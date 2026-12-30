using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

class HookShield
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

    static byte[] cleanLdr; // 16 bytes of LdrLoadDll from disk
    static int rvaLdr;

    static bool FindRemoteModule(int pid, string name, out IntPtr baseAddr)
    {
        baseAddr = IntPtr.Zero;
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
                    baseAddr = me.modBaseAddr; found = true; break;
                }
            } while (Module32NextW(snap, ref me));
        }
        CloseHandle(snap);
        return found;
    }

    static void Main(string[] args)
    {
        // 从磁盘 ntdll.dll 提取 LdrLoadDll 原字节
        string ntdllDisk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "ntdll.dll");
        byte[] data = File.ReadAllBytes(ntdllDisk);
        int pe = BitConverter.ToInt32(data, 0x3c);
        int nsec = BitConverter.ToUInt16(data, pe + 6);
        int osize = BitConverter.ToUInt16(data, pe + 20);
        int secTab = pe + 24 + osize;

        IntPtr hLocal = GetModuleHandle("ntdll.dll");
        IntPtr pLocal = GetProcAddress(hLocal, "LdrLoadDll");
        uint baseLocal = (uint)GetModuleHandle("ntdll.dll").ToInt64(); // 低 32 位不够，用 Int64
        long baseLocal64 = GetModuleHandle("ntdll.dll").ToInt64();
        rvaLdr = (int)(pLocal.ToInt64() - baseLocal64);

        cleanLdr = new byte[16];
        for (int i = 0; i < nsec; i++)
        {
            int s = secTab + i * 40;
            uint vsz = BitConverter.ToUInt32(data, s + 8);
            uint va = BitConverter.ToUInt32(data, s + 12);
            uint rsz = BitConverter.ToUInt32(data, s + 16);
            uint rp = BitConverter.ToUInt32(data, s + 20);
            if (rvaLdr >= va && rvaLdr < va + Math.Max(vsz, rsz))
            {
                Array.Copy(data, (int)(rp + (uint)(rvaLdr - va)), cleanLdr, 0, 16);
                break;
            }
        }
        Console.WriteLine("LdrLoadDll RVA=0x" + rvaLdr.ToString("X") + " clean16=" + BitConverter.ToString(cleanLdr));

        if (args.Length > 0 && args[0] == "launch")
        {
            string exe = @"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe";
            string arguments = "\"C:\\project\\engine\\greyline\\Greyline.uproject\" /Game/Maps/L_GreylinePort -ModelContextProtocolPort=8000 -nosplash -log -abslog=\"C:\\project\\engine\\greyline\\Saved\\Logs\\editor_mcp_shield.log\"";
            ProcessStartInfo psi = new ProcessStartInfo(exe, arguments);
            psi.WorkingDirectory = @"C:\project\engine\greyline";
            psi.UseShellExecute = false;
            psi.EnvironmentVariables.Remove("SBOX_SHARED_DATA_NAME");
            Process p = Process.Start(psi);
            Console.WriteLine("Started UnrealEditor PID=" + p.Id);
        }

        string logPath = @"C:\project\engine\greyline\Saved\Logs\hook_shield.log";
        var knownPids = new HashSet<int>();
        var sw = Stopwatch.StartNew();
        int loopCount = 0;
        while (sw.Elapsed.TotalMinutes < 360)
        {
            loopCount++;
            foreach (string pname in new string[] { "UnrealEditor", "ShaderCompileWorker" })
            {
                Process[] procs = new Process[0];
                try { procs = Process.GetProcessesByName(pname); } catch { continue; }
                foreach (Process proc in procs)
                {
                    try
                    {
                        IntPtr ntBase;
                        if (!FindRemoteModule(proc.Id, "ntdll.dll", out ntBase)) continue;
                        IntPtr addr = new IntPtr(ntBase.ToInt64() + rvaLdr);
                        IntPtr h = OpenProcess(0x438, false, proc.Id);
                        if (h == IntPtr.Zero) continue;
                        byte[] cur = new byte[16];
                        UIntPtr got;
                        bool okR = ReadProcessMemory(h, addr, cur, (UIntPtr)16, out got);
                        if (okR)
                        {
                            bool dirty = false;
                            for (int i = 0; i < 8; i++) if (cur[i] != cleanLdr[i]) dirty = true;
                            if (dirty)
                            {
                                uint oldProt;
                                VirtualProtectEx(h, addr, (UIntPtr)16, 0x40, out oldProt);
                                UIntPtr written;
                                bool okW = WriteProcessMemory(h, addr, cleanLdr, (UIntPtr)16, out written);
                                VirtualProtectEx(h, addr, (UIntPtr)16, oldProt, out oldProt);
                                FlushInstructionCache(h, addr, (UIntPtr)16);
                                string msg = DateTime.Now.ToString("HH:mm:ss.fff") + " restored LdrLoadDll in " + pname + " pid=" + proc.Id + " ok=" + okW + " old=" + BitConverter.ToString(cur, 0, 5) + Environment.NewLine;
                                File.AppendAllText(logPath, msg);
                                if (!knownPids.Contains(proc.Id)) { knownPids.Add(proc.Id); Console.WriteLine(msg.Trim()); }
                            }
                            else if (!knownPids.Contains(proc.Id))
                            {
                                knownPids.Add(proc.Id);
                                Console.WriteLine(DateTime.Now.ToString("HH:mm:ss") + " " + pname + " pid=" + proc.Id + " LdrLoadDll already clean");
                            }
                        }
                        CloseHandle(h);
                    }
                    catch { }
                }
            }
            System.Threading.Thread.Sleep(300);
        }
    }
}
