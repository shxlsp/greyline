import ctypes, os
k = ctypes.windll.kernel32
k.GetModuleHandleW.restype = ctypes.c_void_p
k.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
k.GetProcAddress.restype = ctypes.c_void_p
k.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
h = k.GetModuleHandleW("aiep_sbox.dll")
nt = k.GetModuleHandleW("ntdll.dll")
p = k.GetProcAddress(nt, b"LdrLoadDll")
print(f"SBOX env present={bool(os.environ.get('SBOX_SHARED_DATA_NAME'))} aiep_sbox={h} LdrLoadDll={ctypes.string_at(p,5).hex()}")
