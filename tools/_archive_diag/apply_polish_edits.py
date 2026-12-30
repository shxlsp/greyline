import re
from pathlib import Path

SRC = Path(r"C:\project\engine\greyline\Source\Greyline")

def edit_file(path, replacements):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    for old, new, expected in replacements:
        # 同时兼容 CRLF / LF 匹配
        old_crlf = old.replace("\n", "\r\n")
        cnt_crlf = text.count(old_crlf)
        cnt_lf = text.count(old)
        cnt = cnt_crlf if cnt_crlf else cnt_lf
        assert cnt == expected, f"{path.name}: expected {expected}, got {cnt} (crlf={cnt_crlf}, lf={cnt_lf}) for: {old[:80]!r}"
        old_use = old_crlf if cnt_crlf else old
        new_use = new.replace("\n", "\r\n") if cnt_crlf else new
        text = text.replace(old_use, new_use)
    out = text.encode("utf-8")
    if has_bom:
        out = b"\xef\xbb\xbf" + out
    path.write_bytes(out)
    print(f"OK {path.name}: {len(replacements)} edit rules applied")

# ---------- 1. Character.h ----------
edit_file(SRC / "GreylineCharacter.h", [
    (
        "\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tvoid ApplyRawDamageForTest(float Dmg);",
        "\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tvoid ApplyRawDamageForTest(float Dmg);\n"
        "\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tvoid DebugSetAdsForTest(bool bNewHold);\n"
        "\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tfloat DebugGetAdsAlpha() const;\n"
        "\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tint32 DebugGetAmmoInMag() const;",
        1
    )
])

# ---------- 2. Character.cpp ----------
edit_file(SRC / "GreylineCharacter.cpp", [
    (
        "\twhile (!Weapons.IsValidIndex(SlotIdx)) Weapons.Add(nullptr);\n"
        "\tAGreylineWeapon* W = Weapons[SlotIdx];\n"
        "\tif (W)\n"
        "\t{\n"
        "\t\tW->ReleaseTrigger();\n"
        "\t\tW->Destroy();\n"
        "\t\tWeapons[SlotIdx] = nullptr;\n"
        "\t}\n"
        "\tif (WeaponId.IsEmpty()) return;",
        "\twhile (!Weapons.IsValidIndex(SlotIdx)) Weapons.Add(nullptr);\n"
        "\tAGreylineWeapon* W = Weapons[SlotIdx];\n"
        "\tif (CurrentWeapon && (CurrentWeapon == W || WeaponId.IsEmpty())) CurrentWeapon = nullptr;\n"
        "\tif (W)\n"
        "\t{\n"
        "\t\tW->ReleaseTrigger();\n"
        "\t\tW->Destroy();\n"
        "\t}\n"
        "\tWeapons[SlotIdx] = nullptr;\n"
        "\tif (WeaponId.IsEmpty()) return;",
        1
    ),
    (
        "\tMainBag.Resize(P->GetMainBagW(), P->GetMainBagH());\n"
        "\tRigBag.Resize(4, 2);\n"
        "\tSafeBag.Resize(P->GetSafeBagW(), P->GetSafeBagH());\n"
        "\tSafeBag.Items.Reset();",
        "\tMainBag.Resize(P->GetMainBagW(), P->GetMainBagH());\n"
        "\tRigBag.Resize(4, 2);\n"
        "\tSafeBag.Resize(P->GetSafeBagW(), P->GetSafeBagH());\n"
        "\t// 每次重新配装必须清空主背包与胸挂旧物品，否则大厅初始化与潜入两次调用会重复塞两遍弹药药品\n"
        "\tMainBag.Items.Reset();\n"
        "\tRigBag.Items.Reset();\n"
        "\tSafeBag.Items.Reset();",
        1
    ),
    (
        "\tEquipWeaponSlot(Weapons[0] ? 0 : (Weapons[1] ? 1 : 2));\n}",
        "\tEquipWeaponSlot(0);\n}",
        1
    ),
    (
        "void AGreylineCharacter::CloseAllUI()\n{\n\tif (bInLobbyPreRaid) return;",
        "void AGreylineCharacter::CloseAllUI()\n{\n\tif (bInLobbyPreRaid || bDead || UiMode == 6) return;",
        1
    ),
    (
        "void AGreylineCharacter::EquipWeaponSlot(int32 SlotIndex)\n"
        "{\n"
        "\tif (!Weapons.IsValidIndex(SlotIndex) || !Weapons[SlotIndex]) return;\n"
        "\tActiveWeaponIdx = SlotIndex;\n"
        "\tfor (int32 i = 0; i < Weapons.Num(); ++i)\n"
        "\t{\n"
        "\t\tif (!Weapons[i]) continue;\n"
        "\t\tbool bActive = (i == SlotIndex);\n"
        "\t\tWeapons[i]->ReleaseTrigger();\n"
        "\t\tWeapons[i]->SetADS(false);\n"
        "\t\tWeapons[i]->SetActorHiddenInGame(!bActive);\n"
        "\t\tWeapons[i]->SetActorTickEnabled(bActive);\n"
        "\t}\n"
        "\tCurrentWeapon = Weapons[SlotIndex];\n"
        "}",
        "void AGreylineCharacter::EquipWeaponSlot(int32 SlotIndex)\n"
        "{\n"
        "\tint32 TargetIdx = (Weapons.IsValidIndex(SlotIndex) && Weapons[SlotIndex]) ? SlotIndex : -1;\n"
        "\tif (TargetIdx < 0)\n"
        "\t{\n"
        "\t\tfor (int32 i = 0; i < Weapons.Num(); ++i)\n"
        "\t\t{\n"
        "\t\t\tif (Weapons[i]) { TargetIdx = i; break; }\n"
        "\t\t}\n"
        "\t}\n"
        "\tif (TargetIdx < 0)\n"
        "\t{\n"
        "\t\tCurrentWeapon = nullptr;\n"
        "\t\tActiveWeaponIdx = -1;\n"
        "\t\treturn;\n"
        "\t}\n"
        "\tActiveWeaponIdx = TargetIdx;\n"
        "\tfor (int32 i = 0; i < Weapons.Num(); ++i)\n"
        "\t{\n"
        "\t\tif (!Weapons[i]) continue;\n"
        "\t\tbool bActive = (i == TargetIdx);\n"
        "\t\tWeapons[i]->ReleaseTrigger();\n"
        "\t\tWeapons[i]->SetADS(false);\n"
        "\t\tWeapons[i]->SetActorHiddenInGame(!bActive || bInLobbyPreRaid);\n"
        "\t\tWeapons[i]->SetActorTickEnabled(bActive);\n"
        "\t}\n"
        "\tCurrentWeapon = Weapons[TargetIdx];\n"
        "}",
        1
    ),
    (
        "void AGreylineCharacter::RecordTargetDamage(float Damage, bool bHead, bool bKilled, float KillTtk)",
        "void AGreylineCharacter::DebugSetAdsForTest(bool bNewHold)\n"
        "{\n"
        "\tbInputADSHold = bNewHold;\n"
        "}\n\n"
        "float AGreylineCharacter::DebugGetAdsAlpha() const\n"
        "{\n"
        "\treturn CurrentWeapon ? CurrentWeapon->ADSAlpha : -1.f;\n"
        "}\n\n"
        "int32 AGreylineCharacter::DebugGetAmmoInMag() const\n"
        "{\n"
        "\treturn CurrentWeapon ? CurrentWeapon->AmmoInMag : -1;\n"
        "}\n\n"
        "void AGreylineCharacter::RecordTargetDamage(float Damage, bool bHead, bool bKilled, float KillTtk)",
        1
    ),
    (
        "\tif (CurrentWeapon)\n"
        "\t{\n"
        "\t\tif (!bSandboxInfiniteAmmo) CurrentWeapon->ReserveAmmo = GetReserveAmmoCountForWeapon(CurrentWeapon);",
        "\tif (CurrentWeapon)\n"
        "\t{\n"
        "\t\tCurrentWeapon->SetActorHiddenInGame(bInLobbyPreRaid);\n"
        "\t\tif (!bSandboxInfiniteAmmo) CurrentWeapon->ReserveAmmo = GetReserveAmmoCountForWeapon(CurrentWeapon);",
        1
    )
])

# ---------- 3. GameMode.cpp ----------
edit_file(SRC / "GreylineGameMode.cpp", [
    (
        "\t\tif (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>()) Prof->bAutoDeployNextLevel = true;",
        "\t\tif (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())\n"
        "\t\t{\n"
        "\t\t\t// 阵亡后主副枪与手枪皆空时回特勤处整备，避免赤手空拳带一把不存在的幻影枪空投\n"
        "\t\t\tbool bHasAnyGun = !Prof->Primary1WeaponId.IsEmpty() || !Prof->PistolWeaponId.IsEmpty();\n"
        "\t\t\tProf->bAutoDeployNextLevel = bHasAnyGun;\n"
        "\t\t}",
        1
    )
])

# TotalKills on failure (2 occurrences with different indent)
gm_path = SRC / "GreylineGameMode.cpp"
txt = gm_path.read_text(encoding="utf-8-sig")
pat = re.compile(r"(\t+)Prof->SettleRaidFailure\(P, LastLostValue\);\r?\n\t+Prof->SaveProfile\(\);")
def repl_m(m):
    ind = m.group(1)
    nl = "\r\n" if "\r\n" in m.group(0) else "\n"
    return f"{ind}Prof->SettleRaidFailure(P, LastLostValue);{nl}{ind}Prof->TotalKills += LastExtractKills;{nl}{ind}Prof->SaveProfile();"
txt2, n = pat.subn(repl_m, txt)
assert n == 2, f"TotalKills subn count {n} != 2"
gm_path.write_bytes(txt2.encode("utf-8"))
print("OK GameMode.cpp TotalKills failure paths = 2")

# ---------- 4. HUD.cpp ----------
edit_file(SRC / "GreylineHUD.cpp", [
    (
        "\t\tif (It.Stack > 1) Text(FString::Printf(TEXT(\"%d\"), It.Stack), IX + IW - 6.f - TextWidthApprox(FString::FromInt(It.Stack), 13), IY + IH - 19.f, 13, C_WHITE);\n"
        "\t\t// 物品短名（最多 6 个汉字）\n"
        "\t\tFString Short = It.Name;\n"
        "\t\tif (Short.Len() > 6) Short = Short.Left(6);\n"
        "\t\tif (IH >= 34.f && IW >= 38.f) Text(Short, IX + IW * 0.5f, IY + IH * 0.5f - 9.f, 12, C_WHITE, true);",
        "\t\t// 物品短名按格宽自适应字数，绝不溢出压到相邻格\n"
        "\t\tint32 MaxChars = FMath::Clamp((int32)((IW - 6.f) / 12.f), 1, 5);\n"
        "\t\tFString Short = It.Name.Left(MaxChars);\n"
        "\t\tif (IW >= 26.f)\n"
        "\t\t{\n"
        "\t\t\tfloat NameY = (It.Stack > 1 && IH >= 40.f) ? (IY + IH * 0.5f - 15.f) : (IY + IH * 0.5f - 8.f);\n"
        "\t\t\tText(Short, IX + IW * 0.5f, NameY, 11, C_WHITE, true);\n"
        "\t\t}\n"
        "\t\tif (It.Stack > 1)\n"
        "\t\t{\n"
        "\t\t\tFString St = FString::Printf(TEXT(\"%d\"), It.Stack);\n"
        "\t\t\tText(St, IX + IW - 3.f - TextWidthApprox(St, 10), IY + IH - 16.f, 10, C_MUTED);\n"
        "\t\t}",
        1
    ),
    (
        "\tText((HDeg < 100 ? (HDeg < 10 ? TEXT(\"00\") : TEXT(\"0\")) : TEXT(\"\")) + FString::FromInt(HDeg), X + 34.f, Y + 11.f, 13, C_ACCENT, true);",
        "\tRect(X + 10.f, Y + 8.f, 48.f, 24.f, FLinearColor(0.06f, 0.09f, 0.13f, 0.95f));\n"
        "\tBorder(X + 10.f, Y + 8.f, 48.f, 24.f, FLinearColor(0.32f, 0.38f, 0.46f, 0.9f), 1.f);\n"
        "\tText(FString::FromInt(HDeg), X + 34.f, Y + 12.f, 13, C_ACCENT, true);",
        1
    ),
    (
        "\tRect(22.f, 22.f, 310.f, 94.f, C_PANEL);\n\tRect(22.f, 22.f, 4.f, 94.f, C_ACCENT);",
        "\tRect(22.f, 22.f, 310.f, 110.f, C_PANEL);\n\tRect(22.f, 22.f, 4.f, 110.f, C_ACCENT);",
        1
    ),
    (
        "\t\tText(TimeStr, 38.f, 50.f, 34, TC);\n"
        "\t\tText(FString::Printf(TEXT(\"本局击杀 %d  |  背包估值 %s\"), P->TotalKills, *GreylineData::FormatMoney(P->GetCarriedLootValue())), 38.f, 90.f, 14, C_WHITE);",
        "\t\tText(TimeStr, 38.f, 52.f, 30, TC);\n"
        "\t\tText(FString::Printf(TEXT(\"本局击杀 %d  |  背包估值 %s\"), P->TotalKills, *GreylineData::FormatMoney(P->GetCarriedLootValue())), 38.f, 94.f, 14, C_WHITE);",
        1
    ),
    ("\tfloat FeedY = 128.f;", "\tfloat FeedY = 142.f;", 1),
    (
        "\t\tFString WName = GetWeaponDisplayName(Wep->WeaponId);\n"
        "\t\tText(WName, WX + 18.f, WY + 12.f, 19, C_WHITE);\n"
        "\t\tint32 Res = Wep->GetDisplayReserveAmmo();\n"
        "\t\tFString MagStr = FString::FromInt(Wep->AmmoInMag);\n"
        "\t\tFString ResStr = P->bSandboxInfiniteAmmo ? TEXT(\"∞\") : FString::FromInt(Res);\n"
        "\t\tFLinearColor MagCol = (Wep->AmmoInMag == 0) ? C_RED : C_ACCENT;\n"
        "\t\tText(MagStr, WX + WW - 180.f - TextWidthApprox(MagStr, 40), WY + 38.f, 40, MagCol);\n"
        "\t\tText(FString::Printf(TEXT(\"/ %s\"), *ResStr), WX + WW - 168.f, WY + 54.f, 20, C_WHITE);\n"
        "\t\tText(FString::Printf(TEXT(\"%s  |  T%d 穿甲弹  |  %s\"), *Wep->Row.caliber, Wep->Ammo.pen_tier, Wep->FireMode == EGreylineFireMode::Auto ? TEXT(\"全自动\") : TEXT(\"单发\")), WX + 18.f, WY + 40.f, 14, C_CYAN);\n"
        "\t\tText(FString::Printf(TEXT(\"手感预设：%s [F1]  |  模式切换 [B]\"), *Wep->GetActivePreset().Label), WX + 18.f, WY + 64.f, 12, C_MUTED);",
        "\t\tFString WName = GetWeaponDisplayName(Wep->WeaponId);\n"
        "\t\tText(WName, WX + 18.f, WY + 12.f, 19, C_WHITE);\n"
        "\t\tint32 Res = Wep->GetDisplayReserveAmmo();\n"
        "\t\tFString MagStr = FString::FromInt(Wep->AmmoInMag);\n"
        "\t\tFString ResStr = P->bSandboxInfiniteAmmo ? TEXT(\"∞\") : FString::FromInt(Res);\n"
        "\t\tFLinearColor MagCol = (Wep->AmmoInMag == 0) ? C_RED : C_ACCENT;\n"
        "\t\t// 弹匣大字右上角右对齐、备弹下一行右上角右对齐，左侧放口径与手感预设，互不重叠\n"
        "\t\tText(MagStr, WX + WW - 20.f - TextWidthApprox(MagStr, 32), WY + 10.f, 32, MagCol);\n"
        "\t\tFString CalStr = Wep->Ammo.pen_tier > 0 ? FString::Printf(TEXT(\"%s | T%d 弹 | %s\"), *Wep->Row.caliber, Wep->Ammo.pen_tier, Wep->FireMode == EGreylineFireMode::Auto ? TEXT(\"全自动\") : TEXT(\"单发\")) : FString::Printf(TEXT(\"%s | %s\"), *Wep->Row.caliber, Wep->FireMode == EGreylineFireMode::Auto ? TEXT(\"全自动\") : TEXT(\"单发\"));\n"
        "\t\tText(CalStr, WX + 18.f, WY + 48.f, 14, C_CYAN);\n"
        "\t\tFString ResLine = FString::Printf(TEXT(\"备弹 / %s\"), *ResStr);\n"
        "\t\tText(ResLine, WX + WW - 20.f - TextWidthApprox(ResLine, 13), WY + 50.f, 13, C_WHITE);\n"
        "\t\tText(FString::Printf(TEXT(\"手感预设：%s [F1] | 切模式 [B]\"), *Wep->GetActivePreset().Label), WX + 18.f, WY + 76.f, 12, C_MUTED);",
        1
    ),
    (
        "\t\tText(TEXT(\"特勤仓库（点击物品格子查看详情 / 装备 / 出售）\"), 40.f, 180.f, 20, C_ACCENT);\n"
        "\t\tText(FString::Printf(TEXT(\"仓库容量 %d × %d 格 · 占用物品 %d 组\"), Prof->StashBag.GridW, Prof->StashBag.GridH, Prof->StashBag.Items.Num()), 40.f, 210.f, 13, C_MUTED);\n"
        "\n"
        "\t\tDrawBagGrid(Prof->StashBag, 48.f, 238.f, 31.f, SelectedStashUid, TEXT(\"sel_stash\"), false);",
        "\t\tText(TEXT(\"特勤仓库（点击物品格子查看详情 / 装备 / 出售）\"), 40.f, 176.f, 20, C_ACCENT);\n"
        "\t\tText(FString::Printf(TEXT(\"仓库容量 %d × %d 格 · 占用物品 %d 组\"), Prof->StashBag.GridW, Prof->StashBag.GridH, Prof->StashBag.Items.Num()), 40.f, 210.f, 13, C_MUTED);\n"
        "\n"
        "\t\tDrawBagGrid(Prof->StashBag, 48.f, 242.f, 31.f, SelectedStashUid, TEXT(\"sel_stash\"), false);",
        1
    ),
    (
        "\tfloat SY = 390.f;\n"
        "\tText(TEXT(\"你的随身安全箱（跨局保留，阵亡不掉）\"), PX, SY, 18, C_ACCENT);\n"
        "\tDrawBagGrid(Prof->SafeBag, PX + 8.f, SY + 34.f, 34.f, TEXT(\"\"), TEXT(\"\"), true);",
        "\tfloat SY = 404.f;\n"
        "\tRect(PX - 8.f, SY - 8.f, 960.f, 204.f, FLinearColor(0.04f, 0.06f, 0.09f, 0.90f));\n"
        "\tBorder(PX - 8.f, SY - 8.f, 960.f, 204.f, FLinearColor(0.30f, 0.36f, 0.44f, 0.9f), 1.2f);\n"
        "\tText(TEXT(\"你的随身安全箱（跨局保留，阵亡不掉）\"), PX, SY, 18, C_ACCENT);\n"
        "\tDrawBagGrid(Prof->SafeBag, PX + 8.f, SY + 34.f, 34.f, TEXT(\"\"), TEXT(\"\"), true);",
        1
    ),
    (
        "\tfloat LX = PX + 96.f;\n"
        "\tconst TCHAR* RNames[4] = { TEXT(\"普通\"), TEXT(\"精良\"), TEXT(\"稀有\"), TEXT(\"史诗\") };\n"
        "\tconst TCHAR* RIds[4] = { TEXT(\"Common\"), TEXT(\"Uncommon\"), TEXT(\"Rare\"), TEXT(\"Epic\") };\n"
        "\tfor (int i = 0; i < 4; ++i)\n"
        "\t{\n"
        "\t\tRect(LX, SY + 212.f, 18.f, 18.f, GreylineData::RarityColor(RIds[i]));\n"
        "\t\tText(RNames[i], LX + 24.f, SY + 210.f, 14, C_WHITE);\n"
        "\t\tLX += 110.f;\n"
        "\t}",
        "\tfloat LX = PX + 104.f;\n"
        "\tconst TCHAR* RNames[4] = { TEXT(\"普通\"), TEXT(\"精良\"), TEXT(\"稀有\"), TEXT(\"史诗\") };\n"
        "\tconst TCHAR* RIds[4] = { TEXT(\"Common\"), TEXT(\"Uncommon\"), TEXT(\"Rare\"), TEXT(\"Epic\") };\n"
        "\tfor (int i = 0; i < 4; ++i)\n"
        "\t{\n"
        "\t\tRect(LX, SY + 212.f, 16.f, 16.f, GreylineData::RarityColor(RIds[i]));\n"
        "\t\tText(RNames[i], LX + 22.f, SY + 210.f, 14, C_WHITE);\n"
        "\t\tLX += 116.f;\n"
        "\t}",
        1
    ),
    (
        'FString Desc1 = (O.operator_id == TEXT("OP_ASSAULT")) ? TEXT("6秒动力突进：移速+28%、换弹加速30%、视野拓宽")\n'
        '\t\t\t: ((O.operator_id == TEXT("OP_MEDIC")) ? TEXT("急救激素：立即回血35、止血，并持续回血4秒")\n'
        '\t\t\t\t: TEXT("侦察脉冲：标记140米内敌人位置到雷达与屏幕"));',
        'FString Desc1 = (O.operator_id == TEXT("OP_ASSAULT")) ? TEXT("6秒突进：移速+28%、换弹加速")\n'
        '\t\t\t: ((O.operator_id == TEXT("OP_MEDIC")) ? TEXT("立即回血35并止血，持续回血")\n'
        '\t\t\t\t: TEXT("标记140米内敌人到雷达屏幕"));',
        1
    ),
    (
        'FString Desc2 = (O.operator_id == TEXT("OP_ASSAULT")) ? TEXT("投掷烟雾弹：18秒烟幕遮挡AI视线，掩护舔包撤离")\n'
        '\t\t\t: ((O.operator_id == TEXT("OP_MEDIC")) ? TEXT("烟幕墙：横排三团大范围烟幕封锁街区枪线")\n'
        '\t\t\t\t: TEXT("震撼闪弹：闪光致盲并眩晕敌人6.5秒，硬直突破"));',
        'FString Desc2 = (O.operator_id == TEXT("OP_ASSAULT")) ? TEXT("烟雾弹：18秒烟幕遮挡AI视线")\n'
        '\t\t\t: ((O.operator_id == TEXT("OP_MEDIC")) ? TEXT("三团烟幕墙封锁街区枪线")\n'
        '\t\t\t\t: TEXT("闪弹致盲眩晕敌人6.5秒"));',
        1
    ),
    ("Q/E 探头peek、F4 在靶场", "Q/E 探头窥视、F4 在靶场", 1),
    ("护甲等級", "护甲等级", 1),
    ('TEXT("Q / E：左右探头 peek")', 'TEXT("Q / E：左右探头窥视")', 1),
])
print("ALL CPP EDITS DONE")
