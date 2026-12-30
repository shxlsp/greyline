import io
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read().replace('"GreylineEnemyAI": 32,', '"GreylineEnemyAI": 28,')
io.open(p, "w", encoding="utf-8").write(s)