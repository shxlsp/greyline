import unreal
sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
for path in ["/Game/Maps/L_GreylinePort", "/Game/Maps/L_Range"]:
    ok = sub.load_level(path)
    w = unreal.EditorLevelLibrary.get_editor_world()
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    counts = {}
    xs, ys = [], []
    for a in actors:
        cn = a.get_class().get_name()
        counts[cn] = counts.get(cn, 0) + 1
        loc = a.get_actor_location()
        xs.append(loc.x); ys.append(loc.y)
    unreal.log(f"DISK_CHECK {path} ok={ok} world={w.get_path_name()} total={len(actors)} xrange=({min(xs):.0f},{max(xs):.0f}) yrange=({min(ys):.0f},{max(ys):.0f})")
    for k in sorted(counts):
        unreal.log(f"  CLASS {k} = {counts[k]}")