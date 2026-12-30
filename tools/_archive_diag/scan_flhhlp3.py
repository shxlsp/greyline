import re
data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
ascii_s = [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{4,}", data)]

for target in ["Filter module:", "LoadLibraryExW", "LoadLibraryW"]:
    for i, s in enumerate(ascii_s):
        if target in s:
            print(f"=== CONTEXT around {i} ({s[:80]}) ===")
            for j in range(max(0, i - 25), min(len(ascii_s), i + 25)):
                print(f"  [{j-i:+d}] {ascii_s[j][:120]}")
            print()
            break

# 所有含 Filter / White / Black / Inject 的过滤规则字符串
print("=== RULE STRINGS ===")
for s in ascii_s:
    if any(k in s for k in ["Filter ", "filter_", "White", "blacklist", "Blacklist", "Exclude", "skip_hook", "SkipHook", "Unhook", "unhook"]) and len(s) < 160:
        print(" ", s)
