import sys
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
r = q.run_py("""
import unreal
names = [n for n in dir(unreal) if "Editor" in n and ("Settings" in n or "Perf" in n or "User" in n)]
out = {}
for n in names:
    out[n] = True
# 检查常见的几个类的默认对象上的 throttle / fps 属性
props = {}
for cls_path in (
    "/Script/UnrealEd.EditorSettings",
    "/Script/UnrealEd.EditorPerProjectUserSettings",
    "/Script/UnrealEd.EditorPerformanceSettings",
    "/Script/Engine.GeneralProjectSettings",
    "/Script/UnrealEd.LevelEditorViewportSettings",
):
    cls = unreal.load_class(None, cls_path)
    if cls:
        obj = unreal.get_default_object(cls)
        attrs = [a for a in dir(obj) if any(k in a.lower() for k in ("throttle", "max_fps", "fps", "real_time", "foreground"))]
        props[cls_path] = attrs
res = {"classes": names, "props": props}
res
""")
print(r)
