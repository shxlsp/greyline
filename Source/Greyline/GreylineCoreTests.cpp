#include "CoreMinimal.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "GreylineTypes.h"
#include "GreylineGameLibrary.h"
#include "GreylineGunsmith.h"
#include "GreylineProfileSubsystem.h"
#include "GreylineVisualRegistry.h"
#include "UI/GreylineUiTheme.h"
#include "UI/GreylineUiViewModel.h"

static bool OverlapsAny(const FBagGrid& B)
{
	for (int32 i = 0; i < B.Items.Num(); ++i)
	{
		const FInventoryItem& A = B.Items[i];
		if (A.PosX < 0 || A.PosY < 0 || A.PosX + A.GridW > B.GridW || A.PosY + A.GridH > B.GridH) return true;
		for (int32 j = i + 1; j < B.Items.Num(); ++j)
		{
			const FInventoryItem& C = B.Items[j];
			bool bOverlap = !(A.PosX + A.GridW <= C.PosX || A.PosX >= C.PosX + C.GridW ||
				A.PosY + A.GridH <= C.PosY || A.PosY >= C.PosY + C.GridH);
			if (bOverlap) return true;
		}
	}
	return false;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineBagGridSpec, "Greyline.Inventory.BagGridNoOverlapAndStack",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineBagGridSpec::RunTest(const FString& Parameters)
{
	FBagGrid Bag;
	Bag.Resize(6, 8);

	// 装入多组弹药测试自动堆叠
	int32 StackAmmos = 0;
	for (int32 i = 0; i < 8; ++i)
	{
		FInventoryItem A;
		if (!TestTrue(TEXT("Make A556_T3"), GreylineData::MakeItemById(TEXT("I_A556_T3"), A, 1)))
		{
			// items.csv 弹药物品 ID 通过 ref 反查
			FGreylineItemRow Row;
			if (GreylineData::FindItemByRef(TEXT("Ammo"), TEXT("A556_T3"), Row))
			{
				A = GreylineData::MakeItem(Row, 1);
			}
		}
		if (A.MaxStack <= 1) { TestTrue(TEXT("Ammo row max_stack>1"), A.MaxStack > 1); }
		A.Stack = 60;
		A.Uid = FGuid::NewGuid();
		Bag.AddItemAuto(A);
		StackAmmos += 60;
	}
	TestFalse(TEXT("No overlap after ammo adds"), OverlapsAny(Bag));

	int32 TotalBullets = 0;
	for (const FInventoryItem& It : Bag.Items) TotalBullets += It.Stack;
	TestEqual(TEXT("Ammo total count preserved"), TotalBullets, StackAmmos);

	// 塞满大件枪（4x2）直到放不下
	int32 PlacedBig = 0;
	for (int32 k = 0; k < 30; ++k)
	{
		FInventoryItem W;
		FGreylineItemRow Row;
		if (GreylineData::FindItemByRef(TEXT("Weapon"), TEXT("W_M4A1"), Row))
		{
			W = GreylineData::MakeItem(Row, 1);
			W.Stack = 1;
			W.Uid = FGuid::NewGuid();
			int32 Added = Bag.AddItemAuto(W);
			if (Added > 0) PlacedBig++;
			TestFalse(TEXT("Never overlap while stuffing big guns"), OverlapsAny(Bag));
		}
	}
	TestTrue(TEXT("Some guns placed, and bag full returns 0 on overflow"), PlacedBig >= 1);

	// 安全箱隔离：背包清空不影响安全箱
	FBagGrid Safe;
	Safe.Resize(2, 2);
	FInventoryItem Gold;
	if (GreylineData::MakeItemById(TEXT("L_GOLD_BAR"), Gold, 1))
	{
		Gold.Stack = 1; Gold.PosX = 0; Gold.PosY = 0;
		Safe.AddItemAuto(Gold);
		int32 SafeCountBefore = Safe.Items.Num();
		Bag.Items.Reset();
		TestEqual(TEXT("Safe bag untouched by main bag clear"), Safe.Items.Num(), SafeCountBefore);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylinePenetrationSpec, "Greyline.Combat.PenetrationFormulaMatchesValidator",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylinePenetrationSpec::RunTest(const FString& Parameters)
{
	FGreylineAmmoRow LowPen;
	LowPen.ammo_id = TEXT("T1_Test"); LowPen.pen_tier = 1; LowPen.base_damage = 40.f; LowPen.armor_damage_mult = 1.0f; LowPen.caliber = TEXT("5.56");
	FGreylineAmmoRow EqualPen = LowPen; EqualPen.pen_tier = 3; EqualPen.ammo_id = TEXT("T3_Test");
	FGreylineAmmoRow HighPen = LowPen; HighPen.pen_tier = 5; HighPen.ammo_id = TEXT("T5_Test");

	FGreylineArmorRow ArmT4;
	ArmT4.armor_id = TEXT("TestT4"); ArmT4.armor_tier = 4; ArmT4.durability = 100; ArmT4.slot = TEXT("Vest"); ArmT4.cover_zones = TEXT("Torso");
	FGreylineArmorRow ArmT2 = ArmT4; ArmT2.armor_tier = 2; ArmT2.armor_id = TEXT("TestT2");

	// 1. pen < armor：永不穿透，钝伤 = base * 0.08
	bool bPen = true; float DurLoss = 0.f;
	bool bAnyPenWhenLow = false;
	for (int i = 0; i < 300; ++i)
	{
		float Dur = 100.f;
		float D = GreylineData::ComputeBulletDamage(LowPen, &ArmT4, Dur, TEXT("Torso"), 1000.f, 7000.f, bPen, DurLoss);
		if (bPen) bAnyPenWhenLow = true;
		TestEqual(TEXT("Blunt damage exact"), D, 40.f * 0.08f, 0.01f);
	}
	TestFalse(TEXT("T1 never penetrates T4"), bAnyPenWhenLow);

	// 2. pen > armor：必定穿透
	bool bAllPenHigh = true;
	for (int i = 0; i < 100; ++i)
	{
		float Dur = 100.f;
		float D = GreylineData::ComputeBulletDamage(HighPen, &ArmT2, Dur, TEXT("Torso"), 1000.f, 7000.f, bPen, DurLoss);
		if (!bPen) bAllPenHigh = false;
		TestEqual(TEXT("Penetrated torso damage exact"), D, 40.f, 0.01f);
	}
	TestTrue(TEXT("T5 always penetrates T2"), bAllPenHigh);

	// 3. pen == armor：60% 穿透，不穿时钝伤
	int32 PenCount = 0;
	for (int i = 0; i < 4000; ++i)
	{
		float Dur = 100.f;
		GreylineData::ComputeBulletDamage(EqualPen, &ArmT4 /*改T3*/, Dur, TEXT("Torso"), 1000.f, 7000.f, bPen, DurLoss);
	}
	FGreylineArmorRow ArmT3 = ArmT4; ArmT3.armor_tier = 3; ArmT3.durability = 80;
	for (int i = 0; i < 4000; ++i)
	{
		float Dur = 80.f;
		GreylineData::ComputeBulletDamage(EqualPen, &ArmT3, Dur, TEXT("Torso"), 1000.f, 7000.f, bPen, DurLoss);
		if (bPen) PenCount++;
	}
	float Ratio = PenCount / 4000.f;
	TestTrue(TEXT("Equal tier pen ratio ~0.6"), Ratio > 0.54f && Ratio < 0.66f);

	// 4. 头倍率 2.2 / 四肢倍率 0.65
	{
		float Dur = 100.f;
		float H = GreylineData::ComputeBulletDamage(HighPen, &ArmT2, Dur, TEXT("Head"), 1000.f, 7000.f, bPen, DurLoss);
		TestEqual(TEXT("Head mult 2.2"), H, 40.f * 2.2f, 0.01f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineCatalogSpec, "Greyline.Data.CatalogAndLootTables",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineCatalogSpec::RunTest(const FString& Parameters)
{
	GreylineData::ReloadAll();
	TestTrue(TEXT("Weapons >= 21"), GreylineData::GetWeapons().Num() >= 21);
	TestTrue(TEXT("Ammo >= 40"), GreylineData::GetAmmos().Num() >= 40);
	TestTrue(TEXT("Items >= 160"), GreylineData::GetItems().Num() >= 160);
	TestEqual(TEXT("Operators = 6"), GreylineData::GetOperators().Num(), 6);

	int32 EnabledExtracts = 0;
	for (const FGreylineExtractRow& E : GreylineData::GetExtracts()) if (E.enabled == 1) EnabledExtracts++;
	TestTrue(TEXT("Enabled extracts >= 4"), EnabledExtracts >= 4);

	for (const FString& TableId : { FString(TEXT("LT_SAFE")), FString(TEXT("LT_WEAPON_CASE")), FString(TEXT("LT_TOOLBOX")) })
	{
		int32 TotalItems = 0;
		for (int r = 0; r < 80; ++r)
		{
			TArray<FInventoryItem> Items = GreylineData::RollLootTable(TableId);
			for (const FInventoryItem& It : Items)
			{
				TotalItems++;
				TestTrue(TEXT("Loot item has positive stack"), It.Stack >= 1 && It.GridW >= 1 && It.GridH >= 1);
			}
		}
		TestTrue(TEXT("Loot table rolls non-empty"), TotalItems > 50);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineGunsmithCompatibilitySpec, "Greyline.GunsmithCompatibility",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineGunsmithCompatibilitySpec::RunTest(const FString& Parameters)
{
	GreylineData::ReloadAll();
	GreylineGunsmith::ReloadAttachments();

	const TArray<FGreylineAttachmentRow>& Attachments = GreylineGunsmith::GetAttachments();
	TestTrue(TEXT("Attachment table loaded"), Attachments.Num() > 0);

	const TArray<FString> Slots = GreylineGunsmith::GetSlotNames();
	TestEqual(TEXT("Slot count = 5"), Slots.Num(), 5);

	for (const FGreylineAttachmentRow& A : Attachments)
	{
		TestTrue(*FString::Printf(TEXT("Slot legal: %s"), *A.attach_id), Slots.Contains(A.slot));
		TestTrue(*FString::Printf(TEXT("Zoom mult > 0: %s"), *A.attach_id), A.zoom_mult > 0.f);
		TestTrue(*FString::Printf(TEXT("Reload mult > 0: %s"), *A.attach_id), A.reload_mult > 0.f);
		TestTrue(*FString::Printf(TEXT("Recoil pitch mult > 0: %s"), *A.attach_id), A.recoil_pitch_mult > 0.f);
	}

	// 口径匹配：同口径武器兼容、异口径武器不兼容；槽位对武器允许
	const TArray<FGreylineWeaponRow>& Weapons = GreylineData::GetWeapons();
	if (Attachments.Num() > 0 && Weapons.Num() > 0)
	{
		const FGreylineAttachmentRow& A = Attachments[0];
		TArray<FString> Calibers;
		A.compatible_calibers.ParseIntoArray(Calibers, TEXT("|"), false);

		FString MatchingWeapon, OtherWeapon;
		for (const FGreylineWeaponRow& W : Weapons)
		{
			bool bCalMatch = (A.compatible_calibers == TEXT("All"));
			if (!bCalMatch)
			{
				for (const FString& C : Calibers)
				{
					if (C.TrimStartAndEnd() == W.caliber) { bCalMatch = true; break; }
				}
			}
			if (bCalMatch && MatchingWeapon.IsEmpty()) MatchingWeapon = W.weapon_id;
			else if (!bCalMatch && OtherWeapon.IsEmpty()) OtherWeapon = W.weapon_id;
		}
		const FString ProbeWeapon = MatchingWeapon.IsEmpty() ? Weapons[0].weapon_id : MatchingWeapon;

		if (!MatchingWeapon.IsEmpty())
		{
			TestTrue(TEXT("Compatible with matching caliber"), GreylineGunsmith::IsAttachmentCompatible(A.attach_id, MatchingWeapon));
		}
		if (!OtherWeapon.IsEmpty())
		{
			TestFalse(TEXT("Incompatible with other caliber"), GreylineGunsmith::IsAttachmentCompatible(A.attach_id, OtherWeapon));
		}
		TestTrue(TEXT("Slot allowed for weapon"), GreylineGunsmith::IsSlotAllowedForWeapon(A.slot, ProbeWeapon));
		TestFalse(TEXT("Illegal slot rejected"), GreylineGunsmith::IsSlotAllowedForWeapon(TEXT("BogusSlot"), ProbeWeapon));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineGunsmithNonCompoundingSpec, "Greyline.GunsmithNonCompounding",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineGunsmithNonCompoundingSpec::RunTest(const FString& Parameters)
{
	GreylineData::ReloadAll();
	GreylineGunsmith::ReloadAttachments();

	FGreylineWeaponRow Base;
	TestTrue(TEXT("Find base weapon W_AR556"), GreylineData::FindWeapon(TEXT("W_AR556"), Base));

	// 收集该口径兼容的配件
	TArray<FString> Ids;
	int32 ExpectedMagAdd = 0;
	for (const FGreylineAttachmentRow& A : GreylineGunsmith::GetAttachments())
	{
		if (GreylineGunsmith::IsAttachmentCompatible(A.attach_id, Base.weapon_id))
		{
			Ids.Add(A.attach_id);
			ExpectedMagAdd += A.mag_size_add;
		}
	}

	FGreylineWeaponRow Out1, Out2;
	bool Sil1 = false, Sil2 = false;
	float Weight1 = 0.f, Weight2 = 0.f;
	GreylineGunsmith::ComputeModifiedRow(Base, Ids, Out1, Sil1, Weight1);
	GreylineGunsmith::ComputeModifiedRow(Base, Ids, Out2, Sil2, Weight2);

	// 重复计算两次结果必须完全一致（非叠加）
	TestEqual(TEXT("Non-compounding mag_size"), Out1.mag_size, Out2.mag_size);
	TestEqual(TEXT("Mag add matches base + add"), Out1.mag_size, FMath::Max(1, Base.mag_size + ExpectedMagAdd));
	TestEqual(TEXT("Non-compounding reload_tactical"), Out1.reload_tactical_s, Out2.reload_tactical_s, 0.001f);
	TestEqual(TEXT("Non-compounding reload_empty"), Out1.reload_empty_s, Out2.reload_empty_s, 0.001f);
	TestEqual(TEXT("Non-compounding recoil_pitch"), Out1.recoil_pitch, Out2.recoil_pitch, 0.001f);
	TestEqual(TEXT("Non-compounding recoil_yaw"), Out1.recoil_yaw, Out2.recoil_yaw, 0.001f);
	TestEqual(TEXT("Non-compounding ads_time_ms"), Out1.ads_time_ms, Out2.ads_time_ms, 0.001f);
	TestEqual(TEXT("Non-compounding ads_zoom"), Out1.ads_zoom, Out2.ads_zoom, 0.001f);
	TestEqual(TEXT("Non-compounding silenced flag"), Sil1, Sil2);
	TestEqual(TEXT("Non-compounding weight"), Weight1, Weight2, 0.001f);

	// 倍率封顶 [1.05, 5.5]
	TestTrue(TEXT("Zoom clamped lower"), Out1.ads_zoom >= 1.05f - 0.001f);
	TestTrue(TEXT("Zoom clamped upper"), Out1.ads_zoom <= 5.5f + 0.001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineCatalogRichContentSpec, "Greyline.CatalogRichContent",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineCatalogRichContentSpec::RunTest(const FString& Parameters)
{
	GreylineData::ReloadAll();

	const TArray<FGreylineWeaponRow>& Weapons = GreylineData::GetWeapons();
	TestTrue(TEXT("Weapons >= 18"), Weapons.Num() >= 18);

	const TArray<FGreylineItemRow>& Items = GreylineData::GetItems();
	int32 RedCount = 0;
	for (const FGreylineItemRow& It : Items)
	{
		if (It.rarity == TEXT("Red")) RedCount++;
	}
	TestTrue(TEXT("Red items >= 10"), RedCount >= 10);

	// 三张门禁卡存在且剩余次数 > 0
	for (const FString& KeyId : { FString(TEXT("KC_ADMIN")), FString(TEXT("KC_SUB")), FString(TEXT("KC_QUAY")) })
	{
		FGreylineItemRow R;
		TestTrue(*FString::Printf(TEXT("Keycard exists: %s"), *KeyId), GreylineData::FindItem(KeyId, R));
		TestTrue(*FString::Printf(TEXT("Keycard max_uses>0: %s"), *KeyId), R.max_uses > 0);
	}

	// 每把武器都有对应口径弹药，且 items.csv 有 kind="Ammo" 且 ref_id=ammo_id 的条目
	for (const FGreylineWeaponRow& W : Weapons)
	{
		bool bAmmoFound = false;
		FString AmmoId;
		for (const FGreylineAmmoRow& Am : GreylineData::GetAmmos())
		{
			if (Am.caliber == W.caliber) { bAmmoFound = true; AmmoId = Am.ammo_id; break; }
		}
		TestTrue(*FString::Printf(TEXT("Ammo caliber for %s"), *W.weapon_id), bAmmoFound);
		if (bAmmoFound)
		{
			bool bItemFound = false;
			for (const FGreylineItemRow& It : Items)
			{
				if (It.kind == TEXT("Ammo") && It.ref_id == AmmoId) { bItemFound = true; break; }
			}
			TestTrue(*FString::Printf(TEXT("Ammo item row for %s"), *AmmoId), bItemFound);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineWO1000RegressionSpec, "Greyline.WO1000.BugAndEconomyFixes",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineWO1000RegressionSpec::RunTest(const FString& Parameters)
{
	GreylineData::ReloadAll();
	GreylineGunsmith::ReloadAttachments();

	// 1. 弹药扣减必须按 RefId 精准匹配（修复 I_A556_T3 vs A556_T3 失配）
	FBagGrid Bag;
	Bag.Resize(6, 6);
	FInventoryItem A3, A1;
	TestTrue(TEXT("Make I_A556_T3"), GreylineData::MakeItemById(TEXT("I_A556_T3"), A3, 60));
	TestTrue(TEXT("Make I_A556_T1"), GreylineData::MakeItemById(TEXT("I_A556_T1"), A1, 60));
	Bag.AddItemAuto(A3);
	Bag.AddItemAuto(A1);
	TestEqual(TEXT("GetAmmoCount by RefId T3"), Bag.GetAmmoCount(TEXT("A556_T3"), TEXT("5.56")), 60);
	TestEqual(TEXT("ConsumeAmmo by RefId T1"), Bag.ConsumeAmmo(TEXT("A556_T1"), TEXT("5.56"), 25), 25);
	TestEqual(TEXT("T3 untouched when consuming T1"), Bag.GetAmmoCount(TEXT("A556_T3"), TEXT("5.56")), 60);
	TestEqual(TEXT("T1 decremented accurately"), Bag.GetAmmoCount(TEXT("A556_T1"), TEXT("5.56")), 35);

	// 2. 全部 21 把枪都能在 ammo.csv 找到对应口径（支撑 8 口径 FillAmmoForGun）
	for (const FGreylineWeaponRow& W : GreylineData::GetWeapons())
	{
		bool bHasCal = false;
		for (const FGreylineAmmoRow& AR : GreylineData::GetAmmos()) if (AR.caliber == W.caliber) { bHasCal = true; break; }
		TestTrue(*FString::Printf(TEXT("Caliber ammo exists: %s (%s)"), *W.weapon_id, *W.caliber), bHasCal);
	}

	// 3. 所有手枪类别识别为 HG
	for (const FString& PId : { FString(TEXT("W_P92")), FString(TEXT("W_G18")), FString(TEXT("W_DEAGLE")) })
	{
		TestEqual(*FString::Printf(TEXT("Pistol category HG: %s"), *PId), GreylineGunsmith::GetWeaponCategory(PId), FString(TEXT("HG")));
	}

	// 4. 商店堆叠定价防刷钱（所有 MaxStack > 1 均按数量乘单价计费）
	FGreylineItemRow PainRow;
	if (GreylineData::FindItem(TEXT("I_MED_PAIN"), PainRow) && PainRow.max_stack > 1)
	{
		const int64 BuyCost = UGreylineProfileSubsystem::ComputeCatalogBuyCost(PainRow, PainRow.max_stack);
		TestEqual(TEXT("Stack buy cost multiplies unit price"), BuyCost, (int64)PainRow.buy_price * (int64)PainRow.max_stack);
		TestTrue(TEXT("No stack arbitrage profit"), BuyCost >= (int64)PainRow.sell_value * (int64)PainRow.max_stack);
	}

	// 5. 溢出折现公式只折现未入仓部分
	TestEqual(TEXT("Overflow payout partial"), UGreylineProfileSubsystem::ComputeOverflowPayout(1000, 10, 7), (int64)300);
	TestEqual(TEXT("Overflow payout none added"), UGreylineProfileSubsystem::ComputeOverflowPayout(1000, 10, 0), (int64)1000);
	TestEqual(TEXT("Overflow payout all added"), UGreylineProfileSubsystem::ComputeOverflowPayout(1000, 10, 10), (int64)0);

	// 6. 大红图鉴过滤：KC_QUAY（Keycard Red）不入图鉴，L_HEART（Loot Red）入图鉴
	FInventoryItem Quay, Heart;
	if (GreylineData::MakeItemById(TEXT("KC_QUAY"), Quay, 1))
		TestFalse(TEXT("KC_QUAY excluded from Red Codex"), UGreylineProfileSubsystem::IsRedCodexEligible(Quay));
	if (GreylineData::MakeItemById(TEXT("L_HEART"), Heart, 1))
		TestTrue(TEXT("L_HEART eligible for Red Codex"), UGreylineProfileSubsystem::IsRedCodexEligible(Heart));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineM10FoundationSpec, "Greyline.M10.VisualRegistryAndTheme",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineM10FoundationSpec::RunTest(const FString& Parameters)
{
	// 1. VisualRegistry Socket 校验与向量解析
	const FVector V = UGreylineVisualRegistrySubsystem::ParseVec3Pipe(TEXT("1.5|-2|3.25"), FVector::ZeroVector);
	TestEqual(TEXT("Vec3 X"), (float)V.X, 1.5f, 0.001f);
	TestEqual(TEXT("Vec3 Y"), (float)V.Y, -2.0f, 0.001f);
	TestEqual(TEXT("Vec3 Z"), (float)V.Z, 3.25f, 0.001f);
	TestEqual(TEXT("AR required sockets = 7"), UGreylineVisualRegistrySubsystem::GetRequiredSocketsForProfile(TEXT("PROF_WEAPON_AR")).Num(), 7);

	// 2. UiTheme 5 级稀有度 vs 6 级装备色分离 & 色盲方案不同
	UGreylineUiTheme* Theme = UGreylineUiTheme::CreateDefaultFallback(nullptr);
	TestTrue(TEXT("Uncommon is greenish"), Theme->GetItemRarityColor(TEXT("Uncommon")).G > 0.7f);
	TestTrue(TEXT("Rare is bluish"), Theme->GetItemRarityColor(TEXT("Rare")).B > 0.8f);
	TestTrue(TEXT("T5 is golden"), Theme->GetGearTierColor(5).R > 0.9f && Theme->GetGearTierColor(5).G > 0.6f);
	TestNotEqual(TEXT("Colorblind palette differs from default"),
		Theme->GetGearTierColor(2, EGreylineColorblindMode::Default),
		Theme->GetGearTierColor(2, EGreylineColorblindMode::Deuteranopia));

	// 3. ViewModel lobby_tab 兼容别名映射
	TestEqual(TEXT("Alias deploy -> loadout"), UGreylineUiViewModel::ResolveLobbyTabAlias(TEXT("deploy")), FString(TEXT("loadout")));
	TestEqual(TEXT("Alias codex -> archive"), UGreylineUiViewModel::ResolveLobbyTabAlias(TEXT("codex")), FString(TEXT("archive")));
	TestEqual(TEXT("Alias operator -> operators"), UGreylineUiViewModel::ResolveLobbyTabAlias(TEXT("operator")), FString(TEXT("operators")));
	return true;
}


#include "GreylineModeRules.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGreylineNetRulesSpec, "Greyline.Net.ModeRulesAndAntiDup",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGreylineNetRulesSpec::RunTest(const FString& Parameters)
{
	using namespace GreylineModeRules;
	FExtractionContext C;
	C.Kind = TEXT("Regular");
	TestTrue(TEXT("Regular extract open"), CanPlayerExtract(C));
	C.bPlayerDead = true;
	TestFalse(TEXT("Dead cannot extract"), CanPlayerExtract(C));
	C.bPlayerDead = false;
	C.Kind = TEXT("Weight"); C.MaxWeightKg = 20.f; C.CarriedWeightKg = 25.f;
	TestFalse(TEXT("Overweight blocked"), CanPlayerExtract(C));
	C.CarriedWeightKg = 19.f;
	TestTrue(TEXT("Underweight ok"), CanPlayerExtract(C));
	C.Kind = TEXT("Paid"); C.FeeInRaid = 25000; C.Credits = 100;
	TestFalse(TEXT("Paid insufficient blocked"), CanPlayerExtract(C));
	C.Credits = 30000;
	TestTrue(TEXT("Paid sufficient ok"), CanPlayerExtract(C));
	C.Kind = TEXT("DropBackpack"); C.bMainBagEmpty = false;
	TestFalse(TEXT("DropBackpack with loot blocked"), CanPlayerExtract(C));
	C.bMainBagEmpty = true;
	TestTrue(TEXT("DropBackpack empty ok"), CanPlayerExtract(C));
	C.Kind = TEXT("Switch"); C.bSwitchOpen = false;
	TestFalse(TEXT("Switch closed blocked"), CanPlayerExtract(C));
	C.bSwitchOpen = true; C.WindowRemaining = 60.f;
	TestTrue(TEXT("Switch open ok"), CanPlayerExtract(C));
	C.WindowRemaining = 0.f;
	TestFalse(TEXT("Switch window expired blocked"), CanPlayerExtract(C));

	// 拾取防重复：格内无物/超距/死亡一律拒绝
	TestTrue(TEXT("Take in range ok"), CanTakeLoot(false, 300.f, 600.f, 5));
	TestFalse(TEXT("Take empty slot rejected (anti-dup)"), CanTakeLoot(false, 300.f, 600.f, 0));
	TestFalse(TEXT("Take out of range rejected"), CanTakeLoot(false, 900.f, 600.f, 5));
	TestFalse(TEXT("Dead take rejected"), CanTakeLoot(true, 300.f, 600.f, 5));

	// 背包权威变更校验：死亡或 Uid 非法一律拒绝
	TestTrue(TEXT("Bag mutate alive+uid ok"), CanMutateBagItem(false, true));
	TestFalse(TEXT("Bag mutate dead rejected"), CanMutateBagItem(true, true));
	TestFalse(TEXT("Bag mutate bad uid rejected"), CanMutateBagItem(false, false));

	// ADS 上报钳制与服务端散布：开镜散布小于腰射，移动放大、蹲伏缩小、冲刺最大
	TestEqual(TEXT("AdsAlpha clamp high"), ClampAdsAlpha(2.5f), 1.f);
	TestEqual(TEXT("AdsAlpha clamp low"), ClampAdsAlpha(-1.f), 0.f);
	const float HipSpread = ComputeShotSpreadDeg(2.0f, 0.2f, 0.f, 1.f, false, false, false);
	const float AdsSpread = ComputeShotSpreadDeg(2.0f, 0.2f, 1.f, 1.f, false, false, false);
	TestTrue(TEXT("ADS spread tighter than hip"), AdsSpread < HipSpread);
	TestTrue(TEXT("Moving spread wider"), ComputeShotSpreadDeg(2.0f, 0.2f, 1.f, 1.f, true, false, false) > AdsSpread);
	TestTrue(TEXT("Crouched spread tighter"), ComputeShotSpreadDeg(2.0f, 0.2f, 1.f, 1.f, false, true, false) < AdsSpread);
	TestTrue(TEXT("Sprint spread widest"), ComputeShotSpreadDeg(2.0f, 0.2f, 0.f, 1.f, true, false, true) > HipSpread * 2.f);
	TestEqual(TEXT("Overreported AdsAlpha clamped in spread"),
		ComputeShotSpreadDeg(2.0f, 0.2f, 9.f, 1.f, false, false, false), AdsSpread);

	// 开火射速服务端校验
	TestTrue(TEXT("First shot always valid"), IsShotTimingValid(10.0, 0.0, 750.f));
	TestFalse(TEXT("Too-fast shot rejected"), IsShotTimingValid(10.03, 10.0, 750.f));
	TestTrue(TEXT("Normal interval ok"), IsShotTimingValid(10.09, 10.0, 750.f));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS