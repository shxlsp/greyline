import subprocess, re

for root in ["HKLM", "HKCU"]:
    try:
        r = subprocess.run(["reg", "query", root, "/f", "flhhlp", "/s"], capture_output=True, text=True, timeout=45)
        print(f"=== REG {root} rc={r.returncode} ===")
        print(r.stdout[:6000])
    except Exception as e:
        print(root, "ERR", e)

data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
uni = [m.decode("utf-16le", errors="ignore") for m in re.findall(rb"(?:[\x20-\x7e]\x00){4,}", data)]
print("=== WIDE FILTER/HOOK STRINGS ===")
for s in uni:
    if any(k in s.lower() for k in ["filter", "hook_flag", "software\\", "exclude", "skip", "disable", "whitelist", "corplink"]) and len(s) < 200:
        print(" ", s)
