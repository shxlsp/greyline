import os, io

root = r"C:\project\engine\greyline\Source\Greyline"

def edit(fn, pairs):
    p = os.path.join(root, fn)
    with io.open(p, "r", encoding="utf-8") as f: s = f.read()
    for old, new in pairs:
        if old not in s:
            print("WARN not found in", fn, ":", old[:80])
        s = s.replace(old, new)
    with io.open(p, "w", encoding="utf-8") as f: f.write(s)
    print("edited", fn)

# 1. Character.h/cpp GetSearchProgress01 move out of header (incomplete type)
edit("GreylineCharacter.h", [
    ("float GetSearchProgress01() const { return SearchingContainer ? FMath::Clamp(SearchTimer / FMath::Max(0.1f, SearchingContainer->SearchTimeSec), 0.f, 1.f) : -1.f; }",
     "float GetSearchProgress01() const;")
])
edit("GreylineCharacter.cpp", [
    ("void AGreylineCharacter::GetAimViewPoint(FVector& OutLoc, FVector& OutDir) const",
     "float AGreylineCharacter::GetSearchProgress01() const { return SearchingContainer ? FMath::Clamp(SearchTimer / FMath::Max(0.1f, SearchingContainer->SearchTimeSec), 0.f, 1.f) : -1.f; }\n\nvoid AGreylineCharacter::GetAimViewPoint(FVector& OutLoc, FVector& OutDir) const")
])

# 2. Weapon.h ExecuteSingleShot public
edit("GreylineWeapon.h", [
    ("\tvoid PullTrigger();", "\tvoid PullTrigger();\n\tvoid ExecuteSingleShot(AGreylineCharacter* OwnerChar);"),
    ("\tvoid BuildWeaponGeometry();\n\tvoid ExecuteSingleShot(AGreylineCharacter* OwnerChar);\nprivate:", "\tvoid BuildWeaponGeometry();\nprivate:")
])

# 3. FInputModeGameAndUI SetShowMouseCursor not in 5.9 -> use bShowMouseCursor
edit("GreylinePlayerController.cpp", [
    ("\t\tFInputModeGameAndUI M;\n\t\tM.SetShowMouseCursor(true);\n\t\t// 不把焦点交给空 UMG Widget，保持纯 Canvas 键盘监听畅通\n\t\tSetInputMode(M);",
     "\t\tFInputModeGameAndUI M;\n\t\tSetInputMode(M);")
])
edit("GreylineGameMode.cpp", [
    ("#include \"GreylineCharacter.h\"", "#include \"GreylineCharacter.h\"\n#include \"GreylineWeapon.h\""),
    ("\t\tFInputModeGameAndUI M;\n\t\tM.SetShowMouseCursor(true);\n\t\tPC->SetInputMode(M);",
     "\t\tFInputModeGameAndUI M;\n\t\tPC->SetInputMode(M);")
])

# 4. ProfileSubsystem TSharedPtr -> TSharedRef
edit("GreylineProfileSubsystem.cpp", [
    ("WriteItemsArray(Root, TEXT(\"stash\"), StashBag);", "WriteItemsArray(Root.ToSharedRef(), TEXT(\"stash\"), StashBag);"),
    ("WriteItemsArray(Root, TEXT(\"safe\"), SafeBag);", "WriteItemsArray(Root.ToSharedRef(), TEXT(\"safe\"), SafeBag);"),
    ("ReadItemsArray(Root, TEXT(\"stash\"), StashBag);", "ReadItemsArray(Root.ToSharedRef(), TEXT(\"stash\"), StashBag);"),
    ("ReadItemsArray(Root, TEXT(\"safe\"), SafeBag);", "ReadItemsArray(Root.ToSharedRef(), TEXT(\"safe\"), SafeBag);"),
])

# 5. CJK Font FTypefaceEntry
edit("GreylineGameLibrary.cpp", [
    ("CF.DefaultTypeface.Fonts.Add(FFontData(Face));",
     "FTypefaceEntry Entry(TEXT(\"Default\")); Entry.Font = FFontData(Face); CF.DefaultTypeface.Fonts.Add(Entry);")
])

# 6. EnemyAI forward decl, includes, shadowing, unused param names
edit("GreylineEnemyAI.h", [
    ("class UStaticMeshComponent;", "class UStaticMeshComponent;\nclass UPointLightComponent;"),
    ("FGreylineHitOutcome ReceivePlayerBullet(const FGreylineAmmoRow& Ammo, const FName& Zone, float DistCm, float OptRangeCm, AGreylineCharacter* Player);",
     "FGreylineHitOutcome ReceivePlayerBullet(const FGreylineAmmoRow& Ammo, const FName& Zone, float DistCm, float InOptRangeCm, AGreylineCharacter* Player);")
])
edit("GreylineEnemyAI.cpp", [
    ("#include \"GreylineCharacter.h\"", "#include \"GreylineCharacter.h\"\n#include \"GreylineWeapon.h\""),
    ("float P = BaseAccuracy * FMath::Clamp(1.1f - DistCm / 11500.f, 0.14f, 1.0f);\n\tif (P->bIsSliding || PlayerSpeed > 520.f) P *= 0.55f;\n\tif (AGreylineSmokeVolume::IsSegmentBlocked(GetWorld(), Muzzle, TargetPt)) P *= 0.1f;\n\n\tbool bHitRoll = FMath::FRand() < P;",
     "float HitProb = BaseAccuracy * FMath::Clamp(1.1f - DistCm / 11500.f, 0.14f, 1.0f);\n\tif (P->bIsSliding || PlayerSpeed > 520.f) HitProb *= 0.55f;\n\tif (AGreylineSmokeVolume::IsSegmentBlocked(GetWorld(), Muzzle, TargetPt)) HitProb *= 0.1f;\n\n\tbool bHitRoll = FMath::FRand() < HitProb;"),
    ("FGreylineHitOutcome AGreylineEnemyAI::ReceivePlayerBullet(const FGreylineAmmoRow& InAmmo, const FName& Zone, float DistCm, float OptRangeCm, AGreylineCharacter* Player)",
     "FGreylineHitOutcome AGreylineEnemyAI::ReceivePlayerBullet(const FGreylineAmmoRow& InAmmo, const FName& Zone, float DistCm, float InOptRangeCm, AGreylineCharacter* Player)"),
    ("GreylineData::ComputeBulletDamage(InAmmo, UseArmor, DurPtr ? *DurPtr : 0.f, Zone, DistCm, OptRangeCm, bPen, DurLoss)",
     "GreylineData::ComputeBulletDamage(InAmmo, UseArmor, DurPtr ? *DurPtr : 0.f, Zone, DistCm, InOptRangeCm, bPen, DurLoss)")
])

# 7. WorldActors fixes: ActivateSwitch bool, TSet RemoveAll iterator, Reflect->FMath::GetReflectionVector
edit("GreylineWorldActors.cpp", [
    ("void AGreylineSwitch::ActivateSwitch(AActor* ByActor)\n{\n\t(void)ByActor;\n\tif (bActivated) return;",
     "bool AGreylineSwitch::ActivateSwitch(AActor* ByActor)\n{\n\t(void)ByActor;\n\tif (bActivated) return false;"),
    ("\tUE_LOG(LogTemp, Display, TEXT(\"Greyline Switch activated (%s), opened extracts=%d\"), *ExtractId, Opened);\n}",
     "\tUE_LOG(LogTemp, Display, TEXT(\"Greyline Switch activated (%s), opened extracts=%d\"), *ExtractId, Opened);\n\treturn true;\n}"),
    ("\tActiveSet.RemoveAll([](const TWeakObjectPtr<AGreylineSmokeVolume>& P) { return !P.IsValid(); });",
     "\tfor (auto ItSet = ActiveSet.CreateIterator(); ItSet; ++ItSet) { if (!ItSet->IsValid()) ItSet.RemoveCurrent(); }"),
    ("Velocity = FVector::Reflect(Velocity, Normal) * 0.38f;", "Velocity = FMath::GetReflectionVector(Velocity, Normal) * 0.38f;"),
])

# 8. HUD MainBag on profile
edit("GreylineHUD.cpp", [
    ("Prof->MainBag.GridW, Prof->MainBag.GridH", "Prof->GetMainBagW(), Prof->GetMainBagH()")
])
