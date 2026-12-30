import unreal
unreal.log("FONT_PROBE start")
src = "C:/Program Files/Epic Games/UE_5.9/Engine/Content/Slate/Fonts/DroidSansFallback.ttf"
task = unreal.AssetImportTask()
task.filename = src
task.destination_path = "/Game/Fonts"
task.automated = True
task.save = False
task.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
for p in task.get_editor_property("imported_object_paths"):
    obj = unreal.load_asset(p)
    unreal.log(f"FONT_PROBE imported: {p} class={obj.get_class().get_name() if obj else 'None'}")
    if obj:
        props = [n for n in dir(obj) if 'font' in n.lower() or 'type' in n.lower() or 'cache' in n.lower()]
        unreal.log(f"FONT_PROBE obj props: {props}")
        for prop in ["font_type", "cache_type", "composite_font"]:
            try:
                v = obj.get_editor_property(prop)
                unreal.log(f"FONT_PROBE get {prop} = {v}")
            except Exception as e:
                unreal.log_warning(f"FONT_PROBE get {prop} err: {e}")
el = unreal.EditorAssetLibrary
for d in unreal.Font.get_default_object().get_class().get_default_object().get_class().get_properties() if False else []:
    pass
# 尝试 FontFactory 直接创建并检查属性名
try:
    ff = unreal.FontFactoryNew()
    a = unreal.AssetToolsHelpers.get_asset_tools().create_asset("F_TestTmp", "/Game/Fonts", unreal.Font, ff)
    if a:
        pp = [n for n in dir(a) if 'font' in n.lower() or 'type' in n.lower() or 'comp' in n.lower()]
        unreal.log(f"FONT_PROBE new UFont props: {pp}")
        for prop in ["font_type", "cache_type", "composite_font"]:
            try:
                v = a.get_editor_property(prop)
                unreal.log(f"FONT_PROBE new get {prop} = {type(v)}")
            except Exception as e:
                unreal.log_warning(f"FONT_PROBE new get {prop} err: {e}")
        el.delete_asset("/Game/Fonts/F_TestTmp")
except Exception as e:
    unreal.log_warning(f"FONT_PROBE fontfactory err: {e}")
unreal.log("FONT_PROBE end")
