import re
data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
ascii_s = [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{5,}", data)]
uni_s = [m.decode("utf-16le", errors="ignore") for m in re.findall(rb"(?:[\x20-\x7e]\x00){5,}", data)]
all_s = ascii_s + uni_s

for pat in [r"\.log", r"LoadLibrary", r"ProgramData", r"%[A-Z_]+%", r"FeiLian", r"feilian", r"flhh", r"GetEnv", r"env\b"]:
    print(f"=== PATTERN {pat} ===")
    hits = [s for s in all_s if re.search(pat, s)]
    for s in hits[:25]:
        print(" ", s[:180])
