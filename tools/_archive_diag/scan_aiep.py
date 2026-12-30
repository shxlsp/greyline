import re, struct

p = r"C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\Application\app\sbox\x64\aiep_sbox.dll"
data = open(p, "rb").read()
asc = [m.decode() for m in re.findall(rb"[\x20-\x7e]{5,}", data)]
uni = [m.decode("utf-16le", errors="ignore") for m in re.findall(rb"(?:[\x20-\x7e]\x00){5,}", data)]

print("=== ENV / CONFIG / EXCLUDE STRINGS ===")
for s in asc + uni:
    if any(k in s for k in ["AIEPS", "SBOX_", "sbox_", "_ENV", "Exclude", "EXCLUDE", "exclude", "whitelist", "white_list", "ALLOW", "INJECT", "hook_list", "target_process", "parent", "Parent", "bypass", "BYPASS"]) and len(s) < 160:
        if "api-ms-win" not in s and "Microsoft" not in s:
            print(" ", s)
