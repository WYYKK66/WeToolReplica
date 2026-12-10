using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

internal static class WeCoreProbe
{
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern bool SetDllDirectoryW(string path);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern bool SetEnvironmentVariableW(string name, string value);

    [DllImport("WeCore.dll", EntryPoint = "??0CWeWorker@@QAE@PB_W@Z", CallingConvention = CallingConvention.ThisCall)]
    private static extern IntPtr CWeWorkerCtor(IntPtr self, IntPtr path);

    [DllImport("WeCore.dll", EntryPoint = "??1CWeWorker@@QAE@XZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern void CWeWorkerDtor(IntPtr self);

    [DllImport("WeCore.dll", EntryPoint = "?StartWork@CWeWorker@@QAEHP6AXW4NotifyType@@IJPAX@Z1@Z", CallingConvention = CallingConvention.ThisCall)]
    private static extern int StartWork(IntPtr self, NotifyCallback callback, IntPtr context);

    [DllImport("WeCore.dll", EntryPoint = "?StopWork@CWeWorker@@QAEXXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern void StopWork(IntPtr self);

    [DllImport("WeCore.dll", EntryPoint = "?IsWeChatLogin@CWeWorker@@QAE_NXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern byte IsWeChatLogin(IntPtr self);

    [DllImport("WeCore.dll", EntryPoint = "?WeChatPid@CWeWorker@@QAEHXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern int WeChatPid(IntPtr self);

    [DllImport("WeCore.dll", EntryPoint = "?IsWeChatHooked@CWeWorker@@QAE_NXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern byte IsWeChatHooked(IntPtr self);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void NotifyCallback(int type, uint param2, int param3, IntPtr context);

    private static void OnNotify(int type, uint param2, int param3, IntPtr context)
    {
        Console.WriteLine("notify type={0} p2={1} p3={2}", type, param2, param3);
    }

    private static void Main(string[] args)
    {
        var root = @"D:\大肥鱼的任务栏\完整复刻2\目标任务\防封企业版";
        var versionDir = Path.Combine(root, "WeChatVersion", "2.8.0.121");
        var workerPath = Path.Combine(root, "WeChat");
        SetDllDirectoryW(versionDir);
        SetEnvironmentVariableW("PATH", versionDir + ";" + workerPath + ";" + root + ";" + Environment.GetEnvironmentVariable("PATH"));

        var self = Marshal.AllocHGlobal(4);
        Marshal.WriteIntPtr(self, IntPtr.Zero);
        var path = Marshal.StringToHGlobalUni(workerPath);
        try
        {
            CWeWorkerCtor(self, path);
            Console.WriteLine("worker=0x{0:X}", Marshal.ReadIntPtr(self).ToInt64());
            var callback = new NotifyCallback(OnNotify);
            var result = StartWork(self, callback, IntPtr.Zero);
            Console.WriteLine("start={0}", result);
            for (var i = 0; i < 10; i++)
            {
                Thread.Sleep(1000);
                Console.WriteLine("pid={0} login={1} hooked={2}", WeChatPid(self), IsWeChatLogin(self), IsWeChatHooked(self));
            }
            StopWork(self);
        }
        finally
        {
            Marshal.FreeHGlobal(path);
            try { CWeWorkerDtor(self); } catch { }
            Marshal.FreeHGlobal(self);
        }
    }
}

