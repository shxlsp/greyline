using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

class RhiProbe
{
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr LoadLibrary(string name);
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr h, string name);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll")] static extern bool VirtualProtect(IntPtr lpAddress, UIntPtr dwSize, uint flNewProtect, out uint lpflOldProtect);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteProcessMemory(IntPtr hProcess, IntPtr lpBaseAddress, byte[] lpBuffer, UIntPtr nSize, out IntPtr lpNumberOfBytesWritten);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr hProcess, IntPtr lpBaseAddress, byte[] lpBuffer, UIntPtr nSize, out IntPtr lpNumberOfBytesRead);
    [DllImport("kernel32.dll")] static extern IntPtr VirtualQueryEx(IntPtr hProcess, IntPtr lpAddress, out MEMORY_BASIC_INFORMATION lpBuffer, UIntPtr dwLength);
    [DllImport("kernel32.dll")] static extern bool GetModuleInformation(IntPtr hProcess, IntPtr hModule, out MODULEINFO lpmodinfo, uint cb);

    [StructLayout(LayoutKind.Sequential)]
    struct MODULEINFO { public IntPtr lpBaseOfDll; public uint SizeOfImage; public IntPtr EntryPoint; }

    [StructLayout(LayoutKind.Sequential)]
    struct MEMORY_BASIC_INFORMATION { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public UIntPtr RegionSize; public uint State; public uint Protect; public uint Type; }

    [DllImport("dxgi.dll")] static extern int CreateDXGIFactory1(ref Guid riid, out IntPtr ppFactory);
    [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr pAdapter, int DriverType, IntPtr Software, uint Flags, int[] pFeatureLevels, uint FeatureLevels, uint SDKVersion, out IntPtr ppDevice, out int pFeatureLevel, out IntPtr ppImmediateContext);

    [Guid("7b7166ec-21c7-44ae-b21a-c9ae321ae369")]
    interface IDXGIFactory1
    {
        void _Vtbl0(); void _Vtbl1(); void _Vtbl2(); void _Vtbl3(); void _Vtbl4(); void _Vtbl5(); void _Vtbl6();
        // IDXGIObject: 0..3 SetPrivateData/GetPrivateData/SetPrivateDataInterface/GetParent -> 4,5 CreateSwapChain, EnumAdapters? Let's use raw vtable instead
    }

    static IntPtr VtableFunc(IntPtr comObj, int index)
    {
        IntPtr vtbl = Marshal.ReadIntPtr(comObj);
        return Marshal.ReadIntPtr(vtbl, index * IntPtr.Size);
    }
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int EnumAdapters1D(IntPtr factory, uint Adapter, out IntPtr ppAdapter);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate void ReleaseD(IntPtr obj);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int GetDescD(IntPtr adapter, out DXGI_ADAPTER_DESC1 desc);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int EnumOutputsD(IntPtr adapter, uint idx, out IntPtr output);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct DXGI_ADAPTER_DESC1
    {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string Description;
        public IntPtr DedicatedVideoMemory; public IntPtr DedicatedSystemMemory; public IntPtr SharedSystemMemory;
        public uint AdapterLuidLow; public int AdapterLuidHigh; public uint Flags;
    }

    static byte[] GetCleanBytesFromDisk(string dllPath, uint rva, int count)
    {
        byte[] data = File.ReadAllBytes(dllPath);
        int peOff = BitConverter.ToInt32(data, 0x3c);
        int numSections = BitConverter.ToUInt16(data, peOff + 6);
        int optSize = BitConverter.ToUInt16(data, peOff + 20);
        int secTable = peOff + 24 + optSize;
        for (int i = 0; i < numSections; i++)
        {
            int s = secTable + i * 40;
            uint vsize = BitConverter.ToUInt32(data, s + 8);
            uint va = BitConverter.ToUInt32(data, s + 12);
            uint rawSize = BitConverter.ToUInt32(data, s + 16);
            uint rawPtr = BitConverter.ToUInt32(data, s + 20);
            if (rva >= va && rva < va + Math.Max(vsize, rawSize))
            {
                int off = (int)(rawPtr + (rva - va));
                byte[] res = new byte[count];
                Array.Copy(data, off, res, 0, count);
                return res;
            }
        }
        return null;
    }

    static int CleanOne(IntPtr hProc, string modName, string funcName, bool isRemote)
    {
        string sysPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), modName.ToLower());
        IntPtr hModLocal = GetModuleHandle(modName);
        IntPtr addrLocal = GetProcAddress(hModLocal, funcName);
        uint rva = (uint)(addrLocal.ToInt64() - hModLocal.ToInt64());
        // 对远端进程模块基址：从目标进程枚举同名模块
        return 0;
    }

    static void UnhookSelf()
    {
        IntPtr self = GetCurrentProcess();
        string[] funcs = { "LoadLibraryExW", "LoadLibraryExA", "LoadLibraryW", "LoadLibraryA" };
        IntPtr kbase = GetModuleHandle("kernelbase.dll");
        string disk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "kernelbase.dll");
        foreach (string f in funcs)
        {
            IntPtr p = GetProcAddress(kbase, f);
            uint rva = (uint)(p.ToInt64() - kbase.ToInt64());
            byte[] cur = new byte[32];
            IntPtr read;
            ReadProcessMemory(self, p, cur, (UIntPtr)32, out read);
            byte[] clean = GetCleanBytesFromDisk(disk, rva, 32);
            bool differs = false;
            for (int i = 0; i < 14; i++) if (cur[i] != clean[i]) differs = true;
            Console.WriteLine(string.Format("{0}: cur={1} disk={2} differs={3}", f, BitConverter.ToString(cur, 0, 8), BitConverter.ToString(clean, 0, 8), differs));
            if (differs)
            {
                // 恢复前 16 字节（detours 覆盖通常 14 字节）
                byte[] fix = new byte[16];
                Array.Copy(clean, 0, fix, 0, 16);
                uint oldProt; IntPtr written;
                VirtualProtect(p, (UIntPtr)16, 0x40, out oldProt);
                bool ok = WriteProcessMemory(self, p, fix, (UIntPtr)16, out written);
                VirtualProtect(p, (UIntPtr)16, oldProt, out oldProt);
                Console.WriteLine(string.Format("  -> restored {0}: {1}, written={2}", f, ok, written));
            }
        }
    }

    static void Main(string[] args)
    {
        Console.WriteLine("Preloading d3d11 & dxgi...");
        LoadLibrary("d3d11.dll");
        LoadLibrary("dxgi.dll");
        Console.WriteLine("Unhooking self LoadLibrary*...");
        UnhookSelf();

        Guid iidFactory1 = new Guid("770aae78-f26f-4dba-a829-253c83d1b387");
        IntPtr factory;
        int hr = CreateDXGIFactory1(ref iidFactory1, out factory);
        Console.WriteLine(string.Format("CreateDXGIFactory1 hr=0x{0:X8} factory={1}", hr, factory));
        var enumAd = (EnumAdapters1D)Marshal.GetDelegateForFunctionPointer(VtableFunc(factory, 12), typeof(EnumAdapters1D));
        var rel = (ReleaseD)Marshal.GetDelegateForFunctionPointer(VtableFunc(factory, 2), typeof(ReleaseD));

        for (uint i = 0; i < 8; i++)
        {
            IntPtr adp;
            hr = enumAd(factory, i, out adp);
            if (hr != 0) break;
            // IDXGIAdapter1::GetDesc1 vtable index: IDXGIObject(4) + IDXGIDeviceSubObject(1)=5? Actually IDXGIObject: SetPrivateData(0),SetPrivateDataInterface(1),GetPrivateData(2),GetParent(3); IDXGIAdapter: EnumOutputs(4),GetDesc(5),CheckInterfaceSupport(6); IDXGIAdapter1: GetDesc1(7)
            var getDesc1 = (GetDescD)Marshal.GetDelegateForFunctionPointer(VtableFunc(adp, 10), typeof(GetDescD));
            DXGI_ADAPTER_DESC1 desc;
            int dhr = getDesc1(adp, out desc);
            Console.WriteLine(string.Format("Adapter {0}: descHr=0x{1:X8} desc='{2}'", i, dhr, desc.Description));
            Stopwatch sw = Stopwatch.StartNew();
            IntPtr dev, ctx; int fl;
            int[] levels = new int[] { 0xc000, 0xb000 };
            int dhr2 = D3D11CreateDevice(adp, 0, IntPtr.Zero, 0, levels, 2, 7, out dev, out fl, out ctx);
            Console.WriteLine(string.Format("  D3D11CreateDevice hr=0x{0:X8} in {1}ms (fl=0x{2:X4})", dhr2, sw.ElapsedMilliseconds, fl));
            ReleaseD relObj = (ReleaseD)Marshal.GetDelegateForFunctionPointer(VtableFunc(dev, 2), typeof(ReleaseD));
            ReleaseD relCtx = (ReleaseD)Marshal.GetDelegateForFunctionPointer(VtableFunc(ctx, 2), typeof(ReleaseD));
            if (dev != IntPtr.Zero) relObj(dev);
            if (ctx != IntPtr.Zero) relCtx(ctx);
            rel(adp);
        }
        Console.WriteLine("ALL DONE");
    }
}
