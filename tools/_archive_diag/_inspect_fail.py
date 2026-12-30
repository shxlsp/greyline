import io, os, csv, re
s = io.open(r"C:\project\engine\greyline\Saved\Logs\unit_tests.log", encoding="utf-8", errors="replace").read()
seen = set()
for line in s.splitlines():
    if "LogAutomationController" in line and ("BeginEvents" in line or "EndEvents" in line or "Test Failed" in line or "Test Passed" in line or "Found " in line or "Error:" in line):
        msg = line.split("LogAutomationController:")[-1]
        if msg in seen: continue
        seen.add(msg)
        print(msg[:220])
print("=== items.csv ammo ===")
with io.open(r"C:\project\engine\greyline\data\items.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["kind"] == "Ammo":
            print(r["item_id"], r["ref_id"], r["max_stack"], r["buy_price"])
print("=== LoadCsvStructs ===")
g = io.open(r"C:\project\engine\greyline\Source\Greyline\GreylineGameLibrary.cpp", encoding="utf-8").read()
i = g.find("static void LoadCsvStructs")
print(g[i:i+700])
print("=== material/audio refs ===")
mats, auds = set(), set()
src = r"C:\project\engine\greyline\Source\Greyline"
for fn in os.listdir(src):
    if fn.endswith((".cpp", ".h")):
        t = io.open(os.path.join(src, fn), encoding="utf-8", errors="ignore").read()
        mats.update(re.findall(r"/Game/Materials/[A-Za-z0-9_]+", t))
        auds.update(re.findall(r"/Game/Audio/[A-Za-z0-9_]+", t))
print("MATS:", sorted(mats))
print("AUDS:", sorted(auds))
