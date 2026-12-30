import re
data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
print("SIZE:", len(data))
ascii_s = [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{5,}", data)]
uni_s = [m.decode("utf-16le", errors="ignore") for m in re.findall(rb"(?:[\x20-\x7e]\x00){5,}", data)]
all_s = ascii_s + uni_s
kw = ["env", "getenv", "disable", "enable", "exclude", "ignore", "white", "black", "list", "reg", "software\\", "process", ".exe", "dll", "hook", "flhhlp", "config"]
hits = [s for s in all_s if any(k in s.lower() for k in ["getenv", "disable", "exclude", "ignore", "white", "software\\", ".exe", "hook", "flhhlp", "env:"])]
print("INTERESTING STRINGS (first 120):")
for s in hits[:120]:
    print(" ", s[:140])