import subprocess, sys

ps51 = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
script = r"C:\project\engine\greyline\tools\build_ue.ps1"

targets = sys.argv[1:] or ["GreylineEditor"]
for t in targets:
    print(f"=== Building {t} ===", flush=True)
    r = subprocess.run([ps51, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Target", t],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=1200)
    lines = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if l.strip()]
    for l in lines[-35:]:
        print(l, flush=True)
    if r.returncode != 0 or not any("BUILD VERIFIED" in l for l in lines):
        print(f"BUILD {t} FAILED rc={r.returncode}", flush=True)
        sys.exit(1)
    print(f"BUILD {t} OK", flush=True)
