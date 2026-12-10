"""32-bit QWeBasic bridge client.

The bridge is a small C# x86 executable compiled from ``bridge/WeToolBridge.cs``.
It hosts a real ``QApplication`` + ``QWeBasic`` instance from the target
installation and exposes a line-based JSON protocol over loopback TCP.  The
Python application is 64-bit, so this process boundary is required: QWeBasic
and the Qt5 DLLs it loads are all 32-bit.
"""
from __future__ import annotations

import base64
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


class NativeBridge:
    def __init__(self, executable: Path, target_root: Path, startup_timeout: float = 25.0):
        self.executable = Path(executable)
        self.target_root = Path(target_root)
        self.startup_timeout = startup_timeout
        self.process: subprocess.Popen | None = None
        self.port: int | None = None
        self._lock = threading.Lock()
        self._stderr_path = Path(tempfile.gettempdir()) / "wetool_bridge_stderr.log"

    # ------------------------------------------------------------------ process
    def start(self) -> None:
        if self.process is not None and self.process.poll() is None and self.port:
            return
        if not self.executable.exists():
            raise BridgeError(f"桥接程序不存在：{self.executable}")
        if not self.target_root.exists():
            raise BridgeError(f"目标应用目录不存在：{self.target_root}")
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
                    return
            except OSError:
                time.sleep(0.05)
        raise BridgeError("桥接端口未就绪")

    def close(self) -> None:
        self.stop()

    def stop(self) -> None:
        if self.process is not None:
            try:
                if self.port:
                    self.request("shutdown", timeout=3)
            except Exception:  # noqa: BLE001
                pass
            try:
                self.process.wait(timeout=3)
            except Exception:  # noqa: BLE001
                try:
                    self.process.kill()
                except Exception:  # noqa: BLE001
                    pass
        proc = self.process
        self.process = None
        self.port = None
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
