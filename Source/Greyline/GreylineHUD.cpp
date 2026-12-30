#include "GreylineHUD.h"
#include "GreylineCharacter.h"
#include "GreylineWeapon.h"
#include "GreylineGameMode.h"
#include "GreylineProfileSubsystem.h"
#include "GreylineGameLibrary.h"
#include "GreylineWorldActors.h"
#include "GreylineEnemyAI.h"
#include "GreylineActivities.h"
#include "GreylineGunsmith.h"
#include "UI/GreylineUiSubsystem.h"
#include "UI/GreylineUiViewModel.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Fonts/SlateFontInfo.h"
#include "CanvasItem.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonReader.h"

static FLinearColor C_BG(0.055f, 0.075f, 0.105f, 0.90f);
static FLinearColor C_PANEL(0.011f, 0.017f, 0.026f, 1.0f);
static FLinearColor C_PANEL_LIGHT(0.022f, 0.032f, 0.046f, 1.0f);
static FLinearColor C_ACCENT(0.98f, 0.44f, 0.20f, 1.f); // APEX 竞技橙红
static FLinearColor C_APEX_DARK(0.013f, 0.021f, 0.033f, 0.98f);
static FLinearColor C_WHITE(0.93f, 0.95f, 0.98f, 1.f);
static FLinearColor C_MUTED(0.62f, 0.68f, 0.74f, 1.f);
static FLinearColor C_GREEN(0.24f, 0.86f, 0.48f, 1.f);
static FLinearColor C_RED(0.95f, 0.27f, 0.24f, 1.f);
static FLinearColor C_CYAN(0.30f, 0.78f, 0.92f, 1.f);
static FLinearColor C_ORANGE(0.95f, 0.55f, 0.18f, 1.f);
static FLinearColor C_PURPLE(0.62f, 0.42f, 0.95f, 1.f);

AGreylineHUD::AGreylineHUD()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AGreylineHUD::TestClickButton(const FString& Tag, const FString& Param)
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGreylineUiSubsystem* UiSys = GI->GetSubsystem<UGreylineUiSubsystem>())
		{
			if (UGreylineUiViewModel* VM = UiSys->GetViewModel())
			{
				VM->BindWorldContext(GetWorld());
				VM->ExecuteCommand(Tag, Param);
				return;
			}
		}
	}
	ExecuteHudAction(Tag, Param);
}

UGreylineProfileSubsystem* AGreylineHUD::GetProfile() const
{
	if (UGameInstance* GI = GetGameInstance()) return GI->GetSubsystem<UGreylineProfileSubsystem>();
	return nullptr;
}

AGreylineGameMode* AGreylineHUD::GetGM() const
{
	return GetWorld() ? Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(GetWorld())) : nullptr;
}

void AGreylineHUD::ShowToast(const FString& Msg)
{
	ToastText = Msg;
	ToastTimer = 2.8f;
}

float AGreylineHUD::TextWidthApprox(const FString& S, int32 Size) const
{
	float Em = 0.f;
	for (TCHAR Ch : S)
	{
		// 按真实渲染宽度留余量：中文按 1.30 倍字号，英文数字按 0.60 倍
		Em += ((Ch >= 128 || Ch == 215) ? 1.30f : 0.60f);
	}
	return Em * Size;
}

void AGreylineHUD::ToVirtualMouse()
{
	APlayerController* PC = GetOwningPlayerController();
	float MX = 0.f, MY = 0.f;
	if (PC) PC->GetMousePosition(MX, MY);
	VMouseX = (MX - VT.Ox) / VT.S;
	VMouseY = (MY - VT.Oy) / VT.S;
}

void AGreylineHUD::Rect(float X, float Y, float W, float H, const FLinearColor& C)
{
	if (!Canvas || W <= 0.f || H <= 0.f || C.A <= 0.f) return;
	FVector2D P = ToScreen(X, Y);
	FCanvasTileItem Item(P, FVector2D(W * VT.S, H * VT.S), C);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void AGreylineHUD::SlantPanel(float X, float Y, float W, float H, float Slant, const FLinearColor& C)
{
	if (!Canvas || W <= 0.f || H <= 0.f || C.A <= 0.f) return;
	// 逐行微条绘制斜切平行四边形（APEX 标志性斜切面板的可靠实现）
	const float Step = 2.f;
	for (float yy = 0.f; yy < H; yy += Step)
	{
		float t = yy / H;
		float xo = Slant * (1.f - t);
		float hh = FMath::Min(Step + 0.3f, H - yy);
		Rect(X + xo, Y + yy, W, hh, C);
	}
}

void AGreylineHUD::Diamond(float CX, float CY, float R, const FLinearColor& Fill, const FLinearColor& Outline)
{
	if (!Canvas) return;
	for (float dy = -R; dy <= R; dy += 2.f)
	{
		float hw = FMath::Max(0.f, R - FMath::Abs(dy));
		if (hw > 0.5f) Rect(CX - hw, CY + dy, hw * 2.f, 2.2f, Fill);
	}
	Line(CX, CY - R, CX + R, CY, Outline, 1.6f);
	Line(CX + R, CY, CX, CY + R, Outline, 1.6f);
	Line(CX, CY + R, CX - R, CY, Outline, 1.6f);
	Line(CX - R, CY, CX, CY - R, Outline, 1.6f);
}

void AGreylineHUD::Border(float X, float Y, float W, float H, const FLinearColor& C, float Th)
{
	Rect(X, Y, W, Th, C);
	Rect(X, Y + H - Th, W, Th, C);
	Rect(X, Y, Th, H, C);
	Rect(X + W - Th, Y, Th, H, C);
}

void AGreylineHUD::Line(float X1, float Y1, float X2, float Y2, const FLinearColor& C, float Th)
{
	if (!Canvas || C.A <= 0.f) return;
	FCanvasLineItem Item(ToScreen(X1, Y1), ToScreen(X2, Y2));
	Item.SetColor(C);
	Item.LineThickness = Th * VT.S;
	Canvas->DrawItem(Item);
}

void AGreylineHUD::Text(const FString& S, float X, float Y, int32 Size, const FLinearColor& C, bool bCenterX)
{
	if (!Canvas || !Font || S.IsEmpty() || Size < 6) return;
	if (bCenterX) X -= TextWidthApprox(S, Size) * 0.5f;
	const int32 ScaledSize = FMath::Max(6, FMath::RoundToInt(Size * VT.S));
	FSlateFontInfo FontInfo(Font, ScaledSize);
	FCanvasTextItem Item(ToScreen(X, Y), FText::FromString(S), FontInfo, C);
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.72f), FVector2D(1.f, 1.f));
	Canvas->DrawItem(Item);
}

void AGreylineHUD::Button(const FString& Tag, const FString& Param, float X, float Y, float W, float H, const FString& Label, bool bPrimary, bool bEnabled, int32 FontSize)
{
	bool bHover = bEnabled && VMouseX >= X && VMouseX <= X + W && VMouseY >= Y && VMouseY <= Y + H;
	FLinearColor Bg, Txt, Brd;
	if (!bEnabled)
	{
		Bg = FLinearColor(0.13f, 0.14f, 0.16f, 0.85f);
		Txt = FLinearColor(0.45f, 0.47f, 0.50f, 1.f);
		Brd = FLinearColor(0.2f, 0.22f, 0.25f, 0.8f);
	}
	else if (bPrimary)
	{
		Bg = bHover ? FLinearColor(1.f, 0.58f, 0.32f, 1.f) : C_ACCENT;
		Txt = FLinearColor(0.07f, 0.08f, 0.10f, 1.f);
		Brd = bHover ? FLinearColor(1.f, 0.88f, 0.68f, 1.f) : FLinearColor(1.f, 0.65f, 0.40f, 1.f);
	}
	else
	{
		Bg = bHover ? FLinearColor(0.16f, 0.25f, 0.34f, 0.98f) : C_PANEL_LIGHT;
		Txt = bHover ? C_CYAN : C_WHITE;
		Brd = bHover ? C_CYAN : FLinearColor(0.26f, 0.34f, 0.43f, 1.f);
	}
	const float S = FMath::Min(9.f, H * 0.18f);
	SlantPanel(X, Y, W, H, S, Bg);
	Line(X + S, Y, X + W, Y, Brd, 1.2f);
	Line(X, Y + H, X + W - S, Y + H, Brd, 1.2f);
	if (bEnabled) Line(X + S, Y, X, Y + H, bPrimary ? FLinearColor(0.10f, 0.12f, 0.15f, 1.f) : (bHover ? C_CYAN : C_ACCENT), 3.f);
	Text(Label, X + W * 0.5f, Y + (H - FontSize) * 0.5f - 1.f, FontSize, Txt, true);

	if (bEnabled)
	{
		FGreylineHudButton B;
		B.Rect = FBox2D(FVector2D(X, Y), FVector2D(X + W, Y + H));
		B.Tag = Tag; B.Param = Param;
		Buttons.Add(B);
	}
}

void AGreylineHUD::RegisterGridHit(float X, float Y, float W, float H, const FString& Uid, const FString& BagKey)
{
	if (Uid.IsEmpty()) return;
	FGreylineHudItemHit Hit;
	Hit.Rect = FBox2D(FVector2D(X, Y), FVector2D(X + W, Y + H));
	Hit.Uid = Uid;
	Hit.BagKey = BagKey;
	GridItemHits.Add(Hit);
}

FString AGreylineHUD::GetWeaponDisplayName(const FString& Wid) const
{
	FString N = GetItemNameByRef(TEXT("Weapon"), Wid, TEXT(""));
	if (!N.IsEmpty()) return N;
	if (Wid == TEXT("W_AR556")) return TEXT("AR-556 突击步枪");
	if (Wid == TEXT("W_M4A1")) return TEXT("M4A1 战术步枪");
	if (Wid == TEXT("W_AK762")) return TEXT("AK-762 重击步枪");
	if (Wid == TEXT("W_VECTOR")) return TEXT("Vector 近战冲锋");
	if (Wid == TEXT("W_SR25")) return TEXT("SR-25 精确射手步枪");
	if (Wid == TEXT("W_SMG9")) return TEXT("SMG-9 冲锋枪");
	if (Wid == TEXT("W_P92")) return TEXT("P92 战术手枪");
	return Wid.IsEmpty() ? TEXT("无装备") : Wid;
}

FString AGreylineHUD::GetItemNameByRef(const FString& Kind, const FString& RefId, const FString& Fallback) const
{
	FGreylineItemRow R;
	if (GreylineData::FindItemByRef(Kind, RefId, R)) return R.display_name;
	return Fallback;
}

// ==================== 按钮动作分发 ====================

bool AGreylineHUD::HandleMouseClick()
{
	ToVirtualMouse();
	for (int32 i = Buttons.Num() - 1; i >= 0; --i)
	{
		if (Buttons[i].Rect.IsInsideOrOn(FVector2D(VMouseX, VMouseY)))
		{
			ExecuteHudAction(Buttons[i].Tag, Buttons[i].Param);
			return true;
		}
	}
	return true; // 模态层空白处点击也吞掉，防止误开枪
}

void AGreylineHUD::ExecuteHudAction(const FString& Tag, const FString& Param)
{
	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetOwningPawn());
	AGreylineGameMode* GM = GetGM();
	UGreylineProfileSubsystem* Prof = GetProfile();

	if (Tag == TEXT("lobby_tab")) { LobbyTab = Param; SelectedStashUid = TEXT(""); GS_Page = 0; return; }
	if (Tag == TEXT("shop_tab")) { ShopFilter = Param; ShopPage = 0; return; }
	if (Tag == TEXT("shop_page"))
	{
		ShopPage = FMath::Max(0, ShopPage + FCString::Atoi(*Param));
		return;
	}
	if (Tag == TEXT("open_settings")) { LobbySettingsOpen = !LobbySettingsOpen; return; }
	if (Tag == TEXT("close_settings")) { LobbySettingsOpen = false; if (P && P->UiMode == 5) P->CloseAllUI(); return; }
	if (Tag == TEXT("back_lobby") && GM) { LobbySettingsOpen = false; GM->OpenMainMapLobby(); return; }
	if (Tag == TEXT("quit_game"))
	{
		UKismetSystemLibrary::QuitGame(GetWorld(), GetOwningPlayerController(), EQuitPreference::Quit, false);
		return;
	}
	if (Tag == TEXT("kit_preset") && Prof)
	{
		int32 Idx = FCString::Atoi(*Param);
		if (Prof->ApplyKitPreset(Idx))
		{
			ShowToast(TEXT("起装完成！装备已配齐到干员身上"));
			if (P) P->ApplyLoadoutFromProfile();
		}
		else ShowToast(TEXT("哈夫币不足！可先出售仓库物资或领免费新兵补给"));
		return;
	}
	if (Tag == TEXT("free_kit") && Prof)
	{
		Prof->ClaimFreeRookieKit();
		if (P) P->ApplyLoadoutFromProfile();
		ShowToast(TEXT("已领取免费新兵套装（SMG-9 + 2级甲 + 1级弹），随时能出发！"));
		return;
	}
	if (Tag == TEXT("buy_item") && Prof)
	{
		if (Prof->BuyCatalogItem(Param)) ShowToast(TEXT("购买成功，已放入特勤仓库"));
		else ShowToast(TEXT("购买失败：哈夫币不足或仓库空间不够"));
		return;
	}
	if (Tag == TEXT("sell_all_loot") && Prof)
	{
		int32 Gain = Prof->SellAllLootInStash();
		ShowToast(FString::Printf(TEXT("已出售全部战利品，回收 +%d 哈夫币"), Gain));
		return;
	}
	if (Tag == TEXT("equip_stash") && Prof)
	{
		if (Prof->EquipFromStashByUidString(Param))
		{
			ShowToast(TEXT("已装备到身上（去仓库可卸下或换主武器）"));
			if (P) P->ApplyLoadoutFromProfile();
			SelectedStashUid = TEXT("");
		}
		else ShowToast(TEXT("该物品无法直接装备（请到对应页面操作）"));
		return;
	}
	if (Tag == TEXT("sell_stash") && Prof)
	{
		if (Prof->SellStashItemByUidString(Param)) { ShowToast(TEXT("已出售该物品")); SelectedStashUid = TEXT(""); }
		return;
	}
	if (Tag == TEXT("unequip_slot") && Prof)
	{
		int32 Slot = FCString::Atoi(*Param);
		if (Prof->UnequipSlotToStash(Slot))
		{
			ShowToast(TEXT("已卸下放回仓库"));
			if (P) P->ApplyLoadoutFromProfile();
		}
		else ShowToast(TEXT("卸下失败：仓库已满或槽位为空"));
		return;
	}
	// 旧升级 tag 保留可用
	if (Tag == TEXT("upgrade_bag") && Prof)
	{
		ShowToast(Prof->UpgradeBag() ? TEXT("主背包扩容成功！下局生效更大容量") : TEXT("升级失败：已达满级或哈夫币不足"));
		return;
	}
	if (Tag == TEXT("upgrade_safe") && Prof)
	{
		ShowToast(Prof->UpgradeSafeBox() ? TEXT("安全箱扩容成功！容量立即生效") : TEXT("升级失败：已达满级或哈夫币不足"));
		return;
	}
	if (Tag == TEXT("upgrade_stash") && Prof)
	{
		ShowToast(Prof->UpgradeStash() ? TEXT("特勤仓库扩容成功！") : TEXT("升级失败：已达满级或哈夫币不足"));
		return;
	}
	// 统一新升级 tag：0=主包 1=安全箱 2=仓库 3=训练中心 4=医疗站
	if (Tag == TEXT("upg") && Prof)
	{
		int32 Kind = FCString::Atoi(*Param);
		bool bOk = false;
		FString Msg;
		if (Kind == 0) bOk = Prof->UpgradeBag();
		else if (Kind == 1) bOk = Prof->UpgradeSafeBox();
		else if (Kind == 2) bOk = Prof->UpgradeStash();
		else if (Kind == 3) bOk = Prof->UpgradeTraining();
		else if (Kind == 4) bOk = Prof->UpgradeMedBay();
		ShowToast(bOk ? TEXT("升级成功！永久生效并存档") : TEXT("升级失败：已达满级或哈夫币不足"));
		return;
	}
	if (Tag == TEXT("op_select") && Prof)
	{
		Prof->SelectOperator(Param);
		if (P) P->OperatorId = Param;
		ShowToast(TEXT("已切换干员！"));
		return;
	}
	// 难度选择
	if (Tag == TEXT("sel_diff") && Prof)
	{
		if (Prof->SelectDifficulty(Param)) ShowToast(TEXT("行动难度已切换"));
		else ShowToast(TEXT("难度无效或切换失败"));
		return;
	}
	// 改枪台：枪槽 / 分类 / 购买安装 / 卸下 / 翻页
	if (Tag == TEXT("gs_slot"))
	{
		GS_Slot = FMath::Clamp(FCString::Atoi(*Param), 1, 3);
		GS_Page = 0;
		return;
	}
	if (Tag == TEXT("gs_catslot")) { GS_CatSlot = Param; GS_Page = 0; return; }
	if (Tag == TEXT("gs_page"))
	{
		GS_Page = FMath::Max(0, GS_Page + FCString::Atoi(*Param));
		return;
	}
	if (Tag == TEXT("gs_buy") && Prof)
	{
		if (Prof->BuyAndInstallAttachment(GS_Slot, Param)) ShowToast(TEXT("配件已安装并完成扣费"));
		else ShowToast(TEXT("安装失败：哈夫币不足或配件不兼容"));
		return;
	}
	if (Tag == TEXT("gs_remove") && Prof)
	{
		if (Prof->RemoveAttachment(GS_Slot, GS_CatSlot)) ShowToast(TEXT("配件已卸下并折算退款"));
		else ShowToast(TEXT("该槽位暂无配件可卸下"));
		return;
	}
	// 设置档位循环
	if (Tag == TEXT("set_sens") && GM) { GM->SetGameSetting(TEXT("sens"), Param); return; }
	if (Tag == TEXT("set_fov") && GM) { GM->SetGameSetting(TEXT("fov"), Param); return; }
	if (Tag == TEXT("set_vol") && GM) { GM->SetGameSetting(TEXT("vol"), Param); return; }
	if (Tag == TEXT("set_quality") && GM) { GM->SetGameSetting(TEXT("quality"), Param); return; }

	if (Tag == TEXT("deploy") && GM) { GM->DeployFromLobby(); return; }
	if (Tag == TEXT("go_range") && GM) { GM->OpenRangeMap(); return; }
	if (Tag == TEXT("to_lobby") && GM) { GM->OpenMainMapLobby(); return; }
	if (Tag == TEXT("restart_raid") && GM) { GM->RestartRaidImmediate(); return; }
	if (Tag == TEXT("resume") && P) { LobbySettingsOpen = false; P->CloseAllUI(); return; }
	if (Tag == TEXT("toggle_preset") && P) { P->SwitchFeelPreset(); return; }

	// 背包与搜刮
	if (P)
	{
		if (Tag == TEXT("sel_bag")) { P->SelectedBagItemUidStr = Param; return; }
		if (Tag == TEXT("sel_stash")) { SelectedStashUid = Param; return; }
		if (Tag == TEXT("take_loot_idx") && P->OpenedContainer)
		{
			int32 Idx = FCString::Atoi(*Param);
			int32 Taken = P->HasAuthority() ? P->OpenedContainer->TakeItemToPlayer(P, Idx) : (P->ServerTakeLootItem(P->OpenedContainer, Idx), 1); // 联机走服务端拾取判定
			if (Taken <= 0) ShowToast(TEXT("背包已满！请先塞进安全箱或丢弃低价值物品"));
			return;
		}
		if (Tag == TEXT("take_all_loot") && P->OpenedContainer)
		{
			int32 Taken = P->HasAuthority() ? P->OpenedContainer->TakeAllToPlayer(P) : (P->ServerTakeAllLoot(P->OpenedContainer), 1);
			if (Taken > 0) ShowToast(FString::Printf(TEXT("已拿取 %d 件物资"), Taken));
			else ShowToast(TEXT("背包已满，没拿动"));
			return;
		}
		if (Tag == TEXT("use_sel_med")) { if (!P->UseSelectedBagItem()) ShowToast(TEXT("未选中药品（或当前血量已满）")); return; }
		if (Tag == TEXT("to_safe")) { if (!P->MoveSelectedBagItemToSafe()) ShowToast(TEXT("无法放入安全箱：请先选中物品或安全箱已满")); return; }
		if (Tag == TEXT("to_main")) { if (!P->MoveSelectedBagItemToMain()) ShowToast(TEXT("主背包已满或请先选中安全箱物品")); return; }
		if (Tag == TEXT("drop_sel")) { if (!P->DropSelectedBagItem()) ShowToast(TEXT("请先点击选中一件物品")); return; }
		if (Tag == TEXT("close_ui")) { P->CloseAllUI(); return; }
	}

	// 右键等价自动化入口：right_click_uid + Uid
	if (Tag == TEXT("right_click_uid")) { HandleRightClickOnUid(Param); return; }
}

// ==================== 右键快捷操作 ====================

void AGreylineHUD::HandleRightMouseClick()
{
	ToVirtualMouse();
	for (int32 i = GridItemHits.Num() - 1; i >= 0; --i)
	{
		if (GridItemHits[i].Rect.IsInsideOrOn(FVector2D(VMouseX, VMouseY)))
		{
			HandleRightClickOnUid(GridItemHits[i].Uid);
			return;
		}
	}
}

void AGreylineHUD::HandleRightClickOnUid(const FString& Uid)
{
	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetOwningPawn());
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (Uid.IsEmpty() || !P || !Prof) return;

	FGuid G;
	if (!FGuid::Parse(Uid, G)) return;

	// 搜刮面板：右键直接拿取该件
	if (P->UiMode == 3 && P->OpenedContainer)
	{
		int32 Idx = -1;
		for (int32 k = 0; k < P->OpenedContainer->Items.Num(); ++k) { if (P->OpenedContainer->Items[k].Uid == G) { Idx = k; break; } }
		if (Idx >= 0)
		{
			int32 Taken = P->HasAuthority() ? P->OpenedContainer->TakeItemToPlayer(P, Idx) : (P->ServerTakeLootItem(P->OpenedContainer, Idx), 1); // 联机走服务端拾取判定
			if (Taken <= 0) ShowToast(TEXT("背包已满！请先塞进安全箱或丢弃低价值物品"));
		}
		return;
	}

	// 背包面板：右键优先移入安全箱，塞不下则提示；绝不直接丢弃
	if (P->UiMode == 2 || P->UiMode == 3)
	{
		P->SelectedBagItemUidStr = Uid;
		if (!P->MoveSelectedBagItemToSafe())
		{
			// 安全箱塞不下：尝试主包/胸挂之间转移（沿用现有选中转移逻辑）
			if (!P->MoveSelectedBagItemToMain()) ShowToast(TEXT("安全箱与另一背包均已满，无法转移（右键不会丢弃物品）"));
		}
		return;
	}

	// 大厅仓库：右键装备武器/护甲；普通物资快捷出售；大红/高价值只提示不直卖
	if (P->bInLobbyPreRaid)
	{
		const FInventoryItem* It = Prof->StashBag.FindByUid(G);
		if (!It) return;
		if (It->Kind == TEXT("Weapon") || It->Kind == TEXT("Armor"))
		{
			if (Prof->EquipFromStashByUidString(Uid))
			{
				ShowToast(TEXT("已装备上身"));
				P->ApplyLoadoutFromProfile();
			}
			else ShowToast(TEXT("该物品无法直接装备"));
			return;
		}
		bool bPrecious = (It->Rarity == TEXT("Red")) || It->TotalSellValue() >= 100000;
		if (bPrecious)
		{
			ShowToast(TEXT("贵重物品请选中后点出售按钮确认，右键不直卖"));
			return;
		}
		if (Prof->SellStashItemByUidString(Uid)) ShowToast(TEXT("已出售该物品"));
	}
}

// ==================== 基础组件绘制 ====================

void AGreylineHUD::DrawBagGrid(const FBagGrid& Bag, float X, float Y, float Cell, const FString& SelUidStr, const FString& SelectTag, const FString& BagKey, bool bSafeStyle)
{
	Rect(X - 4.f, Y - 4.f, Bag.GridW * Cell + 8.f, Bag.GridH * Cell + 8.f, bSafeStyle ? FLinearColor(0.16f, 0.14f, 0.08f, 0.92f) : C_PANEL_LIGHT);
	Border(X - 4.f, Y - 4.f, Bag.GridW * Cell + 8.f, Bag.GridH * Cell + 8.f, bSafeStyle ? C_ACCENT : FLinearColor(0.32f, 0.38f, 0.46f, 1.f), 1.5f);
	// 网格线
	FLinearColor GridLine(0.24f, 0.28f, 0.34f, 0.45f);
	for (int32 gx = 0; gx <= Bag.GridW; ++gx) Line(X + gx * Cell, Y, X + gx * Cell, Y + Bag.GridH * Cell, GridLine, 1.f);
	for (int32 gy = 0; gy <= Bag.GridH; ++gy) Line(X, Y + gy * Cell, X + Bag.GridW * Cell, Y + gy * Cell, GridLine, 1.f);

	for (const FInventoryItem& It : Bag.Items)
	{
		if (It.PosX < 0 || It.PosY < 0) continue;
		float IX = X + It.PosX * Cell + 1.5f;
		float IY = Y + It.PosY * Cell + 1.5f;
		float IW = It.GridW * Cell - 3.f;
		float IH = It.GridH * Cell - 3.f;
		FLinearColor RC = GreylineData::RarityColor(It.Rarity);
		FLinearColor Fill = FLinearColor(RC.R * 0.26f + 0.06f, RC.G * 0.26f + 0.07f, RC.B * 0.26f + 0.09f, 0.97f);
		Rect(IX, IY, IW, IH, Fill);
		bool bSel = (It.Uid.ToString() == SelUidStr);
		Border(IX, IY, IW, IH, bSel ? C_ACCENT : RC, bSel ? 3.f : 1.5f);
		// 顶部稀有度条
		Rect(IX + 2.f, IY + 2.f, IW - 4.f, 3.f, RC);

		RegisterGridHit(IX, IY, IW, IH, It.Uid.ToString(), BagKey);

		// 物品短名与数量分行分字号，按真实像素宽度截字保证绝不越界
		auto FitW = [this](const FString& S, float MaxPx, int32 FSize) -> FString
		{
			FString Acc = TEXT("");
			for (TCHAR Ch : S)
			{
				FString Cand = Acc + FString(1, &Ch);
				if (!Acc.IsEmpty() && TextWidthApprox(Cand, FSize) > MaxPx) break;
				Acc = Cand;
			}
			return Acc.IsEmpty() ? S.Left(1) : Acc;
		};
		auto AmmoShort = [FitW](const FInventoryItem& It, float MaxPx, int32 FSize) -> FString
		{
			FString N = It.Name;
			int32 MmIdx = N.Find(TEXT("mm"), ESearchCase::IgnoreCase);
			int32 HaoMiIdx = N.Find(TEXT("毫米"));
			int32 CutIdx = (MmIdx != INDEX_NONE) ? MmIdx : HaoMiIdx;
			if (CutIdx != INDEX_NONE)
			{
				int32 NumStart = CutIdx - 1;
				while (NumStart > 0 && (FChar::IsDigit(N[NumStart - 1]) || N[NumStart - 1] == '.')) NumStart--;
				FString NumStr = N.Mid(NumStart, CutIdx - NumStart);
				double Val = FCString::Atod(*NumStr);
				if (Val > 0.1 && Val < 100.0)
				{
					if (Val < 10.0 && Val != FMath::Floor(Val)) return FString::Printf(TEXT("%.1f"), Val);
					return FString::Printf(TEXT("%.0fmm"), Val);
				}
			}
			return FitW(N, MaxPx, FSize);
		};
		auto AmmoShort2 = [AmmoShort](const FInventoryItem& It, float MaxPx, int32 FSize) -> FString
		{
			FString N = It.Name;
			int32 NumEnd = 0;
			while (NumEnd < N.Len() && (FChar::IsDigit(N[NumEnd]) || N[NumEnd] == '.')) NumEnd++;
			if (NumEnd > 0)
			{
				FString NumStr = N.Mid(0, NumEnd);
				double Val = FCString::Atod(*NumStr);
				if (Val > 0.1 && Val < 30.0)
				{
					if (NumStr.Contains(TEXT("."))) return FString::Printf(TEXT("%.1f"), Val);
					return FString::Printf(TEXT("%.0fmm"), Val);
				}
			}
			return AmmoShort(It, MaxPx, FSize);
		};

		if (It.Stack > 1)
		{
			if (IH < 40.f)
			{
				FString Lbl = (It.Kind == TEXT("Ammo")) ? AmmoShort2(It, IW - 5.f, 9) : FitW(It.Name, IW - 6.f, 9);
				if (IW >= 34.f) Text(Lbl, IX + IW * 0.5f, IY + 4.f, 9, C_MUTED, true);
				Text(FString::Printf(TEXT("%d"), It.Stack), IX + IW * 0.5f, IY + IH * 0.56f, 10, C_WHITE, true);
			}
			else
			{
				Text(FitW(It.Name, IW - 10.f, 11), IX + IW * 0.5f, IY + IH * 0.5f - 15.f, 11, C_WHITE, true);
				Text(FString::Printf(TEXT("%d"), It.Stack), IX + IW * 0.5f, IY + IH - 20.f, 11, C_CYAN, true);
			}
		}
		else if (IW >= 28.f)
		{
			int32 FS = (IW < 50.f) ? 9 : 11;
			FString CellTxt = FitW(It.Name, IW - 8.f, FS);
			Text(CellTxt, IX + IW * 0.5f, IY + IH * 0.5f - (FS * 0.62f), FS, C_WHITE, true);
		}

		if (!SelectTag.IsEmpty())
		{
			FGreylineHudButton B;
			B.Rect = FBox2D(FVector2D(IX, IY), FVector2D(IX + IW, IY + IH));
			B.Tag = SelectTag; B.Param = It.Uid.ToString();
			Buttons.Add(B);
		}
	}
}

void AGreylineHUD::DrawCompass(AGreylineCharacter* P)
{
	if (!P) return;
	float W = 680.f, H = 40.f, X = 960.f - W * 0.5f, Y = 16.f;
	Rect(X, Y, W, H, C_PANEL);
	Border(X, Y, W, H, FLinearColor(0.32f, 0.38f, 0.46f, 0.9f), 1.f);

	// 航向角：0=N(-Y), 90=E(+X), 180=S(+Y), 270=W(-X)
	APlayerController* PC = GetOwningPlayerController();
	FRotator R = PC ? PC->GetControlRotation() : P->GetActorRotation();
	float Heading = FMath::Fmod(R.Yaw + 450.f, 360.f);

	const TCHAR* Cardinal[8] = { TEXT("N"), TEXT("NE"), TEXT("E"), TEXT("SE"), TEXT("S"), TEXT("SW"), TEXT("W"), TEXT("NW") };
	for (int32 deg = -120; deg <= 120; deg += 15)
	{
		float Target = FMath::Floor(Heading / 15.f) * 15.f + deg;
		float Delta = Target - Heading;
		if (FMath::Abs(Delta) > 55.f) continue;
		float PX = 960.f + Delta * 5.4f;
		int32 IntDeg = ((int32)FMath::RoundToInt(Target) % 360 + 360) % 360;
		Line(PX, Y + H - 13.f, PX, Y + H - 5.f, C_MUTED, 1.2f);
		if (IntDeg % 45 == 0)
		{
			Text(Cardinal[(IntDeg / 45) % 8], PX, Y + 6.f, 16, C_WHITE, true);
		}
		else if (IntDeg % 30 == 0)
		{
			Text(FString::FromInt(IntDeg), PX, Y + 8.f, 12, C_MUTED, true);
		}
	}
	// 中心黄色三角
	Line(955.f, Y + H, 960.f, Y + H - 7.f, C_ACCENT, 2.f);
	Line(965.f, Y + H, 960.f, Y + H - 7.f, C_ACCENT, 2.f);
	int32 HDeg = (int32)FMath::Fmod(Heading + 0.5f, 360.f);
	Rect(X + 10.f, Y + 8.f, 48.f, 24.f, FLinearColor(0.06f, 0.09f, 0.13f, 0.95f));
	Border(X + 10.f, Y + 8.f, 48.f, 24.f, FLinearColor(0.32f, 0.38f, 0.46f, 0.9f), 1.f);
	Text(FString::FromInt(HDeg), X + 34.f, Y + 12.f, 13, C_ACCENT, true);
}

// ==================== 局内 HUD ====================

void AGreylineHUD::DrawInGameHud(AGreylineCharacter* P, AGreylineGameMode* GM)
{
	if (!P || !GM) return;
	DrawCompass(P);
	float W = 1920.f, H = 1080.f;

	// 左上：斜切深色战术牌 + 竞技橙红斜条（倒计时与行动信息）
	SlantPanel(22.f, 22.f, 326.f, 106.f, 14.f, C_APEX_DARK);
	Line(36.f, 22.f, 348.f, 22.f, C_CYAN, 1.5f);
	Line(36.f, 22.f, 22.f, 128.f, C_ACCENT, 4.f);
	if (GM->bSandboxMode)
	{
		Text(TEXT("枪感实验室 · 靶场"), 46.f, 31.f, 19, C_WHITE);
		Text(TEXT("无限备弹 · 试枪沙盒"), 46.f, 60.f, 14, C_CYAN);
		Text(FString::Printf(TEXT("命中率 %d/%d"), P->TotalHits, P->TotalShots), 46.f, 86.f, 14, C_MUTED);
	}
	else
	{
		Text(TEXT("灰港货运枢纽 · 机密行动"), 46.f, 30.f, 16, C_WHITE);
		int32 Sec = (int32)FMath::CeilToInt(GM->RaidTimeRemaining);
		int32 Mm = Sec / 60, Ss = Sec % 60;
		FString TimeStr = ((Mm < 10) ? TEXT("0") : TEXT("")) + FString::FromInt(Mm) + TEXT(":") + ((Ss < 10) ? TEXT("0") : TEXT("")) + FString::FromInt(Ss);
		FLinearColor TC = GM->RaidTimeRemaining < 120.f ? C_RED : C_ACCENT;
		Text(TimeStr, 46.f, 52.f, 30, TC);
		Text(FString::Printf(TEXT("击杀 %d  |  背包估值 %s"), P->TotalKills, *GreylineData::FormatMoney(P->GetCarriedLootValue())), 46.f, 96.f, 13, C_WHITE);
	}

	// 左侧播报与击杀信息流
	AGreylineRaidState* RS = nullptr;
	for (TActorIterator<AGreylineRaidState> It(GetWorld()); It; ++It) { RS = *It; break; }
	float FeedY = 142.f;
	if (RS)
	{
		for (int32 i = RS->Announcements.Num() - 1; i >= 0 && i >= RS->Announcements.Num() - 2; --i)
		{
			float FW = FMath::Clamp(TextWidthApprox(RS->Announcements[i], 13) + 26.f, 330.f, 600.f);
			Rect(22.f, FeedY, FW, 28.f, FLinearColor(0.18f, 0.13f, 0.04f, 0.82f));
			Text(RS->Announcements[i], 30.f, FeedY + 6.f, 13, C_ACCENT);
			FeedY += 32.f;
		}
		for (int32 i = RS->KillFeed.Num() - 1; i >= 0 && i >= RS->KillFeed.Num() - 4; --i)
		{
			Rect(22.f, FeedY, 410.f, 24.f, FLinearColor(0.05f, 0.07f, 0.10f, 0.75f));
			Text(RS->KillFeed[i], 30.f, FeedY + 5.f, 12, C_WHITE);
			FeedY += 27.f;
		}
	}

	// 左侧中部：行动目标引导（避开左下血条/负重面板）
	if (!GM->bSandboxMode && !P->IsDead())
	{
		float OY = 300.f, OX = 22.f, OW = 300.f;
		Rect(OX, OY, OW, 176.f, C_PANEL);
		Rect(OX, OY, 4.f, 176.f, C_CYAN);
		Text(TEXT("行动目标"), OX + 16.f, OY + 12.f, 16, C_CYAN);
		int32 Searched = P->LootContainersSearchedCount;
		FString T1 = (Searched >= 3) ? TEXT("✔ 搜刮 3 个物资容器") : FString::Printf(TEXT("搜刮 3 个物资容器（%d/3）"), FMath::Min(Searched, 3));
		FString T2 = (P->TotalKills >= 1) ? TEXT("✔ 击败一名敌人") : TEXT("击败一名敌人或拉闸（0/1）");
		Text(T1, OX + 16.f, OY + 46.f, 14, Searched >= 3 ? C_GREEN : C_WHITE);
		Text(T2, OX + 16.f, OY + 76.f, 14, P->TotalKills >= 1 ? C_GREEN : C_WHITE);
		Text(TEXT("前往绿圈撤离点撤离（M 看地图）"), OX + 16.f, OY + 106.f, 14, C_WHITE);
		Text(TEXT("提示：空投 / 加密匣高风险高回报"), OX + 16.f, OY + 140.f, 12, C_MUTED);
	}

	// 右上角常驻小地图（仅对局进行中、非大厅、未死亡）
	bool bShowRadar = !GM->bSandboxMode && !P->bInLobbyPreRaid && !P->IsDead();
	if (bShowRadar)
	{
		float RX = W - 278.f, RY = 56.f, RW = 256.f, RH = 256.f;
		Rect(RX, RY, RW, RH, FLinearColor(0.04f, 0.07f, 0.10f, 0.86f));
		Border(RX, RY, RW, RH, FLinearColor(0.35f, 0.46f, 0.52f, 0.95f), 1.5f);
		float Rcx = RX + RW * 0.5f, Rcy = RY + RH * 0.5f;
		float RadarRadiusPx = 112.f;
		float MetersToPx = 0.52f; // 1m = 0.52px → 半径覆盖约 215m
		// 网格圈
		Border(Rcx - 55.f, Rcy - 55.f, 110.f, 110.f, FLinearColor(0.2f, 0.3f, 0.35f, 0.35f), 1.f);
		Line(RX + 8.f, Rcy, RX + RW - 8.f, Rcy, FLinearColor(0.2f, 0.3f, 0.35f, 0.4f), 1.f);
		Line(Rcx, RY + 8.f, Rcx, RY + RH - 8.f, FLinearColor(0.2f, 0.3f, 0.35f, 0.4f), 1.f);

		FVector PLoc = P->GetActorLocation();
		// 地图区块边框（世界坐标矩形 → 雷达屏幕）
		auto DrawMapBlock = [&](float WX1, float WY1, float WX2, float WY2, FLinearColor Col)
		{
			float SX = Rcx + ((WX1 - PLoc.X) / 100.f) * MetersToPx;
			float SY = Rcy + ((WY1 - PLoc.Y) / 100.f) * MetersToPx;
			float SW = ((WX2 - WX1) / 100.f) * MetersToPx;
			float SH = ((WY2 - WY1) / 100.f) * MetersToPx;
			float CL = FMath::Max(RX + 2.f, SX), CR = FMath::Min(RX + RW - 2.f, SX + SW);
			float CT = FMath::Max(RY + 2.f, SY), CB = FMath::Min(RY + RH - 2.f, SY + SH);
			if (CR > CL && CB > CT) Rect(CL, CT, CR - CL, CB - CT, Col);
		};
		DrawMapBlock(-16500, -6000, -5200, 9000, FLinearColor(0.2f, 0.5f, 0.6f, 0.12f));
		DrawMapBlock(3500, -6000, 13500, 5000, FLinearColor(0.7f, 0.5f, 0.2f, 0.12f));
		DrawMapBlock(-4800, -3500, 3200, 9000, FLinearColor(0.3f, 0.4f, 0.5f, 0.10f));
		DrawMapBlock(-10000, -15500, 9000, -8500, FLinearColor(0.3f, 0.5f, 0.3f, 0.10f));

		// 撤离点绿方块
		TArray<AActor*> Extracts;
		UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineExtractionPoint::StaticClass(), Extracts);
		for (AActor* A : Extracts)
		{
			if (AGreylineExtractionPoint* EP = Cast<AGreylineExtractionPoint>(A))
			{
				FVector D = EP->GetActorLocation() - PLoc;
				float EX = Rcx + (D.X / 100.f) * MetersToPx;
				float EY = Rcy + (D.Y / 100.f) * MetersToPx;
				EX = FMath::Clamp(EX, RX + 6.f, RX + RW - 6.f);
				EY = FMath::Clamp(EY, RY + 6.f, RY + RH - 6.f);
				bool bOk = (EP->Kind != TEXT("Switch")) || EP->bSwitchOpen || EP->WindowRemaining > 0.f;
				Rect(EX - 4.f, EY - 4.f, 8.f, 8.f, bOk ? C_GREEN : FLinearColor(0.3f, 0.5f, 0.35f, 0.8f));
			}
		}

		// 活动标记：钥匙房橙点 / 破译站紫点 / 空投红金闪烁点
		TArray<FGreylineMapMarker> Markers;
		GreylineActivities::GetMapMarkers(GetWorld(), Markers);
		float NowSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		for (const FGreylineMapMarker& M : Markers)
		{
			FVector D = M.Pos - PLoc;
			float MX = Rcx + (D.X / 100.f) * MetersToPx;
			float MY = Rcy + (D.Y / 100.f) * MetersToPx;
			MX = FMath::Clamp(MX, RX + 6.f, RX + RW - 6.f);
			MY = FMath::Clamp(MY, RY + 6.f, RY + RH - 6.f);
			FLinearColor MC = C_ORANGE;
			float MS = 7.f;
			if (M.Kind == TEXT("Cipher")) { MC = C_PURPLE; MS = 7.f; }
			else if (M.Kind == TEXT("Airdrop"))
			{
				MC = (FMath::Fmod(NowSec, 1.2f) < 0.6f) ? C_RED : C_ACCENT;
				MS = 9.f;
			}
			Rect(MX - MS * 0.5f, MY - MS * 0.5f, MS, MS, MC);
		}

		// 敌人红点（附近枪声/侦察脉冲/近距离可见）
		AICountRefreshTimer -= GetWorld()->GetDeltaSeconds();
		if (AICountRefreshTimer <= 0.f)
		{
			AICountRefreshTimer = 0.8f;
			int32 Alive = 0;
			for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It) if (!It->IsDeadFlag()) Alive++;
			CachedAliveAI = (float)Alive;
		}
		for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
		{
			AGreylineEnemyAI* AI = *It;
			if (!AI || AI->IsDeadFlag()) continue;
			FVector D = AI->GetActorLocation() - PLoc;
			float DistM = D.Size() / 100.f;
			bool bShow = (DistM < 38.f) || (P->ReconPulseTimer > 0.f && DistM < 140.f);
			if (!bShow) continue;
			float DX = Rcx + (D.X / 100.f) * MetersToPx, DY = Rcy + (D.Y / 100.f) * MetersToPx;
			if (FVector2D(DX - Rcx, DY - Rcy).Size() > RadarRadiusPx) continue;
			bool bBoss = (AI->Archetype == 2);
			Rect(DX - (bBoss ? 5.f : 3.5f), DY - (bBoss ? 5.f : 3.5f), bBoss ? 10.f : 7.f, bBoss ? 10.f : 7.f, bBoss ? C_ORANGE : C_RED);
		}
		// 玩家中心黄箭头与朝向扇面
		float PitchYaw = GetOwningPlayerController() ? GetOwningPlayerController()->GetControlRotation().Yaw : P->GetActorRotation().Yaw;
		float Rad = FMath::DegreesToRadians(PitchYaw);
		FVector2D FDir(FMath::Cos(Rad), FMath::Sin(Rad));
		Line(Rcx, Rcy, Rcx + FDir.X * 24.f + FDir.Y * 12.f, Rcy + FDir.Y * 24.f - FDir.X * 12.f, FLinearColor(0.91f, 0.72f, 0.23f, 0.45f), 1.f);
		Line(Rcx, Rcy, Rcx + FDir.X * 24.f - FDir.Y * 12.f, Rcy + FDir.Y * 24.f + FDir.X * 12.f, FLinearColor(0.91f, 0.72f, 0.23f, 0.45f), 1.f);
		Rect(Rcx - 4.f, Rcy - 4.f, 8.f, 8.f, C_ACCENT);
		Text(TEXT("灰港"), RX + 10.f, RY + 6.f, 12, C_ACCENT);
		Text(TEXT("N"), Rcx, RY + 6.f, 12, C_ACCENT, true);
		// 行动时间/存活敌数：小地图正上方一行
		Rect(RX, RY - 34.f, RW, 28.f, C_PANEL);
		Text(FString::Printf(TEXT("AI 存活 %d 人"), (int32)CachedAliveAI), RX + 12.f, RY - 28.f, 12, C_MUTED);
	}

	// 底部左侧：APEX 经典护甲护盾条在上、5段生命条在下 + 菱形技能图标区
	float HX = 24.f, HY = H - 238.f, HW = 432.f, HH = 214.f;
	SlantPanel(HX, HY, HW, HH, 16.f, C_APEX_DARK);
	Line(HX + 16.f, HY, HX + HW, HY, FLinearColor(0.25f, 0.78f, 0.95f, 0.8f), 1.5f);

	FLinearColor TierC = GreylineData::TierColor(FMath::Max(1, P->GetVestTier()));
	// 生命大数字 + 护甲等级斜切徽章 + 干员名
	Text(FString::FromInt(FMath::Max(0, (int32)FMath::CeilToInt(P->Health))), HX + 24.f, HY + 10.f, 40, C_WHITE);
	SlantPanel(HX + 134.f, HY + 20.f, 62.f, 30.f, 6.f, FLinearColor(TierC.R * 0.45f, TierC.G * 0.45f, TierC.B * 0.45f, 0.95f));
	Text(FString::Printf(TEXT("T%d甲"), P->GetVestTier()), HX + 165.f, HY + 27.f, 13, TierC, true);
	FGreylineOperatorSpec OpLeft;
	FString OpNameLeft = GreylineData::FindOperator(P->OperatorId, OpLeft) ? OpLeft.display_name : TEXT("干员");
	Text(OpNameLeft, HX + HW - 24.f - TextWidthApprox(OpNameLeft, 12), HY + 26.f, 12, C_ACCENT);

	float BarX = HX + 24.f, BarW = HW - 52.f;
	float ArmRatio = P->GetArmorMaxDur() > 0.f ? FMath::Clamp(P->GetArmorDur() / P->GetArmorMaxDur(), 0.f, 1.f) : 0.f;
	// 4 段护盾格（未装备甲时显示暗格）
	for (int32 i = 0; i < 4; ++i)
	{
		float SegX = BarX + i * (BarW + 6.f) * 0.25f;
		float SegW = BarW * 0.25f - 6.f;
		Rect(SegX, HY + 60.f, SegW, 10.f, FLinearColor(0.12f, 0.17f, 0.24f, 0.95f));
		float SegFill = FMath::Clamp(ArmRatio * 4.f - i, 0.f, 1.f);
		if (SegFill > 0.f) Rect(SegX, HY + 60.f, SegW * SegFill, 10.f, TierC);
	}
	// 5 段生命格（亮青白，低血转红）
	float HpRatio = FMath::Clamp(P->Health / FMath::Max(1.f, P->MaxHealth), 0.f, 1.f);
	FLinearColor HpC = (P->Health > 60.f) ? FLinearColor(0.88f, 0.97f, 1.f, 1.f) : (P->Health > 30.f ? C_ACCENT : C_RED);
	for (int32 i = 0; i < 5; ++i)
	{
		float SegW = BarW * 0.2f - 5.f;
		float SegX = BarX + i * (BarW * 0.2f);
		Rect(SegX, HY + 76.f, SegW, 12.f, FLinearColor(0.12f, 0.17f, 0.24f, 0.95f));
		float SegFill = FMath::Clamp(HpRatio * 5.f - i, 0.f, 1.f);
		if (SegFill > 0.f) Rect(SegX, HY + 76.f, SegW * SegFill, 12.f, HpC);
	}

	Text(FString::Printf(TEXT("头盔 T%d  |  负重 %.1f kg"), P->GetHelmetTier(), P->GetCarriedWeightKg()), HX + 24.f, HY + 97.f, 12, C_MUTED);
	FString StatusText = P->GetStatusSummaryText();
	if (!StatusText.IsEmpty()) Text(StatusText, HX + 24.f, HY + 119.f, 12, C_CYAN);

	// 菱形技能冷却图标（APEX 风格菱形底 + 键位字母 + 冷却秒数/就绪状态）
	FGreylineOperatorSpec Op;
	FString OpName = GreylineData::FindOperator(P->OperatorId, Op) ? Op.display_name : TEXT("突击干员");
	auto DrawSkillDiamond = [&](float CX, float CY, const FString& Key, float Rem)
	{
		bool bReady = (Rem <= 0.f);
		Diamond(CX, CY, 20.f, bReady ? FLinearColor(0.10f, 0.36f, 0.46f, 0.96f) : FLinearColor(0.10f, 0.13f, 0.18f, 0.95f), bReady ? C_CYAN : C_MUTED);
		if (bReady) Text(Key, CX, CY - 9.f, 14, C_WHITE, true);
		else Text(FString::FromInt((int32)FMath::CeilToInt(Rem)), CX, CY - 9.f, 13, C_ACCENT, true);
	};
	float DY = HY + 174.f;
	DrawSkillDiamond(HX + 48.f, DY, TEXT("X"), P->GetSkill1CdRemaining());
	FString S1Name = (Op.skill1_name.IsEmpty() ? TEXT("技能1") : Op.skill1_name).Left(4);
	Text(S1Name, HX + 76.f, DY - 15.f, 12, C_WHITE);
	Text(P->GetSkill1CdRemaining() <= 0.f ? TEXT("就绪 [X]") : FString::Printf(TEXT("冷却中")), HX + 76.f, DY + 2.f, 10, P->GetSkill1CdRemaining() <= 0.f ? C_CYAN : C_MUTED);

	DrawSkillDiamond(HX + 186.f, DY, TEXT("V"), P->GetSkill2CdRemaining());
	FString S2Name = (Op.skill2_name.IsEmpty() ? TEXT("技能2") : Op.skill2_name).Left(4);
	Text(S2Name, HX + 214.f, DY - 15.f, 12, C_WHITE);
	Text(P->GetSkill2CdRemaining() <= 0.f ? TEXT("就绪 [V]") : FString::Printf(TEXT("冷却中")), HX + 214.f, DY + 2.f, 10, P->GetSkill2CdRemaining() <= 0.f ? C_CYAN : C_MUTED);

	Diamond(HX + 322.f, DY, 20.f, FLinearColor(0.30f, 0.18f, 0.10f, 0.95f), C_ACCENT);
	Text(TEXT("G"), HX + 322.f, DY - 9.f, 14, C_WHITE, true);
	Text(FString::Printf(TEXT("手雷 ×%d"), P->GrenadeCount), HX + 350.f, DY - 8.f, 12, C_WHITE);

	// 底部右侧：APEX 风格斜切武器牌（大弹药数 + 清爽编码卡槽）
	AGreylineWeapon* Wep = P->CurrentWeapon;
	float WX = W - 462.f, WY = H - 232.f, WW = 438.f, WH = 208.f;
	SlantPanel(WX, WY, WW, WH, 16.f, C_APEX_DARK);
	Line(WX + WW, WY + 8.f, WX + WW - 12.f, WY + WH - 4.f, C_ACCENT, 4.f);
	if (Wep)
	{
		FString WName = GetWeaponDisplayName(Wep->WeaponId);
		Text(WName, WX + 24.f, WY + 14.f, 19, C_WHITE);
		FString CalStr = Wep->Ammo.pen_tier > 0 ? FString::Printf(TEXT("%s | T%d 弹 | %s"), *Wep->Row.caliber, Wep->Ammo.pen_tier, Wep->FireMode == EGreylineFireMode::Auto ? TEXT("全自动") : TEXT("单发")) : FString::Printf(TEXT("%s | %s"), *Wep->Row.caliber, Wep->FireMode == EGreylineFireMode::Auto ? TEXT("全自动") : TEXT("单发"));
		Text(CalStr, WX + 24.f, WY + 44.f, 12, C_CYAN);
		FString TagLine;
		if (Wep->Row.ads_zoom > 1.3f) TagLine = FString::Printf(TEXT("倍镜 ×%.1f"), Wep->Row.ads_zoom);
		if (Wep->IsSilenced()) TagLine += TagLine.IsEmpty() ? TEXT("消音") : TEXT("·消音");
		if (TagLine.IsEmpty()) TagLine = Wep->GetActivePreset().Label;
		Text(TagLine, WX + 24.f, WY + 68.f, 12, C_PURPLE);

		int32 Res = Wep->GetDisplayReserveAmmo();
		FString MagStr = FString::FromInt(Wep->AmmoInMag);
		FString ResStr = P->bSandboxInfiniteAmmo ? TEXT("∞") : FString::FromInt(Res);
		FLinearColor MagCol = (Wep->AmmoInMag == 0) ? C_RED : C_WHITE;
		float MagW = TextWidthApprox(MagStr, 38);
		float RightEdge = WX + WW - 30.f;
		Text(MagStr, RightEdge - MagW, WY + 10.f, 38, MagCol);
		FString ResLine = TEXT("/ ") + ResStr;
		Text(ResLine, RightEdge - MagW - 8.f - TextWidthApprox(ResLine, 13), WY + 30.f, 13, C_MUTED);
		Text(TEXT("[T]换弹种  [R]换弹"), WX + WW - 30.f - TextWidthApprox(TEXT("[T]换弹种  [R]换弹"), 11), WY + 64.f, 11, C_MUTED);
	}
	else
	{
		Text(TEXT("赤手空拳 · 搜刮箱中取枪"), WX + 24.f, WY + 20.f, 15, C_MUTED);
	}

	// 三个武器槽斜切卡（用武器编码如 AR556/M4A1，避免中文截断小字糊成一团）
	for (int32 s = 0; s < 3; ++s)
	{
		float SX = WX + 22.f + s * 134.f, SY = WY + 102.f;
		AGreylineWeapon* SW = P->GetWeaponByIndex(s);
		bool bCur = (Wep && SW == Wep);
		SlantPanel(SX, SY, 124.f, 34.f, 7.f, bCur ? FLinearColor(0.14f, 0.38f, 0.50f, 0.96f) : FLinearColor(0.09f, 0.13f, 0.19f, 0.92f));
		if (bCur) Line(SX + 7.f, SY, SX + 124.f, SY, C_CYAN, 2.f);
		FString Code = SW ? SW->WeaponId : TEXT("EMPTY");
		if (Code.StartsWith(TEXT("W_"))) Code = Code.Mid(2);
		if (Code.Len() > 5) Code = Code.Left(5);
		Text(FString::Printf(TEXT("[%d] %s"), s + 1, *Code), SX + 13.f, SY + 9.f, 12, bCur ? C_WHITE : C_MUTED);
	}
	FString HandStr = Wep ? FString::Printf(TEXT("手感 %s [F1]  |  B 切开火模式"), *Wep->GetActivePreset().Label) : TEXT("大厅整备后出击");
	Text(HandStr, WX + 24.f, WY + 154.f, 11, C_MUTED);

	// 靶场底部操作提示条
	if (GM->bSandboxMode || P->bSandboxInfiniteAmmo)
	{
		Rect(450.f, H - 44.f, 1020.f, 34.f, C_PANEL);
		Text(TEXT("靶场：左键射击 · 右键开镜 · R换弹 · F4 切换全部枪型 · F1 切 Plan1/Plan2 手感 · F2 靶机移动 · F3 重置 · Esc 菜单"), 960.f, H - 35.f, 13, C_ACCENT, true);
	}

	// 中央准星（开镜时隐藏外准星看红点）
	float CX = 960.f, CY = 540.f;
	bool bScoped = Wep && Wep->ADSAlpha > 0.6f;
	if (!bScoped && !P->IsDead())
	{
		float Gap = 10.f + (Wep ? Wep->GetEffectiveSpreadDeg() * 20.f : 8.f);
		FLinearColor CCol(1.f, 1.f, 1.f, 0.92f);
		Line(CX - Gap - 11.f, CY, CX - Gap, CY, CCol, 2.f);
		Line(CX + Gap, CY, CX + Gap + 11.f, CY, CCol, 2.f);
		Line(CX, CY - Gap - 11.f, CX, CY - Gap, CCol, 2.f);
		Line(CX, CY + Gap, CX, CY + Gap + 11.f, CCol, 2.f);
		Rect(CX - 1.f, CY - 1.f, 2.f, 2.f, CCol);
	}
	else if (Wep && Wep->GetCurrentFOV(100.f) < 56.f)
	{
		// 高倍镜 ADS：干净写实战术细十字分划 + 细暗色目镜环（对标 APEX 4x+ 开镜视野）
		FLinearColor RetDark(0.03f, 0.035f, 0.04f, 0.88f);
		FLinearColor RetWarm(0.95f, 0.34f, 0.16f, 0.96f);
		const float RingR = 380.f;
		for (int i = 0; i < 72; ++i)
		{
			float A0 = (float)i / 72.f * 6.2831853f;
			float A1 = (float)(i + 1) / 72.f * 6.2831853f;
			Line(CX + FMath::Cos(A0) * RingR, CY + FMath::Sin(A0) * RingR,
				CX + FMath::Cos(A1) * RingR, CY + FMath::Sin(A1) * RingR, FLinearColor(0.02f, 0.022f, 0.026f, 0.92f), 6.f);
			Line(CX + FMath::Cos(A0) * (RingR - 5.f), CY + FMath::Sin(A0) * (RingR - 5.f),
				CX + FMath::Cos(A1) * (RingR - 5.f), CY + FMath::Sin(A1) * (RingR - 5.f), FLinearColor(0.18f, 0.20f, 0.22f, 0.45f), 1.2f);
		}
		// 主细十字（中心断开，避免遮挡瞄准点）
		Line(CX - 320.f, CY, CX - 46.f, CY, RetDark, 1.6f);
		Line(CX + 46.f, CY, CX + 320.f, CY, RetDark, 1.6f);
		Line(CX, CY - 320.f, CX, CY - 46.f, RetDark, 1.6f);
		Line(CX, CY + 46.f, CX, CY + 320.f, RetDark, 1.6f);
		// 密位点与底部下坠刻度
		for (int k = 1; k <= 5; ++k)
		{
			float Off = 46.f * k;
			Rect(CX - Off - 1.5f, CY - 1.5f, 3.f, 3.f, RetDark);
			Rect(CX + Off - 1.5f, CY - 1.5f, 3.f, 3.f, RetDark);
			Rect(CX - 1.5f, CY - Off - 1.5f, 3.f, 3.f, RetDark);
			Rect(CX - 1.5f, CY + Off - 1.5f, 3.f, 3.f, RetDark);
		}
		// APEX 风格中心暖橙红细箭头准星
		Line(CX - 10.f, CY - 6.f, CX, CY + 3.f, RetWarm, 2.2f);
		Line(CX + 10.f, CY - 6.f, CX, CY + 3.f, RetWarm, 2.2f);
		Rect(CX - 1.f, CY + 8.f, 2.f, 4.f, RetWarm);
	}
	else
	{
		Rect(CX - 1.5f, CY - 1.5f, 3.f, 3.f, FLinearColor(1.f, 0.30f, 0.18f, 0.95f));
	}

	// 命中反馈叉（击杀红粗叉 / 普通白叉）
	if (P->GetHitMarkerTimer() > 0.f)
	{
		FLinearColor HC = P->IsHitMarkerKill() ? C_RED : FLinearColor(1.f, 1.f, 1.f, 1.f);
		float R1 = 8.f, R2 = 19.f;
		Line(CX - R1, CY - R1, CX - R2, CY - R2, HC, 2.4f);
		Line(CX + R1, CY - R1, CX + R2, CY - R2, HC, 2.4f);
		Line(CX - R1, CY + R1, CX - R2, CY + R2, HC, 2.4f);
		Line(CX + R1, CY + R1, CX + R2, CY + R2, HC, 2.4f);
	}
	if (P->LastKillTTK != PrevLastKillTTK && P->LastKillTTK > 0.f)
	{
		PrevLastKillTTK = P->LastKillTTK;
		KillBannerTimer = 1.5f;
		BannerKillText = FString::Printf(TEXT("击杀确认 · TTK %.2fs"), P->LastKillTTK);
	}
	if (KillBannerTimer > 0.f)
	{
		KillBannerTimer -= GetWorld()->GetDeltaSeconds();
		Rect(CX - 145.f, CY - 136.f, 290.f, 32.f, FLinearColor(0.12f, 0.06f, 0.05f, 0.88f));
		Border(CX - 145.f, CY - 136.f, 290.f, 32.f, C_RED, 1.f);
		Text(BannerKillText, CX, CY - 129.f, 15, C_ACCENT, true);
	}

	// 换弹进度条 / 打药进度条 / 搜索进度条
	if (Wep && Wep->bReloading)
	{
		Rect(CX - 110.f, CY + 70.f, 220.f, 8.f, FLinearColor(0.1f, 0.12f, 0.16f, 0.85f));
		Rect(CX - 110.f, CY + 70.f, 220.f * Wep->GetReloadProgress01(), 8.f, C_ACCENT);
		Text(TEXT("换弹中..."), CX, CY + 83.f, 12, C_MUTED, true);
	}
	if (P->bUsingMed)
	{
		float Pr = FMath::Clamp(P->MedUseElapsed / P->MedUseDuration, 0.f, 1.f);
		Rect(CX - 130.f, CY + 110.f, 260.f, 26.f, C_PANEL);
		Rect(CX - 130.f, CY + 110.f, 260.f * Pr, 26.f, FLinearColor(0.15f, 0.55f, 0.28f, 0.85f));
		Text(FString::Printf(TEXT("正在打药 %ds"), (int32)(P->MedUseElapsed)), CX, CY + 115.f, 13, C_WHITE, true);
	}
	float SearchPr = P->GetSearchProgress01();
	bool bSearching = (SearchPr >= 0.f);
	if (bSearching)
	{
		Rect(CX - 130.f, CY + 110.f, 260.f, 26.f, C_PANEL);
		Rect(CX - 130.f, CY + 110.f, 260.f * SearchPr, 26.f, C_ACCENT);
		Text(TEXT("正在搜索物资..."), CX, CY + 115.f, 13, FLinearColor(0.05f, 0.06f, 0.08f, 1.f), true);
	}

	// 附近交互提示（契约：GetNearbyInteractHint；正在搜索读条时让位给搜索进度）
	FString InteractHint = P->GetNearbyInteractHint();
	if (!InteractHint.IsEmpty() && !bSearching && !P->IsDead())
	{
		Rect(CX - 230.f, CY + 190.f, 460.f, 38.f, C_PANEL);
		Border(CX - 230.f, CY + 190.f, 460.f, 38.f, C_ACCENT, 1.f);
		Text(InteractHint, CX, CY + 199.f, 15, C_ACCENT, true);
	}

	// 瞄准目标信息：前方 150m 内最靠准星中心的活 AI，画小血条 + 名字
	if (!P->IsDead())
	{
		FVector CamLoc, CamDir;
		P->GetAimViewPoint(CamLoc, CamDir);
		CamDir.Normalize();
		AGreylineEnemyAI* BestAI = nullptr;
		float BestDot = 0.996f;
		for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
		{
			AGreylineEnemyAI* AI = *It;
			if (!AI || AI->IsDeadFlag()) continue;
			FVector To = AI->GetActorLocation() - CamLoc;
			float Dist = To.Size();
			if (Dist > 15000.f || Dist < 1.f) continue;
			float Dot = FVector::DotProduct(CamDir, To.GetSafeNormal());
			if (Dot > BestDot) { BestDot = Dot; BestAI = AI; }
		}
		if (BestAI)
		{
			FVector2D SP;
			if (GetOwningPlayerController() && GetOwningPlayerController()->ProjectWorldLocationToScreen(BestAI->GetActorLocation() + FVector(0, 0, 60.f), SP, true))
			{
				float VX = (SP.X - VT.Ox) / VT.S, VY = (SP.Y - VT.Oy) / VT.S;
				if (VX > 80.f && VX < W - 80.f && VY > 60.f && VY < H - 120.f)
				{
					float AimHpRatio = FMath::Clamp(BestAI->GetHealth() / 95.f, 0.f, 1.f);
					bool bElite = (BestAI->Archetype >= 1);
					FLinearColor NC = bElite ? C_ORANGE : C_WHITE;
					Rect(VX - 52.f, VY - 26.f, 104.f, 18.f, FLinearColor(0.05f, 0.07f, 0.10f, 0.88f));
					Rect(VX - 52.f, VY - 26.f, 104.f * AimHpRatio, 18.f, bElite ? C_ORANGE : C_RED);
					Text(BestAI->DisplayName, VX, VY - 48.f, 14, NC, true);
				}
			}
		}
	}

	// 附近物资箱屏幕标记（25m 内）
	AGreylineLootContainer* NearBox = nullptr;
	float BestD = 380.f;
	TArray<AActor*> Boxes;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineLootContainer::StaticClass(), Boxes);
	for (AActor* A : Boxes)
	{
		AGreylineLootContainer* B = Cast<AGreylineLootContainer>(A);
		if (!B || B->Items.Num() == 0) continue;
		float D = FVector::Dist(P->GetActorLocation(), B->GetActorLocation());
		if (D < 2500.f && GetOwningPlayerController())
		{
			FVector2D SP;
			if (GetOwningPlayerController()->ProjectWorldLocationToScreen(B->GetActorLocation() + FVector(0, 0, 45.f), SP, true))
			{
				FVector2D Vp(SP.X, SP.Y);
				float VX = (Vp.X - VT.Ox) / VT.S, VY = (Vp.Y - VT.Oy) / VT.S;
				if (VX > 50.f && VX < W - 50.f && VY > 50.f && VY < H - 50.f)
				{
					FString Lab = B->bSearched ? TEXT("已搜刮") : B->ContainerTitle;
					Text(Lab, VX, VY, 12, B->LootTier >= 3 ? C_ACCENT : FLinearColor(0.85f, 0.9f, 0.95f, 0.88f), true);
				}
			}
		}
		if (D < BestD) { BestD = D; NearBox = B; }
	}

	// 撤离点读条显示
	TArray<AActor*> Extracts;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineExtractionPoint::StaticClass(), Extracts);
	for (AActor* A : Extracts)
	{
		AGreylineExtractionPoint* EP = Cast<AGreylineExtractionPoint>(A);
		if (!EP) continue;
		float D = FVector::Dist(EP->GetActorLocation(), P->GetActorLocation());
		if (D < EP->Radius + 400.f)
		{
			bool bInside = EP->IsPlayerInside(P);
			FLinearColor BC = bInside ? C_GREEN : C_MUTED;
			Rect(CX - 280.f, 82.f, 560.f, 52.f, FLinearColor(0.04f, 0.10f, 0.06f, 0.9f));
			Border(CX - 280.f, 82.f, 560.f, 52.f, BC, 1.5f);
			Text(EP->GetStatusText(), CX, 88.f, 15, BC, true);
			if (EP->bCountdownActive && EP->CountdownRemaining > 0.f)
			{
				float Pr = 1.f - EP->CountdownRemaining / FMath::Max(1.f, EP->ChannelDuration);
				Rect(CX - 260.f, 116.f, 520.f, 10.f, FLinearColor(0.1f, 0.2f, 0.14f, 1.f));
				Rect(CX - 260.f, 116.f, 520.f * Pr, 10.f, C_GREEN);
			}
		}
	}

	// 检视卡片：右侧中部偏右
	if (P->InspectItemTimer > 0.f)
	{
		const FInventoryItem& I = P->InspectedItem;
		FLinearColor RC = GreylineData::RarityColor(I.Rarity);
		float IX = W * 0.63f, IY = 380.f, IW = 430.f, IH = 190.f;
		Rect(IX, IY, IW, IH, FLinearColor(0.06f, 0.05f, 0.08f, 0.94f));
		Border(IX, IY, IW, IH, RC, 2.5f);
		Text(TEXT("正在检视"), IX + 24.f, IY + 18.f, 14, C_MUTED);
		Text(I.Name, IX + 24.f, IY + 46.f, 22, RC);
		Text(FString::Printf(TEXT("估值：¥ %s"), *GreylineData::FormatMoney(I.TotalSellValue())), IX + 24.f, IY + 92.f, 17, C_WHITE);
		if (I.Rarity == TEXT("Red") || I.ItemId == TEXT("L_CORE"))
		{
			Text(TEXT("◆ 红运当头 · 稀世珍品 ◆"), IX + IW * 0.5f, IY + 136.f, 16, C_RED, true);
		}
	}

	// 快捷提示：顶部居中偏下，黑底金字
	if (P->QuickHintTimer > 0.f && !P->QuickHintText.IsEmpty())
	{
		Rect(CX - 260.f, CY - 180.f, 520.f, 36.f, FLinearColor(0.04f, 0.05f, 0.07f, 0.92f));
		Border(CX - 260.f, CY - 180.f, 520.f, 36.f, C_ACCENT, 1.f);
		Text(P->QuickHintText, CX, CY - 173.f, 15, C_ACCENT, true);
	}

	// 受击方向红弧、低血量边缘红框、闪光白屏
	if (P->DamageFlashTimer > 0.f)
	{
		float PCYaw = GetOwningPlayerController() ? GetOwningPlayerController()->GetControlRotation().Yaw : 0.f;
		float RelYaw = FMath::Fmod(P->LastDamageDirYaw - PCYaw + 540.f, 360.f) - 180.f;
		float RelRad = FMath::DegreesToRadians(RelYaw - 90.f);
		float Rdx = FMath::Cos(RelRad), Rdy = FMath::Sin(RelRad);
		for (int32 s = -2; s <= 2; ++s)
		{
			float A = RelRad + s * 0.07f;
			Line(CX + FMath::Cos(A) * 120.f, CY + FMath::Sin(A) * 120.f, CX + FMath::Cos(A) * 155.f, CY + FMath::Sin(A) * 155.f, FLinearColor(1.f, 0.15f, 0.12f, FMath::Clamp(P->DamageFlashTimer * 3.f, 0.f, 1.f)), 5.f);
		}
	}
	if (P->Health < 35.f && !P->IsDead())
	{
		float A = 0.22f + 0.12f * FMath::Sin((GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f) * 6.f);
		FLinearColor VCol(0.75f, 0.04f, 0.04f, A);
		Rect(0.f, 0.f, W, 26.f, VCol); Rect(0.f, H - 26.f, W, 26.f, VCol);
		Rect(0.f, 0.f, 26.f, H, VCol); Rect(W - 26.f, 0.f, 26.f, H, VCol);
	}
	if (P->FlashScreenTimer > 0.f)
	{
		float A = FMath::Clamp(P->FlashScreenTimer / 3.2f, 0.f, 0.96f);
		Rect(0.f, 0.f, W, H, FLinearColor(1.f, 1.f, 1.f, A));
	}

	// 底部极简洁键位条（非沙盒）
	if (!P->bSandboxInfiniteAmmo)
	{
		Rect(500.f, H - 38.f, 920.f, 28.f, FLinearColor(0.04f, 0.06f, 0.09f, 0.72f));
		Text(TEXT("WASD移动 Shift冲刺/屏息 C滑铲 Q/E探头 R换弹 F搜刮 Tab背包 M地图 H打药 X/V技能 G手雷 Esc暂停"), 960.f, H - 31.f, 12, C_MUTED, true);
	}
}

// ==================== 大厅 ====================

void AGreylineHUD::DrawLobby(AGreylineCharacter* P, AGreylineGameMode* GM)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (Prof) Prof->EnsureLoaded();
	if (!Prof || !P) return;

	// 半透明深色幕布，透出上方高空俯瞰港口的背景景色
	Rect(0.f, 0.f, 1920.f, 1080.f, FLinearColor(0.03f, 0.05f, 0.08f, 0.52f));
	// 顶部边框与标题
	Rect(0.f, 0.f, 1920.f, 112.f, FLinearColor(0.05f, 0.075f, 0.11f, 0.96f));
	Rect(0.f, 110.f, 1920.f, 2.f, C_ACCENT);
	Rect(36.f, 24.f, 6.f, 60.f, C_ACCENT);
	Text(TEXT("特勤处 · 灰港整备中心"), 58.f, 20.f, 34, C_WHITE);
	Text(TEXT("GREYLINE TACTICAL OPERATIONS  ·  目标：搜物资、打强敌、活着撤离"), 58.f, 66.f, 15, C_MUTED);

	// 货币与战绩
	Text(TEXT("哈夫币"), 1350.f, 26.f, 15, C_MUTED);
	Text(FString::Printf(TEXT(" %s"), *GreylineData::FormatMoney(Prof->Credits)), 1350.f, 46.f, 30, C_ACCENT);
	Text(FString::Printf(TEXT("生涯：撤离 %d/%d 局 · 击杀 %d · 最佳带出 %s"), Prof->TotalExtracts, Prof->TotalRaids, Prof->TotalKills, *GreylineData::FormatMoney(Prof->BestHaulValue)), 1350.f, 86.f, 12, C_MUTED);

	// 一级标签页（6 个分页，保留 lobby_tab tag 与旧 key）
	float TabX = 36.f;
	auto MainTab = [&](const TCHAR* Key, const TCHAR* Label, float W)
	{
		bool bSel = (LobbyTab == Key);
		Button(TEXT("lobby_tab"), Key, TabX, 122.f, W, 42.f, Label, bSel, true, 16);
		TabX += W + 10.f;
	};
	MainTab(TEXT("loadout"), TEXT("起装"), 140.f);
	MainTab(TEXT("gunsmith"), TEXT("改枪台"), 140.f);
	MainTab(TEXT("stash"), TEXT("仓库"), 110.f);
	MainTab(TEXT("shop"), TEXT("商店"), 110.f);
	MainTab(TEXT("upgrade"), TEXT("特勤处"), 140.f);
	MainTab(TEXT("archive"), TEXT("战绩图鉴"), 160.f);

	// 全局键位与设置入口
	Button(TEXT("open_settings"), TEXT(""), 1180.f, 126.f, 170.f, 42.f, TEXT("键位与设置"), false, true, 15);
	// 全局右上主行动按钮
	Button(TEXT("go_range"), TEXT(""), 1380.f, 126.f, 180.f, 46.f, TEXT("靶场试枪"), false, true, 17);
	Button(TEXT("deploy"), TEXT(""), 1578.f, 120.f, 306.f, 58.f, TEXT("开始行动  潜入灰港 "), true, true, 22);

	// 当前装备速览底栏（每一页都能看到身上穿的什么）
	Rect(0.f, 1010.f, 1920.f, 70.f, FLinearColor(0.05f, 0.075f, 0.11f, 0.97f));
	Text(FString::Printf(TEXT("当前配装：主武器1 [%s]   副武器 [%s]   手枪 [%s]   防弹衣 [%s]   头盔 [%s]"),
		*GetWeaponDisplayName(Prof->Primary1WeaponId),
		Prof->Primary2WeaponId.IsEmpty() ? TEXT("无") : *GetWeaponDisplayName(Prof->Primary2WeaponId),
		Prof->PistolWeaponId.IsEmpty() ? TEXT("无") : *GetWeaponDisplayName(Prof->PistolWeaponId),
		Prof->VestArmorId.IsEmpty() ? TEXT("无甲") : *GetItemNameByRef(TEXT("Armor"), Prof->VestArmorId, Prof->VestArmorId),
		Prof->HelmetArmorId.IsEmpty() ? TEXT("无盔") : *GetItemNameByRef(TEXT("Armor"), Prof->HelmetArmorId, Prof->HelmetArmorId)),
		36.f, 1032.f, 15, C_WHITE);

	if (LobbyTab == TEXT("loadout")) DrawLobbyLoadout(P);
	else if (LobbyTab == TEXT("gunsmith")) DrawLobbyGunsmith(P);
	else if (LobbyTab == TEXT("stash")) DrawLobbyStash(P);
	else if (LobbyTab == TEXT("shop")) DrawLobbyShop(P);
	else if (LobbyTab == TEXT("upgrade")) DrawLobbyUpgrade(P);
	else DrawLobbyArchive(P);

	if (ToastTimer > 0.f)
	{
		Rect(610.f, 956.f, 700.f, 42.f, FLinearColor(0.14f, 0.11f, 0.03f, 0.96f));
		Border(610.f, 956.f, 700.f, 42.f, C_ACCENT, 1.5f);
		Text(ToastText, 960.f, 967.f, 15, C_ACCENT, true);
	}
}

void AGreylineHUD::DrawLobbyLoadout(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;

	// 顶部红底白字提示横幅（留专门 34px 高位，不压其他文字）
	AGreylineGameMode* GM = GetGM();
	FString Notice = GM ? GM->LobbyNotice : TEXT("");
	if (!Notice.IsEmpty())
	{
		Rect(40.f, 172.f, 1840.f, 34.f, FLinearColor(0.55f, 0.08f, 0.08f, 0.96f));
		Text(Notice, 56.f, 179.f, 15, C_WHITE);
	}

	// 难度选择：读 GetDifficulties()，高亮当前 DifficultyId
	const TArray<FGreylineDifficultySpec>& Diffs = GreylineData::GetDifficulties();
	struct FDiffView { FString Id; FString Name; int64 Fee; FString Desc; };
	TArray<FDiffView> DiffViews;
	if (Diffs.Num() > 0)
	{
		for (const FGreylineDifficultySpec& D : Diffs)
		{
			FDiffView V;
			V.Id = D.diff_id; V.Name = D.display_name; V.Fee = D.entry_fee; V.Desc = D.desc;
			DiffViews.Add(V);
		}
	}
	else
	{
		DiffViews.Add({ TEXT("D_NORMAL"), TEXT("普通行动"), 0, TEXT("常规灰港守备，适合稳扎稳打积累家底") });
		DiffViews.Add({ TEXT("D_SECRET"), TEXT("机密行动"), 50000, TEXT("敌方护甲火力与精英小队加强，高级物资爆率提升") });
		DiffViews.Add({ TEXT("D_ABYSS"), TEXT("绝密行动"), 120000, TEXT("重兵与特遣猎杀小队驻守，大红爆率大幅上调") });
	}
	float DiffX = 40.f;
	for (int32 i = 0; i < DiffViews.Num(); ++i)
	{
		const FDiffView& D = DiffViews[i];
		bool bSel = (Prof->DifficultyId == D.Id);
		FString Lbl = D.Fee > 0 ? FString::Printf(TEXT("%s（门票 %s）"), *D.Name, *GreylineData::FormatMoney(D.Fee)) : FString::Printf(TEXT("%s（免费）"), *D.Name);
		Button(TEXT("sel_diff"), D.Id, DiffX, 214.f, 590.f, 50.f, Lbl, bSel, true, 15);
		DiffX += 610.f;
	}
	// 当前难度说明
	FString CurDiffDesc;
	for (const FGreylineDifficultySpec& D : Diffs)
	{
		if (D.diff_id == Prof->DifficultyId) { CurDiffDesc = FString::Printf(TEXT("AI 血量 ×%.2f · 伤害 ×%.2f · 额外小队 %d · %s"), D.ai_hp_mult, D.ai_dmg_mult, D.extra_squad_count, *D.desc); break; }
	}
	if (CurDiffDesc.IsEmpty()) CurDiffDesc = TEXT("常规灰港守备，适合稳扎稳打积累家底");
	Text(CurDiffDesc, 40.f, 272.f, 13, C_MUTED);

	// 左栏：一键起装预设
	Text(TEXT("① 一键起装预设（自动配齐武器、护具、弹药与药品）"), 40.f, 306.f, 18, C_ACCENT);
	auto KitCard = [&](float Y, const FString& Title, const FString& CostStr, const FString& Detail1, const FString& Detail2, int32 PresetIdx, const FString& Tag)
	{
		Rect(40.f, Y, 640.f, 100.f, C_PANEL);
		Border(40.f, Y, 640.f, 100.f, FLinearColor(0.30f, 0.36f, 0.44f, 1.f), 1.2f);
		Text(Title, 58.f, Y + 10.f, 18, C_WHITE);
		Text(Detail1, 58.f, Y + 42.f, 13, C_CYAN);
		Text(Detail2, 58.f, Y + 66.f, 12, C_MUTED);
		const int64 KitCosts[3] = { 45000, 128000, 295000 };
		bool bCanAfford = (PresetIdx >= 0 && PresetIdx < 3) ? (Prof->Credits >= KitCosts[PresetIdx]) : true;
		Button(Tag, FString::FromInt(PresetIdx), 500.f, Y + 20.f, 164.f, 60.f, CostStr, PresetIdx == 1, bCanAfford, 16);
	};
	KitCard(336.f, TEXT("新兵轻装 · 稳健跑刀"), TEXT("45,000"), TEXT("AR-556 + P92 + 2级甲头 + T2子弹 + 绷带急救"), TEXT("低成本熟悉地图与搜刮节奏"), 0, TEXT("kit_preset"));
	KitCard(446.f, TEXT("精英特战 · 均衡全能（推荐）"), TEXT("128,000"), TEXT("M4A1 + Vector双枪 + 3级甲头 + T3弹 + IFAK"), TEXT("中近距全能，应对精英守备与玩家节奏"), 1, TEXT("kit_preset"));
	KitCard(556.f, TEXT("重装猛攻 · 毕业火力"), TEXT("295,000"), TEXT("AK-762 + SR-25远程 + 4级重甲头 + T4弹 + 大包"), TEXT("正面硬刚首领“铁砧”与高价值区争夺"), 2, TEXT("kit_preset"));

	Rect(40.f, 672.f, 640.f, 56.f, FLinearColor(0.07f, 0.12f, 0.09f, 0.95f));
	Text(TEXT("破产了？资金不够起装随时领免费新兵包"), 58.f, 684.f, 14, C_GREEN);
	Button(TEXT("free_kit"), TEXT(""), 480.f, 680.f, 184.f, 38.f, TEXT("免费新兵补给"), false, true, 15);

	// 装备槽可卸下（武器卡下方显示已装配件 n/5）
	Text(TEXT("当前身上穿戴（可卸下回仓库）"), 40.f, 744.f, 16, C_ACCENT);
	struct FSlotInfo { int32 Slot; FString Name; FString Cur; bool bWeapon; };
	FString VestN = Prof->VestArmorId.IsEmpty() ? TEXT("无") : GetItemNameByRef(TEXT("Armor"), Prof->VestArmorId, Prof->VestArmorId);
	FString HelmN = Prof->HelmetArmorId.IsEmpty() ? TEXT("无") : GetItemNameByRef(TEXT("Armor"), Prof->HelmetArmorId, Prof->HelmetArmorId);
	TArray<FSlotInfo> Slots = {
		{1, TEXT("主武器1"), GetWeaponDisplayName(Prof->Primary1WeaponId), true},
		{2, TEXT("副武器2"), Prof->Primary2WeaponId.IsEmpty() ? TEXT("空槽") : GetWeaponDisplayName(Prof->Primary2WeaponId), true},
		{3, TEXT("手枪"), Prof->PistolWeaponId.IsEmpty() ? TEXT("空槽") : GetWeaponDisplayName(Prof->PistolWeaponId), true},
		{4, TEXT("防弹衣"), VestN, false},
		{5, TEXT("头盔"), HelmN, false}
	};
	for (int32 i = 0; i < Slots.Num(); ++i)
	{
		float SX = 40.f + (i % 3) * 216.f, SY = 772.f + (i / 3) * 76.f;
		Rect(SX, SY, 204.f, 66.f, C_PANEL);
		Text(Slots[i].Name, SX + 12.f, SY + 8.f, 13, C_MUTED);
		FString V = Slots[i].Cur;
		if (V.Len() > 10) V = V.Left(10);
		Text(V, SX + 12.f, SY + 30.f, 14, C_WHITE);
		if (Slots[i].bWeapon && Slots[i].Slot >= 1 && Slots[i].Slot <= 3)
		{
			int32 AttN = Prof->GetAttachmentsForSlot(Slots[i].Slot).Num();
			Text(FString::Printf(TEXT("配件 %d/5"), AttN), SX + 12.f, SY + 48.f, 11, C_CYAN);
		}
		if (!Slots[i].Cur.IsEmpty() && Slots[i].Cur != TEXT("无") && Slots[i].Cur != TEXT("空槽"))
		{
			Button(TEXT("unequip_slot"), FString::FromInt(Slots[i].Slot), SX + 150.f, SY + 32.f, 48.f, 28.f, TEXT("卸下"), false, true, 12);
		}
	}

	// 右栏：干员选择（循环全部干员，3×2 紧凑卡）
	Text(TEXT("② 选择行动干员（被动与 X / V 战术技能）"), 760.f, 306.f, 18, C_ACCENT);
	const TArray<FGreylineOperatorSpec>& Ops = GreylineData::GetOperators();
	for (int32 i = 0; i < Ops.Num(); ++i)
	{
		const FGreylineOperatorSpec& O = Ops[i];
		float OX = 760.f + (i % 3) * 362.f, OY = 336.f + (i / 3) * 156.f;
		float OW = 352.f, OH = 146.f;
		bool bSel = (Prof->OperatorId == O.operator_id);
		Rect(OX, OY, OW, OH, bSel ? FLinearColor(0.14f, 0.13f, 0.07f, 0.97f) : C_PANEL);
		Border(OX, OY, OW, OH, bSel ? C_ACCENT : FLinearColor(0.30f, 0.36f, 0.44f, 1.f), bSel ? 3.f : 1.5f);
		Text(O.display_name, OX + 18.f, OY + 12.f, 19, bSel ? C_ACCENT : C_WHITE);
		if (bSel) Text(TEXT("当前出战"), OX + OW - 96.f, OY + 16.f, 13, C_GREEN);
		Text(FString::Printf(TEXT("被动：移速 +%d%%"), (int32)FMath::RoundToInt((O.speed_mult - 1.f) * 100.f)), OX + 18.f, OY + 44.f, 13, C_CYAN);
		Text(FString::Printf(TEXT("[X] %s  CD %ds"), *O.skill1_name, (int32)O.skill1_cd), OX + 18.f, OY + 72.f, 12, C_WHITE);
		Text(FString::Printf(TEXT("[V] %s  CD %ds"), *O.skill2_name, (int32)O.skill2_cd), OX + 18.f, OY + 94.f, 12, C_WHITE);
		Button(TEXT("op_select"), O.operator_id, OX + 60.f, OY + 114.f, OW - 120.f, 26.f, bSel ? TEXT("已出战") : TEXT("出战此干员"), bSel, true, 12);
	}

	// 右下行动指南卡
	Rect(760.f, 660.f, 1116.f, 292.f, C_PANEL);
	Rect(760.f, 660.f, 1116.f, 3.f, C_ACCENT);
	Text(TEXT("③ 搜打撤行动简报（新手 1 分钟上手）"), 786.f, 676.f, 20, C_ACCENT);
	TArray<FString> Guide = {
		TEXT("1. 玩法只有一件事：搜打撤。带装备空降灰港，翻箱倒柜找高价值物资，活着走到撤离绿圈读条即可把战利品带回仓库卖钱。"),
		TEXT("2. 死亡惩罚与保底：阵亡后背包物资和穿戴装备会丢失！但“安全箱”里的物品 100% 保留 —— 摸到金条/门禁卡第一时间塞进安全箱。"),
		TEXT("3. 撤离方式（按 M 看地图绿点）：常驻公路撤离点随到随走；拉闸点需先去开关拉闸开启；轻载撤离要求总负重 ≤ 35kg。"),
		TEXT("4. 时间限制：单局 15 分钟。超时未撤离判“迷失”同样丢失非安全箱物资；拉闸开启会全图播报并引来周边 AI 注意。"),
		TEXT("5. 战斗与枪感：Shift 冲刺，冲刺中按 C/Ctrl 触发滑铲，滑铲中按空格跳铲；右键开镜、Shift 屏息稳枪、Q/E 探头、F4 靶场换枪。"),
		TEXT("6. 弹甲穿透规则：子弹穿透 T1–T5 对抗护甲 T1–T5。高级甲防低级弹很强，打高级兵/首领要带 T3 以上穿甲弹或专打四肢。")
	};
	for (int32 i = 0; i < Guide.Num(); ++i)
	{
		const FString& Full = Guide[i];
		int32 Cut = Full.Len();
		FString Acc = TEXT("");
		for (int32 c = 0; c < Full.Len(); ++c)
		{
			FString Cand = Acc + Full.Mid(c, 1);
			if (TextWidthApprox(Cand, 12) > 1040.f) { Cut = c; break; }
			Acc = Cand;
		}
		if (Cut >= Full.Len())
		{
			Text(Full, 786.f, 712.f + i * 40.f, 12, C_WHITE);
		}
		else
		{
			int32 L1Len = Cut;
			while (L1Len > 4 && FString(TEXT("，。、；：！？）》】")).Contains(Full.Mid(L1Len, 1))) L1Len--;
			Text(Full.Mid(0, L1Len), 786.f, 712.f + i * 40.f, 12, C_WHITE);
			Text(Full.Mid(L1Len), 796.f, 712.f + i * 40.f + 18.f, 12, C_MUTED);
		}
	}
}

// ==================== 改枪台 ====================

static FString SlotWeaponIdOf(UGreylineProfileSubsystem* Prof, int32 Slot)
{
	if (Slot == 1) return Prof->Primary1WeaponId;
	if (Slot == 2) return Prof->Primary2WeaponId;
	return Prof->PistolWeaponId;
}

void AGreylineHUD::DrawLobbyGunsmith(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;

	Text(TEXT("改枪台 · 选枪槽位 → 选配件槽 → 购买安装 / 卸下（换下按回收价折算退款）"), 40.f, 176.f, 20, C_ACCENT);

	// 上方 3 个枪槽
	for (int32 s = 1; s <= 3; ++s)
	{
		FString Wid = SlotWeaponIdOf(Prof, s);
		FGreylineWeaponRow Wrow;
		bool bW = GreylineData::FindWeapon(Wid, Wrow);
		FString Lbl = FString::Printf(TEXT("槽 %d：%s"), s, Wid.IsEmpty() ? TEXT("空槽") : *GetWeaponDisplayName(Wid));
		Button(TEXT("gs_slot"), FString::FromInt(s), 40.f + (s - 1) * 300.f, 216.f, 280.f, 46.f, Lbl, GS_Slot == s, true, 14);
	}

	FString Wid = SlotWeaponIdOf(Prof, GS_Slot);
	FGreylineWeaponRow Wrow;
	bool bW = GreylineData::FindWeapon(Wid, Wrow);
	FString Caliber = bW ? Wrow.caliber : TEXT("-");
	Text(FString::Printf(TEXT("当前槽位：%s  ·  口径 %s"), Wid.IsEmpty() ? TEXT("无武器") : *GetWeaponDisplayName(Wid), *Caliber), 960.f, 228.f, 14, C_CYAN);

	// 槽位分类按钮
	const TArray<FString> SlotNames = GreylineGunsmith::GetSlotNames();
	float CatX = 40.f;
	for (const FString& SN : SlotNames)
	{
		Button(TEXT("gs_catslot"), SN, CatX, 276.f, 170.f, 40.f, GreylineGunsmith::SlotDisplayName(SN), GS_CatSlot == SN, true, 14);
		CatX += 180.f;
	}

	// 左侧：当前槽位已装 5 槽
	Rect(40.f, 332.f, 560.f, 420.f, C_PANEL);
	Text(TEXT("已装配件"), 60.f, 348.f, 17, C_ACCENT);
	TArray<FString> Installed = Prof->GetAttachmentsForSlot(GS_Slot);
	for (int32 i = 0; i < SlotNames.Num(); ++i)
	{
		FString SN = SlotNames[i];
		FString InstalledName = TEXT("未安装");
		for (const FString& Aid : Installed)
		{
			FGreylineAttachmentRow Row;
			if (GreylineGunsmith::FindAttachment(Aid, Row) && Row.slot == SN)
			{
				InstalledName = Row.display_name;
				break;
			}
		}
		float RY = 384.f + i * 68.f;
		Rect(60.f, RY, 520.f, 56.f, C_PANEL_LIGHT);
		Text(GreylineGunsmith::SlotDisplayName(SN), 76.f, RY + 10.f, 14, C_MUTED);
		Text(InstalledName, 76.f, RY + 32.f, 15, InstalledName == TEXT("未安装") ? C_MUTED : C_WHITE);
	}

	// 右侧：候选配件列表（分页）
	Rect(630.f, 332.f, 1250.f, 420.f, C_PANEL);
	if (Wid.IsEmpty())
	{
		Text(TEXT("该槽位暂无武器，请先在【起装】页装备枪械。"), 660.f, 400.f, 16, C_MUTED);
		return;
	}

	TArray<FGreylineAttachmentRow> All = GreylineGunsmith::GetAttachments();
	TArray<FGreylineAttachmentRow> Candidates;
	for (const FGreylineAttachmentRow& R : All)
	{
		if (R.slot != GS_CatSlot) continue;
		if (!GreylineGunsmith::IsAttachmentCompatible(R.attach_id, Wid)) continue;
		Candidates.Add(R);
	}
	const int32 PerPage = 6;
	int32 MaxPage = FMath::Max(0, (Candidates.Num() - 1) / PerPage);
	GS_Page = FMath::Clamp(GS_Page, 0, MaxPage);
	Text(FString::Printf(TEXT("可选配件 %d 件 · 第 %d / %d 页"), Candidates.Num(), GS_Page + 1, MaxPage + 1), 660.f, 348.f, 14, C_MUTED);
	Button(TEXT("gs_page"), TEXT("-1"), 1480.f, 342.f, 120.f, 34.f, TEXT("上一页"), false, GS_Page > 0, 13);
	Button(TEXT("gs_page"), TEXT("1"), 1610.f, 342.f, 120.f, 34.f, TEXT("下一页"), false, GS_Page < MaxPage, 13);

	int32 Start = GS_Page * PerPage;
	for (int32 i = 0; i < PerPage; ++i)
	{
		int32 Idx = Start + i;
		if (Idx >= Candidates.Num()) break;
		const FGreylineAttachmentRow& R = Candidates[Idx];
		float RY = 392.f + i * 58.f;
		Rect(660.f, RY, 1190.f, 50.f, C_PANEL_LIGHT);
		bool bInstalled = Installed.Contains(R.attach_id);
		Text(R.display_name, 678.f, RY + 8.f, 15, bInstalled ? C_ACCENT : C_WHITE);
		FString Desc = R.desc;
		if (Desc.Len() > 30) Desc = Desc.Left(30);
		Text(Desc, 678.f, RY + 30.f, 12, C_MUTED);
		int64 Net = Prof->GetAttachmentNetCost(GS_Slot, R.attach_id);
		Text(FString::Printf(TEXT("净花费 %s"), *GreylineData::FormatMoney(Net)), 1180.f, RY + 16.f, 14, C_CYAN);
		Button(TEXT("gs_buy"), R.attach_id, 1340.f, RY + 8.f, 170.f, 34.f, bInstalled ? TEXT("已安装") : TEXT("购买并安装"), true, !bInstalled, 13);
		Button(TEXT("gs_remove"), R.slot, 1530.f, RY + 8.f, 130.f, 34.f, TEXT("卸下"), false, bInstalled, 13);
	}

	// 底部：当前改枪综合效果 + 去靶场试枪
	FString Summary = GreylineGunsmith::BuildSummaryText(Installed, Wid);
	Rect(40.f, 776.f, 1250.f, 110.f, C_PANEL);
	Text(TEXT("当前枪改枪效果"), 60.f, 792.f, 16, C_ACCENT);
	Text(Summary.IsEmpty() ? TEXT("（暂无配件，基础性能）") : Summary, 60.f, 826.f, 15, C_WHITE);
	Button(TEXT("go_range"), TEXT(""), 1340.f, 796.f, 540.f, 64.f, TEXT("去靶场试枪（无限弹药）"), false, true, 18);
}

// ==================== 仓库 ====================

void AGreylineHUD::DrawLobbyStash(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;
	Text(TEXT("特勤仓库（点击物品格子查看详情 / 装备 / 出售；右键可快速装备或出售）"), 40.f, 176.f, 19, C_ACCENT);
	Text(FString::Printf(TEXT("仓库容量 %d × %d 格 · 占用物品 %d 组"), Prof->StashBag.GridW, Prof->StashBag.GridH, Prof->StashBag.Items.Num()), 40.f, 210.f, 13, C_MUTED);

	DrawBagGrid(Prof->StashBag, 48.f, 242.f, 38.f, SelectedStashUid, TEXT("sel_stash"), TEXT("Stash"), false);

	// 右侧详情与批量操作
	float PX = 880.f;
	Rect(PX, 184.f, 990.f, 180.f, C_PANEL);
	Button(TEXT("sell_all_loot"), TEXT(""), PX + 18.f, 198.f, 270.f, 44.f, TEXT("一键出售所有战利品"), true, true, 16);
	Button(TEXT("upgrade_stash"), TEXT(""), PX + 302.f, 198.f, 210.f, 44.f, TEXT("升级仓库扩容"), false, true, 16);
	Button(TEXT("upgrade_safe"), TEXT(""), PX + 526.f, 198.f, 230.f, 44.f, TEXT("升级安全箱(防死)"), false, true, 16);
	Text(TEXT("安全箱里的物资阵亡也带得回来！摸到金条/门禁卡第一件事塞进安全箱。"), PX + 20.f, 262.f, 15, C_GREEN);

	// 选中物品详情
	const FInventoryItem* Sel = nullptr;
	if (!SelectedStashUid.IsEmpty())
	{
		FGuid G;
		if (FGuid::Parse(SelectedStashUid, G)) Sel = Prof->StashBag.FindByUid(G);
	}
	if (Sel)
	{
		Text(FString::Printf(TEXT("已选：%s  ×%d"), *Sel->Name, Sel->Stack), PX + 20.f, 298.f, 19, GreylineData::RarityColor(Sel->Rarity));
		FString Extra;
		if (Sel->Kind == TEXT("Ammo"))
		{
			FGreylineAmmoRow AR;
			if (GreylineData::FindAmmo(Sel->RefId, AR)) Extra = FString::Printf(TEXT("穿甲等级 T%d · 基础肉伤 %s · 口径 %s"), AR.pen_tier, *FString::SanitizeFloat(AR.base_damage, 0), *AR.caliber);
		}
		else if (Sel->Kind == TEXT("Armor")) Extra = GetItemNameByRef(TEXT("Armor"), Sel->RefId, TEXT(""));
		else if (Sel->Kind == TEXT("Med")) Extra = FString::Printf(TEXT("使用后恢复 %s 生命"), *FString::SanitizeFloat(Sel->HealAmount, 0));
		else if (Sel->Kind == TEXT("Weapon")) Extra = TEXT("枪械：点击右侧按钮装备到主武器1槽位");
		Text(Extra, PX + 20.f, 328.f, 13, C_MUTED);
		if (Sel->Kind == TEXT("Weapon") || Sel->Kind == TEXT("Armor"))
		{
			Button(TEXT("equip_stash"), Sel->Uid.ToString(), PX + 640.f, 284.f, 160.f, 44.f, TEXT("装备上身"), true, true, 15);
		}
		Button(TEXT("sell_stash"), Sel->Uid.ToString(), PX + 812.f, 284.f, 156.f, 44.f, FString::Printf(TEXT("出售 +%s"), *GreylineData::FormatMoney(Sel->TotalSellValue())), false, true, 13);
	}
	else
	{
		Text(TEXT("提示：点击左侧任意物品格可装备枪械/护甲或出售单件。"), PX + 20.f, 300.f, 15, C_MUTED);
	}

	// 安全箱展示与说明（底部右侧）
	float SY = 404.f;
	Rect(PX - 8.f, SY - 8.f, 960.f, 208.f, FLinearColor(0.04f, 0.06f, 0.09f, 0.90f));
	Border(PX - 8.f, SY - 8.f, 960.f, 208.f, FLinearColor(0.30f, 0.36f, 0.44f, 0.9f), 1.2f);
	Text(TEXT("你的随身安全箱（跨局保留，阵亡不掉）"), PX, SY, 18, C_ACCENT);
	DrawBagGrid(Prof->SafeBag, PX + 8.f, SY + 34.f, 34.f, TEXT(""), TEXT(""), TEXT("Safe"), true);
	Text(FString::Printf(TEXT("安全箱等级 %d：%d × %d 格"), Prof->SafeLevel, Prof->SafeBag.GridW, Prof->SafeBag.GridH), PX + 160.f, SY + 52.f, 14, C_WHITE);
	Text(TEXT("玩法建议：把最贵的小件（金条、门禁卡、实验芯片）"), PX + 160.f, SY + 86.f, 13, C_MUTED);
	Text(TEXT("放进安全箱；扩容安全箱是长期最值得的投资。"), PX + 160.f, SY + 110.f, 13, C_MUTED);

	// 图例
	Text(TEXT("稀有度颜色："), PX, SY + 210.f, 14, C_MUTED);
	float LX = PX + 104.f;
	const TCHAR* RNames[5] = { TEXT("普通"), TEXT("精良"), TEXT("稀有"), TEXT("史诗"), TEXT("大红") };
	const TCHAR* RIds[5] = { TEXT("Common"), TEXT("Uncommon"), TEXT("Rare"), TEXT("Epic"), TEXT("Red") };
	for (int i = 0; i < 5; ++i)
	{
		Rect(LX, SY + 212.f, 16.f, 16.f, GreylineData::RarityColor(RIds[i]));
		Text(RNames[i], LX + 22.f, SY + 210.f, 14, C_WHITE);
		LX += 116.f;
	}
}

// ==================== 商店 ====================

void AGreylineHUD::DrawLobbyShop(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;

	float TX = 40.f;
	auto ShopTabBtn = [&](const TCHAR* Key, const TCHAR* Label, float W)
	{
		Button(TEXT("shop_tab"), Key, TX, 180.f, W, 38.f, Label, ShopFilter == Key, true, 15);
		TX += W + 8.f;
	};
	ShopTabBtn(TEXT("All"), TEXT("全部"), 90.f);
	ShopTabBtn(TEXT("Weapon"), TEXT("枪械"), 96.f);
	ShopTabBtn(TEXT("Ammo"), TEXT("弹药整盒"), 120.f);
	ShopTabBtn(TEXT("Armor"), TEXT("防具"), 96.f);
	ShopTabBtn(TEXT("Med"), TEXT("医疗用品"), 116.f);

	// 分页
	TArray<FGreylineItemRow> List;
	for (const FGreylineItemRow& R : GreylineData::GetItems())
	{
		if (R.buy_price <= 0) continue;
		if (ShopFilter != TEXT("All") && R.kind != ShopFilter) continue;
		List.Add(R);
	}
	const int32 PerPage = 12;
	int32 MaxPage = FMath::Max(0, (List.Num() - 1) / PerPage);
	ShopPage = FMath::Clamp(ShopPage, 0, MaxPage);

	Text(FString::Printf(TEXT("商品 %d 件 · 第 %d / %d 页"), List.Num(), ShopPage + 1, MaxPage + 1), 1150.f, 188.f, 14, C_MUTED);
	Button(TEXT("shop_page"), TEXT("-1"), 1350.f, 178.f, 110.f, 38.f, TEXT("上一页"), false, ShopPage > 0, 15);
	Button(TEXT("shop_page"), TEXT("1"), 1472.f, 178.f, 110.f, 38.f, TEXT("下一页"), false, ShopPage < MaxPage, 15);
	Text(TEXT("提示：商店弹药按整盒60发报价；买回的装备进【特勤仓库】，可在仓库点装备或直接穿走。"), 40.f, 226.f, 13, C_GREEN);

	int32 StartIdx = ShopPage * PerPage;
	for (int32 i = 0; i < PerPage; ++i)
	{
		int32 Idx = StartIdx + i;
		if (Idx >= List.Num()) break;
		const FGreylineItemRow& R = List[Idx];
		float CX = 40.f + (i % 3) * 620.f;
		float CY = 256.f + (i / 3) * 182.f;
		Rect(CX, CY, 600.f, 170.f, C_PANEL);
		FLinearColor RC = GreylineData::RarityColor(R.rarity);
		Rect(CX, CY, 6.f, 170.f, RC);
		Border(CX, CY, 600.f, 170.f, FLinearColor(0.25f, 0.30f, 0.38f, 0.9f), 1.f);

		Text(R.display_name, CX + 20.f, CY + 12.f, 18, C_WHITE);
		Rect(CX + 482.f, CY + 14.f, 98.f, 26.f, FLinearColor(RC.R * 0.3f, RC.G * 0.3f, RC.B * 0.3f, 1.f));
		Text(R.kind, CX + 531.f, CY + 19.f, 12, RC, true);

		FString Spec1, Spec2;
		int64 Price = R.buy_price;
		if (R.kind == TEXT("Weapon"))
		{
			FGreylineWeaponRow W;
			if (GreylineData::FindWeapon(R.ref_id, W))
			{
				Spec1 = FString::Printf(TEXT("口径 %s · 弹匣 %d 发 · 射速 %d RPM"), *W.caliber, W.mag_size, W.rpm);
				Spec2 = FString::Printf(TEXT("开镜 %dms · 最优射程 %dm · 占格 %d×%d"), (int32)W.ads_time_ms, (int32)W.optimal_range_m, R.grid_w, R.grid_h);
			}
		}
		else if (R.kind == TEXT("Ammo"))
		{
			FGreylineAmmoRow A;
			if (GreylineData::FindAmmo(R.ref_id, A))
			{
				Spec1 = FString::Printf(TEXT("穿甲等级 T%d · 单发肉伤 %s · 口径 %s"), A.pen_tier, *FString::SanitizeFloat(A.base_damage, 0), *A.caliber);
				Spec2 = FString::Printf(TEXT("整盒 %d 发入仓（高穿甲弹打高级甲必备）"), R.max_stack);
			}
			Price = (int64)R.buy_price * R.max_stack;
		}
		else if (R.kind == TEXT("Armor"))
		{
			FGreylineArmorRow AR;
			if (GreylineData::FindArmor(R.ref_id, AR))
			{
				Spec1 = FString::Printf(TEXT("等级 T%d 护具 · 耐久 %d · 移速系数 %s"), AR.armor_tier, AR.durability, *FString::SanitizeFloat(AR.move_speed_mult, 2));
				Spec2 = (AR.slot == TEXT("Helmet")) ? TEXT("部位：头部防护（护头但不护四肢）") : TEXT("部位：躯干胸腹防护");
			}
		}
		else if (R.kind == TEXT("Med"))
		{
			Spec1 = FString::Printf(TEXT("恢复生命 %s"), *FString::SanitizeFloat(R.heal_amount, 0));
			Spec2 = TEXT("在背包或局内按 H 一键打药");
		}
		Text(Spec1, CX + 20.f, CY + 52.f, 14, C_CYAN);
		Text(Spec2, CX + 20.f, CY + 76.f, 13, C_MUTED);
		Text(FString::Printf(TEXT("重量 %s kg · 占格 %d×%d"), *FString::SanitizeFloat(R.weight_kg, 1), R.grid_w, R.grid_h), CX + 20.f, CY + 102.f, 12, C_MUTED);

		Text(FString::Printf(TEXT(" %s"), *GreylineData::FormatMoney(Price)), CX + 20.f, CY + 128.f, 18, C_ACCENT);
		Button(TEXT("buy_item"), R.item_id, CX + 390.f, CY + 118.f, 190.f, 40.f, TEXT("购买放入仓库"), true, Prof->Credits >= Price, 15);
	}
}

// ==================== 特勤处升级 ====================

void AGreylineHUD::DrawLobbyUpgrade(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;
	Text(TEXT("特勤处设施升级（永久生效，存入本地档案）"), 40.f, 176.f, 22, C_ACCENT);

	struct FUpgView { int32 Kind; FString Title; FString Desc; };
	TArray<FUpgView> Rows = {
		{0, TEXT("主背包扩容"), TEXT("每级扩大主背包格位空间")},
		{1, TEXT("安全箱扩容"), TEXT("阵亡保留，高价值投资")},
		{2, TEXT("特勤仓库扩容"), TEXT("扩充格位存更多战利品")},
		{3, TEXT("训练中心"), TEXT("移速 +2%/级 跑刀更灵活")},
		{4, TEXT("医疗站"), TEXT("每级最大生命 +5")}
	};
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		int32 Kind = Rows[i].Kind;
		float CX = 40.f + (i % 3) * 620.f;
		float CY = 230.f + (i / 3) * 230.f;
		int32 Lv = Prof->GetUpgradeLevel(Kind);
		int32 MaxLv = Prof->GetUpgradeMaxLevel(Kind);
		int64 Cost = Prof->GetUpgradeCost(Kind);
		bool bMax = (Lv >= MaxLv);
		bool bCan = !bMax && Prof->Credits >= Cost;

		Rect(CX, CY, 600.f, 200.f, C_PANEL);
		Rect(CX, CY, 6.f, 200.f, C_ACCENT);
		Text(Rows[i].Title, CX + 30.f, CY + 26.f, 22, C_WHITE);
		Text(FString::Printf(TEXT("等级 Lv.%d / %d"), Lv, MaxLv), CX + 30.f, CY + 66.f, 16, C_CYAN);
		Text(Rows[i].Desc, CX + 30.f, CY + 100.f, 13, C_MUTED);
		FString CostStr = bMax ? TEXT("已满级") : FString::Printf(TEXT("%s"), *GreylineData::FormatMoney(Cost));
		Button(TEXT("upg"), FString::FromInt(Kind), CX + 320.f, CY + 70.f, 240.f, 70.f, CostStr, !bMax, bCan, 18);
	}
}

// ==================== 战绩图鉴 ====================

void AGreylineHUD::DrawLobbyArchive(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!Prof) return;

	// 左栏：生涯总览
	Rect(40.f, 176.f, 430.f, 780.f, C_PANEL);
	Text(TEXT("生涯总览"), 60.f, 196.f, 20, C_ACCENT);
	int64 StashValue = Prof->StashBag.GetTotalSellValue();
	int64 TotalAsset = Prof->Credits + StashValue;
	int32 Raids = Prof->TotalRaids;
	int32 Extracts = Prof->TotalExtracts;
	int32 Deaths = Prof->TotalDeaths;
	int32 ExtractRate = Raids > 0 ? Extracts * 100 / Raids : 0;

	struct FStatRow { FString Label; FString Value; FLinearColor Col; };
	TArray<FStatRow> Stats = {
		{ TEXT("总资产（哈夫币 + 仓库估值）"), GreylineData::FormatMoney(TotalAsset), C_ACCENT },
		{ TEXT("哈夫币"), GreylineData::FormatMoney(Prof->Credits), C_WHITE },
		{ TEXT("总行动场次"), FString::FromInt(Raids), C_WHITE },
		{ TEXT("成功撤离"), FString::Printf(TEXT("%d 局（撤离率 %d%%）"), Extracts, ExtractRate), C_GREEN },
		{ TEXT("总击杀"), FString::FromInt(Prof->TotalKills), C_WHITE },
		{ TEXT("总阵亡 / 迷失"), FString::FromInt(Deaths), C_RED },
		{ TEXT("历史最佳单局带出"), GreylineData::FormatMoney(Prof->BestHaulValue), C_ACCENT }
	};
	for (int32 i = 0; i < Stats.Num(); ++i)
	{
		float RY = 246.f + i * 84.f;
		Text(Stats[i].Label, 60.f, RY, 14, C_MUTED);
		Text(Stats[i].Value, 60.f, RY + 28.f, 20, Stats[i].Col);
	}

	// 中上：最近 10 局战绩列表
	Rect(500.f, 176.f, 640.f, 430.f, C_PANEL);
	Text(TEXT("最近 10 局行动"), 520.f, 196.f, 20, C_ACCENT);

	// 解析 Prof->GetRaidHistoryJson()
	TArray<FString> Rows;
	TArray<FLinearColor> RowCols;
	TSharedPtr<FJsonValue> RootVal;
	{
		FString Json = Prof->GetRaidHistoryJson();
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
		if (FJsonSerializer::Deserialize(Reader, RootVal) && RootVal.IsValid() && RootVal->Type == EJson::Array)
		{
			const TArray<TSharedPtr<FJsonValue>>& Arr = RootVal->AsArray();
			for (int32 i = 0; i < Arr.Num() && i < 10; ++i)
			{
				const TSharedPtr<FJsonObject>* Obj = nullptr;
				if (!Arr[i]->TryGetObject(Obj) || !Obj || !*Obj) continue;
				FJsonObject& O = **Obj;
				FString Time = O.GetStringField(TEXT("time"));
				FString Result = O.GetStringField(TEXT("result"));
				FString Title = O.GetStringField(TEXT("title"));
				int64 Haul = (int64)O.GetNumberField(TEXT("haul"));
				int32 Kills = (int32)O.GetNumberField(TEXT("kills"));
				double Sec = O.GetNumberField(TEXT("seconds"));
				int32 Mm = (int32)Sec / 60, Ss = (int32)Sec % 60;
				bool bWin = (Result == TEXT("EXTRACT_SUCCESS"));
				FString ShortTitle = Title.Left(4);
				FString Line = FString::Printf(TEXT("%s  %s  带出 %s  击杀 %d  %02d:%02d"), *Time, *ShortTitle, *GreylineData::FormatMoney(Haul), Kills, Mm, Ss);
				Rows.Add(Line);
				RowCols.Add(bWin ? C_GREEN : C_RED);
			}
		}
	}
	if (Rows.Num() == 0)
	{
		Text(TEXT("暂无行动记录，去灰港打第一局吧"), 520.f, 250.f, 16, C_MUTED);
	}
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		float RY = 240.f + i * 36.f;
		Rect(520.f, RY - 4.f, 600.f, 30.f, C_PANEL_LIGHT);
		Text(Rows[i], 532.f, RY + 3.f, 13, RowCols[i]);
	}

	// 下半：大红收藏图鉴网格
	Rect(1170.f, 176.f, 710.f, 780.f, C_PANEL);
	Text(TEXT("大红收藏图鉴"), 1190.f, 196.f, 20, C_ACCENT);

	TArray<FGreylineItemRow> RedItems;
	for (const FGreylineItemRow& R : GreylineData::GetItems())
	{
		if (R.rarity == TEXT("Red") && R.kind != TEXT("Keycard")) RedItems.Add(R);
	}
	int32 Cols = 4;
	for (int32 i = 0; i < RedItems.Num() && i < 16; ++i)
	{
		const FGreylineItemRow& R = RedItems[i];
		bool bGot = Prof->RedCodexIds.Contains(R.item_id);
		float CX = 1190.f + (i % Cols) * 170.f;
		float CY = 240.f + (i / Cols) * 172.f;
		Rect(CX, CY, 160.f, 156.f, bGot ? FLinearColor(0.16f, 0.07f, 0.07f, 0.95f) : C_PANEL_LIGHT);
		Border(CX, CY, 160.f, 156.f, bGot ? C_RED : FLinearColor(0.25f, 0.28f, 0.32f, 1.f), 1.5f);
		Text(bGot ? R.display_name : TEXT("? ? ?"), CX + 10.f, CY + 14.f, 14, bGot ? C_WHITE : C_MUTED);
		Text(bGot ? GreylineData::FormatMoney(R.sell_value) : TEXT("未解锁"), CX + 10.f, CY + 54.f, 13, bGot ? C_ACCENT : C_MUTED);
		if (!bGot) Text(TEXT("未在带出物资中发现"), CX + 10.f, CY + 104.f, 10, C_MUTED);
		else Text(TEXT("已收入大红图鉴"), CX + 10.f, CY + 104.f, 11, C_GREEN);
	}
}

// ==================== 搜刮 / 背包面板 ====================

void AGreylineHUD::DrawLootOrBagModal(AGreylineCharacter* P)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!P || !Prof) return;

	Rect(0.f, 0.f, 1920.f, 1080.f, FLinearColor(0.02f, 0.03f, 0.05f, 0.78f));

	bool bLoot = P->UiMode == 3;
	Rect(32.f, 24.f, 1856.f, 1012.f, C_BG);
	Border(32.f, 24.f, 1856.f, 1012.f, FLinearColor(0.30f, 0.36f, 0.44f, 1.f), 2.f);
	Text(bLoot ? TEXT("搜刮物资容器") : TEXT("背包 · 战利品管理"), 56.f, 44.f, 26, C_WHITE);
	Text(FString::Printf(TEXT("背包估值 %s"), *GreylineData::FormatMoney(P->GetCarriedLootValue())), 56.f, 84.f, 15, C_ACCENT);

	auto FitLabelWidth = [this](const FString& S, float MaxPx, int32 FS) -> FString { FString A; for (TCHAR Ch : S) { FString C = A + FString(1, &Ch); if (!A.IsEmpty() && TextWidthApprox(C, FS) > MaxPx) break; A = C; } return A.IsEmpty() ? S.Left(1) : A; };
	// 左：背包三格（动态纵向排布，绝不重叠）
	float CellL = 26.f;
	float MainY = 134.f;
	float RigY = MainY + P->MainBag.GridH * CellL + 30.f;
	float SafeLabelY = RigY + P->RigBag.GridH * CellL + 18.f;
	float SafeY = SafeLabelY + 24.f;
	Text(FString::Printf(TEXT("主背包 %dx%d"), P->MainBag.GridW, P->MainBag.GridH), 60.f, MainY - 24.f, 14, C_MUTED);
	DrawBagGrid(P->MainBag, 60.f, MainY, CellL, P->SelectedBagItemUidStr, TEXT("sel_bag"), TEXT("Main"), false);
	Text(FString::Printf(TEXT("胸挂 %dx%d"), P->RigBag.GridW, P->RigBag.GridH), 60.f, RigY - 22.f, 14, C_MUTED);
	DrawBagGrid(P->RigBag, 60.f, RigY, CellL, P->SelectedBagItemUidStr, TEXT("sel_bag"), TEXT("Rig"), false);
	Text(TEXT("安全箱（死亡也保留）"), 60.f, SafeLabelY, 14, C_ACCENT);
	DrawBagGrid(P->SafeBag, 60.f, SafeY, CellL, P->SelectedBagItemUidStr, TEXT("sel_bag"), TEXT("Safe"), true);
	Button(TEXT("close_ui"), TEXT(""), 1660.f, 40.f, 200.f, 44.f, TEXT("关闭面板 [Tab]"), true, true, 15);

	// 中间：选中物品详情与操作
	float PX = 400.f, PY = 110.f;
	Rect(PX, PY, 470.f, 400.f, C_PANEL);
	Border(PX, PY, 470.f, 400.f, FLinearColor(0.28f, 0.34f, 0.42f, 1.f), 1.5f);
	Text(TEXT("选中物品"), PX + 22.f, PY + 18.f, 16, C_MUTED);
	FGuid SelGuid;
	FInventoryItem* Sel = nullptr;
	if (FGuid::Parse(P->SelectedBagItemUidStr, SelGuid))
	{
		Sel = P->MainBag.FindByUid(SelGuid);
		if (!Sel) Sel = P->RigBag.FindByUid(SelGuid);
		if (!Sel) Sel = P->SafeBag.FindByUid(SelGuid);
	}
	if (Sel)
	{
		Text(FitLabelWidth(Sel->Name, 420.f, 20), PX + 22.f, PY + 52.f, 20, GreylineData::RarityColor(Sel->Rarity));
		FString Spec;
		if (Sel->Kind == TEXT("Ammo"))
		{
			FGreylineAmmoRow A;
			if (GreylineData::FindAmmo(Sel->RefId, A)) Spec = FString::Printf(TEXT("穿甲 %d 级 · 伤害 %s · %s"), A.pen_tier, *FString::SanitizeFloat(A.base_damage, 0), *A.caliber);
		}
		else if (Sel->Kind == TEXT("Med")) Spec = FString::Printf(TEXT("医疗用品 · 恢复 %s"), *FString::SanitizeFloat(Sel->HealAmount, 0));
		else if (Sel->Kind == TEXT("Weapon")) Spec = TEXT("武器（不可丢弃已装备武器）");
		else if (Sel->Kind == TEXT("Armor")) Spec = TEXT("防具装备");
		else if (Sel->Kind == TEXT("Keycard")) Spec = FString::Printf(TEXT("门禁密钥卡 · 剩余次数 %d"), (int32)Sel->Durability);
		else Spec = TEXT("战利品 · 带出撤离后可在仓库出售换哈夫币");
		Text(FitLabelWidth(Spec, 420.f, 14), PX + 22.f, PY + 90.f, 14, C_MUTED);
		Text(FString::Printf(TEXT("估值 %s  ×%d"), *GreylineData::FormatMoney(Sel->TotalSellValue()), Sel->Stack), PX + 22.f, PY + 124.f, 15, C_ACCENT);
		Button(TEXT("use_sel_med"), TEXT(""), PX + 22.f, PY + 180.f, 205.f, 46.f, TEXT("使用药品"), false, Sel->Kind == TEXT("Med"), 15);
		Button(TEXT("to_safe"), TEXT(""), PX + 242.f, PY + 180.f, 205.f, 46.f, TEXT("放入安全箱"), false, true, 15);
		Button(TEXT("to_main"), TEXT(""), PX + 22.f, PY + 242.f, 205.f, 46.f, TEXT("放回主背包"), false, true, 15);
		Button(TEXT("drop_sel"), TEXT(""), PX + 242.f, PY + 242.f, 205.f, 46.f, TEXT("丢弃在地"), false, true, 15);
		Text(TEXT("右键物品：快捷移入安全箱/转移，绝不直接丢弃"), PX + 22.f, PY + 326.f, 12, C_MUTED);
	}
	else
	{
		Text(TEXT("点击右侧物品查看详情"), PX + 22.f, PY + 60.f, 15, C_WHITE);
		Text(TEXT("右键物品可快速转移或塞入安全箱"), PX + 22.f, PY + 96.f, 14, C_MUTED);
	}

	// 右侧/下方：搜刮列表
	if (bLoot && P->OpenedContainer)
	{
		AGreylineLootContainer* Box = P->OpenedContainer;
		Text(Box->ContainerTitle, 910.f, 524.f, 18, C_WHITE);
		Button(TEXT("take_all_loot"), TEXT(""), 1570.f, 516.f, 190.f, 42.f, TEXT("全部拿走"), true, true, 15);
		float LY = 576.f;
		for (int32 i = 0; i < Box->Items.Num(); ++i)
		{
			const FInventoryItem& It = Box->Items[i];
			if (LY > 1000.f) break;
			Rect(900.f, LY, 880.f, 44.f, C_PANEL_LIGHT);
			Rect(900.f, LY, 4.f, 44.f, GreylineData::RarityColor(It.Rarity));
			Text(It.Name, 920.f, LY + 12.f, 15, C_WHITE);
			Text(FString::Printf(TEXT("×%d"), It.Stack), 1280.f, LY + 12.f, 14, C_MUTED);
			Text(FString::Printf(TEXT("估值 %s"), *GreylineData::FormatMoney(It.TotalSellValue())), 1380.f, LY + 12.f, 14, C_ACCENT);
			Button(TEXT("take_loot_idx"), FString::FromInt(i), 1690.f, LY + 6.f, 170.f, 32.f, TEXT("拿走"), false, true, 14);
			RegisterGridHit(900.f, LY, 880.f, 44.f, It.Uid.ToString(), TEXT("Loot"));
			LY += 50.f;
		}
		if (Box->Items.Num() == 0) Text(TEXT("已被搜空"), 920.f, LY, 15, C_MUTED);
	}
	else
	{
		// 背包页：底部战利品总览与出口
		Text(TEXT("背包内物品（右键安全箱转移；丢弃会掉在地上被别人捡走）"), 900.f, 540.f, 15, C_MUTED);
		Button(TEXT("close_ui"), TEXT(""), 1560.f, 960.f, 220.f, 50.f, TEXT("关闭背包 [Tab]"), true, true, 16);
	}
}

// ==================== 战术大地图 ====================

void AGreylineHUD::DrawTacticalMap(AGreylineCharacter* P)
{
	AGreylineGameMode* GM = GetGM();
	if (!P || !GM) return;
	Rect(0.f, 0.f, 1920.f, 1080.f, FLinearColor(0.03f, 0.05f, 0.07f, 0.92f));
	Text(TEXT("战术地图 [M]"), 40.f, 28.f, 26, C_WHITE);
	Text(TEXT("绿圈=可撤离 · 橙点=钥匙房 · 紫点=破译站 · 红/金=空投 · 黄三角=你的位置朝向"), 40.f, 70.f, 14, C_MUTED);

	float MX = 80.f, MY = 110.f, MW = 1760.f, MH = 880.f;
	Rect(MX, MY, MW, MH, FLinearColor(0.10f, 0.14f, 0.18f, 1.f));

	// 世界坐标 → 面板坐标：X[-17200,17200] → [MX,MX+MW]，Y[-17200,17200] → [MY,MY+MH]
	auto WorldToMap = [&](const FVector& W) -> FVector2D
	{
		float U = (W.X + 17200.f) / 34400.f;
		float V = (W.Y + 17200.f) / 34400.f;
		return FVector2D(MX + U * MW, MY + V * MH);
	};

	// 分区色块（按世界坐标矩形）
	struct FBlock { float X1, Y1, X2, Y2; FLinearColor C; };
	TArray<FBlock> Blocks = {
		{ -16500.f, -6000.f, -5200.f, 9000.f, FLinearColor(0.16f, 0.34f, 0.38f, 0.85f) },
		{ 3500.f, -6000.f, 13500.f, 5000.f, FLinearColor(0.42f, 0.30f, 0.16f, 0.85f) },
		{ -4800.f, -3500.f, 3200.f, 9000.f, FLinearColor(0.22f, 0.28f, 0.34f, 0.80f) },
		{ -10000.f, -15500.f, 9000.f, -8500.f, FLinearColor(0.20f, 0.34f, 0.22f, 0.80f) }
	};
	for (const FBlock& B : Blocks)
	{
		FVector2D A = WorldToMap(FVector(B.X1, B.Y1, 0));
		FVector2D C2 = WorldToMap(FVector(B.X2, B.Y2, 0));
		Rect(A.X, A.Y, C2.X - A.X, C2.Y - A.Y, B.C);
	}
	// 道路十字
	FVector2D Mid = WorldToMap(FVector(0, 0, 0));
	Line(MX, Mid.Y, MX + MW, Mid.Y, FLinearColor(0.75f, 0.78f, 0.82f, 0.30f), 3.f);
	Line(Mid.X, MY, Mid.X, MY + MH, FLinearColor(0.75f, 0.78f, 0.82f, 0.30f), 3.f);

	// 撤离点
	TArray<AActor*> Extracts;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineExtractionPoint::StaticClass(), Extracts);
	for (AActor* A : Extracts)
	{
		AGreylineExtractionPoint* EP = Cast<AGreylineExtractionPoint>(A);
		if (!EP) continue;
		FVector2D P2 = WorldToMap(EP->GetActorLocation());
		bool bOk = (EP->Kind != TEXT("Switch")) || EP->bSwitchOpen || EP->WindowRemaining > 0.f;
		Rect(P2.X - 9.f, P2.Y - 9.f, 18.f, 18.f, bOk ? C_GREEN : FLinearColor(0.35f, 0.5f, 0.38f, 0.8f));
		Text(EP->DisplayName.Left(7), P2.X, P2.Y - 30.f, 12, C_WHITE, true);
	}

	// 活动标记：钥匙房 / 破译站 / 空投
	TArray<FGreylineMapMarker> Markers;
	GreylineActivities::GetMapMarkers(GetWorld(), Markers);
	float NowSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	for (const FGreylineMapMarker& M : Markers)
	{
		FVector2D P2 = WorldToMap(M.Pos);
		FLinearColor MC = C_ORANGE;
		float MS = 14.f;
		if (M.Kind == TEXT("Cipher")) { MC = C_PURPLE; MS = 14.f; }
		else if (M.Kind == TEXT("Airdrop")) { MC = (FMath::Fmod(NowSec, 1.2f) < 0.6f) ? C_RED : C_ACCENT; MS = 18.f; }
		Rect(P2.X - MS * 0.5f, P2.Y - MS * 0.5f, MS, MS, MC);
		Text(M.Label, P2.X, P2.Y + 12.f, 11, C_WHITE, true);
	}

	// 敌人红点
	for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
	{
		AGreylineEnemyAI* AI = *It;
		if (!AI || AI->IsDeadFlag()) continue;
		FVector2D P2 = WorldToMap(AI->GetActorLocation());
		Rect(P2.X - 4.f, P2.Y - 4.f, 8.f, 8.f, AI->Archetype == 2 ? C_ORANGE : C_RED);
	}

	// 玩家位置朝向
	FVector2D PP = WorldToMap(P->GetActorLocation());
	float Yaw = GetOwningPlayerController() ? GetOwningPlayerController()->GetControlRotation().Yaw : P->GetActorRotation().Yaw;
	float Rad = FMath::DegreesToRadians(Yaw);
	FVector2D Dir(FMath::Cos(Rad), FMath::Sin(Rad));
	FVector2D P1 = PP - FVector2D(Dir.Y, -Dir.X) * 10.f;
	FVector2D P2 = PP + FVector2D(Dir.Y, -Dir.X) * 10.f;
	Line(P1.X, P1.Y, PP.X + Dir.X * 22.f, PP.Y + Dir.Y * 22.f, C_ACCENT, 3.f);
	Line(P2.X, P2.Y, PP.X + Dir.X * 22.f, PP.Y + Dir.Y * 22.f, C_ACCENT, 3.f);
	Rect(PP.X - 5.f, PP.Y - 5.f, 10.f, 10.f, C_ACCENT);

	Button(TEXT("close_ui"), TEXT(""), 1620.f, 1000.f, 220.f, 50.f, TEXT("关闭地图 [M]"), true, true, 16);
}

// ==================== 设置 / 暂停菜单 ====================

void AGreylineHUD::DrawSettingsMenu(AGreylineCharacter* P, bool bInLobby)
{
	AGreylineGameMode* GM = GetGM();
	if (!P) return;

	const FLinearColor COuter(0.011f, 0.016f, 0.024f, 1.0f);
	const FLinearColor CCard(0.021f, 0.030f, 0.043f, 1.0f);
	const FLinearColor CRow(0.031f, 0.044f, 0.062f, 1.0f);
	const FLinearColor CRowHover(0.055f, 0.075f, 0.098f, 1.0f);
	const FLinearColor CLineDim(0.20f, 0.26f, 0.33f, 1.0f);

	// 对称 45° 真切角八边形面板（完全不透明深色，杜绝半透明叠灰）
	auto Chamfer = [&](float X, float Y, float W, float H, float Cut, const FLinearColor& Col)
	{
		const float Step = 2.f;
		for (float yy = 0.f; yy < H - 0.01f; yy += Step)
		{
			float hh = FMath::Min(Step, H - yy);
			float mid = yy + hh * 0.5f;
			float ins = 0.f;
			if (mid < Cut) ins = Cut - mid;
			else if (mid > H - Cut) ins = mid - (H - Cut);
			Rect(X + ins, Y + yy, FMath::Max(1.f, W - ins * 2.f), hh + (Col.A >= 0.999f ? 0.15f : 0.4f), Col);
		}
	};
	auto ChamferOutline = [&](float X, float Y, float W, float H, float Cut, const FLinearColor& Col, float Th)
	{
		Line(X + Cut, Y, X + W - Cut, Y, Col, Th);
		Line(X + W - Cut, Y, X + W, Y + Cut, Col, Th);
		Line(X + W, Y + Cut, X + W, Y + H - Cut, Col, Th);
		Line(X + W, Y + H - Cut, X + W - Cut, Y + H, Col, Th);
		Line(X + W - Cut, Y + H, X + Cut, Y + H, Col, Th);
		Line(X + Cut, Y + H, X, Y + H - Cut, Col, Th);
		Line(X, Y + H - Cut, X, Y + Cut, Col, Th);
		Line(X, Y + Cut, X + Cut, Y, Col, Th);
	};
	// 真实感键帽小框
	auto KeyCap = [&](float X, float Y, float W, const FString& KeyTxt)
	{
		Chamfer(X, Y, W, 30.f, 5.f, FLinearColor(0.05f, 0.066f, 0.088f, 1.0f));
		ChamferOutline(X, Y, W, 30.f, 5.f, FLinearColor(0.24f, 0.30f, 0.38f, 1.0f), 1.2f);
		Line(X + 5.f, Y + 1.5f, X + W - 5.f, Y + 1.5f, FLinearColor(0.45f, 0.52f, 0.60f, 0.9f), 1.2f);
		Text(KeyTxt, X + W * 0.5f, Y + 6.f, 12, FLinearColor(0.95f, 0.68f, 0.42f, 1.0f), true);
	};
	// 设置行（保留原 Tag/Param/点击区，附带矢量小图标与右侧参数徽章）
	auto SettingRow = [&](const FString& Tag, const FString& Param, float X, float Y, float W, float H, const FString& Label, const FString& ValTxt, int32 IconKind)
	{
		bool bHover = VMouseX >= X && VMouseX <= X + W && VMouseY >= Y && VMouseY <= Y + H;
		Chamfer(X, Y, W, H, 9.f, bHover ? CRowHover : CRow);
		ChamferOutline(X, Y, W, H, 9.f, bHover ? C_ACCENT : FLinearColor(0.16f, 0.21f, 0.28f, 1.0f), bHover ? 1.8f : 1.1f);
		if (bHover) Rect(X + 10.f, Y + 14.f, 3.f, H - 28.f, C_ACCENT);
		const float Ix = X + 28.f, Iy = Y + H * 0.5f;
		const FLinearColor Ic = bHover ? FLinearColor(1.f, 0.68f, 0.42f, 1.0f) : C_ACCENT;
		if (IconKind == 0) // 准星图标
		{
			Rect(Ix - 2.f, Iy - 2.f, 4.f, 4.f, Ic);
			Line(Ix - 10.f, Iy, Ix - 4.f, Iy, Ic, 2.f); Line(Ix + 4.f, Iy, Ix + 10.f, Iy, Ic, 2.f);
			Line(Ix, Iy - 10.f, Ix, Iy - 4.f, Ic, 2.f); Line(Ix, Iy + 4.f, Ix, Iy + 10.f, Ic, 2.f);
		}
		else if (IconKind == 1) // 视野角括号
		{
			Line(Ix - 10.f, Iy - 8.f, Ix - 4.f, Iy, Ic, 2.2f); Line(Ix - 4.f, Iy, Ix - 10.f, Iy + 8.f, Ic, 2.2f);
			Line(Ix + 10.f, Iy - 8.f, Ix + 4.f, Iy, Ic, 2.2f); Line(Ix + 4.f, Iy, Ix + 10.f, Iy + 8.f, Ic, 2.2f);
		}
		else if (IconKind == 2) // 音量波形
		{
			Rect(Ix - 10.f, Iy - 3.f, 4.f, 6.f, Ic);
			Line(Ix - 5.f, Iy - 6.f, Ix - 5.f, Iy + 6.f, Ic, 2.f); Line(Ix, Iy - 9.f, Ix, Iy + 9.f, Ic, 2.2f);
			Line(Ix + 5.f, Iy - 6.f, Ix + 5.f, Iy + 6.f, Ic, 2.f); Line(Ix + 10.f, Iy - 4.f, Ix + 10.f, Iy + 4.f, Ic, 2.f);
		}
		else // 画质柱状图
		{
			Rect(Ix - 9.f, Iy + 2.f, 4.f, 7.f, Ic); Rect(Ix - 2.f, Iy - 4.f, 4.f, 13.f, Ic); Rect(Ix + 5.f, Iy - 9.f, 4.f, 18.f, Ic);
		}
		Text(Label, X + 52.f, Y + (H - 16.f) * 0.5f, 16, C_WHITE, false);
		// 右侧切角参数徽章与左右切换箭头
		float BX = X + W - 136.f, BY = Y + (H - 36.f) * 0.5f;
		Chamfer(BX, BY, 108.f, 36.f, 7.f, FLinearColor(0.075f, 0.058f, 0.048f, 1.0f));
		ChamferOutline(BX, BY, 108.f, 36.f, 7.f, FLinearColor(0.55f, 0.32f, 0.18f, 1.0f), 1.1f);
		Text(ValTxt, BX + 54.f, BY + 8.f, 16, C_ACCENT, true);
		Text(TEXT("<"), BX - 16.f, BY + 8.f, 14, C_MUTED, true);
		Text(TEXT(">"), BX + W * 0.f + 118.f, BY + 8.f, 14, C_MUTED, true);
		FGreylineHudButton B;
		B.Rect = FBox2D(FVector2D(X, Y), FVector2D(X + W, Y + H));
		B.Tag = Tag; B.Param = Param;
		Buttons.Add(B);
	};

	// 背景压暗遮罩 + 顶部冷灰压暗过渡
	Rect(0.f, 0.f, 1920.f, 1080.f, FLinearColor(0.006f, 0.010f, 0.016f, 0.80f));
	for (int32 g = 0; g < 8; ++g)
	{
		Rect(0.f, g * 135.f, 1920.f, 136.f, FLinearColor(0.008f, 0.012f, 0.020f, 0.03f + g * 0.008f));
	}

	// 主外框（对称 45° 切角 + 细冷灰钛色描边 + 左上红色/橙色战术眉标）
	Chamfer(316.f, 92.f, 1288.f, 896.f, 30.f, COuter);
	ChamferOutline(316.f, 92.f, 1288.f, 896.f, 30.f, CLineDim, 1.6f);
	Line(346.f, 92.f, 600.f, 92.f, C_ACCENT, 4.f);
	Line(316.f, 122.f, 316.f, 330.f, C_ACCENT, 3.f);
	Line(1260.f, 988.f, 1574.f, 988.f, CLineDim, 2.f);

	// 标题区：左对齐英文小标 + 中文主标题 + 实时状态徽章
	Text(bInLobby ? TEXT("SYSTEM CONFIGURATION") : TEXT("TACTICAL PAUSE  //  LIVE OPERATION"), 372.f, 124.f, 12, C_ACCENT, false);
	Text(bInLobby ? TEXT("特勤处系统设置") : TEXT("战术菜单"), 370.f, 144.f, 34, C_WHITE, false);
	Text(bInLobby ? TEXT("配置实时生效并自动保存") : TEXT("局内世界持续运行 · 请留意周边动静"), 562.f, 158.f, 13, C_MUTED, false);
	Chamfer(1380.f, 132.f, 168.f, 36.f, 8.f, FLinearColor(0.028f, 0.05f, 0.036f, 1.0f));
	ChamferOutline(1380.f, 132.f, 168.f, 36.f, 8.f, FLinearColor(0.20f, 0.48f, 0.30f, 1.0f), 1.2f);
	Rect(1396.f, 147.f, 7.f, 7.f, C_GREEN);
	Text(bInLobby ? TEXT("LOBBY READY") : TEXT("LIVE LINK"), 1474.f, 141.f, 13, C_GREEN, true);

	Line(372.f, 202.f, 1548.f, 202.f, FLinearColor(0.16f, 0.22f, 0.29f, 1.0f), 1.5f);
	Line(372.f, 202.f, 470.f, 202.f, C_ACCENT, 2.5f);

	// 左栏设置卡片
	Chamfer(368.f, 224.f, 524.f, 476.f, 18.f, CCard);
	ChamferOutline(368.f, 224.f, 524.f, 476.f, 18.f, FLinearColor(0.13f, 0.18f, 0.24f, 1.0f), 1.0f);
	Text(TEXT("基础设置"), 396.f, 246.f, 18, C_WHITE, false);
	Text(TEXT("SETTINGS"), 524.f, 250.f, 12, C_MUTED, false);
	Line(396.f, 282.f, 864.f, 282.f, FLinearColor(0.13f, 0.18f, 0.24f, 1.0f), 1.f);

	// 灵敏度循环
	const TCHAR* SensIds[6] = { TEXT("0.6"), TEXT("0.8"), TEXT("1.0"), TEXT("1.2"), TEXT("1.5"), TEXT("2.0") };
	float CurSens = GM ? GM->MouseSensitivityMult : 1.f;
	int32 SensIdx = 2;
	for (int32 i = 0; i < 6; ++i) if (FMath::Abs(CurSens - FCString::Atof(SensIds[i])) < 0.01f) SensIdx = i;
	int32 NextSens = (SensIdx + 1) % 6;
	SettingRow(TEXT("set_sens"), SensIds[NextSens], 392.f, 302.f, 476.f, 62.f, TEXT("鼠标灵敏度"), FString(SensIds[SensIdx]), 0);

	// FOV 循环
	const TCHAR* FovIds[5] = { TEXT("85"), TEXT("90"), TEXT("95"), TEXT("100"), TEXT("105") };
	int32 CurFov = GM ? GM->FovSetting : 90;
	int32 FovIdx = 1;
	for (int32 i = 0; i < 5; ++i) if (CurFov == FCString::Atoi(FovIds[i])) FovIdx = i;
	int32 NextFov = (FovIdx + 1) % 5;
	SettingRow(TEXT("set_fov"), FovIds[NextFov], 392.f, 376.f, 476.f, 62.f, TEXT("视野 FOV"), FString::Printf(TEXT("%s°"), FovIds[FovIdx]), 1);

	// 音量循环
	const TCHAR* VolIds[5] = { TEXT("0"), TEXT("0.25"), TEXT("0.5"), TEXT("0.75"), TEXT("1.0") };
	float CurVol = GM ? GM->MasterVolumeMult : 1.f;
	int32 VolIdx = 4;
	for (int32 i = 0; i < 5; ++i) if (FMath::Abs(CurVol - FCString::Atof(VolIds[i])) < 0.01f) VolIdx = i;
	int32 NextVol = (VolIdx + 1) % 5;
	SettingRow(TEXT("set_vol"), VolIds[NextVol], 392.f, 450.f, 476.f, 62.f, TEXT("主音量"), FString::Printf(TEXT("%d%%"), int32(FMath::RoundToInt(CurVol * 100.f))), 2);

	// 画质循环
	const TCHAR* QualIds[3] = { TEXT("Low"), TEXT("Medium"), TEXT("High") };
	FString CurQual = GM ? GM->QualityPreset : TEXT("Medium");
	int32 QualIdx = 1;
	for (int32 i = 0; i < 3; ++i) if (CurQual == QualIds[i]) QualIdx = i;
	int32 NextQual = (QualIdx + 1) % 3;
	SettingRow(TEXT("set_quality"), QualIds[NextQual], 392.f, 524.f, 476.f, 62.f, TEXT("画质预设"), CurQual, 3);

	Text(TEXT("点击参数条切换下一档 · 修改即时生效"), 396.f, 614.f, 12, C_MUTED, false);
	Line(396.f, 646.f, 864.f, 646.f, FLinearColor(0.10f, 0.14f, 0.19f, 1.0f), 1.f);
	Text(TEXT("TIP  Low 画质可提升低配机帧率稳定性"), 396.f, 660.f, 11, FLinearColor(0.48f, 0.55f, 0.64f, 1.f), false);

	// 右栏键位速查卡片（每项独立键帽框）
	Chamfer(916.f, 224.f, 636.f, 476.f, 18.f, CCard);
	ChamferOutline(916.f, 224.f, 636.f, 476.f, 18.f, FLinearColor(0.13f, 0.18f, 0.24f, 1.0f), 1.0f);
	Text(TEXT("操作键位速查"), 944.f, 246.f, 18, C_WHITE, false);
	Text(TEXT("KEYBINDINGS"), 1132.f, 250.f, 12, C_MUTED, false);
	Line(944.f, 282.f, 1524.f, 282.f, FLinearColor(0.13f, 0.18f, 0.24f, 1.0f), 1.f);

	const TCHAR* KeyLeft[][2] = {
		{ TEXT("WASD"), TEXT("移动 / 奔跑") },
		{ TEXT("Shift"), TEXT("冲刺、屏息稳枪") },
		{ TEXT("C / Ctrl"), TEXT("滑铲、蹲伏") },
		{ TEXT("空格"), TEXT("跳跃、跳铲") },
		{ TEXT("Q / E"), TEXT("左 / 右探头") },
		{ TEXT("左键"), TEXT("开火") },
		{ TEXT("右键"), TEXT("开镜瞄准") },
		{ TEXT("R"), TEXT("换弹") }
	};
	const TCHAR* KeyRight[][2] = {
		{ TEXT("T"), TEXT("切换弹种") },
		{ TEXT("F"), TEXT("搜刮 / 交互") },
		{ TEXT("H"), TEXT("使用药品") },
		{ TEXT("X / V"), TEXT("干员技能") },
		{ TEXT("G"), TEXT("投掷手雷") },
		{ TEXT("Tab"), TEXT("背包 / 战利品") },
		{ TEXT("M"), TEXT("战术地图") },
		{ TEXT("I / Esc"), TEXT("检视 / 菜单") }
	};
	for (int32 i = 0; i < 8; ++i)
	{
		float RY = 296.f + i * 46.f;
		KeyCap(944.f, RY, 86.f, KeyLeft[i][0]);
		Text(KeyLeft[i][1], 1044.f, RY + 6.f, 13, FLinearColor(0.84f, 0.88f, 0.93f, 1.0f), false);
		KeyCap(1252.f, RY, 86.f, KeyRight[i][0]);
		Text(KeyRight[i][1], 1352.f, RY + 6.f, 13, FLinearColor(0.84f, 0.88f, 0.93f, 1.0f), false);
	}

	// 底部操作区（保留全部原 Tag 与点击矩形）
	Line(372.f, 722.f, 1548.f, 722.f, FLinearColor(0.13f, 0.18f, 0.24f, 1.0f), 1.f);

	if (!bInLobby)
	{
		Button(TEXT("resume"), TEXT(""), 420.f, 740.f, 300.f, 60.f, TEXT("继续行动"), true, true, 18);
	}
	Button(TEXT("back_lobby"), TEXT(""), 760.f, 740.f, 320.f, 60.f, TEXT("返回特勤处大厅"), false, true, 17);
	Button(TEXT("quit_game"), TEXT(""), 1120.f, 740.f, 320.f, 60.f, TEXT("退出游戏到桌面"), false, true, 17);
}

// ==================== 结算界面 ====================

void AGreylineHUD::DrawResultScreen(AGreylineCharacter* P, AGreylineGameMode* GM)
{
	UGreylineProfileSubsystem* Prof = GetProfile();
	if (!P || !GM) return;

	Rect(0.f, 0.f, 1920.f, 1080.f, FLinearColor(0.03f, 0.04f, 0.06f, 0.92f));
	bool bWin = (GM->EndReason == TEXT("EXTRACT_SUCCESS"));
	FLinearColor Head = bWin ? C_GREEN : C_RED;
	Text(bWin ? TEXT("行动成功 · 已撤离灰港") : TEXT("行动失败 · 阵亡"), 960.f, 120.f, 40, Head, true);

	int64 Haul = (GM->LastHaulValue > 0) ? GM->LastHaulValue : P->GetCarriedLootValue();
	Text(FString::Printf(TEXT("带出物资估值：%s"), *GreylineData::FormatMoney(Haul)), 960.f, 196.f, 26, C_ACCENT, true);
	if (bWin && Haul >= 80000) Text(TEXT("收获颇丰！这批物资换完哈夫币可以升级装备再打"), 960.f, 244.f, 16, C_GREEN, true);

	Rect(560.f, 300.f, 800.f, 300.f, C_PANEL);
	int32 Shots = P->TotalShots, Hits = P->TotalHits, Heads = P->TotalHeads;
	int32 HitRate = Shots > 0 ? Hits * 100 / Shots : 0;
	FString DiffName = GM->DifficultyDisplayText;
	if (DiffName.IsEmpty()) DiffName = TEXT("普通行动");
	Text(FString::Printf(TEXT("本局击杀：%d"), P->TotalKills), 600.f, 330.f, 20, C_WHITE);
	Text(FString::Printf(TEXT("命中率：%d%% （命中 %d / 射击 %d）"), HitRate, Hits, Shots), 600.f, 376.f, 18, C_WHITE);
	Text(FString::Printf(TEXT("爆头数：%d"), Heads), 600.f, 416.f, 18, C_WHITE);
	Text(FString::Printf(TEXT("行动难度：%s"), *DiffName), 600.f, 456.f, 18, C_CYAN);
	Text(TEXT("阵亡会丢失非安全箱物资；下局记得先把高价值小件塞进安全箱。"), 600.f, 510.f, 14, C_MUTED);

	Button(TEXT("resume"), TEXT(""), 620.f, 680.f, 280.f, 60.f, TEXT("继续行动（再来一局）"), true, true, 18);
	Button(TEXT("to_lobby"), TEXT(""), 1020.f, 680.f, 280.f, 60.f, TEXT("返回特勤处大厅"), false, true, 18);
}

// ==================== HUD 主入口 ====================

void AGreylineHUD::DrawHUD()
{
	if (!Canvas) return;
	Font = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto"));
	// 虚拟坐标基准：1920×1080
	float CW = Canvas->SizeX, CH = Canvas->SizeY;
	VT.S = FMath::Min(CW / 1920.f, CH / 1080.f);
	VT.Ox = (CW - 1920.f * VT.S) * 0.5f;
	VT.Oy = (CH - 1080.f * VT.S) * 0.5f;

	Buttons.Reset();
	GridItemHits.Reset();

	float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (LastTickDrawTime >= 0.f && GetWorld()) ToastTimer = FMath::Max(0.f, ToastTimer - (Now - LastTickDrawTime));
	LastTickDrawTime = Now;

	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetOwningPawn());
	AGreylineGameMode* GM = GetGM();

	if (P)
	{
		if (P->UiMode == 1 || P->bInLobbyPreRaid)
		{
			DrawLobby(P, GM);
			if (LobbySettingsOpen) DrawSettingsMenu(P, true);
			return;
		}
		if (P->UiMode == 6)
		{
			DrawResultScreen(P, GM);
			return;
		}
		if (P->UiMode == 2 || P->UiMode == 3)
		{
			DrawLootOrBagModal(P);
			return;
		}
		if (P->UiMode == 4)
		{
			DrawTacticalMap(P);
			return;
		}
		DrawInGameHud(P, GM);
		if (P->UiMode == 5) DrawSettingsMenu(P, false);
	}
	else
	{
		// 未拥有 Pawn（主菜单/加载中）：画一个占位标题
		Text(TEXT("灰区撤离 GREYLINE"), 960.f, 500.f, 30, C_WHITE, true);
	}
}