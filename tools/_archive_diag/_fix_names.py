import glob, os
root = r"C:\project\engine\greyline\Source\Greyline"
for p in glob.glob(os.path.join(root, "*.h")) + glob.glob(os.path.join(root, "*.cpp")):
    with open(p, "r", encoding="utf-8") as f:
        s = f.read()
    orig = s
    s = s.replace("AGreylineProfileSubsystem", "UGreylineProfileSubsystem")
    s = s.replace("AActor* Instigator", "AActor* InInstigator")
    if p.endswith("GreylineEnemyAI.cpp"):
        s = s.replace("if (Health <= 0.f) Die(Instigator);", "if (Health <= 0.f) Die(InInstigator);")
    if s != orig:
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        print("updated", os.path.basename(p))
