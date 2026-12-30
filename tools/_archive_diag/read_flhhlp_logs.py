import os, glob

logdirs = [
    r"C:\Users\sunhaoxing1\AppData\Local\corplink-ow\logs",
    r"C:\Users\sunhaoxing1\AppData\Local\Temp\corplink-ow\logs",
    r"C:\Users\Administrator\AppData\Local\Temp\corplink-ow\logs",
]
for d in logdirs:
    if not os.path.isdir(d):
        continue
    print(f"=== DIR {d} ===")
    fs = sorted(glob.glob(os.path.join(d, "*")), key=os.path.getmtime, reverse=True)
    for f in fs[:12]:
        print(f"  {os.path.basename(f):40s} {os.path.getsize(f):>12}  mtime={__import__('datetime').datetime.fromtimestamp(os.path.getmtime(f))}")
    # 读最新 4 个非空文件的尾部，过滤关键词
    shown = 0
    for f in fs:
        if os.path.getsize(f) == 0 or shown >= 4:
            continue
        shown += 1
        with open(f, "rb") as fp:
            fp.seek(max(0, os.path.getsize(f) - 300000))
            txt = fp.read().decode("utf-8", errors="replace")
        lines = txt.splitlines()
        hits = [l for l in lines if any(k in l.lower() for k in ["flh", "hook", "nvldumdx", "unreal", "rpc", "timeout", "handleSync".lower(), "module", "loadlibrary", "inject"])]
        print(f"--- tail matches in {os.path.basename(f)} ({len(hits)}/{len(lines)}) ---")
        for l in hits[-35:]:
            print(" ", l[:220])
