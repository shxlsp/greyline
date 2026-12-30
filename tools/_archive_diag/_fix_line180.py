import io, ast, builtins
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()
s = s.replace("io_open_target(tf) if False else ", "")
io.open(p, "w", encoding="utf-8").write(s)
tree = ast.parse(s)
assigned = set(dir(builtins))
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store): assigned.add(node.id)
    elif isinstance(node, (ast.FunctionDef, ast.ClassDef)): assigned.add(node.name)
    elif isinstance(node, ast.arg): assigned.add(node.arg)
    elif isinstance(node, ast.alias): assigned.add((node.asname or node.name).split(".")[0])
loads = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - assigned)
print("UNDEFINED:", loads)
assert not loads