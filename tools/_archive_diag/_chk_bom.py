import io
p = r"C:\project\engine\greyline\Source\Greyline\GreylineGameLibrary.cpp"
s = io.open(p, encoding="utf-8").read()
print(s[:1700])
s2 = io.open(r"C:\project\engine\greyline\Saved\Logs\unit_tests.log", encoding="utf-8", errors="replace").read()
seen = set()
for line in s2.splitlines():
    if "CSV import" in line or "Bad" in line or "DataTable" in line:
        m = line[-180:]
        if m not in seen: seen.add(m); print("LOG:", m)
