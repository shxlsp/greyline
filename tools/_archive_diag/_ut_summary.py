import io
s = io.open(r"C:\project\engine\greyline\Saved\Logs\unit_tests.log", encoding="utf-8", errors="replace").read()
seen = set()
for line in s.splitlines():
    if "LogAutomationController" in line and any(k in line for k in ("Result={", "Found ", "Error:")):
        m = line.split("LogAutomationController:")[-1]
        if m not in seen: seen.add(m); print(m[:240])
