import io
p = r"C:\project\engine\greyline\Source\Greyline\GreylineGameLibrary.cpp"
s = io.open(p, encoding="utf-8").read()
s = s.replace("UStruct* RowStruct)", "UScriptStruct* RowStruct)")
s = s.replace("UStruct* RowStruct\n", "UScriptStruct* RowStruct\n")
io.open(p, "w", encoding="utf-8").write(s)
# 检查签名行
for line in s.splitlines()[:40]:
    if "LoadCsvStructs" in line: print("SIG:", line)
b = r"C:\project\engine\greyline\tools\build_ue.ps1"
bs = io.open(b, encoding="utf-8").read()
if "chcp 65001" not in bs:
    bs = bs.replace("$ErrorActionPreference = 'Continue'", "$ErrorActionPreference = 'Continue'\nchcp 65001 > $null\n[Console]::OutputEncoding = [System.Text.Encoding]::UTF8")
    io.open(b, "w", encoding="utf-8").write(bs)
