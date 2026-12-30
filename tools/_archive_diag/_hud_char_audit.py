import io, re
from collections import Counter

p = r"C:\project\engine\greyline\Source\Greyline\GreylineHUD.cpp"
s = io.open(p, encoding="utf-8").read()
s = s.replace("¥", "").replace("▶", "")
io.open(p, "w", encoding="utf-8").write(s)

# 列出所有非 ASCII 且非 CJK 标点/汉字的符号，确认无豆腐块风险字符
syms = Counter(ch for ch in s if ord(ch) > 127 and not (0x4E00 <= ord(ch) <= 0x9FFF) and ch not in "，。：；！？（）【】《》、「」“”‘’·—…")
print("NON_CJK_SYMBOLS:", dict(syms))
