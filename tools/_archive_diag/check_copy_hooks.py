import ctypes, struct
from ctypes import wintypes

k32 = ctypes.windll.kernel32
k32.GetModuleHandleW.restype = ctypes.c_void_p
k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
psapi = ctypes.windll.psapi

for mod, fnames in [
    ("kernelbase.dll", ["CopyFileExW", "CopyFileW", "CopyFileExA", "CopyFileA", "MoveFileExW", "DeleteFileW", "CreateFileW", "CreateFile2", "LoadLibraryExW", "OpenFile"]),
    ("ntdll.dll", ["LdrLoadDll", "NtMapViewOfSection", "NtOpenFile", "NtReadFile", "NtWriteFile", "NtCreateFile"]),
]:
    h = k32.GetModuleHandleW(mod)
    print(f"=== {mod} base={hex(h & 0xffffffffffffffff)} ===")
    for fn in fnames:
        p = k32.GetProcAddress(ctypes.c_void_p(h), fn.encode()) & 0xffffffffffffffff
        buf = (ctypes.c_ubyte * 16).from_address(p)
        b = bytes(buf)
        desc = b[:12].hex()
        jmp_target = None
        if b[0] == 0xE9:
            rel = struct.unpack_from("<i", b, 1)[0]
            jmp_target = p + 5 + rel
        elif b[0] == 0xFF and b[1] == 0x25:
            rel = struct.unpack_from("<i", b, 2)[0]
            ptr_loc = p + 6 + rel
            jmp_target = ctypes.c_uint64.from_address(ptr_loc).value
        owner = ""
        if jmp_target:
            mi = ctypes.create_string_buffer(300)
            # GetModuleHandleEx GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS
            hm = wintypes.HMODULE()
            if k32.GetModuleHandleExW(4, ctypes.c_void_p(jmp_target), ctypes.byref(hm)):
                bufn = ctypes.create_unicode_buffer(260)
                k32.GetModuleFileNameW(hm, bufn, 260)
                owner = f" -> jumps to {hex(jmp_target)} in {bufn.value}"
            else:
                owner = f" -> jumps to {hex(jmp_target)} (unknown module)"
        print(f"  {fn:22s}: {desc}{owner}")
