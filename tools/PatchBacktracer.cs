using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

class PatchBacktracer
{
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, UIntPtr size, out UIntPtr read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, UIntPtr size, out UIntPtr written);
    [DllImport("kernel32.dll")] static extern bool VirtualProtectEx(IntPtr h, IntPtr addr, UIntPtr size, uint newProt, out uint oldProt);
    [DllImport("psapi.dll")] static extern bool EnumProcessModules(IntPtr h, IntPtr[] lphModule, uint cb, out uint lpcbNeeded);
    [DllImport("psapi.dll", CharSet = CharSet.Unicode)] static extern bool GetModuleFileNameExW(IntPtr h, IntPtr hModule, IntPtr lpBaseName, uint nSize);

    const uint PROCESS_ALL_ACCESS = 0x1F0FFF;
    const long FUNC_RVA = 0x669100;
    static readonly byte[] EXPECT_PROLOG = new byte[] { 0x48, 0x89, 0x5c, 0x24, 0x08, 0x48, 0x89, 0x74 };

    static long FindCoreBase(IntPtr h)
    {
        IntPtr[] mods = new IntPtr[2048];
        uint needed;
        if (!EnumProcessModules(h, mods, (uint)(mods.Length * IntPtr.Size), out needed)) return 0;
        int count = (int)(needed / IntPtr.Size);
        for (int i = 0; i < count; i++)
        {
            IntPtr nb = Marshal.AllocHGlobal(520);
            string nm = "";
            if (GetModuleFileNameExW(h, mods[i], nb, 260)) nm = Marshal.PtrToStringUni(nb);
            Marshal.FreeHGlobal(nb);
            if (!string.IsNullOrEmpty(nm) && nm.EndsWith("\\UnrealEditor-Core.dll", StringComparison.OrdinalIgnoreCase))
                return mods[i].ToInt64();
        }
        return 0;
    }

    static bool PatchPid(int pid, string tag)
    {
        IntPtr h = OpenProcess(PROCESS_ALL_ACCESS, false, pid);
        if (h == IntPtr.Zero) return false;
        try
        {
            long cb = FindCoreBase(h);
            if (cb == 0) return false;
            long fn = cb + FUNC_RVA;
            byte[] b = new byte[8];
            UIntPtr r;
            if (!ReadProcessMemory(h, new IntPtr(fn), b, new UIntPtr(8), out r) || (uint)r != 8) return false;
            if (b[0] == 0xC3) { Console.WriteLine("already patched pid=" + pid + " (" + tag + ")"); return true; }
            bool match = true;
            for (int i = 0; i < EXPECT_PROLOG.Length; i++) if (b[i] != EXPECT_PROLOG[i]) { match = false; break; }
            if (!match)
            {
                Console.WriteLine(string.Format("PROLOG MISMATCH pid={0} at 0x{1:X}: {2} - refusing to patch", pid, fn, BitConverter.ToString(b)));
                return false;
            }
            uint oldP;
            VirtualProtectEx(h, new IntPtr(fn), new UIntPtr(8), 0x40, out oldP);
            UIntPtr w;
            byte[] ret1 = new byte[] { 0xC3 };
            bool ok = WriteProcessMemory(h, new IntPtr(fn), ret1, new UIntPtr(1), out w) && (uint)w == 1;
            VirtualProtectEx(h, new IntPtr(fn), new UIntPtr(8), oldP, out oldP);
            Console.WriteLine(string.Format("{0} RET-patch FBacktracer::AddModule at Core+0x669100 (addr 0x{1:X}) pid={2} ({3})", ok ? "OK" : "FAIL", fn, pid, tag));
            return ok;
        }
        finally { CloseHandle(h); }
    }

    [DllImport("kernel32.dll")] static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint pid);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool Process32FirstW(IntPtr snap, ref PROCESSENTRY32 pe);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool Process32NextW(IntPtr snap, ref PROCESSENTRY32 pe);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct PROCESSENTRY32
    {
        public uint dwSize; public uint cntUsage; public uint th32ProcessID; public IntPtr th32DefaultHeapID;
        public uint th32ModuleID; public uint cntThreads; public uint th32ParentProcessID; public int pcPriClassBase;
        public uint dwFlags; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string szExeFile;
    }

    static List<KeyValuePair<int, string>> FindTargets()
    {
        var list = new List<KeyValuePair<int, string>>();
        IntPtr snap = CreateToolhelp32Snapshot(0x2, 0);
        PROCESSENTRY32 pe = new PROCESSENTRY32();
        pe.dwSize = (uint)Marshal.SizeOf(typeof(PROCESSENTRY32));
        if (Process32FirstW(snap, ref pe))
        {
            do
            {
                string n = pe.szExeFile.ToLowerInvariant();
                if (n == "unrealeditor.exe" || n == "unrealeditor-cmd.exe" || n == "shadercompileworker.exe" || n == "greyline.exe")
                    list.Add(new KeyValuePair<int, string>((int)pe.th32ProcessID, pe.szExeFile));
            } while (Process32NextW(snap, ref pe));
        }
        CloseHandle(snap);
        return list;
    }

    static void Main(string[] args)
    {
        int hours = 8;
        if (args != null && args.Length >= 1) { int.TryParse(args[0], out hours); }
        if (hours <= 0) hours = 8;
        var patched = new HashSet<int>();
        long end = DateTimeOffset.UtcNow.ToUnixTimeSeconds() + (long)hours * 3600L;
        while (DateTimeOffset.UtcNow.ToUnixTimeSeconds() < end)
        {
            foreach (var kv in FindTargets())
            {
                if (patched.Contains(kv.Key)) continue;
                if (PatchPid(kv.Key, kv.Value)) patched.Add(kv.Key);
            }
            System.Threading.Thread.Sleep(300);
        }
        Console.WriteLine("Watcher finished. Patched count=" + patched.Count);
    }
}
