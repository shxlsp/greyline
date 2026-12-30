import io
s = io.open(r"C:\project\engine\greyline\Saved\Logs\build_maps.log", encoding="utf-8", errors="replace").read()
for line in s.splitlines():
    if "GREYLINE_MAPS" in line or "LogPython: Error" in line or "Traceback" in line:
        print(line[-260:])
