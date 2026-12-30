import subprocess, os, re

r = subprocess.run(["powershell", "-NoProfile", "-Command",
    "Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like '*CorpLink*' -or $_.Name -match 'flh|ow_|corplink|ed_' } | Select-Object ProcessId, Name, ExecutablePath | Format-Table -AutoSize | Out-String -Width 200"],
    capture_output=True, text=True, timeout=30)
print(r.stdout)

# 搜 corplink-ow 目录（剪枝加速）
found = []
for drive_root in ["C:\\", "D:\\"]:
    if not os.path.exists(drive_root):
        continue
    for root, dirs, files in os.walk(drive_root):
        depth = root.count("\\")
        if depth > 6:
            dirs[:] = []
            continue
        low = root.lower()
        if any(skip in low for skip in ["\\winsxs", "\\servicing", "\\packages\\", "node_modules", "\\.git", "filerepository", "\\assembly", "\\crashdumps"]):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d.lower() not in ("winsxs", "node_modules", ".git", "driverstore")]
        if "corplink-ow" in root.lower():
            found.append((root, len(files), files[:8]))
            print("FOUND:", root, files[:10])
print("scan done, found count:", len(found))

# flhhlp 字符串里找 pipe / Rpc / InvokeRpc 上下文
data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
uni = [m.decode("utf-16le", errors="ignore") for m in re.findall(rb"(?:[\x20-\x7e]\x00){4,}", data)]
asc = [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{5,}", data)]
for label, arr in [("UNI", uni), ("ASC", asc)]:
    for i, s in enumerate(arr):
        if "Filter module:" in s:
            print(f"{label} Filter module ctx:")
            for j in range(max(0, i-12), min(len(arr), i+12)):
                print(f"  [{j-i:+d}] {arr[j][:130]}")
        if "\\\\.\\pipe" in s or "InvokeRpc" in s or "mailslot" in s.lower() or "corplink-ow" in s:
            print(f"{label} RPCSTR: {s[:160]}")
