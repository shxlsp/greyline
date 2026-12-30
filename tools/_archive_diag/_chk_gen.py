import io
s = io.open(r"C:\project\engine\greyline\Saved\Logs\gen_assets.log", encoding="utf-8", errors="replace").read()
for line in s.splitlines():
    if "GREYLINE_ALL_ASSETS" in line or "LogPython: Error" in line or "Traceback" in line or "Error:" in line and "GREYLINE" in line:
        print(line[-260:])
