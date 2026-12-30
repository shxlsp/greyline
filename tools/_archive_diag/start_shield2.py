import subprocess, os

out = r"C:\project\engine\greyline\tools\HookShield2.exe"
if not os.path.exists(out):
    raise SystemExit("exe not built")

flog = open(r"C:\project\engine\greyline\Saved\Logs\hook_shield2_console.log", "w")
p = subprocess.Popen([out, "launch"], stdout=flog, stderr=subprocess.STDOUT, creationflags=0x00000200 | 0x00000008)
print("shield2 pid=", p.pid)
