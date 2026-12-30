using System;
using System.Runtime.InteropServices;
using System.Text;

class NotifyProbe
{
    [DllImport("ntdll.dll")] static extern int LdrRegisterDllNotification(uint Flags, DllNotificationCallback Callback, IntPtr Context, out IntPtr Cookie);
    [DllImport("ntdll.dll")] static extern int LdrUnregisterDllNotification(IntPtr Cookie);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr LoadLibraryExW(string lpFileName, IntPtr hFile, uint dwFlags);

    [StructLayout(LayoutKind.Sequential)]
    public struct UNICODE_STRING { public ushort Length; public ushort MaximumLength; public IntPtr Buffer; }

    [UnmanagedFunctionPointer(CallingConvention.Winapi)]
    public delegate void DllNotificationCallback(uint Reason, IntPtr Data, IntPtr Context);

    static DllNotificationCallback _cb; // keep rooted
    static int _count = 0;

    static void OnNotify(uint reason, IntPtr data, IntPtr ctx)
    {
        // LDR_DLL_NOTIFICATION_DATA (loaded): Flags(4) pad(4) FullPath*(8) BaseName*(8) DllBase(8) SizeOfImage(4)...
        uint flags = (uint)Marshal.ReadInt32(data, 0);
        IntPtr fullPathPtr = Marshal.ReadIntPtr(data, 8);
        IntPtr dllBase = Marshal.ReadIntPtr(data, 24);
        uint sizeOfImg = (uint)Marshal.ReadInt32(data, 32);
        string path = Marshal.PtrToStringUni(Marshal.ReadIntPtr(fullPathPtr, IntPtr.Size));
        _count++;
        if (_count < 80 || path.IndexOf("nvgpucomp", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            int e_lfanew = Marshal.ReadInt32(dllBase + 0x3C);
            int magic = (ushort)Marshal.ReadInt16(dllBase + e_lfanew + 24);
            uint dbgRva = (uint)Marshal.ReadInt32(dllBase + e_lfanew + 24 + 112 + 6 * 8);
            uint dbgSz = (uint)Marshal.ReadInt32(dllBase + e_lfanew + 24 + 112 + 6 * 8 + 4);
            Console.WriteLine(string.Format("notify reason={0} base=0x{1:X} size=0x{2:X} lfanew=0x{3:X} magic=0x{4:X} dbgRva=0x{5:X} dbgSz=0x{6:X} name={7}",
                reason, dllBase.ToInt64(), sizeOfImg, e_lfanew, magic, dbgRva, dbgSz, path.Length > 80 ? path.Substring(path.Length - 60) : path));
            if (dbgRva != 0 && dbgRva < sizeOfImg && dbgSz > 0 && dbgSz < 0x10000)
            {
                int n = (int)(dbgSz / 28);
                for (int i = 0; i < n && i < 8; i++)
                {
                    IntPtr ent = dllBase + (int)dbgRva + i * 28;
                    uint type = (uint)Marshal.ReadInt32(ent + 12);
                    uint sz = (uint)Marshal.ReadInt32(ent + 16);
                    uint araw = (uint)Marshal.ReadInt32(ent + 20);
                    Console.WriteLine(string.Format("   DD[{0}] type={1} sz={2} araw=0x{3:X} abs=0x{4:X}", i, type, sz, araw, dllBase.ToInt64() + araw));
                }
            }
        }
    }

    static void Main()
    {
        _cb = new DllNotificationCallback(OnNotify);
        IntPtr cookie;
        int st = LdrRegisterDllNotification(0, _cb, IntPtr.Zero, out cookie);
        Console.WriteLine("LdrRegisterDllNotification status=0x" + st.ToString("X8") + " cookie=0x" + cookie.ToInt64().ToString("X"));
        string nvDir = @"C:\Windows\System32\DriverStore\FileRepository\nvdd.inf_amd64_e6d362ec2adc41f1\nvgpucomp64.dll";
        Console.WriteLine("explicit LoadLibrary nvgpucomp64...");
        IntPtr h = LoadLibraryExW(nvDir, IntPtr.Zero, 0);
        Console.WriteLine("loaded handle=0x" + h.ToInt64().ToString("X"));
        LdrUnregisterDllNotification(cookie);
        Console.WriteLine("DONE OK");
    }
}
