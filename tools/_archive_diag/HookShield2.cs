using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;

class HookShield2
{
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr h, string name);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr hProc, IntPtr baseAddr, byte[] buf, UIntPtr size, out UIntPtr read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteProcessMemory(IntPtr hProc, IntPtr baseAddr, byte[] buf, UIntPtr size, out UIntPtr written);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool VirtualProtectEx(IntPtr hProc, IntPtr addr, UIntPtr size, uint newProt, out uint oldProt);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool FlushInstructionCache(IntPtr hProc, IntPtr addr, UIntPtr size);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint pid);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool Module32FirstW(IntPtr snap, ref MODULEENTRY32 me);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool Module32NextW(IntPtr snap, ref MODULEENTRY32 me);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct MODULEENTRY32
    {
        public uint dwSize; public uint th32ModuleID; public uint th32ProcessID;
        public uint GlblcntUsage; public uint ProccntUsage; public IntPtr modBaseAddr;
        public uint modBaseSize; public IntPtr hModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)] public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string szExePath;
    }

    class TargetMod
    {
        public string name;
        public int sizeOfImage;
        public Dictionary<int, byte[]> clean16 = new Dictionary<int, byte[]>();
    }

    static List<TargetMod> targets = new List<TargetMod>();

    static void BuildTarget(string modName, string diskPath)
    {
        byte[] data = File.ReadAllBytes(diskPath);
        int pe = BitConverter.ToInt32(data, 0x3c);
        int nsec = BitConverter.ToUInt16(data, pe + 6);
        int osize = BitConverter.ToUInt16(data, pe + 20);
        int sizeOfImage = BitConverter.ToInt32(data, pe + 24 + 56);
        int secTab = pe + 24 + osize;

        Func<int, int> r2o = delegate(int rva) {
            for (int i = 0; i < nsec; i++)
            {
                int s = secTab + i * 40;
                int vsz = (int)BitConverter.ToUInt32(data, s + 8);
                int va = (int)BitConverter.ToUInt32(data, s + 12);
                int rsz = (int)BitConverter.ToUInt32(data, s + 16);
                int rp = (int)BitConverter.ToUInt32(data, s + 20);
                if (rva >= va && rva < va + Math.Max(vsz, rsz)) return rp + (rva - va);
            }
            return -1;
        };

        int expRva = BitConverter.ToInt32(data, pe + 24 + 112);
        int expOff = r2o(expRva);
        int nnames = BitConverter.ToInt32(data, expOff + 24);
        int af = r2o(BitConverter.ToInt32(data, expOff + 28));
        int an = r2o(BitConverter.ToInt32(data, expOff + 32));
        int ao = r2o(BitConverter.ToInt32(data, expOff + 36));

        TargetMod tm = new TargetMod { name = modName, sizeOfImage = sizeOfImage };
        var seenRvas = new HashSet<int>();
        for (int i = 0; i < nnames; i++)
        {
            int fidx = BitConverter.ToUInt16(data, ao + i * 2) & 0xffff;
            int rva = BitConverter.ToInt32(data, af + fidx * 4);
            if (!seenRvas.Add(rva)) continue;
            int fo = r2o(rva);
            if (fo < 0 || fo + 16 > data.Length) continue;
            byte[] c = new byte[16];
            Array.Copy(data, fo, c, 0, 16);
            // 只接受不含 RIP 相对寻址的典型序言（跳过 E9 / EB / FF 开头的转发或特殊跳板）
            byte b0 = c[0];
            bool safeFirst = (b0 == 0x4c || b0 == 0x48 || b0 == 0x40 || b0 == 0x53 || b0 == 0x55 || b0 == 0x56 || b0 == 0x57 || b0 == 0x41 || b0 == 0x50 || b0 == 0x51 || b0 == 0x8b || b0 == 0x33 || b0 == 0x85 || b0 == 0xf6 || b0 == 0x83 || b0 == 0x88 || b0 == 0xb8);
            if (!safeFirst) continue;
            tm.clean16[rva] = c;
        }
        targets.Add(tm);
        Console.WriteLine("Built clean prologue set for " + modName + ": " + tm.clean16.Count + " funcs");
    }

    static bool FindRemoteModule(int pid, string name, out IntPtr baseAddr, out int size)
    {
        baseAddr = IntPtr.Zero; size = 0;
        IntPtr snap = CreateToolhelp32Snapshot(0x18, (uint)pid);
        if (snap == new IntPtr(-1) || snap == IntPtr.Zero) return false;
        MODULEENTRY32 me = new MODULEENTRY32();
        me.dwSize = (uint)Marshal.SizeOf(typeof(MODULEENTRY32));
        bool found = false;
        if (Module32FirstW(snap, ref me))
        {
            do
            {
                if (string.Equals(me.szModule, name, StringComparison.OrdinalIgnoreCase))
                {
                    baseAddr = me.modBaseAddr; size = (int)me.modBaseSize; found = true; break;
                }
            } while (Module32NextW(snap, ref me));
        }
        CloseHandle(snap);
        return found;
    }

    static string LogPath = @"C:\project\engine\greyline\Saved\Logs\hook_shield2.log";
    static long totalRestored = 0;

    static void Main(string[] args)
    {
        string sys = Environment.GetFolderPath(Environment.SpecialFolder.System);
        BuildTarget("ntdll.dll", Path.Combine(sys, "ntdll.dll"));
        BuildTarget("kernelbase.dll", Path.Combine(sys, "kernelbase.dll"));

        if (args.Length > 0 && args[0] == "launch")
        {
            string exe = @"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe";
            string arguments = "\"C:\\project\\engine\\greyline\\Greyline.uproject\" /Game/Maps/L_GreylinePort -ModelContextProtocolPort=8000 -nosplash -log -abslog=\"C:\\project\\engine\\greyline\\Saved\\Logs\\editor_mcp_shield2.log\"";
            ProcessStartInfo psi = new ProcessStartInfo(exe, arguments);
            psi.WorkingDirectory = @"C:\project\engine\greyline";
            psi.UseShellExecute = false;
            psi.EnvironmentVariables.Remove("SBOX_SHARED_DATA_NAME");
            Process p = Process.Start(psi);
            Console.WriteLine("Started UnrealEditor PID=" + p.Id);
        }

        var sw = Stopwatch.StartNew();
        while (sw.Elapsed.TotalMinutes < 360)
        {
            foreach (string pname in new string[] { "UnrealEditor", "ShaderCompileWorker" })
            {
                Process[] procs;
                try { procs = Process.GetProcessesByName(pname); } catch { continue; }
                foreach (Process proc in procs)
                {
                    IntPtr h = OpenProcess(0x438, false, proc.Id);
                    if (h == IntPtr.Zero) continue;
                    try
                    {
                        foreach (TargetMod tm in targets)
                        {
                            IntPtr mBase; int mSize;
                            if (!FindRemoteModule(proc.Id, tm.name, out mBase, out mSize) || mSize == 0) mSize = tm.sizeOfImage;
                            if (mBase == IntPtr.Zero) continue;
                            long lo = mBase.ToInt64(), hi = lo + mSize;
                            foreach (KeyValuePair<int, byte[]> kv in tm.clean16)
                            {
                                IntPtr addr = new IntPtr(lo + kv.Key);
                                byte[] cur = new byte[16];
                                UIntPtr got;
                                if (!ReadProcessMemory(h, addr, cur, (UIntPtr)16, out got) || got.ToUInt64() < 16) continue;
                                // 检测是否是外跳到其他模块/匿名区的 JMP E9 或 FF 25
                                long jmpTarget = -1;
                                if (cur[0] == 0xE9)
                                {
                                    int rel = BitConverter.ToInt32(cur, 1);
                                    jmpTarget = addr.ToInt64() + 5 + rel;
                                }
                                else if (cur[0] == 0xFF && cur[1] == 0x25)
                                {
                                    int rel = BitConverter.ToInt32(cur, 2);
                                    IntPtr slot = new IntPtr(addr.ToInt64() + 6 + rel);
                                    byte[] ptrBuf = new byte[8]; UIntPtr pg;
                                    if (ReadProcessMemory(h, slot, ptrBuf, (UIntPtr)8, out pg) && pg.ToUInt64() == 8)
                                        jmpTarget = BitConverter.ToInt64(ptrBuf, 0);
                                }
                                bool externalDetour = false;
                                if (jmpTarget > 0) externalDetour = (jmpTarget < lo || jmpTarget >= hi);
                                if (!externalDetour)
                                {
                                    // 有些 hook 在 +2/+3 处放 JMP（如 48 89 5c e9 ...），兜底检查前 5 字节是否与磁盘不符且含 E9
                                    if (cur[0] != 0xE9)
                                    {
                                        bool hasEarlyJmp = false;
                                        for (int j = 0; j < 5; j++) if (cur[j] == 0xE9) hasEarlyJmp = true;
                                        if (hasEarlyJmp)
                                        {
                                            for (int j = 0; j < 5; j++) if (cur[j] != kv.Value[j]) externalDetour = true;
                                        }
                                    }
                                }

                                if (externalDetour)
                                {
                                    uint oldProt;
                                    VirtualProtectEx(h, addr, (UIntPtr)16, 0x40, out oldProt);
                                    UIntPtr w;
                                    bool okW = WriteProcessMemory(h, addr, kv.Value, (UIntPtr)16, out w);
                                    VirtualProtectEx(h, addr, (UIntPtr)16, oldProt, out oldProt);
                                    FlushInstructionCache(h, addr, (UIntPtr)16);
                                    totalRestored++;
                                    if (totalRestored % 20 == 1)
                                    {
                                        string line = DateTime.Now.ToString("HH:mm:ss.fff") + " [" + pname + ":" + proc.Id + "] " + tm.name + "+0x" + kv.Key.ToString("X") + " restored ok=" + okW + " total=" + totalRestored + Environment.NewLine;
                                        File.AppendAllText(LogPath, line);
                                        Console.WriteLine(line.Trim());
                                    }
                                }
                            }
                        }
                    }
                    catch { }
                    finally { CloseHandle(h); }
                }
            }
            System.Threading.Thread.Sleep(200);
        }
    }
}
