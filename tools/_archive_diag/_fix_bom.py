import io, re
src = r"C:\project\engine\greyline\Source\Greyline"
# 1. BOM strip in LoadCsvStructs and GetOperators
p = src + r"\GreylineGameLibrary.cpp"
s = io.open(p, encoding="utf-8").read()
s = s.replace("Csv.ReplaceInline(TEXT(\"\\xFEFF\"), TEXT(\"\"));", "")
bom_cpp = "if (!Csv.IsEmpty() && Csv[0] == 0xFEFF) Csv.RightChopInline(1);"
s = s.replace("\t\t\tUE_LOG(LogTemp, Error, TEXT(\"Greyline CSV load failed: %s\"), *FullPath);\n\t\t\treturn;\n\t\t}\n",
              "\t\t\tUE_LOG(LogTemp, Error, TEXT(\"Greyline CSV load failed: %s\"), *FullPath);\n\t\t\treturn;\n\t\t}\n\t\t" + bom_cpp + "\n")
s = s.replace("\t\tif (FFileHelper::LoadFileToString(Csv, *(FPaths::ProjectDir() / TEXT(\"data/operators.csv\"))))\n\t\t{\n",
              "\t\tif (FFileHelper::LoadFileToString(Csv, *(FPaths::ProjectDir() / TEXT(\"data/operators.csv\"))))\n\t\t{\n\t\t\t" + bom_cpp + "\n")
# default cover_zones fallback by slot when empty
s = s.replace("\t\tif (ArmorRow && DurBefore > 0.f)\n\t\t{\n\t\t\tTArray<FString> Zones;\n\t\t\tArmorRow->cover_zones.ParseIntoArray(Zones, TEXT(\"|\"), false);\n\t\t\tfor (const FString& Z : Zones) if (Zone.ToString() == Z) bCovered = true;\n\t\t}",
              "\t\tif (ArmorRow && DurBefore > 0.f)\n\t\t{\n\t\t\tif (ArmorRow->cover_zones.IsEmpty())\n\t\t\t{\n\t\t\t\tbCovered = (ArmorRow->slot == TEXT(\"Helmet\")) ? (Zone == TEXT(\"Head\")) : (Zone == TEXT(\"Torso\"));\n\t\t\t}\n\t\t\telse\n\t\t\t{\n\t\t\t\tTArray<FString> Zones;\n\t\t\t\tArmorRow->cover_zones.ParseIntoArray(Zones, TEXT(\"|\"), false);\n\t\t\t\tfor (const FString& Z : Zones) { Z.TrimStartAndEnd(); if (Zone.ToString() == Z) bCovered = true; }\n\t\t\t}\n\t\t}")
io.open(p, "w", encoding="utf-8").write(s)

# 2. Test fixture cover_zones
t = io.open(src + r"\GreylineCoreTests.cpp", encoding="utf-8").read()
t = t.replace('ArmT4.armor_id = TEXT("TestT4"); ArmT4.armor_tier = 4; ArmT4.durability = 100; ArmT4.slot = TEXT("Vest");',
              'ArmT4.armor_id = TEXT("TestT4"); ArmT4.armor_tier = 4; ArmT4.durability = 100; ArmT4.slot = TEXT("Vest"); ArmT4.cover_zones = TEXT("Torso");')
io.open(src + r"\GreylineCoreTests.cpp", "w", encoding="utf-8").write(t)
print("patched GameLibrary + CoreTests")

# 3. Inspect weight/stack semantics
h = io.open(src + r"\GreylineTypes.h", encoding="utf-8").read()
for m in re.finditer(r"float TotalWeight\(\).*?}|TotalWeight\(\)|GetTotalWeight|SellValue", h):
    pass
idx = h.find("struct FInventoryItem")
print(h[idx:idx+1400])
p_cpp = io.open(src + r"\GreylineProfileSubsystem.cpp", encoding="utf-8").read()
i2 = p_cpp.find("SellItem")
print("=== SellItem snippet ===")
print(p_cpp[i2:i2+1100])
