import io, re
src = r"C:\project\engine\greyline\Source\Greyline"
for fn in ["GreylineEnemyAI.h", "GreylineWorldActors.h", "GreylineTargetDummy.h"]:
    t = io.open(src + "\\" + fn, encoding="utf-8").read()
    print("=====", fn)
    for m in re.finditer(r"UPROPERTY\(([^)]*)\)\s*([^\n;]+);", t):
        print("  ", m.group(1), "|", m.group(2).strip())
    for m in re.finditer(r"void ConfigureLoot\([^;]+;|void ConfigureTarget\([^;]+;", t):
        print("  FN:", m.group(0))
w = io.open(src + r"\GreylineWorldActors.cpp", encoding="utf-8").read()
for fn in ["AGreylineLootContainer::BeginPlay", "AGreylineLootContainer::ConfigureLoot", "AGreylineSwitch::AGreylineSwitch", "AGreylineExtractionPoint::AGreylineExtractionPoint", "AGreylineExtractionPoint::BuildVisual"]:
    i = w.find(fn)
    if i >= 0: print("----", fn, "\n", w[i:i+950])
