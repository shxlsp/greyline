import io, csv
s = io.open(r"C:\project\engine\greyline\Saved\Logs\unit_tests.log", encoding="utf-8", errors="replace").read()
msgs = []
for line in s.splitlines():
    if "CSV import" in line or "Greyline CSV" in line or "Make A556" in line or "Ammo row" in line:
        m = line.split("]", 1)[-1]
        if m not in msgs: msgs.append(m)
for m in msgs[:40]: print(m)
with io.open(r"C:\project\engine\greyline\data\items.csv", encoding="utf-8-sig") as f:
    for i, row in enumerate(csv.reader(f)):
        if row and ("A556_T3" in row or i == 0): print("CSV row", i, len(row), row)
