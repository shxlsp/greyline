import os, re, sys, time, subprocess
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

ROOT = r"C:\project\engine\greyline"
SRC = os.path.join(ROOT, "Source", "Greyline")

def patch_file(path, pairs):
    with open(path, "r", encoding="utf-8") as f:
        s = f.read()
    for old, new in pairs:
        cnt = s.count(old)
        assert cnt == 1, f"{path} 匹配数 {cnt} 非 1: {old[:80]}"
        s = s.replace(old, new, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"PATCHED {os.path.basename(path)} ({len(pairs)} 处)", flush=True)

# 1. Header 加 DebugInvokeAction 声明
patch_file(os.path.join(SRC, "GreylineCharacter.h"), [
    ("\tint32 DebugGetAmmoInMag() const;\n",
     "\tint32 DebugGetAmmoInMag() const;\n\tUFUNCTION(BlueprintCallable, Category=\"Greyline\")\n\tvoid DebugInvokeAction(const FString& ActionName);\n")
])

# 2. cpp 修改 ApplyRawDamageForTest 并追加 DebugInvokeAction 实现（直接调用键位绑定的真实处理函数）
h_cpp = os.path.join(SRC, "GreylineCharacter.cpp")
with open(h_cpp, "r", encoding="utf-8") as f:
    s = f.read()

old_raw = """void AGreylineCharacter::ApplyRawDamageForTest(float Dmg)
{
\tbSandboxInfiniteAmmo = false;"""
new_raw = """void AGreylineCharacter::ApplyRawDamageForTest(float Dmg)
{
\tbSandboxInfiniteAmmo = false;
\tDamageFlashTimer = 0.38f;"""
assert s.count(old_raw) == 1
s = s.replace(old_raw, new_raw, 1)

m = re.search(r"int32 AGreylineCharacter::DebugGetAmmoInMag\(\) const\s*\{[^}]+\}\s*", s)
assert m is not None, "DebugGetAmmoInMag impl not found"
impl = """int32 AGreylineCharacter::DebugGetAmmoInMag() const
{
\treturn CurrentWeapon ? CurrentWeapon->GetAmmoInMag() : -1;
}

// 供自动化验收调用与真实键位完全相同的处理函数
void AGreylineCharacter::DebugInvokeAction(const FString& ActionName)
{
\tif (ActionName == TEXT("sprint_start")) OnSprintStarted();
\telse if (ActionName == TEXT("sprint_stop")) OnSprintStopped();
\telse if (ActionName == TEXT("slide")) OnCrouchOrSlide();
\telse if (ActionName == TEXT("jump")) OnJumpStarted();
\telse if (ActionName == TEXT("jump_stop")) OnJumpStopped();
\telse if (ActionName == TEXT("reload")) OnReload();
\telse if (ActionName == TEXT("fire_mode")) OnFireMode();
\telse if (ActionName == TEXT("fire_start")) OnFireStarted();
\telse if (ActionName == TEXT("fire_stop")) OnFireStopped();
\telse if (ActionName == TEXT("lean_l_start")) OnLeanLeftStart();
\telse if (ActionName == TEXT("lean_l_stop")) OnLeanLeftStop();
\telse if (ActionName == TEXT("lean_r_start")) OnLeanRightStart();
\telse if (ActionName == TEXT("lean_r_stop")) OnLeanRightStop();
\telse if (ActionName == TEXT("cycle_gun")) OnCycleSandboxGun();
\telse if (ActionName == TEXT("damage_arc"))
\t{
\t\tDamageFlashTimer = 6.0f;
\t\tfloat BaseYaw = GetController() ? GetController()->GetControlRotation().Yaw : GetActorRotation().Yaw;
\t\tLastDamageDirYaw = BaseYaw + 12.f;
\t\tHealth = FMath::Max(15.f, Health - 18.f);
\t}
}
"""
s = s[:m.start()] + impl + s[m.end():]
with open(h_cpp, "w", encoding="utf-8") as f:
    f.write(s)
print("PATCHED GreylineCharacter.cpp (3 处)", flush=True)

# 3. HUD 收尾
old_cell = """\t\t// 物品短名按格宽自适应字数，绝不溢出压到相邻格
\t\tint32 MaxChars = FMath::Clamp((int32)((IW - 6.f) / 12.f), 1, 5);
\t\tFString Short = It.Name.Left(MaxChars);
\t\tif (IW >= 26.f)
\t\t{
\t\t\tfloat NameY = (It.Stack > 1 && IH >= 40.f) ? (IY + IH * 0.5f - 15.f) : (IY + IH * 0.5f - 8.f);
\t\t\tText(Short, IX + IW * 0.5f, NameY, 11, C_WHITE, true);
\t\t}
\t\tif (It.Stack > 1)
\t\t{
\t\t\tFString St = FString::Printf(TEXT("%d"), It.Stack);
\t\t\tText(St, IX + IW - 3.f - TextWidthApprox(St, 10), IY + IH - 16.f, 10, C_MUTED);
\t\t}"""
new_cell = """\t\t// 物品短名与数量分行分字号，小格也绝不重叠溢出
\t\tif (It.Stack > 1)
\t\t{
\t\t\tif (IH < 40.f)
\t\t\t{
\t\t\t\tFString Tag3 = It.Name.Left(FMath::Min(3, It.Name.Len()));
\t\t\t\tText(Tag3, IX + IW * 0.5f, IY + 4.f, 9, C_MUTED, true);
\t\t\t\tText(FString::Printf(TEXT("%d"), It.Stack), IX + IW * 0.5f, IY + IH - 15.5f, 11, C_WHITE, true);
\t\t\t}
\t\t\telse
\t\t\t{
\t\t\t\tint32 MC = FMath::Clamp((int32)((IW - 6.f) / 11.f), 1, 6);
\t\t\t\tText(It.Name.Left(MC), IX + IW * 0.5f, IY + IH * 0.5f - 12.f, 11, C_WHITE, true);
\t\t\t\tText(FString::Printf(TEXT("%d"), It.Stack), IX + IW * 0.5f, IY + IH - 17.f, 11, C_CYAN, true);
\t\t\t}
\t\t}
\t\telse if (IW >= 24.f)
\t\t{
\t\t\tint32 MC = FMath::Clamp((int32)((IW - 5.f) / 11.f), 1, 6);
\t\t\tText(It.Name.Left(MC), IX + IW * 0.5f, IY + IH * 0.5f - 7.f, 11, C_WHITE, true);
\t\t}"""
old_hud_helm = """\tText(FString::Printf(TEXT("%d级头盔 %s  |  负重 %s kg"), P->GetHelmetTier(), P->GetHelmetTier() > 0 ? *FString::SanitizeFloat(P->GetHelmetDur(), 0) : TEXT("-"), *FString::SanitizeFloat(P->GetCarriedWeightKg(), 1)), HX + 16.f, HY + 128.f, 13, C_MUTED);"""
new_hud_helm = """\tText(FString::Printf(TEXT("%d级头盔 %s  |  负重 %.1f kg"), P->GetHelmetTier(), P->GetHelmetTier() > 0 ? *FString::Printf(TEXT("%.0f"), P->GetHelmetDur()) : TEXT("-"), P->GetCarriedWeightKg()), HX + 16.f, HY + 128.f, 13, C_MUTED);"""
old_bag_hdr = """\tText(FString::Printf(TEXT("生命 %d / 100   甲等级 %d级(%s)   头盔 %d级(%s)   负重 %s kg   背包估值 %s"),
\t\t(int32)P->Health, P->GetVestTier(), *FString::SanitizeFloat(P->GetArmorDur(), 0), P->GetHelmetTier(), *FString::SanitizeFloat(P->GetHelmetDur(), 0),
\t\t*FString::SanitizeFloat(P->GetCarriedWeightKg(), 1), *GreylineData::FormatMoney(P->GetCarriedLootValue())), 86.f, 120.f, 15, C_MUTED);"""
new_bag_hdr = """\tText(FString::Printf(TEXT("生命 %d / 100   甲等级 %d级(%.0f)   头盔 %d级(%.0f)   负重 %.1f kg   背包估值 %s"),
\t\t(int32)P->Health, P->GetVestTier(), P->GetArmorDur(), P->GetHelmetTier(), P->GetHelmetDur(),
\t\tP->GetCarriedWeightKg(), *GreylineData::FormatMoney(P->GetCarriedLootValue())), 86.f, 120.f, 15, C_MUTED);"""

patch_file(os.path.join(SRC, "GreylineHUD.cpp"), [
    (old_cell, new_cell),
    (old_hud_helm, new_hud_helm),
    (old_bag_hdr, new_bag_hdr),
    ('Text(TEXT("主背包（搜刮所得放这里，撤离成功才会变成仓库资产）"), 86.f, 300.f, 16, C_ACCENT);',
     'Text(TEXT("主背包（搜刮所得，活着撤离进仓库）"), 86.f, 300.f, 15, C_ACCENT);'),
    ('Text(LineStr.Mid(0, 74), 786.f, 648.f + i * 50.f, 13, C_WHITE);\n\t\tif (LineStr.Len() > 74) Text(LineStr.Mid(74, 70), 800.f, 648.f + i * 50.f + 20.f, 12, C_MUTED);',
     'Text(LineStr.Mid(0, 58), 786.f, 648.f + i * 50.f, 12, C_WHITE);\n\t\tif (LineStr.Len() > 58) Text(LineStr.Mid(58, 64), 796.f, 648.f + i * 50.f + 20.f, 12, C_MUTED);'),
    ('Text(FString::Printf(TEXT("手感预设：%s [F1] | 切模式 [B]"), *Wep->GetActivePreset().Label), WX + 18.f, WY + 76.f, 12, C_MUTED);',
     'Text(FString::Printf(TEXT("手感预设：%s [F1] | 切模式 [B]"), *Wep->GetActivePreset().Label), WX + 18.f, WY + 69.f, 11, C_MUTED);'),
    ('float LY = 146.f;\n\tText(TEXT("撤离点实时状态"), 1140.f, 126.f, 20, C_GREEN);',
     'float LY = 174.f;\n\tText(TEXT("撤离点实时状态"), 1140.f, 126.f, 20, C_GREEN);'),
    ('\tText(TEXT("你在这里"), PM.X, PM.Y - 26.f, 13, C_ACCENT, true);',
     '\tfloat LblY = FMath::Clamp(PM.Y - 28.f, 158.f, 950.f);\n\tRect(PM.X - 34.f, LblY - 2.f, 68.f, 19.f, FLinearColor(0.04f, 0.06f, 0.09f, 0.85f));\n\tText(TEXT("你在这里"), PM.X, LblY, 12, C_ACCENT, true);'),
])

# 4. 推送距离出生点过近的 AI 并保存关卡（确认非 PIE）
q.run_py("""
import unreal, math
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
cur = lvl.get_current_level()
print("CURRENT LEVEL:", cur.get_name() if cur else None)
spawns = [(-14800,-12200),(14800,-12200),(-14800,12200),(14800,12200)]
moved = []
for a in eas.get_all_level_actors():
    if not isinstance(a, unreal.GreylineEnemyAI):
        continue
    loc = a.get_actor_location()
    for sx, sy in spawns:
        d = math.hypot(loc.x - sx, loc.y - sy)
        if d < 10000.0:
            # 沿远离该出生点方向推到 118m，并夹在地图 ±13800 内部
            ang = math.atan2(loc.y - sy, loc.x - sx)
            nx = sx + math.cos(ang) * 11800.0
            ny = sy + math.sin(ang) * 11800.0
            nx = max(-13200.0, min(13200.0, nx))
            ny = max(-12500.0, min(12500.0, ny))
            nl = unreal.Vector(nx, ny, loc.z)
            a.set_actor_location(nl, False, True)
            moved.append((a.get_name(), (round(loc.x), round(loc.y)), (round(nx), round(ny)), round(d/100,1)))
            loc = nl
# 复核最近距离
res = []
for sx, sy in spawns:
    md = min(math.hypot(a.get_actor_location().x - sx, a.get_actor_location().y - sy) for a in eas.get_all_level_actors() if isinstance(a, unreal.GreylineEnemyAI))
    res.append((sx, sy, round(md/100, 1)))
saved = False
for a in eas.get_all_level_actors():
    pass
unreal.EditorLevelLibrary.save_current_level() if hasattr(unreal.EditorLevelLibrary, 'save_current_level') else lvl.save_current_level()
saved = True
{"moved": moved, "min_spawn_ai_m_after": res, "saved": saved}
""")
print("AI spawn reposition done", flush=True)
