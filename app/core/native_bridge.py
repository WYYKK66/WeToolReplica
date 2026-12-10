"""32-bit QWeBasic bridge client.

The bridge is a small C# x86 executable compiled from ``bridge/WeToolBridge.cs``.
It hosts a real ``QApplication`` + ``QWeBasic`` instance from the target
installation and exposes a line-based JSON protocol over loopback TCP.  The
Python application is 64-bit, so this process boundary is required: QWeBasic
and the Qt5 DLLs it loads are all 32-bit.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import queue
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any


class BridgeError(RuntimeError):
    pass


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _bridge_process_ports() -> list[tuple[int, int]]:
    """Return (port, pid) for WeToolBridge.exe TCP listeners on this host."""
    if os.name != "nt":
        return []
    try:
        tasklist = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq WeToolBridge.exe", "/FO", "CSV", "/NH"],
            text=True, errors="replace", timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    pids: set[int] = set()
    for row in csv.reader(tasklist.splitlines()):
        if len(row) >= 2:
            try:
                pids.add(int(row[1]))
            except ValueError:
                pass
    if not pids:
        return []
    try:
        netstat = subprocess.check_output(
            ["netstat", "-ano", "-p", "TCP"], text=True, errors="replace", timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return []
    found: list[tuple[int, int]] = []
    for line in netstat.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP" or parts[3].upper() != "LISTENING":
            continue
        try:
            pid = int(parts[4])
        except ValueError:
            continue
        if pid not in pids:
            continue
        try:
            _host, port_text = parts[1].rsplit(":", 1)
            port = int(port_text)
        except (ValueError, IndexError):
            continue
        if 0 < port < 65536:
            found.append((port, pid))
    return found


class NativeBridge:
    def __init__(self, executable: Path, target_root: Path, startup_timeout: float = 25.0):
        self.executable = Path(executable)
        self.target_root = Path(target_root)
        self.startup_timeout = startup_timeout
        self.process: subprocess.Popen | None = None
        self.port: int | None = None
        self._lock = threading.Lock()
        self._reused = False
        self._stderr_path = Path(tempfile.gettempdir()) / "wetool_bridge_stderr.log"
        self._state_file = self._make_state_file()

    # ------------------------------------------------------------------ process
    def _make_state_file(self) -> Path:
        base = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "WeToolProReplica"
        try:
            base.mkdir(parents=True, exist_ok=True)
        except OSError:
            base = Path(tempfile.gettempdir())
        target = str(self.target_root.resolve()).lower().encode("utf-8", "replace")
        digest = hashlib.sha1(target).hexdigest()[:12]
        return base / f"bridge-{digest}.json"

    def _state(self) -> dict[str, Any]:
        try:
            data = json.loads(self._state_file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_state(self, port: int, pid: int) -> None:
        data = {
            "port": int(port),
            "pid": int(pid),
            "target_root": str(self.target_root.resolve()),
            "executable": str(self.executable.resolve()),
            "updated_at": time.time(),
        }
        tmp = self._state_file.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self._state_file)
        except OSError:
            pass

    def _probe(self, port: int, timeout: float = 1.5) -> dict[str, Any] | None:
        previous = self.port
        self.port = port
        try:
            return self.request("status", timeout=timeout)
        except (BridgeError, OSError):
            return None
        finally:
            self.port = previous

    def _reuse_existing(self) -> bool:
        state = self._state()
        state_root = str(state.get("target_root", "") or "")
        state_port = int(state.get("port", 0) or 0)
        state_pid = int(state.get("pid", 0) or 0)
        candidates: list[tuple[int, int]] = []
        if state_port and _pid_alive(state_pid) and state_root:
            try:
                same_root = Path(state_root).resolve() == self.target_root.resolve()
            except OSError:
                same_root = False
            if same_root:
                candidates.append((state_port, state_pid))
        candidates.extend(_bridge_process_ports())
        seen: set[int] = set()
        for port, pid in candidates:
            if port in seen:
                continue
            seen.add(port)
            data = self._probe(port)
            if not data:
                continue
            # Only the current bridge protocol carries bridge_pid.  Older
            # helpers are the ones that get stuck in a duplicate-debugger
            # state; replace them instead of reusing their broken session.
            if not data.get("bridge_pid"):
                continue
            # A live bridge may not have received its first "start" command yet;
            # the caller always follows reuse with start_work(), which initializes
            # QWeBasic and retries the debug attach.
            self.port = port
            self._reused = True
            self._write_state(port, pid)
            return True
        return False

    def _kill_helpers(self) -> None:
        if os.name != "nt":
            return
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", "WeToolBridge.exe"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    def start(self) -> None:
        if self.process is not None and self.process.poll() is None and self.port:
            return
        if self._reuse_existing():
            return
        if not self.executable.exists():
            raise BridgeError(f"桥接程序不存在：{self.executable}")
        if not self.target_root.exists():
            raise BridgeError(f"目标应用目录不存在：{self.target_root}")
        # Old installations leave one or more orphan helpers behind.  More than
        # one helper cannot attach to the same WeChat process: DebugActiveProcess
        # accepts only one debugger, so the second silently runs with inner4C=0.
        # Reuse a verified live helper above; otherwise replace every orphan.
        self._kill_helpers()
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._stderr = open(self._stderr_path, "ab", buffering=0)
        self.process = subprocess.Popen(
            [str(self.executable), "--target-root", str(self.target_root)],
            cwd=str(self.target_root),
            stdout=subprocess.PIPE,
            stderr=self._stderr,
            stdin=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        assert self.process.stdout is not None
        line_queue: queue.Queue[str] = queue.Queue()

        def _read_line() -> None:
            try:
                line_queue.put(self.process.stdout.readline().decode("utf-8", "replace").strip())
            except Exception as exc:  # noqa: BLE001
                line_queue.put(f"__ERROR__ {exc}")

        threading.Thread(target=_read_line, daemon=True).start()
        try:
            line = line_queue.get(timeout=self.startup_timeout)
        except queue.Empty:
            self.stop()
            raise BridgeError("桥接程序启动超时（未输出端口）")
        if not line.startswith("PORT "):
            self.stop()
            raise BridgeError(f"桥接程序启动失败：{line or '无输出'}")
        self.port = int(line.split()[1])
        # Wait for the port to accept; the listener is created before printing,
        # but a short retry avoids a race with the accept thread.
        deadline = time.time() + 5
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.5):
                    self._write_state(self.port, self.process.pid)
                    return
            except OSError:
                time.sleep(0.05)
        raise BridgeError("桥接端口未就绪")

    def close(self) -> None:
        self.stop()

    def detach(self) -> None:
        """Release the client handle without killing the shared bridge.

        The bridge is a machine-level daemon: closing one app window must not
        stop the single debugger attached to WeChat.  The next app instance
        finds the port file and reuses the same bridge.
        """
        self.process = None
        self.port = None
        self._reused = False

    def stop(self, terminate: bool = True) -> None:
        proc = self.process
        if terminate and self.port:
            try:
                self.request("shutdown", timeout=3)
            except Exception:  # noqa: BLE001
                pass
        if proc is not None and terminate:
            try:
                proc.wait(timeout=3)
            except Exception:  # noqa: BLE001
                try:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    pass
        self.process = None
        self.port = None
        self._reused = False
        if terminate:
            try:
                self._state_file.unlink()
            except OSError:
                pass
        try:
            if proc is not None and proc.stdout is not None:
                proc.stdout.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            if getattr(self, "_stderr", None):
                self._stderr.close()
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------------ protocol
    def request(self, cmd: str, timeout: float = 30.0, **params: Any) -> dict[str, Any]:
        if not self.port:
            raise BridgeError("桥接未启动")
        payload = {"id": int(time.time() * 1000) & 0x7FFFFFFF, "cmd": cmd}
        payload.update(params)
        wire = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        with self._lock:
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=timeout) as sock:
                    sock.sendall(wire)
                    chunks = bytearray()
                    while not chunks.endswith(b"\n"):
                        part = sock.recv(65536)
                        if not part:
                            break
                        chunks.extend(part)
            except OSError as exc:
                raise BridgeError(f"桥接通信失败：{exc}") from exc
        line = chunks.decode("utf-8", "replace").rstrip("\n")
        fields = line.split("\t", 2)
        if len(fields) != 3:
            raise BridgeError(f"桥接响应格式错误：{line[:200]}")
        _id, ok_text, body = fields
        try:
            decoded = json.loads(base64.b64decode(body).decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise BridgeError(f"桥接响应解码失败：{exc}") from exc
        if ok_text != "true":
            raise BridgeError(str(decoded.get("message", "桥接调用失败")))
        # Status returns a nested JSON string under "message" for compatibility
        # with the first bridge revision; unwrap it when present.
        message = decoded.get("message")
        if isinstance(message, str) and message.startswith("{"):
            try:
                parsed = json.loads(message)
                if isinstance(parsed, dict):
                    return parsed
            except ValueError:
                pass
        return decoded

    def status(self) -> dict[str, Any]:
        return self.request("status", timeout=5)

    def start_work(self) -> dict[str, Any]:
        return self.request("start", timeout=20)

    def stop_work(self) -> dict[str, Any]:
        return self.request("stop", timeout=10)

    def open_wechat(self) -> dict[str, Any]:
        return self.request("open_wechat", timeout=10)

    def show_wechat(self) -> dict[str, Any]:
        return self.request("show_wechat", timeout=10)

    def send_text(self, target: str, text: str) -> dict[str, Any]:
        return self.request("send_text", target=target, text=text, timeout=20)

    def send_msg(self, target: str, content: str, msg_type: str = "text", **extra: Any) -> dict[str, Any]:
        params = {"target": target, "content": content, "msg_type": msg_type}
        params.update({key: value for key, value in extra.items() if value is not None})
        return self.request("send_msg", timeout=30, **params)

    def set_room_announcement(self, group: str, text: str) -> dict[str, Any]:
        return self.request("set_room_announcement", group=group, text=text, timeout=20)

    def accept_friend(self, wxid: str, verify: str = "") -> dict[str, Any]:
        return self.request("accept_friend", wxid=wxid, verify=verify, timeout=20)

    def add_friend(self, wxid: str, message: str = "") -> dict[str, Any]:
        return self.request("add_friend", wxid=wxid, message=message, timeout=20)

    def delete_friend(self, wxid: str) -> dict[str, Any]:
        return self.request("delete_friend", wxid=wxid, timeout=20)

    def set_remark(self, wxid: str, remark: str) -> dict[str, Any]:
        return self.request("set_remark", wxid=wxid, remark=remark, timeout=20)

    def set_room_name(self, group: str, name: str) -> dict[str, Any]:
        return self.request("set_room_name", group=group, name=name, timeout=20)

    def remove_member(self, group: str, member: str) -> dict[str, Any]:
        return self.request("remove_member", group=group, member=member, timeout=20)

    def get_contacts(self) -> dict[str, Any]:
        return self.request("get_contacts", timeout=30)

    def get_rooms(self) -> dict[str, Any]:
        return self.request("get_rooms", timeout=30)

    def get_members(self, group: str) -> dict[str, Any]:
        return self.request("get_members", group=group, timeout=20)

    def invite_members(self, group: str, contacts: list[str]) -> dict[str, Any]:
        return self.request("invite_members", group=group, contacts=contacts, timeout=40)

    def accept_group_invite(self, group: str) -> dict[str, Any]:
        return self.request("accept_group_invite", group=group, timeout=20)

    def poll_events(self) -> dict[str, Any]:
        return self.request("poll_events", timeout=5)
