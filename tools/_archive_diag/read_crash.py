import xml.etree.ElementTree as ET

f = r"C:\project\engine\greyline\Saved\Crashes\UECC-Windows-835894DB4D0C1D32C5772EAC44E57AA6_0000\CrashContext.runtime-xml"
r = ET.parse(f).getroot()

def walk(e, depth=0):
    if depth > 2: return
    txt = (e.text or "").strip()
    if txt and len(txt) < 600 and e.tag in ("ErrorMessage", "CrashType", "ExceptionCode", "FullCrashDumpLocation", "Description", "Message", "Stack", "Frame"):
        print(f"{e.tag}: {txt[:500]}")
    if txt and depth == 1 and len(txt) < 200:
        print(f"{e.tag}: {txt}")
    for c in e:
        walk(c, depth + 1)

# 找 ErrorMessage / Exception / CallStack 所在真实路径
for el in r.iter():
    if any(k in el.tag.lower() for k in ["error", "exception", "crash", "callstack", "stack"]):
        t = (el.text or "").strip()
        if t and len(t) > 10:
            print(f"TAG <{el.tag}> ({len(t)} chars): {t[:3000]}\n")
