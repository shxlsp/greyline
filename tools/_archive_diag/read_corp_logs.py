import json, os, glob

base = r"C:\Program Files\CorpLink\current"
logf = os.path.join(base, "logs", "Service-Win-Lib.log")
with open(logf, "rb") as f:
    f.seek(max(0, os.path.getsize(logf) - 40000))
    tail = f.read().decode("utf-8", errors="replace")
print("=== Service-Win-Lib.log TAIL ===")
print(tail[-12000:])

cfgp = os.path.join(base, ".config.json")
try:
    raw = open(cfgp, "rb").read().decode("utf-8", errors="replace")
    print("=== .config.json length", len(raw), "===")
    cfg = json.loads(raw)
    def walk(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                kp = f"{path}.{k}"
                if any(w in k.lower() for w in ["hook", "flh", "inject", "log", "flag", "white", "black", "filter", "dll", "path", "dir", "module"]):
                    s = json.dumps(v, ensure_ascii=False)
                    print(f"  {kp} = {s[:200]}")
                walk(v, kp)
        elif isinstance(obj, list):
            for i, v in enumerate(obj[:30]):
                walk(v, f"{path}[{i}]")
    walk(cfg)
except Exception as e:
    print("cfg parse err", e)

for cand in [r"C:\Windows\Temp\corplink-ow", r"C:\Users\Public\corplink-ow", r"C:\Users\Public\Documents\corplink-ow", r"D:\corplink-ow", r"C:\ProgramData\corplink-ow", r"C:\corplink-ow"]:
    if os.path.exists(cand):
        print("FOUND DIR:", cand, os.listdir(cand))
