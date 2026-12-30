import io
p = r"C:\project\engine\greyline\Saved\Logs\unit_tests.log"
s = io.open(p, encoding="utf-8", errors="replace").read()
for line in s.splitlines():
    if any(k in line for k in ("AutomationController", "Automation Test", "Greyline.", "Test Failed", "Fail", "Fail:", "Succ", "TEST COMPLETE", "Exit")):
        if "Asset" not in line and "LogInit" not in line:
            print(line[-220:])
