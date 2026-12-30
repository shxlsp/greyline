using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

class DisableModuleTrace
{
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, UIntPtr size, out UIntPtr read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, UIntPtr size, out UIntPtr written);
    [DllImport("kernel32.dll")] static extern UIntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MEMORY_BASIC_INFORMATION mbi, UIntPtr len);
    [DllImport("kernel32.dll")] static extern IntPtr CreateRemoteThread(IntPtr h, IntPtr sa, uint stackSize, IntPtr startAddr, IntPtr param, uint flags, IntPtr tid);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr GetModuleHandleW(string name);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr mod, string name);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool VirtualProtectEx(IntPtr h, IntPtr addr, UIntPtr size, uint newProt, out uint oldProt);

    [StructLayout(LayoutKind.Sequential)]
    struct MEMORY_BASIC_INFORMATION
    {
        public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public uint __align;
        public UIntPtr RegionSize; public uint State; public uint Protect; public uint Type; public uint __align2;
    }

    const uint PROCESS_ALL_ACCESS = 0x1F0FFF;
    const uint MEM_COMMIT = 0x1000;
    const uint PAGE_READWRITE = 0x04;
    const uint PAGE_EXECUTE_READWRITE = 0x40;
    const uint PAGE_WRITECOPY = 0x08;

    static byte[] ReadMem(IntPtr h, long addr, int size)
    {
        byte[] b = new byte[size];
        UIntPtr r;
        if (!ReadProcessMemory(h, new IntPtr(addr), b, new UIntPtr((uint)size), out r) || (uint)r != (uint)size) return null;
        return b;
    }

    static ulong ReadU64(IntPtr h, long addr)
    {
        byte[] b = ReadMem(h, addr, 8);
        if (b == null) return 0;
        return BitConverter.ToUInt64(b, 0);
    }

    static long FindModuleBase(IntPtr h, string dllName)
    {
        // 用 Toolhelp32 快照
        var ts = new SYSTEM_INFO();
        // 直接用 EnumProcessModules 更简单
        IntPtr[] mods = new IntPtr[1024];
        uint needed;
        if (EnumProcessModules(h, mods, (uint)(mods.Length * IntPtr.Size), out needed))
        {
            int count = (int)(needed / IntPtr.Size);
            for (int i = 0; i < count; i++)
            {
                IntPtr nameBuf = Marshal.AllocHGlobal(520);
                string nm = "";
                if (GetModuleFileNameExW(h, mods[i], nameBuf, 260)) nm = Marshal.PtrToStringUni(nameBuf);
                Marshal.FreeHGlobal(nameBuf);
                if (nm != null && nm.EndsWith("\\" + dllName, StringComparison.OrdinalIgnoreCase))
                    return mods[i].ToInt64();
            }
        }
        return 0;
    }

    [DllImport("psapi.dll")] static extern bool EnumProcessModules(IntPtr h, IntPtr[] lphModule, uint cb, out uint lpcbNeeded);
    [DllImport("psapi.dll", CharSet = CharSet.Unicode)] static extern bool GetModuleFileNameExW(IntPtr h, IntPtr hModule, IntPtr lpBaseName, uint nSize);
    struct SYSTEM_INFO { }

    static int Main(string[] args)
    {
        int pid = int.Parse(args[0]);
        IntPtr h = OpenProcess(PROCESS_ALL_ACCESS, false, pid);
        if (h == IntPtr.Zero) { Console.WriteLine("OpenProcess failed pid=" + pid); return 2; }

        long coreBase = 0;
        for (int i = 0; i < 60 && coreBase == 0; i++) { coreBase = FindModuleBase(h, "UnrealEditor-Core.dll"); if (coreBase == 0) System.Threading.Thread.Sleep(500); }
        if (coreBase == 0) { Console.WriteLine("Core.dll not found yet"); return 3; }

        // 读 Core.dll PE 头拿到 SizeOfImage 和 .text 范围
        byte[] hdr = ReadMem(h, coreBase, 4096);
        if (hdr == null || hdr[0] != 'M' || hdr[1] != 'Z') { Console.WriteLine("bad PE hdr"); return 4; }
        int pe = BitConverter.ToInt32(hdr, 0x3C);
        int nsec = BitConverter.ToUInt16(hdr, pe + 6);
        int osize = BitConverter.ToUInt16(hdr, pe + 20);
        long textStart = 0, textEnd = 0;
        for (int s = 0; s < nsec; s++)
        {
            int so = pe + 24 + osize + s * 40;
            uint vsz = BitConverter.ToUInt32(hdr, so + 8);
            uint va = BitConverter.ToUInt32(hdr, so + 12);
            uint chars = BitConverter.ToUInt32(hdr, so + 36);
            // IMAGE_SCN_MEM_EXECUTE = 0x20000000
            if ((chars & 0x20000000) != 0 && textStart == 0) { textStart = coreBase + va; textEnd = coreBase + va + Math.Max(vsz, BitConverter.ToUInt32(hdr, so + 16)); }
        }
        uint coreImgSize = BitConverter.ToUInt32(hdr, pe + 24 + 56);
        Console.WriteLine(string.Format("pid={0} Core=0x{1:X} imgSize=0x{2:X} text=[0x{3:X},0x{4:X})", pid, coreBase, coreImgSize, textStart, textEnd));

        IntPtr localNtdll = GetModuleHandleW("ntdll.dll");
        IntPtr unregFn = GetProcAddress(localNtdll, "LdrUnregisterDllNotification");
        Console.WriteLine("LdrUnregisterDllNotification local addr=0x" + unregFn.ToInt64().ToString("X"));

        long deadline = DateTimeOffset.UtcNow.ToUnixTimeSeconds() + 180;
        while (DateTimeOffset.UtcNow.ToUnixTimeSeconds() < deadline)
        {
            // 在 Core.dll 的 .data（CoreBase .. CoreBase+coreImgSize 内的已提交可写区域）里找 FModuleTrace
            long scanAddr = coreBase;
            long scanEnd = coreBase + coreImgSize + 0x2000000;
            int found = 0;
            while (scanAddr < scanEnd)
            {
                MEMORY_BASIC_INFORMATION mbi;
                if (VirtualQueryEx(h, new IntPtr(scanAddr), out mbi, new UIntPtr((uint)Marshal.SizeOf(typeof(MEMORY_BASIC_INFORMATION)))) == UIntPtr.Zero) break;
                long next = scanAddr + (long)mbi.RegionSize.ToUInt64();
                if (next <= scanAddr) break;
                scanAddr = next;

                if (mbi.State != MEM_COMMIT) continue;
                if (mbi.Protect != PAGE_READWRITE && mbi.Protect != PAGE_WRITECOPY && mbi.Protect != PAGE_EXECUTE_READWRITE) continue;
                // 跳过过大区域
                long rsize = (long)mbi.RegionSize.ToUInt64();
                if (rsize > 64 * 1024 * 1024) continue;
                long regBase = mbi.BaseAddress.ToInt64();
                byte[] buf = ReadMem(h, regBase, (int)rsize);
                if (buf == null) continue;

                for (int off = 0; off + 32 <= buf.Length; off += 8)
                {
                    long dataPtr = (long)BitConverter.ToUInt64(buf, off);
                    int arrNum = BitConverter.ToInt32(buf, off + 8);
                    int arrMax = BitConverter.ToInt32(buf, off + 12);
                    long cookie = (long)BitConverter.ToUInt64(buf, off + 16);
                    if (arrNum < 1 || arrNum > 8) continue;
                    if (arrMax < arrNum || arrMax > 256) continue;
                    if (dataPtr < 0x10000 || cookie < 0x10000) continue;
                    // dataPtr 指向的订阅者函数指针必须全部在 Core.dll .text 内（铁证校验）
                    byte[] dbuf = ReadMem(h, dataPtr, arrNum * 8);
                    if (dbuf == null) continue;
                    bool allInCore = true;
                    for (int k = 0; k < arrNum; k++)
                    {
                        long fp = (long)BitConverter.ToUInt64(dbuf, k * 8);
                        if (fp < textStart || fp > textEnd) { allInCore = false; break; }
                    }
                    if (!allInCore) continue;

                    // 验证 cookie 是有效内存指针（ntdll 链表节点前两个指针）
                    ulong flink = ReadU64(h, cookie);
                    ulong blink = ReadU64(h, cookie + 8);
                    if (flink == 0 || blink == 0) continue;
                    if (flink < 0x10000 || blink < 0x10000) continue;

                    long structAddr = regBase + off;
                    Console.WriteLine(string.Format("MATCH FModuleTrace at 0x{0:X}: arrNum={1} arrMax={2} dataPtr=0x{3:X} cookie=0x{4:X}", structAddr, arrNum, arrMax, dataPtr, cookie));

                    // 官方注销通知（在目标进程内 CreateRemoteThread 调用 ntdll!LdrUnregisterDllNotification）
                    IntPtr rt = CreateRemoteThread(h, IntPtr.Zero, 0, unregFn, new IntPtr(cookie), 0, IntPtr.Zero);
                    if (rt != IntPtr.Zero)
                    {
                        WaitForSingleObject(rt, 5000);
                        CloseHandle(rt);
                        Console.WriteLine("LdrUnregisterDllNotification called OK");
                    }
                    else
                    {
                        Console.WriteLine("CreateRemoteThread failed err=" + Marshal.GetLastWin32Error());
                    }
                    // 把 Subscribers.ArrayNum 置 0，双保险防止 AddModule 订阅者再跑
                    byte[] zero4 = new byte[4];
                    UIntPtr wr; uint oldP;
                    long numAddr = structAddr + 8;
                    VirtualProtectEx(h, new IntPtr(numAddr), new UIntPtr(4), PAGE_READWRITE, out oldP);
                    WriteProcessMemory(h, new IntPtr(numAddr), zero4, new UIntPtr(4), out wr);
                    VirtualProtectEx(h, new IntPtr(numAddr), new UIntPtr(4), oldP, out oldP);
                    found++;
                    off += 24;
                }
            }
            if (found > 0)
            {
                Console.WriteLine("Disabled " + found + " FModuleTrace instance(s). Continuing light patrol for late re-registers...");
            }
            System.Threading.Thread.Sleep(2000);
        }
        CloseHandle(h);
        return 0;
    }
}
