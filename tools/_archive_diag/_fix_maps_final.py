import ast, builtins, io

p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

if "CYL = " not in s:
    anchor = 'CUBE = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube.Cube")'
    assert anchor in s
    s = s.replace(anchor, anchor + '\nCYL = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")', 1)

# box 支持 mesh= 参数
s = s.replace("def box(x, y, z, sx_m, sy_m, sz_m, mat_name, yaw=0.0, label=\"box\", collide=True):",
              "def box(x, y, z, sx_m, sy_m, sz_m, mat_name, yaw=0.0, label=\"box\", collide=True, mesh=None):")
s = s.replace("    comp.set_static_mesh(CUBE)\n", "    comp.set_static_mesh(mesh if mesh is not None else CUBE)\n", 1)

# CorridorWall L -> Ln
s = s.replace("int(0.16*L)", "int(0.16*Ln)").replace("int(0.26*L)", "int(0.26*Ln)")
s = s.replace("int(0.45*L)", "int(0.45*Ln)").replace("int(0.55*L)", "int(0.55*Ln)")
s = s.replace("int(0.78*L)", "int(0.78*Ln)").replace("int(0.88*L)", "int(0.88*Ln)")
# 确保 Ln 在循环开头定义
s = s.replace("for fi, fz in enumerate(floor_zs[:3]):", "for fi, fz in enumerate(floor_zs[:3]):\n        Ln = AX1 - AX0")
s = s.replace("    Ln = AX1 - AX0\n        Ln = AX1 - AX0", "    Ln = AX1 - AX0") # 清理可能重复缩进的行
# 移除循环内多余缩进的重复 Ln 行
s = s.replace("        Ln = AX1 - AX0\n        Ln = AX1 - AX0\n", "        Ln = AX1 - AX0\n")

# setup_clean_world 强制 load_level 并断言
i0 = s.index("def setup_clean_world(name):")
i1 = s.index("def save_clean_map(name, expect):")
s = s[:i0] + '''def setup_clean_world(name):
    ok = level_sub.load_level("/Game/Maps/" + name)
    assert ok, "load_level failed for " + name
    ew = el.get_editor_world()
    assert ew.get_name() == name, f"expected {name}, got {ew.get_path_name()}"
    old = list(el.get_all_level_actors())
    for a in old:
        el.destroy_actor(a)
    unreal.log(f"{TAG} cleaned {name}: removed {len(old)} old actors, remain={len(el.get_all_level_actors())}")
    return ew

''' + s[i1:]

# TARGET 支持文件 Saved/build_target.txt 覆盖，方便包装脚本
s = s.replace('TARGET = os.environ.get("GREYLINE_MAP_TARGET", "L_GreylinePort").strip()',
'''tf = r"C:\\project\\engine\\greyline\\Saved\\build_target.txt"
TARGET = (open(tf).read().strip() if os.path.exists(tf) else "L_GreylinePort")''')

# 把 save_clean_map 里保存逻辑改成只用 save_current_level（避免 save_map 副作用），并验证返回值
s = s.replace('''    ok = level_sub.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_map(ew, f"C:/project/engine/greyline/Content/Maps/{name}.umap")''',
'''    ok = level_sub.save_current_level()
    assert ok, "save_current_level returned False"''')

io.open(p, "w", encoding="utf-8").write(s)

# AST 全量检查：未定义 Name + 对本地 def 调用的未知 kwarg
tree = ast.parse(s)
assigned = set(dir(builtins))
funcs = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store): assigned.add(node.id)
    elif isinstance(node, ast.FunctionDef):
        assigned.add(node.name)
        names = [a.arg for a in node.args.args] + [a.arg for a in node.args.kwonlyargs]
        funcs[node.name] = (names, node.args.vararg is not None, node.args.kwarg is not None)
    elif isinstance(node, ast.ClassDef): assigned.add(node.name)
    elif isinstance(node, ast.arg): assigned.add(node.arg)
    elif isinstance(node, ast.alias): assigned.add((node.asname or node.name).split(".")[0])
loads = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - assigned)
kw_errs = []
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs:
        names, va, vk = funcs[node.func.id]
        for kw in node.keywords:
            if kw.arg is not None and kw.arg not in names and not vk:
                kw_errs.append((node.func.id, kw.arg, node.lineno))
print("UNDEFINED:", loads, "KW_ERRORS:", kw_errs)
assert not loads and not kw_errs
print("AST STATIC CHECK CLEAN")
