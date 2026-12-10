using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

internal static class Program
{
    private const string DefaultVersion = "2.8.0.121";
    private static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    private static readonly ConcurrentQueue<Job> Jobs = new ConcurrentQueue<Job>();
    private static readonly object QtGate = new object();

    private static IntPtr _qtCore;
    private static IntPtr _qwb;
    private static IntPtr _instance;
    private static IntPtr _private;
    private static bool _started;
    private static volatile bool _running = true;
    private static TcpListener _listener;
    private static string _targetRoot;
    private static int _lastContactCount = -1;
    private static DateTime _lastContactScanAt = DateTime.MinValue;
    private static string _loginWxid = "";
    private static string _loginNickname = "";

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool SetDllDirectoryW(string path);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr LoadLibraryW(string path);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr GetModuleHandleW(string name);

    [DllImport("kernel32.dll", CharSet = CharSet.Ansi, SetLastError = true)]
    private static extern IntPtr GetProcAddress(IntPtr module, string name);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool FreeLibrary(IntPtr module);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint processId);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool Module32FirstW(IntPtr snapshot, ref ModuleEntry32 entry);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool Module32NextW(IntPtr snapshot, ref ModuleEntry32 entry);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr OpenProcess(uint access, bool inheritHandle, uint processId);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool ReadProcessMemory(IntPtr process, IntPtr address, byte[] buffer, int size, out IntPtr read);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool CloseHandle(IntPtr handle);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr FindWindowW(string className, string windowName);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct ModuleEntry32
    {
        public int dwSize;
        public int th32ModuleID;
        public int th32ProcessID;
        public int GlblcntUsage;
        public int ProccntUsage;
        public IntPtr modBaseAddr;
        public int modBaseSize;
        public IntPtr hModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)]
        public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)]
        public string szExePath;
    }

    [DllImport("Qt5Widgets.dll", EntryPoint = "??0QApplication@@QAE@AAHPAPADH@Z", CallingConvention = CallingConvention.ThisCall)]
    private static extern void QApplicationCtor(IntPtr self, ref int argc, IntPtr argv, int flags);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl, CharSet = CharSet.Unicode)]
    private delegate IntPtr FromWCharArrayFn(IntPtr result, string text, int length);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void QStringDtorFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void SetApplicationNameFn(IntPtr name);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate IntPtr InstanceFn();

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate IntPtr PrivateSingletonFn();

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void StartWorkFn(IntPtr self, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void VoidFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate byte BoolFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate int IntFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SendTextMsgFn(IntPtr self, IntPtr target, IntPtr text, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SendMsgOnlyFn(IntPtr self, IntPtr message, int flag, ulong msgId);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SetAnnouncementFn(IntPtr self, IntPtr group, IntPtr text);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void AcceptFriendFn(IntPtr self, IntPtr wxid, IntPtr verify, int scene, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void AddFriendFn(IntPtr self, IntPtr wxid, IntPtr message, int unknown, int scene, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void DeleteFriendFn(IntPtr self, IntPtr wxid, int unknown, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SetRemarkFn(IntPtr self, IntPtr wxid, IntPtr remark, int unknown, int scene, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SetRoomNameFn(IntPtr self, IntPtr group, IntPtr name);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void DelRoomMemberFn(IntPtr self, IntPtr group, IntPtr member, int flag);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void GetRoomListFn(IntPtr self, IntPtr result);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void GetMemberListFn(IntPtr self, IntPtr result, IntPtr group);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void GetFriendsOfRoomFn(IntPtr self, IntPtr result, IntPtr group);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void RequestRoomInfoFn(IntPtr self, IntPtr group);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate int GetRoomMemberCountFn(IntPtr self, IntPtr group);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void SendInviteFn(IntPtr self, IntPtr group, IntPtr member, int flag, int unknown);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void AcceptInviteFn(IntPtr self, IntPtr group);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate int ToWCharArrayFn(IntPtr self, IntPtr buffer);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate byte DebugAttachFn(IntPtr self, uint pid);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate IntPtr DebugCtorFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void DebugSetVersionFn(IntPtr self, IntPtr value);

    [UnmanagedFunctionPointer(CallingConvention.ThisCall)]
    private delegate void DebugVoidFn(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void NotifyCallback(int type, uint param2, int param3, IntPtr context);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void ProcessEventsFn(int flags);

    private static FromWCharArrayFn _fromWCharArray;
    private static QStringDtorFn _qstringDtor;
    private static StartWorkFn _startWork;
    private static VoidFn _stopWork;
    private static VoidFn _openWeChat;
    private static VoidFn _showWeChatWnd;
    private static BoolFn _isLogin;
    private static IntFn _wechatPid;
    private static SendTextMsgFn _sendText;
    private static SendMsgOnlyFn _sendMsgOnly;
    private static SetAnnouncementFn _setAnnouncement;
    private static AcceptFriendFn _acceptFriend;
    private static AddFriendFn _addFriend;
    private static DeleteFriendFn _deleteFriend;
    private static SetRemarkFn _setRemark;
    private static SetRoomNameFn _setRoomName;
    private static DelRoomMemberFn _delRoomMember;
    private static GetRoomListFn _getRooms;
    private static GetMemberListFn _getMembers;
    private static GetFriendsOfRoomFn _getFriendsOfRoom;
    private static RequestRoomInfoFn _requestRoomInfo;
    private static GetRoomMemberCountFn _getRoomMemberCount;
    private static SendInviteFn _sendInvite;
    private static AcceptInviteFn _acceptInvite;
    private static ToWCharArrayFn _toWCharArray;
    private static DebugAttachFn _debugAttach;
    private static DebugCtorFn _debugCtor;
    private static DebugSetVersionFn _debugSetVersion;
    private static DebugVoidFn _debugGetContacts;
    private static IntPtr _sharedNull;
    private static ProcessEventsFn _processEvents;

    private sealed class NativeEvent
    {
        public int type;
        public uint param2;
        public int param3;
    }

    private sealed class WeChatContact
    {
        public string Wxid = "";
        public string Nickname = "";
        public string Remark = "";
        public string Alias = "";
        public bool IsRoom;
        public string DisplayName
        {
            get
            {
                if (!string.IsNullOrEmpty(Remark)) return Remark;
                if (!string.IsNullOrEmpty(Nickname)) return Nickname;
                return Wxid;
            }
        }
    }

    private static readonly ConcurrentQueue<NativeEvent> Events = new ConcurrentQueue<NativeEvent>();
    private static NotifyCallback _notifyCallback;
    private static IntPtr _debug;
    private static IntPtr _debugInner;
    private static IntPtr _originalCallback;
    private static IntPtr _originalContext;
    private static bool _callbackInstalled;
    private static volatile bool _forwardOriginal = true;

    private sealed class Job
    {
        public Dictionary<string, object> Request;
        public string Response;
        public readonly ManualResetEventSlim Done = new ManualResetEventSlim(false);
    }

    private static void Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        Console.InputEncoding = Encoding.UTF8;
        _targetRoot = ArgValue(args, "--target-root", "");
        if (string.IsNullOrWhiteSpace(_targetRoot) || !Directory.Exists(_targetRoot))
        {
            Console.Error.WriteLine("target root missing: " + _targetRoot);
            Environment.Exit(2);
        }

        try
        {
            InitializeQt();
            InitializeQWeBasic();
            StartServer(ArgInt(args, "--port", 0));
            RunLoop();
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("bridge fatal: " + ex);
            try { Console.Error.WriteLine(ex.StackTrace); } catch { }
            Environment.Exit(1);
        }
    }

    private static string ArgValue(string[] args, string name, string fallback)
    {
        for (var i = 0; i < args.Length - 1; i++)
            if (args[i] == name) return args[i + 1];
        return fallback;
    }

    private static int ArgInt(string[] args, string name, int fallback)
    {
        int value;
        return int.TryParse(ArgValue(args, name, ""), out value) ? value : fallback;
    }

    private static void InitializeQt()
    {
        SetDllDirectoryW(_targetRoot);
        Environment.SetEnvironmentVariable("QT_PLUGIN_PATH", _targetRoot);
        Environment.SetEnvironmentVariable("QT_QPA_PLATFORM", "windows");
        Environment.SetEnvironmentVariable("QT_OPENGL", "software");
        Environment.SetEnvironmentVariable("PATH", _targetRoot + ";" + Environment.GetEnvironmentVariable("PATH"));

        _qtCore = LoadLibraryW(Path.Combine(_targetRoot, "Qt5Core.dll"));
        if (_qtCore == IntPtr.Zero)
            throw new InvalidOperationException("Qt5Core.dll load failed: " + Marshal.GetLastWin32Error());
        var widgets = LoadLibraryW(Path.Combine(_targetRoot, "Qt5Widgets.dll"));
        if (widgets == IntPtr.Zero)
            throw new InvalidOperationException("Qt5Widgets.dll load failed: " + Marshal.GetLastWin32Error());

        var appMem = Marshal.AllocHGlobal(0x1000);
        for (var i = 0; i < 0x1000; i++) Marshal.WriteByte(appMem, i, 0);
        var argv = Marshal.AllocHGlobal(IntPtr.Size * 2);
        var arg0 = Marshal.StringToHGlobalAnsi("WeToolBridge");
        Marshal.WriteIntPtr(argv, 0, arg0);
        Marshal.WriteIntPtr(argv, IntPtr.Size, IntPtr.Zero);
        var argc = 1;
        QApplicationCtor(appMem, ref argc, argv, 0);
        Console.Error.WriteLine("qt ready");
    }

    private static void InitializeQWeBasic()
    {
        var fromPtr = GetProcAddress(_qtCore, "?fromWCharArray@QString@@SA?AV1@PB_WH@Z");
        var dtorPtr = GetProcAddress(_qtCore, "??1QString@@QAE@XZ");
        var toWPtr = GetProcAddress(_qtCore, "?toWCharArray@QString@@QBEHPA_W@Z");
        if (fromPtr == IntPtr.Zero || dtorPtr == IntPtr.Zero || toWPtr == IntPtr.Zero)
            throw new InvalidOperationException("QString exports missing");
        _fromWCharArray = Marshal.GetDelegateForFunctionPointer<FromWCharArrayFn>(fromPtr);
        _qstringDtor = Marshal.GetDelegateForFunctionPointer<QStringDtorFn>(dtorPtr);
        _toWCharArray = Marshal.GetDelegateForFunctionPointer<ToWCharArrayFn>(toWPtr);
        var processEventsPtr = GetProcAddress(_qtCore, "?processEvents@QCoreApplication@@SAXV?$QFlags@W4ProcessEventsFlag@QEventLoop@@@@@Z");
        if (processEventsPtr != IntPtr.Zero)
            _processEvents = Marshal.GetDelegateForFunctionPointer<ProcessEventsFn>(processEventsPtr);
        _sharedNull = GetProcAddress(_qtCore, "?shared_null@QListData@@2UData@1@B");

        // QWeBasicPrivate::Init (FUN_101107c0) keys its internal object off
        // QCoreApplication::applicationName().  The original process is
        // WeToolPro.exe; without this the bridge creates a second, empty
        // instance and IsWechatLogin always returns false.
        var setAppNamePtr = GetProcAddress(_qtCore, "?setApplicationName@QCoreApplication@@SAXABVQString@@@Z");
        if (setAppNamePtr != IntPtr.Zero)
        {
            var appName = QString("WeToolPro");
            try
            {
                var setAppName = Marshal.GetDelegateForFunctionPointer<SetApplicationNameFn>(setAppNamePtr);
                setAppName(appName);
                Console.Error.WriteLine("qt applicationName=WeToolPro");
            }
            finally
            {
                QStringFree(appName);
            }
        }
        else
        {
            Console.Error.WriteLine("qt setApplicationName unavailable");
        }

        _qwb = LoadLibraryW(Path.Combine(_targetRoot, "QWeBasic.dll"));
        if (_qwb == IntPtr.Zero)
            throw new InvalidOperationException("QWeBasic.dll load failed: " + Marshal.GetLastWin32Error());

        var debugModule = GetModuleHandleW("WeDebug.dll");
        if (debugModule == IntPtr.Zero)
        {
            var debugPath = Path.Combine(_targetRoot, "WeChatVersion", "2.8.0.121", "WeDebug.dll");
            debugModule = LoadLibraryW(debugPath);
        }
        if (debugModule != IntPtr.Zero)
        {
            var attachPtr = GetProcAddress(debugModule, "?Attach@CWeDebug@@QAE_NK@Z");
            if (attachPtr != IntPtr.Zero)
                _debugAttach = Marshal.GetDelegateForFunctionPointer<DebugAttachFn>(attachPtr);
            var ctorPtr = GetProcAddress(debugModule, "??0CWeDebug@@QAE@XZ");
            if (ctorPtr != IntPtr.Zero)
                _debugCtor = Marshal.GetDelegateForFunctionPointer<DebugCtorFn>(ctorPtr);
            var versionPtr = GetProcAddress(debugModule, "?SetVersionStr@CWeDebug@@QAEXPB_W@Z");
            if (versionPtr != IntPtr.Zero)
                _debugSetVersion = Marshal.GetDelegateForFunctionPointer<DebugSetVersionFn>(versionPtr);
            var contactsPtr = GetProcAddress(debugModule, "?GetContactData@CWeDebug@@QAEXXZ");
            if (contactsPtr != IntPtr.Zero)
                _debugGetContacts = Marshal.GetDelegateForFunctionPointer<DebugVoidFn>(contactsPtr);
        }
        if (_debugAttach == null)
            Console.Error.WriteLine("CWeDebug::Attach unavailable");

        var instPtr = GetProcAddress(_qwb, "?Instance@QWeBasic@@SAPAV1@XZ");
        var startPtr = GetProcAddress(_qwb, "?StartWork@QWeBasic@@QAEXW4EUseWeChatFlag@1@@Z");
        var stopPtr = GetProcAddress(_qwb, "?StopWork@QWeBasic@@QAEXXZ");
        var openPtr = GetProcAddress(_qwb, "?OpenWeChat@QWeBasic@@QAEXXZ");
        var showPtr = GetProcAddress(_qwb, "?ShowWeCahtWnd@QWeBasic@@QAEXXZ");
        var loginPtr = GetProcAddress(_qwb, "?IsWechatLogin@QWeBasic@@QAE_NXZ");
        var pidPtr = GetProcAddress(_qwb, "?WeChatPid@QWeBasic@@QAEHXZ");
        var sendPtr = GetProcAddress(_qwb, "?SendTextMsg@QWeBasic@@QAEXABVQString@@0H@Z");
        var sendOnlyPtr = GetProcAddress(_qwb, "?SendMsgOnly@QWeBasic@@QAEXABUQWeSendMsg@@H_K@Z");
        var announcePtr = GetProcAddress(_qwb, "?SetRoomAnnouncement@QWeBasicPrivate@@QAEXABVQString@@0@Z");
        var acceptPtr = GetProcAddress(_qwb, "?AcceptFriend@QWeBasicPrivate@@QAEXABVQString@@0HH@Z");
        var addPtr = GetProcAddress(_qwb, "?AddFriend@QWeBasicPrivate@@QAEXABVQString@@0_NHH@Z");
        var deletePtr = GetProcAddress(_qwb, "?DeleteFriend@QWeBasicPrivate@@QAEXABVQString@@HH@Z");
        var remarkPtr = GetProcAddress(_qwb, "?SetRemark@QWeBasicPrivate@@QAEXABVQString@@0HH_N@Z");
        var roomNamePtr = GetProcAddress(_qwb, "?SetRoomName@QWeBasicPrivate@@QAEXABVQString@@0@Z");
        var delMemberPtr = GetProcAddress(_qwb, "?DelRoomMember@QWeBasicPrivate@@QAEXVQString@@ABV2@_N@Z");
        var roomsPtr = GetProcAddress(_qwb, "?GetAllRoomIdList@QWeBasic@@QAE?AVQStringList@@XZ");
        var membersPtr = GetProcAddress(_qwb, "?GetAllMemberIdList@QWeBasic@@QAE?AVQStringList@@ABVQString@@@Z");
        var friendsOfRoomPtr = GetProcAddress(_qwb, "?GetFriendsOfRoom@QWeBasic@@QAE?AVQStringList@@ABVQString@@@Z");
        var requestRoomPtr = GetProcAddress(_qwb, "?RequestRoomInfo@QWeBasicPrivate@@QAEXABVQString@@@Z");
        var roomCountPtr = GetProcAddress(_qwb, "?GetRoomMemberCount@QWeBasic@@QAEHABVQString@@@Z");
        var invitePtr = GetProcAddress(_qwb, "?SendInviteMsg@QWeBasicPrivate@@QAEXABVQString@@0_NH@Z");
        var acceptInvitePtr = GetProcAddress(_qwb, "?AcceptInvite@QWeBasicPrivate@@QAEXABVQString@@@Z");
        if (instPtr == IntPtr.Zero || startPtr == IntPtr.Zero || loginPtr == IntPtr.Zero ||
            pidPtr == IntPtr.Zero || sendPtr == IntPtr.Zero || sendOnlyPtr == IntPtr.Zero)
            throw new InvalidOperationException("QWeBasic export set incomplete");

        _startWork = Marshal.GetDelegateForFunctionPointer<StartWorkFn>(startPtr);
        if (stopPtr != IntPtr.Zero) _stopWork = Marshal.GetDelegateForFunctionPointer<VoidFn>(stopPtr);
        if (openPtr != IntPtr.Zero) _openWeChat = Marshal.GetDelegateForFunctionPointer<VoidFn>(openPtr);
        if (showPtr != IntPtr.Zero) _showWeChatWnd = Marshal.GetDelegateForFunctionPointer<VoidFn>(showPtr);
        _isLogin = Marshal.GetDelegateForFunctionPointer<BoolFn>(loginPtr);
        _wechatPid = Marshal.GetDelegateForFunctionPointer<IntFn>(pidPtr);
        _sendText = Marshal.GetDelegateForFunctionPointer<SendTextMsgFn>(sendPtr);
        _sendMsgOnly = Marshal.GetDelegateForFunctionPointer<SendMsgOnlyFn>(sendOnlyPtr);
        if (announcePtr != IntPtr.Zero)
            _setAnnouncement = Marshal.GetDelegateForFunctionPointer<SetAnnouncementFn>(announcePtr);
        if (acceptPtr != IntPtr.Zero) _acceptFriend = Marshal.GetDelegateForFunctionPointer<AcceptFriendFn>(acceptPtr);
        if (addPtr != IntPtr.Zero) _addFriend = Marshal.GetDelegateForFunctionPointer<AddFriendFn>(addPtr);
        if (deletePtr != IntPtr.Zero) _deleteFriend = Marshal.GetDelegateForFunctionPointer<DeleteFriendFn>(deletePtr);
        if (remarkPtr != IntPtr.Zero) _setRemark = Marshal.GetDelegateForFunctionPointer<SetRemarkFn>(remarkPtr);
        if (roomNamePtr != IntPtr.Zero) _setRoomName = Marshal.GetDelegateForFunctionPointer<SetRoomNameFn>(roomNamePtr);
        if (delMemberPtr != IntPtr.Zero) _delRoomMember = Marshal.GetDelegateForFunctionPointer<DelRoomMemberFn>(delMemberPtr);
        if (roomsPtr != IntPtr.Zero) _getRooms = Marshal.GetDelegateForFunctionPointer<GetRoomListFn>(roomsPtr);
        if (membersPtr != IntPtr.Zero) _getMembers = Marshal.GetDelegateForFunctionPointer<GetMemberListFn>(membersPtr);
        if (friendsOfRoomPtr != IntPtr.Zero) _getFriendsOfRoom = Marshal.GetDelegateForFunctionPointer<GetFriendsOfRoomFn>(friendsOfRoomPtr);
        if (requestRoomPtr != IntPtr.Zero) _requestRoomInfo = Marshal.GetDelegateForFunctionPointer<RequestRoomInfoFn>(requestRoomPtr);
        if (roomCountPtr != IntPtr.Zero) _getRoomMemberCount = Marshal.GetDelegateForFunctionPointer<GetRoomMemberCountFn>(roomCountPtr);
        if (invitePtr != IntPtr.Zero) _sendInvite = Marshal.GetDelegateForFunctionPointer<SendInviteFn>(invitePtr);
        if (acceptInvitePtr != IntPtr.Zero) _acceptInvite = Marshal.GetDelegateForFunctionPointer<AcceptInviteFn>(acceptInvitePtr);

        var instanceFn = Marshal.GetDelegateForFunctionPointer<InstanceFn>(instPtr);
        _instance = instanceFn();
        if (_instance == IntPtr.Zero)
            throw new InvalidOperationException("QWeBasic::Instance returned null");
        try
        {
            // FUN_10110420, RVA 0x110420: QWeBasicPrivate singleton used by the
            // public QWeBasic wrappers; not exported, resolved by module-relative RVA.
            var privateFn = Marshal.GetDelegateForFunctionPointer<PrivateSingletonFn>(IntPtr.Add(_qwb, 0x110420));
            _private = privateFn();
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("private singleton unavailable: " + ex.Message);
            _private = IntPtr.Zero;
        }
        Console.Error.WriteLine("qwebasic ready instance=0x" + _instance.ToInt64().ToString("X") +
                                " private=0x" + _private.ToInt64().ToString("X"));
    }

    private static bool EnsureDebugObject()
    {
        if (_private == IntPtr.Zero || _debugCtor == null) return false;

        // The live CWeDebug object is owned by the CWeBasic wrapper at
        // p8->obj+0x54.  QWeBasicPrivate+0x54 is a separate shell that exists
        // before the worker starts and is not the object QWeBasic wires up.
        var p8 = Marshal.ReadIntPtr(_private, 0x8);
        var obj = p8 == IntPtr.Zero ? IntPtr.Zero : Marshal.ReadIntPtr(p8);
        var live = obj == IntPtr.Zero ? IntPtr.Zero : Marshal.ReadIntPtr(obj, 0x54);
        if (live != IntPtr.Zero)
        {
            var liveInner = Marshal.ReadIntPtr(live);
            if (liveInner != IntPtr.Zero)
            {
                _debug = live;
                _debugInner = liveInner;
                return true;
            }
        }

        var current = Marshal.ReadIntPtr(_private, 0x54);
        if (current != IntPtr.Zero)
        {
            var inner = Marshal.ReadIntPtr(current);
            if (inner != IntPtr.Zero)
            {
                _debug = current;
                _debugInner = inner;
                return true;
            }
        }

        // QWeBasic only constructs CWeDebug while its worker thread starts.  When
        // that thread has not reached the constructor, +0x54 is null or a shell
        // with a null inner pointer.  Build the singleton here so Attach and the
        // callback slot target a real object.
        var outer = Marshal.AllocHGlobal(4);
        Marshal.WriteIntPtr(outer, IntPtr.Zero);
        _debugCtor(outer);
        _debugInner = Marshal.ReadIntPtr(outer);
        if (_debugInner == IntPtr.Zero)
        {
            Marshal.FreeHGlobal(outer);
            return false;
        }
        _debug = outer;
        Marshal.WriteIntPtr(_private, 0x54, outer);
        if (_debugSetVersion != null)
        {
            var version = Marshal.StringToHGlobalUni("2.8.0.121");
            try { _debugSetVersion(outer, version); }
            finally { Marshal.FreeHGlobal(version); }
        }
        Console.Error.WriteLine("CWeDebug created inner=0x" + _debugInner.ToInt64().ToString("X"));
        return true;
    }

    private static IntPtr QString(string value)
    {
        var mem = Marshal.AllocHGlobal(8);
        for (var i = 0; i < 8; i++) Marshal.WriteByte(mem, i, 0);
        _fromWCharArray(mem, value ?? "", -1);
        return mem;
    }

    private static void QStringFree(IntPtr value)
    {
        if (value == IntPtr.Zero) return;
        try { _qstringDtor(value); } catch { }
        Marshal.FreeHGlobal(value);
    }

    private static string[] ReadStringList(IntPtr list)
    {
        var data = Marshal.ReadIntPtr(list);
        if (data == IntPtr.Zero) return new string[0];
        var begin = Marshal.ReadInt32(data, 8);
        var end = Marshal.ReadInt32(data, 0xC);
        var array = Marshal.ReadIntPtr(data, 0x10);
        if (array == IntPtr.Zero || end <= begin) return new string[0];
        var count = end - begin;
        var result = new string[count];
        var buffer = Marshal.AllocHGlobal(4096 * 2);
        try
        {
            for (var i = 0; i < count; i++)
            {
                var qstring = Marshal.ReadIntPtr(array, (begin + i) * 4);
                var length = _toWCharArray(qstring, buffer);
                result[i] = length > 0 ? Marshal.PtrToStringUni(buffer, length) : "";
            }
        }
        finally
        {
            Marshal.FreeHGlobal(buffer);
        }
        return result;
    }

    private static IntPtr EmptyStringList()
    {
        var list = Marshal.AllocHGlobal(4);
        Marshal.WriteIntPtr(list, _sharedNull);
        return list;
    }

    private static string[] GetAllRooms()
    {
        if (_getRooms == null) throw new InvalidOperationException("GetAllRoomIdList unavailable");
        var list = EmptyStringList();
        try
        {
            _getRooms(_instance, list);
            return ReadStringList(list);
        }
        finally
        {
            Marshal.FreeHGlobal(list);
        }
    }

    private static string[] GetAllMembers(string group)
    {
        var qGroup = QString(group);
        var list = EmptyStringList();
        try
        {
            if (_getMembers != null)
            {
                _getMembers(_instance, list, qGroup);
                var native = ReadStringList(list);
                if (native.Length > 0) return native;
            }
            if (_getFriendsOfRoom != null)
            {
                var fallback = EmptyStringList();
                try
                {
                    _getFriendsOfRoom(_instance, fallback, qGroup);
                    return ReadStringList(fallback);
                }
                finally
                {
                    Marshal.FreeHGlobal(fallback);
                }
            }
            return new string[0];
        }
        finally
        {
            QStringFree(qGroup);
            Marshal.FreeHGlobal(list);
        }
    }

    private static int GetWeChatPid()
    {
        // Prefer the logged-in main window.  A machine can have both the
        // login window and an older logged-in WeChat.exe process alive.
        try
        {
            var hwnd = FindWindowW("WeChatMainWndForPC", null);
            if (hwnd != IntPtr.Zero)
            {
                uint windowPid;
                GetWindowThreadProcessId(hwnd, out windowPid);
                if (windowPid > 0) return (int)windowPid;
            }
        }
        catch { }
        try
        {
            var pid = _wechatPid(_instance);
            if (pid > 0) return pid;
        }
        catch { }
        try
        {
            foreach (var proc in Process.GetProcessesByName("WeChat"))
            {
                if (proc.MainWindowHandle != IntPtr.Zero && proc.MainWindowTitle == "微信")
                    return proc.Id;
            }
            var procs = Process.GetProcessesByName("WeChat");
            if (procs.Length > 0) return procs[0].Id;
        }
        catch { }
        return 0;
    }

    private static IntPtr FindModuleBase(int pid, string moduleName)
    {
        var snapshot = CreateToolhelp32Snapshot(0x18, (uint)pid);
        if (snapshot == IntPtr.Zero || snapshot == new IntPtr(-1)) return IntPtr.Zero;
        try
        {
            var entry = new ModuleEntry32();
            entry.dwSize = Marshal.SizeOf(typeof(ModuleEntry32));
            if (!Module32FirstW(snapshot, ref entry)) return IntPtr.Zero;
            do
            {
                if (string.Equals(entry.szModule, moduleName, StringComparison.OrdinalIgnoreCase))
                    return entry.modBaseAddr;
            } while (Module32NextW(snapshot, ref entry));
        }
        finally
        {
            CloseHandle(snapshot);
        }
        return IntPtr.Zero;
    }

    private static uint ReadU32(IntPtr process, IntPtr address)
    {
        var buffer = new byte[4];
        IntPtr read;
        if (!ReadProcessMemory(process, address, buffer, 4, out read) || read.ToInt64() != 4) return 0;
        return BitConverter.ToUInt32(buffer, 0);
    }

    private static byte ReadU8(IntPtr process, IntPtr address)
    {
        var buffer = new byte[1];
        IntPtr read;
        if (!ReadProcessMemory(process, address, buffer, 1, out read) || read.ToInt64() != 1) return 0xFF;
        return buffer[0];
    }

    private static string ReadUtf16(IntPtr process, uint address, uint length)
    {
        if (address < 0x10000 || length == 0 || length > 4096) return "";
        var buffer = new byte[length * 2];
        IntPtr read;
        if (!ReadProcessMemory(process, new IntPtr((long)address), buffer, buffer.Length, out read) ||
            read.ToInt64() != buffer.Length) return "";
        return Encoding.Unicode.GetString(buffer).TrimEnd('\0');
    }

    private static List<WeChatContact> ScanWeChatContacts()
    {
        var result = new List<WeChatContact>();
        var pid = GetWeChatPid();
        if (pid <= 0) throw new InvalidOperationException("未找到已登录的微信进程");
        var baseAddress = FindModuleBase(pid, "WeChatWin.dll");
        if (baseAddress == IntPtr.Zero) throw new InvalidOperationException("未找到 WeChatWin.dll");
        var process = OpenProcess(0x0410, false, (uint)pid);
        if (process == IntPtr.Zero) throw new InvalidOperationException("无法打开微信进程内存");
        try
        {
            var global = ReadU32(process, new IntPtr(baseAddress.ToInt64() + 0x161cf54));
            if (global == 0) throw new InvalidOperationException("联系人根对象为空");
            var holder = ReadU32(process, new IntPtr((long)global + 0xac));
            if (holder == 0) throw new InvalidOperationException("联系人容器为空");
            var root = ReadU32(process, new IntPtr((long)holder + 4));
            if (root == 0) throw new InvalidOperationException("联系人树为空");

            var stack = new Stack<uint>();
            var seen = new HashSet<uint>();
            stack.Push(root);
            while (stack.Count > 0 && result.Count < 20000 && seen.Count < 40000)
            {
                var node = stack.Pop();
                if (node < 0x10000 || !seen.Add(node)) continue;
                var flag = ReadU8(process, new IntPtr((long)node + 0xd));
                if (flag == 0)
                {
                    var wxid = ReadUtf16(process,
                        ReadU32(process, new IntPtr((long)node + 0x10)),
                        ReadU32(process, new IntPtr((long)node + 0x14)));
                    if (wxid.Length > 0 && !wxid.Contains("\u0000"))
                    {
                        var contact = new WeChatContact();
                        contact.Wxid = wxid;
                        contact.Alias = ReadUtf16(process,
                            ReadU32(process, new IntPtr((long)node + 0x44)),
                            ReadU32(process, new IntPtr((long)node + 0x48)));
                        contact.Remark = ReadUtf16(process,
                            ReadU32(process, new IntPtr((long)node + 0x78)),
                            ReadU32(process, new IntPtr((long)node + 0x7c)));
                        contact.Nickname = ReadUtf16(process,
                            ReadU32(process, new IntPtr((long)node + 0x8c)),
                            ReadU32(process, new IntPtr((long)node + 0x90)));
                        contact.IsRoom = wxid.EndsWith("@chatroom", StringComparison.OrdinalIgnoreCase);
                        result.Add(contact);
                    }
                }
                var left = ReadU32(process, new IntPtr((long)node));
                var right = ReadU32(process, new IntPtr((long)node + 8));
                if (left != 0) stack.Push(left);
                if (right != 0) stack.Push(right);
            }
        }
        finally
        {
            CloseHandle(process);
        }
        return result;
    }

    private static string ReadAnsiStdString(IntPtr process, IntPtr address)
    {
        var header = new byte[0x18];
        IntPtr read;
        if (!ReadProcessMemory(process, address, header, header.Length, out read) || read.ToInt64() != header.Length)
            return "";
        var size = BitConverter.ToInt32(header, 0x10);
        var capacity = BitConverter.ToInt32(header, 0x14);
        if (size <= 0 || size > 1024) return "";
        var data = new byte[size + 1];
        if (capacity < 0x10)
            Array.Copy(header, 0, data, 0, Math.Min(data.Length, 0x10));
        else
        {
            var pointer = new IntPtr(BitConverter.ToInt32(header, 0));
            if (pointer == IntPtr.Zero || !ReadProcessMemory(process, pointer, data, data.Length, out read))
                return "";
        }
        return Encoding.GetEncoding(936).GetString(data).TrimEnd('\0');
    }

    private static void RefreshLoginIdentity()
    {
        var pid = GetWeChatPid();
        if (pid <= 0) return;
        var baseAddress = FindModuleBase(pid, "WeChatWin.dll");
        if (baseAddress == IntPtr.Zero) return;
        var process = OpenProcess(0x0410, false, (uint)pid);
        if (process == IntPtr.Zero) return;
        try
        {
            _loginWxid = ReadAnsiStdString(process, new IntPtr(baseAddress.ToInt64() + 0x161c814));
            _loginNickname = ReadAnsiStdString(process, new IntPtr(baseAddress.ToInt64() + 0x161c9f0));
        }
        finally
        {
            CloseHandle(process);
        }
    }

    private static bool HasContactData()
    {
        if (_lastContactCount >= 0 && (DateTime.UtcNow - _lastContactScanAt).TotalSeconds < 5)
            return _lastContactCount > 0;
        try
        {
            _lastContactCount = ScanWeChatContacts().Count;
            _lastContactScanAt = DateTime.UtcNow;
            return _lastContactCount > 0;
        }
        catch
        {
            _lastContactCount = 0;
            _lastContactScanAt = DateTime.UtcNow;
            return false;
        }
    }

    private static bool IsConnected()
    {
        try { if (_isLogin(_instance) != 0) return true; } catch { }
        return HasContactData();
    }

    private static bool AttachCurrentDebug()
    {
        if (_debugAttach == null || !EnsureDebugObject()) return false;
        if (_debugInner == IntPtr.Zero) return false;
        if (Marshal.ReadByte(_debugInner, 0x4C) != 0) return true;
        var pid = GetWeChatPid();
        if (pid <= 0) return false;
        try
        {
            var ok = _debugAttach(_debug, (uint)pid);
            Console.Error.WriteLine("wechat attach pid=" + pid + " ok=" + ok);
            if (ok == 0) return false;
            if (_debugInner == IntPtr.Zero) return false;
            return Marshal.ReadByte(_debugInner, 0x4C) != 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("wechat attach failed: " + ex.Message);
            return false;
        }
    }

    // The bridge has no UI event loop, so QWeBasic may not receive the original
    // login-state event even though the WeChat window is logged in.  The
    // contact tree is a reliable proof of login; mirror that state into the
    // QWeBasic private object before operations that call its native API.
    private static bool EnsureLoggedIn()
    {
        // Do not trust QWeBasic's cached _isLogin: after a bare debug attach it
        // can be non-zero while WeChat is still sitting on the QR login page.
        // The contact tree is the reliable proof that the account is live.
        if (!HasContactData()) return false;
        try { if (_isLogin(_instance) != 0) return true; } catch { }
        AttachCurrentDebug();
        try { if (_isLogin(_instance) != 0) return true; } catch { }
        try
        {
            var p8 = Marshal.ReadIntPtr(_private, 8);
            var obj = p8 == IntPtr.Zero ? IntPtr.Zero : Marshal.ReadIntPtr(p8);
            if (obj != IntPtr.Zero) Marshal.WriteInt32(obj, 0x44, 3);
        }
        catch { }
        try { return _isLogin(_instance) != 0; } catch { return false; }
    }

    private static List<Dictionary<string, object>> ContactEntries()
    {
        var entries = new List<Dictionary<string, object>>();
        foreach (var contact in ScanWeChatContacts())
        {
            if (contact.IsRoom) continue;
            var item = new Dictionary<string, object>();
            item["wxid"] = contact.Wxid;
            item["nickname"] = contact.Nickname;
            item["remark"] = contact.Remark;
            item["alias"] = contact.Alias;
            item["is_room"] = false;
            entries.Add(item);
        }
        return entries;
    }

    private static List<Dictionary<string, object>> RoomEntries()
    {
        var entries = new List<Dictionary<string, object>>();
        foreach (var contact in ScanWeChatContacts())
        {
            if (!contact.IsRoom) continue;
            var item = new Dictionary<string, object>();
            item["wxid"] = contact.Wxid;
            item["name"] = contact.DisplayName;
            item["nickname"] = contact.Nickname;
            item["remark"] = contact.Remark;
            entries.Add(item);
        }
        return entries;
    }

    private static void InstallCallback()
    {
        if (_callbackInstalled || _private == IntPtr.Zero) return;
        // QWeBasicPrivate+0x54 owns the CWeDebug singleton.  The callback slot is
        // CWeDebug+0x3c / context CWeDebug+0x40; QWeBasicPrivate+0x3c is the
        // room-list data pointer and must not be overwritten.
        if (!EnsureDebugObject())
        {
            Console.Error.WriteLine("CWeDebug singleton unavailable; native events disabled");
            return;
        }
        _originalCallback = Marshal.ReadIntPtr(_debugInner, 0x3c);
        _originalContext = Marshal.ReadIntPtr(_debugInner, 0x40);
        _notifyCallback = OnNativeNotify;
        Marshal.WriteIntPtr(_debugInner, 0x3c, Marshal.GetFunctionPointerForDelegate(_notifyCallback));
        _callbackInstalled = true;
    }

    private static void RestoreCallback()
    {
        if (!_callbackInstalled || _debugInner == IntPtr.Zero) return;
        Marshal.WriteIntPtr(_debugInner, 0x3c, _originalCallback);
        _callbackInstalled = false;
    }

    private static void OnNativeNotify(int type, uint param2, int param3, IntPtr context)
    {
        Events.Enqueue(new NativeEvent { type = type, param2 = param2, param3 = param3 });
        // Keep the QWeBasic event chain intact: the original callback updates
        // Qt signals, login state and the UI notification window.
        if (_forwardOriginal && _originalCallback != IntPtr.Zero)
        {
            try
            {
                var callback = Marshal.GetDelegateForFunctionPointer<NotifyCallback>(_originalCallback);
                callback(type, param2, param3, _originalContext);
            }
            catch
            {
                // The event is already queued; a broken original chain must not
                // take down the native worker thread.
            }
        }
    }

    private static List<Dictionary<string, object>> TakeEvents()
    {
        var result = new List<Dictionary<string, object>>();
        NativeEvent item;
        while (Events.TryDequeue(out item))
        {
            result.Add(new Dictionary<string, object>
            {
                { "type", item.type },
                { "param2", item.param2 },
                { "param3", item.param3 }
            });
        }
        return result;
    }

    private static void StartServer(int requestedPort)
    {
        _listener = new TcpListener(IPAddress.Loopback, requestedPort);
        _listener.Start();
        var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
        Console.WriteLine("PORT " + port);
        Console.Out.Flush();
        var accept = new Thread(AcceptLoop) { IsBackground = true, Name = "bridge-accept" };
        accept.Start();
        Console.Error.WriteLine("bridge listening on 127.0.0.1:" + port);
    }

    private static void AcceptLoop()
    {
        while (_running)
        {
            TcpClient client = null;
            try
            {
                client = _listener.AcceptTcpClient();
                var thread = new Thread(() => HandleClient(client)) { IsBackground = true, Name = "bridge-client" };
                thread.Start();
            }
            catch (SocketException)
            {
                if (!_running) return;
            }
            catch (ObjectDisposedException)
            {
                return;
            }
        }
    }

    private static void HandleClient(TcpClient client)
    {
        try
        {
            using (client)
            using (var stream = client.GetStream())
            using (var reader = new StreamReader(stream, new UTF8Encoding(false), false, 4096, true))
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false), 4096, true))
            {
                writer.AutoFlush = true;
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    Dictionary<string, object> request;
                    try
                    {
                        request = Json.DeserializeObject(line) as Dictionary<string, object>;
                    }
                    catch
                    {
                        writer.WriteLine("0\tfalse\t" + B64("bad json"));
                        continue;
                    }
                    if (request == null)
                    {
                        writer.WriteLine("0\tfalse\t" + B64("bad request"));
                        continue;
                    }
                    var job = new Job { Request = request };
                    Jobs.Enqueue(job);
                    if (!job.Done.Wait(30000))
                    {
                        writer.WriteLine(IdOf(request) + "\tfalse\t" + B64("bridge timeout"));
                        continue;
                    }
                    writer.WriteLine(job.Response);
                }
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("client error: " + ex.Message);
        }
    }

    private static void RunLoop()
    {
        while (_running)
        {
            Job job;
            while (Jobs.TryDequeue(out job))
            {
                try
                {
                    job.Response = Execute(job.Request);
                }
                catch (Exception ex)
                {
                    job.Response = Response(job.Request, false, "bridge exception: " + ex.Message);
                }
                job.Done.Set();
            }
            // QWeBasic posts part of its send/login machinery through Qt's
            // event queue.  The bridge has no QApplication::exec(), so pump
            // queued events from the owning (main) thread here.
            if (_processEvents != null)
            {
                try { _processEvents(0); } catch { }
            }
            Thread.Sleep(10);
        }
    }

    private static string Execute(Dictionary<string, object> request)
    {
        var cmd = Str(request, "cmd");
        lock (QtGate)
        {
            switch (cmd)
            {
                case "ping":
                    return Response(request, true, "pong");
                case "status":
                    return StatusResponse(request);
                case "debug_state":
                    return Response(request, true, DebugState());
                case "debug_contacts":
                {
                    if (_debug == IntPtr.Zero || _debugGetContacts == null)
                        return Response(request, false, "GetContactData unavailable");
                    NativeEvent ignored;
                    while (Events.TryDequeue(out ignored)) { }
                    _forwardOriginal = false;
                    try
                    {
                        _debugGetContacts(_debug);
                    }
                    finally
                    {
                        _forwardOriginal = true;
                    }
                    Thread.Sleep(400);
                    var count = Events.Count;
                    return Response(request, true, "contact events=" + count + " " + DebugState());
                }
                case "force_login":
                {
                    if (_private == IntPtr.Zero) return Response(request, false, "private null");
                    var p8 = Marshal.ReadIntPtr(_private, 8);
                    var obj = p8 == IntPtr.Zero ? IntPtr.Zero : Marshal.ReadIntPtr(p8);
                    if (obj == IntPtr.Zero) return Response(request, false, "obj null");
                    Marshal.WriteInt32(obj, 0x44, 3);
                    return StatusResponse(request);
                }
                case "request_room":
                {
                    if (_private == IntPtr.Zero || _requestRoomInfo == null)
                        return Response(request, false, "RequestRoomInfo unavailable");
                    var group = Str(request, "group");
                    if (group.Length == 0) return Response(request, false, "group empty");
                    var qGroup = QString(group);
                    try { _requestRoomInfo(_instance, qGroup); }
                    finally { QStringFree(qGroup); }
                    Thread.Sleep(500);
                    var members = GetAllMembers(group);
                    return Response(request, true, Json.Serialize(new Dictionary<string, object>
                    {
                        { "members", members }
                    }));
                }
                case "room_count":
                {
                    if (_getRoomMemberCount == null) return Response(request, false, "GetRoomMemberCount unavailable");
                    var group = Str(request, "group");
                    if (group.Length == 0) return Response(request, false, "group empty");
                    var qGroup = QString(group);
                    try
                    {
                        var count = _getRoomMemberCount(_instance, qGroup);
                        return Response(request, true, Json.Serialize(new Dictionary<string, object>
                        {
                            { "group", group }, { "count", count }
                        }));
                    }
                    finally { QStringFree(qGroup); }
                }
                case "start":
                    if (!_started)
                    {
                        EnsureWeChatProcess();
                        _startWork(_instance, 0);
                        InstallCallback();
                        _started = true;
                        // QWeBasic creates its live CWeDebug object on the worker
                        // thread.  Attach after it has settled, then mirror the
                        // verified contact-tree login state.
                        Thread.Sleep(1400);
                    }
                    // A reused bridge may have outlived a WeChat restart.  Retry
                    // the debug attach on every start command; the operation is
                    // idempotent when the same inner object is already attached.
                    AttachCurrentDebug();
                    EnsureLoggedIn();
                    return StatusResponse(request);
                case "stop":
                    if (_started && _stopWork != null) _stopWork(_instance);
                    RestoreCallback();
                    _started = false;
                    return StatusResponse(request);
                case "open_wechat":
                    if (_openWeChat != null) _openWeChat(_instance);
                    if (_showWeChatWnd != null) _showWeChatWnd(_instance);
                    return StatusResponse(request);
                case "show_wechat":
                    if (_showWeChatWnd != null) _showWeChatWnd(_instance);
                    return StatusResponse(request);
                case "send_text":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    var target = Str(request, "target");
                    var text = Str(request, "text");
                    if (target.Length == 0 || text.Length == 0)
                        return Response(request, false, "target/text empty");
                    var qTarget = QString(target);
                    var qText = QString(text);
                    try
                    {
                        _sendText(_instance, qTarget, qText, 0);
                    }
                    finally
                    {
                        QStringFree(qText);
                        QStringFree(qTarget);
                    }
                    return Response(request, true, "已提交文本消息");
                }
                case "send_msg":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    var target = Str(request, "target");
                    var kind = Str(request, "msg_type").Trim().ToLowerInvariant();
                    var content = Str(request, "content");
                    if (target.Length == 0 || content.Length == 0)
                        return Response(request, false, "target/content empty");
                    if (kind.Length == 0) kind = "text";
                    var msg = BuildMessage(kind, target, content, request);
                    try
                    {
                        _sendMsgOnly(_instance, msg.Pointer, 0, 0);
                    }
                    finally
                    {
                        msg.Dispose();
                    }
                    return Response(request, true, "已提交消息 type=" + kind);
                }
                case "set_room_announcement":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_setAnnouncement == null || _private == IntPtr.Zero)
                        return Response(request, false, "群公告接口不可用");
                    var group = Str(request, "group");
                    var text = Str(request, "text");
                    if (group.Length == 0)
                        return Response(request, false, "group empty");
                    var qGroup = QString(group);
                    var qText = QString(text);
                    try
                    {
                        _setAnnouncement(_private, qGroup, qText);
                    }
                    finally
                    {
                        QStringFree(qText);
                        QStringFree(qGroup);
                    }
                    return Response(request, true, "已提交群公告");
                }
                case "accept_friend":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_acceptFriend == null || _private == IntPtr.Zero)
                        return Response(request, false, "通过好友接口不可用");
                    var wxid = Str(request, "wxid");
                    var verify = Str(request, "verify");
                    var qWxid = QString(wxid);
                    var qVerify = QString(verify);
                    try { _acceptFriend(_private, qWxid, qVerify, 0, 0); }
                    finally { QStringFree(qVerify); QStringFree(qWxid); }
                    return Response(request, true, "已提交通好友验证");
                }
                case "add_friend":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_addFriend == null || _private == IntPtr.Zero)
                        return Response(request, false, "添加好友接口不可用");
                    var wxid = Str(request, "wxid");
                    var message = Str(request, "message");
                    var qWxid = QString(wxid);
                    var qMessage = QString(message);
                    try { _addFriend(_private, qWxid, qMessage, 1, 0, 0); }
                    finally { QStringFree(qMessage); QStringFree(qWxid); }
                    return Response(request, true, "已提交好友申请");
                }
                case "delete_friend":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_deleteFriend == null || _private == IntPtr.Zero)
                        return Response(request, false, "删除好友接口不可用");
                    var wxid = Str(request, "wxid");
                    var qWxid = QString(wxid);
                    try { _deleteFriend(_private, qWxid, 0, 0); }
                    finally { QStringFree(qWxid); }
                    return Response(request, true, "已提交删除好友");
                }
                case "set_remark":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_setRemark == null || _private == IntPtr.Zero)
                        return Response(request, false, "修改备注接口不可用");
                    var wxid = Str(request, "wxid");
                    var remark = Str(request, "remark");
                    var qWxid = QString(wxid);
                    var qRemark = QString(remark);
                    try { _setRemark(_private, qWxid, qRemark, 0, 0, 1); }
                    finally { QStringFree(qRemark); QStringFree(qWxid); }
                    return Response(request, true, "已提交修改备注");
                }
                case "set_room_name":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_setRoomName == null || _private == IntPtr.Zero)
                        return Response(request, false, "修改群名称接口不可用");
                    var group = Str(request, "group");
                    var name = Str(request, "name");
                    var qGroup = QString(group);
                    var qName = QString(name);
                    try { _setRoomName(_private, qGroup, qName); }
                    finally { QStringFree(qName); QStringFree(qGroup); }
                    return Response(request, true, "已提交修改群名称");
                }
                case "remove_member":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_delRoomMember == null || _private == IntPtr.Zero)
                        return Response(request, false, "移出群成员接口不可用");
                    var group = Str(request, "group");
                    var member = Str(request, "member");
                    var qGroup = QString(group);
                    var qMember = QString(member);
                    try { _delRoomMember(_private, qGroup, qMember, 1); }
                    finally { QStringFree(qMember); QStringFree(qGroup); }
                    return Response(request, true, "已提交移出群成员");
                }
                case "get_contacts":
                {
                    try
                    {
                        var contacts = ContactEntries();
                        return Response(request, true, Json.Serialize(new Dictionary<string, object>
                        {
                            { "contacts", contacts }
                        }));
                    }
                    catch (Exception ex)
                    {
                        return Response(request, false, "读取联系人失败：" + ex.Message);
                    }
                }
                case "get_rooms":
                {
                    try
                    {
                        var rooms = RoomEntries();
                        if (rooms.Count == 0 && _getRooms != null && _isLogin(_instance) != 0)
                        {
                            foreach (var wxid in GetAllRooms())
                                rooms.Add(new Dictionary<string, object> { { "wxid", wxid }, { "name", wxid } });
                        }
                        return Response(request, true, Json.Serialize(new Dictionary<string, object>
                        {
                            { "rooms", rooms }
                        }));
                    }
                    catch (Exception ex)
                    {
                        return Response(request, false, "读取群列表失败：" + ex.Message);
                    }
                }
                case "get_members":
                {
                    if (!IsConnected())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_getMembers == null)
                        return Response(request, false, "群成员接口不可用");
                    var group = Str(request, "group");
                    if (group.Length == 0)
                        return Response(request, false, "group empty");
                    try
                    {
                        var members = GetAllMembers(group);
                        return Response(request, true, Json.Serialize(new Dictionary<string, object>
                        {
                            { "members", members }
                        }));
                    }
                    catch (Exception ex)
                    {
                        return Response(request, false, "读取群成员失败：" + ex.Message);
                    }
                }
                case "invite_members":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_sendInvite == null || _private == IntPtr.Zero)
                        return Response(request, false, "邀请入群接口不可用");
                    var group = Str(request, "group");
                    var contacts = new List<string>();
                    object raw;
                    if (request.TryGetValue("contacts", out raw) && raw is object[])
                        foreach (var item in (object[])raw)
                            contacts.Add(Convert.ToString(item));
                    if (group.Length == 0 || contacts.Count == 0)
                        return Response(request, false, "group/contacts empty");
                    var sent = 0;
                    foreach (var contact in contacts)
                    {
                        if (string.IsNullOrWhiteSpace(contact)) continue;
                        var qGroup = QString(group);
                        var qMember = QString(contact);
                        try
                        {
                            _sendInvite(_private, qGroup, qMember, 1, 0);
                            sent++;
                        }
                        finally
                        {
                            QStringFree(qMember);
                            QStringFree(qGroup);
                        }
                    }
                    return Response(request, true, Json.Serialize(new Dictionary<string, object>
                    {
                        { "invited", sent }
                    }));
                }
                case "accept_group_invite":
                {
                    if (!EnsureLoggedIn())
                        return Response(request, false, "微信未登录：请先在微信窗口扫码登录");
                    if (_acceptInvite == null || _private == IntPtr.Zero)
                        return Response(request, false, "接受群邀请接口不可用");
                    var group = Str(request, "group");
                    if (group.Length == 0)
                        return Response(request, false, "group empty");
                    var qGroup = QString(group);
                    try { _acceptInvite(_private, qGroup); }
                    finally { QStringFree(qGroup); }
                    return Response(request, true, "已提交接受群邀请");
                }
                case "poll_events":
                {
                    var events = TakeEvents();
                    return Response(request, true, Json.Serialize(new Dictionary<string, object>
                    {
                        { "events", events }
                    }));
                }
                case "probe_rooms":
                {
                    if (_getRooms == null)
                        return Response(request, false, "群列表接口不可用");
                    try
                    {
                        var rooms = GetAllRooms();
                        return Response(request, true, Json.Serialize(new Dictionary<string, object>
                        {
                            { "rooms", rooms }, { "count", rooms.Length }
                        }));
                    }
                    catch (Exception ex)
                    {
                        return Response(request, false, "probe rooms failed: " + ex.Message);
                    }
                }
                case "probe_roomraw":
                {
                    if (_getRooms == null)
                        return Response(request, false, "群列表接口不可用");
                    Console.Error.WriteLine("probe_roomraw begin");
                    var list = EmptyStringList();
                    _getRooms(_instance, list);
                    Console.Error.WriteLine("probe_roomraw after native");
                    var values = new List<int>();
                    for (var i = 0; i < 4; i++) values.Add(Marshal.ReadInt32(list, i * 4));
                    Console.Error.WriteLine("probe_roomraw after read");
                    var data = new Dictionary<string, object> { { "raw", values } };
                    var d = Marshal.ReadIntPtr(list);
                    if (d != IntPtr.Zero)
                    {
                        data["begin"] = Marshal.ReadInt32(d, 8);
                        data["end"] = Marshal.ReadInt32(d, 0xC);
                        data["array"] = Marshal.ReadIntPtr(d, 0x10).ToInt64();
                    }
                    Marshal.FreeHGlobal(list);
                    return Response(request, true, Json.Serialize(data));
                }
                case "shutdown":
                    _running = false;
                    try { _listener.Stop(); } catch { }
                    new Thread(() => { Thread.Sleep(200); Environment.Exit(0); }) { IsBackground = true }.Start();
                    return Response(request, true, "bye");
                default:
                    return Response(request, false, "unknown command: " + cmd);
            }
        }
    }

    private sealed class MessageBuffer : IDisposable
    {
        public readonly IntPtr Pointer;
        private readonly int[] _stringOffsets = { 4, 8, 0xC, 0x10, 0x14, 0x18, 0x20, 0x24, 0x28 };

        public MessageBuffer()
        {
            Pointer = Marshal.AllocHGlobal(0x2C);
            for (var i = 0; i < 0x2C; i++) Marshal.WriteByte(Pointer, i, 0);
        }

        public void SetType(int type)
        {
            Marshal.WriteInt32(Pointer, 0, type);
        }

        public void Set(int offset, string value)
        {
            _fromWCharArray(IntPtr.Add(Pointer, offset), value ?? "", -1);
        }

        public void Dispose()
        {
            foreach (var offset in _stringOffsets)
            {
                try { _qstringDtor(IntPtr.Add(Pointer, offset)); } catch { }
            }
            Marshal.FreeHGlobal(Pointer);
        }
    }

    private static MessageBuffer BuildMessage(string kind, string target, string content,
                                               Dictionary<string, object> request)
    {
        var buffer = new MessageBuffer();
        try
        {
            buffer.Set(4, target);
            buffer.Set(0xC, "");
            buffer.Set(0x10, "");
            buffer.Set(0x14, "");
            buffer.Set(0x18, "");
            buffer.Set(0x20, "");
            buffer.Set(0x24, "");
            buffer.Set(0x28, "");

            switch (kind)
            {
                case "text":
                    buffer.SetType(1);
                    buffer.Set(8, content);
                    break;
                case "image":
                    buffer.SetType(3);
                    buffer.Set(8, content);
                    buffer.Set(0x18, content);
                    break;
                case "video":
                    buffer.SetType(43);
                    buffer.Set(8, content);
                    buffer.Set(0x18, content);
                    break;
                case "file":
                {
                    var path = content;
                    var name = Str(request, "file_name");
                    if (name.Length == 0) name = Path.GetFileName(path);
                    buffer.SetType(0x31);
                    buffer.Set(8, FileAppMsg(path, name));
                    buffer.Set(0x14, name);
                    buffer.Set(0x18, path);
                    break;
                }
                case "link":
                {
                    var url = Str(request, "url");
                    if (url.Length == 0) url = content;
                    var title = Str(request, "title");
                    if (title.Length == 0) title = url;
                    var desc = Str(request, "description");
                    buffer.SetType(0x31);
                    buffer.Set(8, LinkAppMsg(title, desc, url));
                    break;
                }
                case "card":
                {
                    var wxid = Str(request, "card_wxid");
                    if (wxid.Length == 0) wxid = content;
                    var nickname = Str(request, "card_nickname");
                    if (nickname.Length == 0) nickname = wxid;
                    buffer.SetType(0x2A);
                    buffer.Set(8, CardXml(wxid, nickname));
                    break;
                }
                case "miniprogram":
                case "mini":
                {
                    var title = Str(request, "title");
                    if (title.Length == 0) title = "小程序";
                    var page = Str(request, "page");
                    if (page.Length == 0) page = "pages/index/index";
                    var appid = Str(request, "appid");
                    var username = Str(request, "username");
                    buffer.SetType(0x31);
                    buffer.Set(8, MiniProgramAppMsg(title, content, page, appid, username));
                    break;
                }
                default:
                    throw new InvalidOperationException("unsupported msg_type: " + kind);
            }
            return buffer;
        }
        catch
        {
            buffer.Dispose();
            throw;
        }
    }

    private static string XmlEscape(string value)
    {
        return (value ?? "").Replace("&", "&amp;").Replace("<", "&lt;")
            .Replace(">", "&gt;").Replace("\"", "&quot;");
    }

    private static string FileAppMsg(string path, string name)
    {
        long size = 0;
        try { if (File.Exists(path)) size = new FileInfo(path).Length; } catch { }
        var ext = Path.GetExtension(name).TrimStart('.').ToLowerInvariant();
        return "<appmsg appid=\"\" sdkver=\"0\"><title>" + XmlEscape(name) +
               "</title><des></des><type>6</type><appattach><totallen>" + size +
               "</totallen><fileext>" + XmlEscape(ext) + "</fileext><attachid></attachid>" +
               "<filekey></filekey></appattach></appmsg>";
    }

    private static string LinkAppMsg(string title, string description, string url)
    {
        return "<appmsg appid=\"\" sdkver=\"0\"><title>" + XmlEscape(title) +
               "</title><des>" + XmlEscape(description) + "</des><type>5</type><url>" +
               XmlEscape(url) + "</url></appmsg>";
    }

    private static string CardXml(string wxid, string nickname)
    {
        return "<msg bigheadimgurl=\"\" smallheadimgurl=\"\" username=\"" + XmlEscape(wxid) +
               "\" nickname=\"" + XmlEscape(nickname) +
               "\" fullpy=\"\" shortpy=\"\" alias=\"\" imagestatus=\"0\" scene=\"17\" " +
               "province=\"\" city=\"\" sign=\"\" sex=\"0\" certflag=\"0\" certinfo=\"\" " +
               "brandIconUrl=\"\" brandHomeUrl=\"\" brandSubscriptConfigUrl=\"\" " +
               "brandFlags=\"0\" regionCode=\"\" />";
    }

    private static string MiniProgramAppMsg(string title, string url, string page, string appid, string username)
    {
        return "<appmsg appid=\"" + XmlEscape(appid) + "\" sdkver=\"0\"><title>" +
               XmlEscape(title) + "</title><type>33</type><url>" + XmlEscape(url) +
               "</url><weappinfo><appid>" + XmlEscape(appid) + "</appid><username>" +
               XmlEscape(username) + "</username><pagepath>" + XmlEscape(page) +
               "</pagepath><weappiconurl></weappiconurl></weappinfo></appmsg>";
    }

    private static void EnsureWeChatProcess()
    {
        try
        {
            if (Process.GetProcessesByName("WeChat").Length > 0) return;
            var exe = Path.Combine(_targetRoot, "WeChat", "WeChat.exe");
            if (!File.Exists(exe)) return;
            var info = new ProcessStartInfo(exe)
            {
                WorkingDirectory = Path.GetDirectoryName(exe) ?? _targetRoot,
                UseShellExecute = true
            };
            Process.Start(info);
            Thread.Sleep(1500);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("launch WeChat failed: " + ex.Message);
        }
    }

    private static string DebugState()
    {
        var sb = new StringBuilder();
        sb.Append("private=0x").Append(_private.ToInt64().ToString("X"));
        if (_private != IntPtr.Zero)
        {
            sb.Append(" p8=0x").Append(Marshal.ReadIntPtr(_private, 0x8).ToInt64().ToString("X"));
            sb.Append(" pC=").Append(Marshal.ReadByte(_private, 0xC));
            sb.Append(" p18=").Append(Marshal.ReadByte(_private, 0x18));
            sb.Append(" p44=").Append(Marshal.ReadInt32(_private, 0x44));
            sb.Append(" p54=0x").Append(Marshal.ReadIntPtr(_private, 0x54).ToInt64().ToString("X"));
            sb.Append(" p78=0x").Append(Marshal.ReadIntPtr(_private, 0x78).ToInt64().ToString("X"));
            var p8 = Marshal.ReadIntPtr(_private, 0x8);
            sb.Append(" p8_outer=0x").Append(p8.ToInt64().ToString("X"));
            if (p8 != IntPtr.Zero)
            {
                var obj = Marshal.ReadIntPtr(p8);
                sb.Append(" obj=0x").Append(obj.ToInt64().ToString("X"));
                if (obj != IntPtr.Zero)
                {
                    sb.Append(" obj44=").Append(Marshal.ReadInt32(obj, 0x44));
                    sb.Append(" obj4C=").Append(Marshal.ReadInt32(obj, 0x4C));
                    sb.Append(" obj50=").Append(Marshal.ReadInt32(obj, 0x50));
                    sb.Append(" obj58=").Append(Marshal.ReadInt32(obj, 0x58));
                    var obj54 = Marshal.ReadIntPtr(obj, 0x54);
                    sb.Append(" obj54=0x").Append(obj54.ToInt64().ToString("X"));
                    if (obj54 != IntPtr.Zero)
                    {
                        var obj54inner = Marshal.ReadIntPtr(obj54);
                        sb.Append(" obj54inner=0x").Append(obj54inner.ToInt64().ToString("X"));
                        if (obj54inner != IntPtr.Zero)
                        {
                            sb.Append(" obj54inner4C=").Append(Marshal.ReadByte(obj54inner, 0x4C));
                            sb.Append(" obj54inner3C=0x").Append(Marshal.ReadIntPtr(obj54inner, 0x3C).ToInt64().ToString("X"));
                        }
                    }
                }
            }
        }
        if (_debug != IntPtr.Zero)
        {
            sb.Append(" debug=0x").Append(_debug.ToInt64().ToString("X"));
            sb.Append(" inner=0x").Append(_debugInner.ToInt64().ToString("X"));
            if (_debugInner != IntPtr.Zero)
                sb.Append(" inner4C=").Append(Marshal.ReadByte(_debugInner, 0x4C));
        }
        return sb.ToString();
    }

    private static string StatusResponse(Dictionary<string, object> request)
    {
        bool login = false;
        bool qwbLogin = false;
        bool debugAttached = false;
        int pid = -1;
        int qwbPid = -1;
        bool hasContacts = false;
        try { qwbLogin = _isLogin(_instance) != 0; } catch { }
        try { qwbPid = _wechatPid(_instance); } catch { }
        try { pid = GetWeChatPid(); } catch { }
        if (pid <= 0) { try { pid = _wechatPid(_instance); } catch { } }
        try { hasContacts = HasContactData(); } catch { }
        try
        {
            debugAttached = _debugInner != IntPtr.Zero && Marshal.ReadByte(_debugInner, 0x4C) != 0;
        }
        catch { }
        // QWeBasic's _isLogin can be true merely because the debugger is
        // attached; the contact tree is the reliable proof that WeChat is
        // actually logged in.  Do not show a false green "online" state.
        login = hasContacts;
        if (string.IsNullOrEmpty(_loginWxid) || string.IsNullOrEmpty(_loginNickname))
            RefreshLoginIdentity();
        var data = new Dictionary<string, object>
        {
            { "connected", login },
            { "mode", "native" },
            { "nickname", _loginNickname },
            { "wxid", _loginWxid },
            { "wechat_version", DefaultVersion },
            { "pid", pid },
            { "qwb_pid", qwbPid },
            { "qwb_login", qwbLogin },
            { "debug_attached", debugAttached },
            { "bridge_pid", Process.GetCurrentProcess().Id },
            { "has_contacts", hasContacts },
            { "detail", login ? "QWeBasic 已连接（通讯录读取）" : "QWeBasic 已加载，微信未登录" }
        };
        return Response(request, true, Json.Serialize(data));
    }

    private static string Response(Dictionary<string, object> request, bool ok, string message)
    {
        var data = new Dictionary<string, object> { { "ok", ok }, { "message", message } };
        return IdOf(request) + "\t" + (ok ? "true" : "false") + "\t" + B64(Json.Serialize(data));
    }

    private static string IdOf(Dictionary<string, object> request)
    {
        object id;
        return request.TryGetValue("id", out id) && id != null ? Convert.ToInt64(id).ToString() : "0";
    }

    private static string Str(Dictionary<string, object> request, string key)
    {
        object value;
        return request.TryGetValue(key, out value) && value != null ? Convert.ToString(value) : "";
    }

    private static string B64(string value)
    {
        return Convert.ToBase64String(Encoding.UTF8.GetBytes(value ?? ""));
    }
}
