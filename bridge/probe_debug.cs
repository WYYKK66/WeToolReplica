using System;
using System.Runtime.InteropServices;
using System.Threading;

internal static class DebugProbe
{
    [DllImport("WeDebug.dll", EntryPoint = "??0CWeDebug@@QAE@XZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern IntPtr Ctor(IntPtr self);
    [DllImport("WeDebug.dll", EntryPoint = "?SetVersionStr@CWeDebug@@QAEXPB_W@Z", CallingConvention = CallingConvention.ThisCall)]
    private static extern void SetVersion(IntPtr self, IntPtr value);
    [DllImport("WeDebug.dll", EntryPoint = "?Attach@CWeDebug@@QAE_NK@Z", CallingConvention = CallingConvention.ThisCall)]
    private static extern byte Attach(IntPtr self, uint pid);
    [DllImport("WeDebug.dll", EntryPoint = "?IsAttached@CWeDebug@@QAE_NXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern byte IsAttached(IntPtr self);
    [DllImport("WeDebug.dll", EntryPoint = "?Detach@CWeDebug@@QAEXXZ", CallingConvention = CallingConvention.ThisCall)]
    private static extern void Detach(IntPtr self);

    private static void Main()
    {
        var outer = Marshal.AllocHGlobal(4);
        Marshal.WriteIntPtr(outer, IntPtr.Zero);
        Ctor(outer);
        Console.WriteLine("outer=0x{0:X} inner=0x{1:X}", outer.ToInt64(), Marshal.ReadIntPtr(outer).ToInt64());
        var version = Marshal.StringToHGlobalUni("2.8.0.121");
        try
        {
            SetVersion(outer, version);
            Console.WriteLine("version set");
            var ok = Attach(outer, 25084);
            Console.WriteLine("attach={0}", ok);
            for (var i = 0; i < 8; i++)
            {
                Thread.Sleep(1000);
                Console.WriteLine("attached={0}", IsAttached(outer));
            }
            Detach(outer);
        }
        finally
        {
            Marshal.FreeHGlobal(version);
            Marshal.FreeHGlobal(outer);
        }
    }
}
