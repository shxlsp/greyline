#include "GreylineProfileSubsystem.h"
#include "GreylineCharacter.h"
#include "GreylineGameLibrary.h"
#include "GreylineGunsmith.h"

#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonWriter.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "HAL/PlatformFileManager.h"

static FString ProfileFilePath()
{
	return FPaths::ProjectSavedDir() / TEXT("GreylineProfile.json");
}

static FString ProfileBackupPath()
{
	return ProfileFilePath() + TEXT(".bak");
}

static FString ProfileTempPath()
{
	return ProfileFilePath() + TEXT(".tmp");
}

int64 UGreylineProfileSubsystem::ComputeCatalogBuyCost(const FGreylineItemRow& Row, int32 StackCount)
{
	const int32 C = FMath::Max(1, StackCount);
	// 修复 WO-1000：所有可堆叠物品（含弹药、成组药品、护甲插板）一律按购买数量计价，彻底堵死堆叠刷钱漏洞
	return (int64)Row.buy_price * (int64)C;
}

int64 UGreylineProfileSubsystem::ComputeOverflowPayout(int64 FullSellValue, int32 TotalStack, int32 AddedCount)
{
	if (TotalStack <= 0 || AddedCount >= TotalStack) return 0;
	if (AddedCount <= 0) return FullSellValue;
	// 修复 WO-1000：只折现未能放进仓库的剩余部分，而不是已入仓部分
	return FullSellValue * (int64)(TotalStack - AddedCount) / (int64)TotalStack;
}

bool UGreylineProfileSubsystem::IsRedCodexEligible(const FInventoryItem& It)
{
	// 修复 WO-1000：严格限定 Kind=="Loot" && Rarity=="Red"，防止 KC_QUAY 钥匙卡污染 14 格大红陈列室
	return It.Kind.Equals(TEXT("Loot"), ESearchCase::IgnoreCase) && It.Rarity.Equals(TEXT("Red"), ESearchCase::IgnoreCase);
}

void UGreylineProfileSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	EnsureLoaded();
}

void UGreylineProfileSubsystem::Deinitialize()
{
	if (bLoaded) SaveProfile();
	Super::Deinitialize();
}

void UGreylineProfileSubsystem::EnsureLoaded()
{
	if (bLoaded) return;
	// 原子存档保障：优先读主文件，仅主文件缺失或损坏时回退 .bak
	if (FPaths::FileExists(ProfileFilePath()) || FPaths::FileExists(ProfileBackupPath()))
	{
		if (LoadProfile()) { bLoaded = true; return; }
	}
	BootstrapNewProfile();
	SaveProfile();
	bLoaded = true;
}

void UGreylineProfileSubsystem::BootstrapNewProfile()
{
	Credits = 450000;
	BagLevel = 1; SafeLevel = 1; StashLevel = 1;
	AmmoTier556 = 3; AmmoTier762 = 3; AmmoTier9 = 2;
	MedPackLevel = 1;
	Primary1WeaponId = TEXT("W_AR556");
	Primary2WeaponId = TEXT("W_SMG9");
	PistolWeaponId = TEXT("W_P92");
	VestArmorId = TEXT("V_CARRIER_3");
	HelmetArmorId = TEXT("H_MIL_3");
	VestDurability = -1.f;
	HelmetDurability = -1.f;
	bRookieLoanerActive = false;
	OperatorId = TEXT("OP_ASSAULT");
	TotalRaids = 0; TotalExtracts = 0; TotalKills = 0; TotalDeaths = 0; BestHaulValue = 0;
	LastKitCost = 0;

	DifficultyId = TEXT("D_NORMAL");
	TrainingLevel = 0; MedBayLevel = 0;
	AttachIdsSlot1.Reset(); AttachIdsSlot2.Reset(); AttachIdsSlot3.Reset();
	RedCodexIds.Reset();
	RaidHistoryJson = TEXT("[]");

	StashBag = FBagGrid();
	StashBag.Resize(GetStashW(), GetStashH());
	SafeBag = FBagGrid();
	SafeBag.Resize(GetSafeBagW(), GetSafeBagH());
	LobbyRigBag = FBagGrid();
	LobbyRigBag.Resize(4, 2);
	LobbyMainBag = FBagGrid();
	LobbyMainBag.Resize(GetMainBagW(), GetMainBagH());

	// 新手初始仓库送几样看得见的家底与一把 SR-25 体验枪
	const TArray<FString> StarterIds = { TEXT("I_SR25"), TEXT("I_A556_T3"), TEXT("I_A556_T3"), TEXT("I_A762_T3"), TEXT("I_MED_IFAK"), TEXT("I_MED_FIRSTAID"), TEXT("L_GOLD_BAR"), TEXT("L_RADIO") };
	for (const FString& Id : StarterIds)
	{
		FInventoryItem It;
		if (GreylineData::MakeItemById(Id, It, 1))
		{
			if (It.Kind == TEXT("Ammo")) It.Stack = 60;
			StashBag.AddItemAuto(It);
		}
	}
}

void UGreylineProfileSubsystem::ResetProfileToDefaults()
{
	IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();
	PF.DeleteFile(*ProfileFilePath());
	PF.DeleteFile(*ProfileBackupPath());
	PF.DeleteFile(*ProfileTempPath());
	BootstrapNewProfile();
	bLoaded = true;
	SaveProfile();
}

bool UGreylineProfileSubsystem::ApplyKitPreset(int32 PresetIdx)
{
	EnsureLoaded();
	int32 Cost = 0;
	FString P1, P2, Pistol, Vest, Helmet;
	int32 T556 = 3, T762 = 3, T9 = 2, MedLv = 1;

	if (PresetIdx == 0)
	{
		Cost = 45000; P1 = TEXT("W_AR556"); P2 = TEXT(""); Pistol = TEXT("W_P92");
		Vest = TEXT("V_VEST_2"); Helmet = TEXT("H_SOFT_2"); T556 = 2; T9 = 2; MedLv = 0;
	}
	else if (PresetIdx == 1)
	{
		Cost = 128000; P1 = TEXT("W_M4A1"); P2 = TEXT("W_VECTOR"); Pistol = TEXT("W_P92");
		Vest = TEXT("V_CARRIER_3"); Helmet = TEXT("H_MIL_3"); T556 = 3; T9 = 3; MedLv = 1;
	}
	else
	{
		Cost = 295000; P1 = TEXT("W_AK762"); P2 = TEXT("W_SR25"); Pistol = TEXT("W_P92");
		Vest = TEXT("V_PLATE_4"); Helmet = TEXT("H_HEAVY_4"); T762 = 4; T9 = 3; MedLv = 2;
	}
	if (Credits < Cost) return false;

	// 修复 WO-1000：应用起装预设时安全退回原已穿戴装备到仓库（非救济装才退回，避免旧装被静默吞掉）
	if (!bRookieLoanerActive)
	{
		FBagGrid TestStash = StashBag;
		auto TryReturnW = [&](const FString& Wid)
		{
			if (Wid.IsEmpty()) return;
			FInventoryItem OldW;
			if (GreylineData::BuildWeaponItem(Wid, OldW)) TestStash.AddItemAuto(OldW);
		};
		auto TryReturnA = [&](const FString& Aid, float CurDur)
		{
			if (Aid.IsEmpty()) return;
			FGreylineArmorRow AR;
			float Ratio = 1.f;
			if (CurDur >= 0.f && GreylineData::FindArmor(Aid, AR) && AR.durability > 0) Ratio = CurDur / (float)AR.durability;
			FInventoryItem OldA;
			if (GreylineData::BuildArmorItem(Aid, OldA, Ratio)) TestStash.AddItemAuto(OldA);
		};
		TryReturnW(Primary1WeaponId);
		TryReturnW(Primary2WeaponId);
		TryReturnW(PistolWeaponId);
		TryReturnA(VestArmorId, VestDurability);
		TryReturnA(HelmetArmorId, HelmetDurability);
		StashBag = TestStash;
	}

	Credits -= Cost;
	Primary1WeaponId = P1; Primary2WeaponId = P2; PistolWeaponId = Pistol;
	VestArmorId = Vest; HelmetArmorId = Helmet;
	VestDurability = -1.f; HelmetDurability = -1.f;
	bRookieLoanerActive = false;
	AmmoTier556 = T556; AmmoTier762 = T762; AmmoTier9 = T9;
	MedPackLevel = MedLv;
	LastKitCost = Cost;
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::ClaimFreeRookieKit()
{
	EnsureLoaded();
	// 修复 WO-1000：防止无限领取免费救济装卸下卖钱刷币
	const bool bHasAnyGun = !Primary1WeaponId.IsEmpty() || !Primary2WeaponId.IsEmpty();
	if (bHasAnyGun && Credits >= 30000) return false;
	Primary1WeaponId = TEXT("W_SMG9");
	Primary2WeaponId = TEXT("");
	PistolWeaponId = TEXT("W_P92");
	VestArmorId = TEXT("V_VEST_2");
	HelmetArmorId = TEXT("");
	VestDurability = -1.f;
	HelmetDurability = -1.f;
	bRookieLoanerActive = true;
	AmmoTier9 = 1;
	MedPackLevel = 0;
	LastKitCost = 0;
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::BuyCatalogItem(const FString& ItemId)
{
	EnsureLoaded();
	FGreylineItemRow R;
	if (!GreylineData::FindItem(ItemId, R) || R.buy_price <= 0) return false;
	FInventoryItem It = GreylineData::MakeItem(R, 1);
	if (It.MaxStack > 1) It.Stack = It.MaxStack;
	const int64 UnitCost = ComputeCatalogBuyCost(R, It.Stack);
	if (Credits < UnitCost) return false;

	FBagGrid Test = StashBag;
	if (Test.AddItemAuto(It) < It.Stack) return false;
	StashBag = Test;
	Credits -= UnitCost;
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::SellStashItemByUidString(const FString& UidStr)
{
	EnsureLoaded();
	FGuid G;
	if (!FGuid::Parse(UidStr, G)) return false;
	const FInventoryItem* Found = StashBag.FindByUid(G);
	if (!Found) return false;
	int64 Gain = Found->TotalSellValue();
	StashBag.RemoveByUid(G);
	Credits += Gain;
	SaveProfile();
	return true;
}

int32 UGreylineProfileSubsystem::SellAllLootInStash()
{
	EnsureLoaded();
	int64 Gain = 0;
	for (int32 i = StashBag.Items.Num() - 1; i >= 0; --i)
	{
		if (StashBag.Items[i].Kind == TEXT("Loot"))
		{
			Gain += StashBag.Items[i].TotalSellValue();
			StashBag.Items.RemoveAt(i);
		}
	}
	Credits += Gain;
	SaveProfile();
	return (int32)FMath::Min<int64>(Gain, INT32_MAX);
}

bool UGreylineProfileSubsystem::EquipFromStashByUidString(const FString& UidStr)
{
	EnsureLoaded();
	FGuid G;
	if (!FGuid::Parse(UidStr, G)) return false;
	int32 Idx = StashBag.IndexOfUid(G);
	if (Idx == INDEX_NONE) return false;
	FInventoryItem It = StashBag.Items[Idx];

	FBagGrid Test = StashBag;
	Test.RemoveByUid(G);

	if (It.Kind == TEXT("Weapon"))
	{
		// 修复 WO-1000：按武器类别 HG 识别全部手枪（W_P92/W_G18/W_DEAGLE），不再写死 W_P92
		if (GreylineGunsmith::GetWeaponCategory(It.RefId) == TEXT("HG"))
		{
			if (!PistolWeaponId.IsEmpty() && !bRookieLoanerActive)
			{
				FInventoryItem OldP;
				if (GreylineData::BuildWeaponItem(PistolWeaponId, OldP))
				{
					if (Test.AddItemAuto(OldP) < 1) return false;
				}
			}
			PistolWeaponId = It.RefId;
		}
		else if (Primary1WeaponId.IsEmpty()) Primary1WeaponId = It.RefId;
		else
		{
			// 替换主武器1，旧的放回仓库，避免装备凭空消失
			if (!Primary1WeaponId.IsEmpty() && !bRookieLoanerActive)
			{
				FInventoryItem OldW;
				if (GreylineData::BuildWeaponItem(Primary1WeaponId, OldW))
				{
					if (Test.AddItemAuto(OldW) < 1) return false;
				}
			}
			Primary1WeaponId = It.RefId;
		}
		bRookieLoanerActive = false;
	}
	else if (It.Kind == TEXT("Armor"))
	{
		FGreylineArmorRow AR;
		if (GreylineData::FindArmor(It.RefId, AR))
		{
			if (AR.slot == TEXT("Helmet"))
			{
				FInventoryItem OldA;
				if (!HelmetArmorId.IsEmpty() && !bRookieLoanerActive && GreylineData::BuildArmorItem(HelmetArmorId, OldA, 1.f))
				{
					if (Test.AddItemAuto(OldA) < 1) return false;
				}
				HelmetArmorId = It.RefId;
				HelmetDurability = It.MaxDurability > 0.f ? It.Durability : -1.f;
			}
			else
			{
				FInventoryItem OldA;
				if (!VestArmorId.IsEmpty() && !bRookieLoanerActive && GreylineData::BuildArmorItem(VestArmorId, OldA, 1.f))
				{
					if (Test.AddItemAuto(OldA) < 1) return false;
				}
				VestArmorId = It.RefId;
				VestDurability = It.MaxDurability > 0.f ? It.Durability : -1.f;
			}
		}
	}
	else
	{
		return false;
	}
	StashBag = Test;
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::UnequipSlotToStash(int32 SlotIdx)
{
	EnsureLoaded();
	FInventoryItem It;
	if (SlotIdx == 1) { if (!GreylineData::BuildWeaponItem(Primary1WeaponId, It)) return false; }
	else if (SlotIdx == 2) { if (!GreylineData::BuildWeaponItem(Primary2WeaponId, It)) return false; }
	else if (SlotIdx == 3) { if (!GreylineData::BuildWeaponItem(PistolWeaponId, It)) return false; }
	else if (SlotIdx == 4)
	{
		FGreylineArmorRow AR; float Ratio = 1.f;
		if (VestDurability >= 0.f && GreylineData::FindArmor(VestArmorId, AR) && AR.durability > 0) Ratio = VestDurability / (float)AR.durability;
		if (!GreylineData::BuildArmorItem(VestArmorId, It, Ratio)) return false;
	}
	else if (SlotIdx == 5)
	{
		FGreylineArmorRow AR; float Ratio = 1.f;
		if (HelmetDurability >= 0.f && GreylineData::FindArmor(HelmetArmorId, AR) && AR.durability > 0) Ratio = HelmetDurability / (float)AR.durability;
		if (!GreylineData::BuildArmorItem(HelmetArmorId, It, Ratio)) return false;
	}
	else return false;

	// 修复 WO-1000：免费救济装卸下后 SellValue=0，杜绝反复刷币
	if (bRookieLoanerActive) It.SellValue = 0;

	FBagGrid Test = StashBag;
	if (Test.AddItemAuto(It) < 1) return false;
	StashBag = Test;
	if (SlotIdx == 1) Primary1WeaponId = TEXT("");
	else if (SlotIdx == 2) Primary2WeaponId = TEXT("");
	else if (SlotIdx == 3) PistolWeaponId = TEXT("");
	else if (SlotIdx == 4) { VestArmorId = TEXT(""); VestDurability = -1.f; }
	else if (SlotIdx == 5) { HelmetArmorId = TEXT(""); HelmetDurability = -1.f; }
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::MoveStashItemToLobbyBag(const FString& UidStr, const FString& TargetBagKey)
{
	EnsureLoaded();
	FGuid G;
	if (!FGuid::Parse(UidStr, G)) return false;
	const FInventoryItem* Found = StashBag.FindByUid(G);
	if (!Found) return false;

	FBagGrid* Dst = nullptr;
	if (TargetBagKey == TEXT("Rig")) Dst = &LobbyRigBag;
	else if (TargetBagKey == TEXT("Main")) Dst = &LobbyMainBag;
	else if (TargetBagKey == TEXT("Safe")) Dst = &SafeBag;
	else return false;

	FInventoryItem Copy = *Found;
	Copy.PosX = -1; Copy.PosY = -1;
	FBagGrid StashTest = StashBag;
	FBagGrid DstTest = *Dst;
	StashTest.RemoveByUid(G);
	if (DstTest.AddItemAuto(Copy) < Copy.Stack) return false;
	StashBag = StashTest;
	*Dst = DstTest;
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::MoveLobbyBagItemToStash(const FString& UidStr, const FString& SourceBagKey)
{
	EnsureLoaded();
	FGuid G;
	if (!FGuid::Parse(UidStr, G)) return false;

	FBagGrid* Src = nullptr;
	if (SourceBagKey == TEXT("Rig")) Src = &LobbyRigBag;
	else if (SourceBagKey == TEXT("Main")) Src = &LobbyMainBag;
	else if (SourceBagKey == TEXT("Safe")) Src = &SafeBag;
	else return false;

	const FInventoryItem* Found = Src->FindByUid(G);
	if (!Found) return false;

	FInventoryItem Copy = *Found;
	Copy.PosX = -1; Copy.PosY = -1;
	FBagGrid SrcTest = *Src;
	FBagGrid StashTest = StashBag;
	SrcTest.RemoveByUid(G);
	if (StashTest.AddItemAuto(Copy) < Copy.Stack) return false;
	*Src = SrcTest;
	StashBag = StashTest;
	SaveProfile();
	return true;
}

int64 UGreylineProfileSubsystem::GetEquippedArmorRepairCost() const
{
	int64 Cost = 0;
	auto AddArmorCost = [&](const FString& Aid, float CurDur)
	{
		if (Aid.IsEmpty() || CurDur < 0.f) return;
		FGreylineArmorRow AR; FGreylineItemRow IR;
		if (!GreylineData::FindArmor(Aid, AR) || !GreylineData::FindItemByRef(TEXT("Armor"), Aid, IR) || AR.durability <= 0) return;
		float MissingRatio = FMath::Clamp(1.f - (CurDur / (float)AR.durability), 0.f, 1.f);
		if (MissingRatio <= 0.01f) return;
		int64 RefPrice = (IR.buy_price > 0) ? IR.buy_price : (IR.sell_value * 2);
		Cost += FMath::Max<int64>(1, (int64)(RefPrice * 0.35f * MissingRatio));
	};
	AddArmorCost(VestArmorId, VestDurability);
	AddArmorCost(HelmetArmorId, HelmetDurability);
	return Cost;
}

bool UGreylineProfileSubsystem::RepairEquippedArmor()
{
	EnsureLoaded();
	const int64 Cost = GetEquippedArmorRepairCost();
	if (Cost <= 0 || Credits < Cost) return false;
	Credits -= Cost;
	VestDurability = -1.f;
	HelmetDurability = -1.f;
	SaveProfile();
	return true;
}

int32 UGreylineProfileSubsystem::GetUpgradeLevel(int32 Kind) const
{
	switch (Kind)
	{
	case 0: return BagLevel;
	case 1: return SafeLevel;
	case 2: return StashLevel;
	case 3: return TrainingLevel;
	case 4: return MedBayLevel;
	default: return 0;
	}
}

int32 UGreylineProfileSubsystem::GetUpgradeMaxLevel(int32 Kind) const
{
	switch (Kind)
	{
	case 0: case 1: case 2: return 4;
	case 3: case 4: return 5;
	default: return 1;
	}
}

int64 UGreylineProfileSubsystem::GetUpgradeCost(int32 Kind) const
{
	const int32 Lv = GetUpgradeLevel(Kind);
	const int32 Max = GetUpgradeMaxLevel(Kind);
	if (Lv >= Max) return 0;
	switch (Kind)
	{
	case 0: // 主包：价位递增，4 级 28 万
		return (Lv == 1) ? 80000 : (Lv == 2) ? 180000 : 280000;
	case 1: // 安全箱：价位递增，4 级 45 万
		return (Lv == 1) ? 150000 : (Lv == 2) ? 280000 : 450000;
	case 2: // 仓库：价位递增，4 级 50 万
		return (Lv == 1) ? 120000 : (Lv == 2) ? 300000 : 500000;
	case 3: // 训练中心：第 n+1 级 (n+1)*80000
		return (int64)(Lv + 1) * 80000;
	case 4: // 医疗站：第 n+1 级 (n+1)*60000
		return (int64)(Lv + 1) * 60000;
	default: return 0;
	}
}

bool UGreylineProfileSubsystem::SpendUpgrade(int32 Kind)
{
	EnsureLoaded();
	const int64 Cost = GetUpgradeCost(Kind);
	if (Cost <= 0 || Credits < Cost) return false;
	Credits -= Cost;
	switch (Kind)
	{
	case 0: BagLevel++; break;
	case 1: SafeLevel++; break;
	case 2: StashLevel++; break;
	case 3: TrainingLevel++; break;
	case 4: MedBayLevel++; break;
	default: return false;
	}
	// 扩容后重排背包，放不下的物品保留到新格
	if (Kind == 1)
	{
		FBagGrid NewSafe;
		NewSafe.Resize(GetSafeBagW(), GetSafeBagH());
		for (const FInventoryItem& It : SafeBag.Items) NewSafe.AddItemAuto(It);
		SafeBag = NewSafe;
	}
	else if (Kind == 2)
	{
		FBagGrid NewStash;
		NewStash.Resize(GetStashW(), GetStashH());
		for (const FInventoryItem& It : StashBag.Items) NewStash.AddItemAuto(It);
		StashBag = NewStash;
	}
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::UpgradeBag() { return SpendUpgrade(0); }

bool UGreylineProfileSubsystem::UpgradeSafeBox() { return SpendUpgrade(1); }

bool UGreylineProfileSubsystem::UpgradeStash() { return SpendUpgrade(2); }

bool UGreylineProfileSubsystem::UpgradeTraining() { return SpendUpgrade(3); }

bool UGreylineProfileSubsystem::UpgradeMedBay() { return SpendUpgrade(4); }

void UGreylineProfileSubsystem::SelectOperator(const FString& InOperatorId)
{
	EnsureLoaded();
	FGreylineOperatorSpec S;
	if (GreylineData::FindOperator(InOperatorId, S)) OperatorId = InOperatorId;
}

bool UGreylineProfileSubsystem::SelectDifficulty(const FString& InDiffId)
{
	EnsureLoaded();
	FGreylineDifficultySpec Spec;
	if (!GreylineData::FindDifficulty(InDiffId, Spec)) return false;
	DifficultyId = Spec.diff_id;
	SaveProfile();
	return true;
}

// 槽位 1/2/3 → 对应装备枪 ID
const FString& UGreylineProfileSubsystem::WeaponIdForSlot(int32 SlotIdx) const
{
	static const FString Empty;
	if (SlotIdx == 1) return Primary1WeaponId;
	if (SlotIdx == 2) return Primary2WeaponId;
	if (SlotIdx == 3) return PistolWeaponId;
	return Empty;
}

TArray<FString>& UGreylineProfileSubsystem::AttachArrayForSlot(int32 SlotIdx)
{
	static TArray<FString> Empty;
	if (SlotIdx == 1) return AttachIdsSlot1;
	if (SlotIdx == 2) return AttachIdsSlot2;
	if (SlotIdx == 3) return AttachIdsSlot3;
	return Empty;
}

TArray<FString> UGreylineProfileSubsystem::GetAttachmentsForSlot(int32 SlotIdx) const
{
	if (SlotIdx == 1) return AttachIdsSlot1;
	if (SlotIdx == 2) return AttachIdsSlot2;
	if (SlotIdx == 3) return AttachIdsSlot3;
	return TArray<FString>();
}

int64 UGreylineProfileSubsystem::GetAttachmentNetCost(int32 SlotIdx, const FString& AttachId) const
{
	const FString& Wid = WeaponIdForSlot(SlotIdx);
	if (Wid.IsEmpty()) return 0;
	FGreylineAttachmentRow NewRow;
	if (!GreylineGunsmith::FindAttachment(AttachId, NewRow)) return 0;
	if (!GreylineGunsmith::IsAttachmentCompatible(AttachId, Wid)) return 0;

	const TArray<FString>& Arr = (SlotIdx == 1) ? AttachIdsSlot1 : (SlotIdx == 2) ? AttachIdsSlot2 : AttachIdsSlot3;
	int64 Refund = 0;
	for (const FString& OldId : Arr)
	{
		FGreylineAttachmentRow OldRow;
		if (GreylineGunsmith::FindAttachment(OldId, OldRow) && OldRow.slot == NewRow.slot)
		{
			Refund = OldRow.sell_value;
			break;
		}
	}
	return FMath::Max<int64>(0, (int64)NewRow.price - Refund);
}

bool UGreylineProfileSubsystem::BuyAndInstallAttachment(int32 SlotIdx, const FString& AttachId)
{
	EnsureLoaded();
	const FString& Wid = WeaponIdForSlot(SlotIdx);
	if (Wid.IsEmpty()) return false;
	FGreylineAttachmentRow NewRow;
	if (!GreylineGunsmith::FindAttachment(AttachId, NewRow)) return false;
	if (!GreylineGunsmith::IsAttachmentCompatible(AttachId, Wid)) return false;

	TArray<FString>& Arr = AttachArrayForSlot(SlotIdx);
	int64 Refund = 0;
	FString OldId;
	for (const FString& Id : Arr)
	{
		FGreylineAttachmentRow OldRow;
		if (GreylineGunsmith::FindAttachment(Id, OldRow) && OldRow.slot == NewRow.slot)
		{
			Refund = OldRow.sell_value;
			OldId = Id;
			break;
		}
	}
	const int64 Net = (int64)NewRow.price - Refund;
	if (Net >= 0)
	{
		if (Credits < Net) return false;
		Credits -= Net;
	}
	else
	{
		// 旧配件退款高于新配件价格：退还差额，绝不扣成负数
		Credits += -Net;
	}
	if (!OldId.IsEmpty()) Arr.Remove(OldId);
	Arr.AddUnique(AttachId);
	SaveProfile();
	return true;
}

bool UGreylineProfileSubsystem::RemoveAttachment(int32 SlotIdx, const FString& SlotName)
{
	EnsureLoaded();
	TArray<FString>& Arr = AttachArrayForSlot(SlotIdx);
	if (Arr.Num() == 0) return false;
	FString RemovedId;
	int64 Refund = 0;
	for (const FString& Id : Arr)
	{
		FGreylineAttachmentRow Row;
		if (GreylineGunsmith::FindAttachment(Id, Row) && Row.slot == SlotName)
		{
			RemovedId = Id;
			Refund = Row.sell_value;
			break;
		}
	}
	if (RemovedId.IsEmpty()) return false;
	Arr.Remove(RemovedId);
	Credits += Refund;
	SaveProfile();
	return true;
}

void UGreylineProfileSubsystem::SettleRaidSuccess(AGreylineCharacter* Player, int64& OutHaulValue, int64& OutOverflowSold)
{
	EnsureLoaded();
	OutHaulValue = 0;
	OutOverflowSold = 0;
	if (!Player) return;

	// 1. 安全箱物品与剩余护甲耐久回存 Profile（战前背包清空由带出物资回仓结算）
	SafeBag.Items.Reset();
	SafeBag.Resize(GetSafeBagW(), GetSafeBagH());
	for (const FInventoryItem& It : Player->SafeBag.Items) SafeBag.AddItemAuto(It);
	LobbyRigBag.Items.Reset();
	LobbyRigBag.Resize(4, 2);
	LobbyMainBag.Items.Reset();
	LobbyMainBag.Resize(GetMainBagW(), GetMainBagH());
	VestDurability = Player->VestArmorId.IsEmpty() ? -1.f : Player->GetArmorDur();
	HelmetDurability = Player->HelmetArmorId.IsEmpty() ? -1.f : Player->GetHelmetDur();

	// 2. 主背包与胸挂的所有带出物品价值计入战利品
	OutHaulValue = Player->MainBag.GetTotalSellValue() + Player->RigBag.GetTotalSellValue();

	// 3. 逐件移入仓库；仓库满则自动按回收价折现，绝不丢玩家物资
	TArray<FInventoryItem> ToStore = Player->MainBag.Items;
	ToStore.Append(Player->RigBag.Items);
	for (FInventoryItem It : ToStore)
	{
		if (It.ItemId == TEXT("SAFE_TRANSFER_SKIP")) continue;
		It.Uid = FGuid::NewGuid();
		FBagGrid Test = StashBag;
		int32 Added = Test.AddItemAuto(It);
		if (Added >= It.Stack)
		{
			StashBag = Test;
		}
		else
		{
			StashBag = Test;
			// 修复 WO-1000：剩余未入仓部分折算哈夫币（使用修复后的 ComputeOverflowPayout）
			int64 Payout = ComputeOverflowPayout(It.TotalSellValue(), It.Stack, Added);
			Credits += Payout;
			OutOverflowSold += Payout;
		}
	}

	// 4. 大红图鉴：严格限定 Kind=="Loot" && Rarity=="Red"（防 KC_QUAY 污染 14 格图鉴）
	auto CollectCodex = [&](const FBagGrid& Bag)
	{
		for (const FInventoryItem& It : Bag.Items)
		{
			if (IsRedCodexEligible(It))
			{
				RedCodexIds.AddUnique(It.ItemId);
			}
		}
	};
	CollectCodex(Player->MainBag);
	CollectCodex(Player->RigBag);
	CollectCodex(Player->SafeBag);

	if (OutHaulValue > BestHaulValue) BestHaulValue = OutHaulValue;
	SaveProfile();
}

void UGreylineProfileSubsystem::SettleRaidFailure(AGreylineCharacter* Player, int64& OutLostValue)
{
	EnsureLoaded();
	OutLostValue = 0;
	if (!Player) return;

	// 安全箱保住，其余背包物资、已穿装备与已装枪械配件全部丢失
	SafeBag.Items.Reset();
	SafeBag.Resize(GetSafeBagW(), GetSafeBagH());
	for (const FInventoryItem& It : Player->SafeBag.Items) SafeBag.AddItemAuto(It);
	LobbyRigBag.Items.Reset();
	LobbyRigBag.Resize(4, 2);
	LobbyMainBag.Items.Reset();
	LobbyMainBag.Resize(GetMainBagW(), GetMainBagH());

	OutLostValue = Player->MainBag.GetTotalSellValue() + Player->RigBag.GetTotalSellValue();
	auto AddRefPrice = [&](const FString& Wid) { FGreylineWeaponRow W; if (GreylineData::FindWeapon(Wid, W)) { FInventoryItem It; if (GreylineData::BuildWeaponItem(Wid, It)) OutLostValue += It.SellValue; } };
	AddRefPrice(Primary1WeaponId); AddRefPrice(Primary2WeaponId); AddRefPrice(PistolWeaponId);

	Primary1WeaponId = TEXT("");
	Primary2WeaponId = TEXT("");
	PistolWeaponId = TEXT("");
	VestArmorId = TEXT("");
	HelmetArmorId = TEXT("");
	VestDurability = -1.f;
	HelmetDurability = -1.f;
	bRookieLoanerActive = false;
	// 修复 WO-1000：阵亡清空三槽枪械配件，防止死后无限保留/退款配件
	AttachIdsSlot1.Reset();
	AttachIdsSlot2.Reset();
	AttachIdsSlot3.Reset();
	MedPackLevel = 0;

	SaveProfile();
}

FString UGreylineProfileSubsystem::GetRaidHistoryJson() const
{
	return RaidHistoryJson.IsEmpty() ? TEXT("[]") : RaidHistoryJson;
}

void UGreylineProfileSubsystem::RecordRaidResult(const FString& Reason, int64 Haul, int64 SafeValue, int32 Kills, float DurationSec, const FString& ExtraTitle)
{
	EnsureLoaded();
	// 每局只在结算入口递增一次：场次 +1；撤离成功 +1 撤离；KIA/MIA +1 阵亡
	TotalRaids++;
	if (Reason == TEXT("EXTRACT_SUCCESS")) TotalExtracts++;
	else TotalDeaths++;

	TArray<TSharedPtr<FJsonValue>> History;
	if (!RaidHistoryJson.IsEmpty())
	{
		TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(RaidHistoryJson);
		TSharedPtr<FJsonValue> Parsed;
		if (FJsonSerializer::Deserialize(Reader, Parsed) && Parsed.IsValid() && Parsed->Type == EJson::Array)
		{
			History = Parsed->AsArray();
		}
	}

	TSharedPtr<FJsonObject> Entry = MakeShared<FJsonObject>();
	Entry->SetStringField(TEXT("time"), FDateTime::Now().ToString(TEXT("%m-%d %H:%M")));
	Entry->SetStringField(TEXT("result"), Reason);
	Entry->SetStringField(TEXT("title"), ExtraTitle);
	Entry->SetNumberField(TEXT("haul"), (double)Haul);
	Entry->SetNumberField(TEXT("safe"), (double)SafeValue);
	Entry->SetNumberField(TEXT("kills"), Kills);
	Entry->SetNumberField(TEXT("seconds"), (double)DurationSec);
	History.Add(MakeShared<FJsonValueObject>(Entry));
	while (History.Num() > 10) History.RemoveAt(0);

	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&RaidHistoryJson);
	FJsonSerializer::Serialize(History, Writer);
	SaveProfile();
}

static TSharedPtr<FJsonObject> ItemToJson(const FInventoryItem& It)
{
	TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetStringField(TEXT("item_id"), It.ItemId);
	O->SetNumberField(TEXT("stack"), It.Stack);
	O->SetNumberField(TEXT("dur"), It.MaxDurability > 0.f ? (double)It.Durability : 1.0);
	return O;
}

static TArray<TSharedPtr<FJsonValue>> MakeAttachmentArrayValue(const TArray<FString>& Ids)
{
	TArray<TSharedPtr<FJsonValue>> Arr;
	for (const FString& Id : Ids) Arr.Add(MakeShared<FJsonValueString>(Id));
	return Arr;
}

static void ReadStringArray(const TSharedRef<FJsonObject>& Root, const TCHAR* Key, TArray<FString>& Out)
{
	Out.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (!Root->TryGetArrayField(Key, Arr) || !Arr) return;
	for (const TSharedPtr<FJsonValue>& V : *Arr)
	{
		if (V.IsValid() && V->Type == EJson::String) Out.Add(V->AsString());
	}
}

void UGreylineProfileSubsystem::WriteItemsArray(TSharedRef<FJsonObject> Root, const TCHAR* Key, const FBagGrid& Bag) const
{
	TArray<TSharedPtr<FJsonValue>> Arr;
	for (const FInventoryItem& It : Bag.Items) Arr.Add(MakeShared<FJsonValueObject>(ItemToJson(It)));
	Root->SetArrayField(Key, Arr);
}

void UGreylineProfileSubsystem::ReadItemsArray(const TSharedRef<FJsonObject>& Root, const TCHAR* Key, FBagGrid& Target) const
{
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (!Root->TryGetArrayField(Key, Arr) || !Arr) return;
	Target.Items.Reset();
	for (const TSharedPtr<FJsonValue>& V : *Arr)
	{
		TSharedPtr<FJsonObject> O = V->AsObject();
		if (!O.IsValid()) continue;
		FString Id;
		if (!O->TryGetStringField(TEXT("item_id"), Id)) continue;
		int32 Stack = (int32)O->GetNumberField(TEXT("stack"));
		double Dur = O->GetNumberField(TEXT("dur"));
		FGreylineItemRow R;
		if (GreylineData::FindItem(Id, R))
		{
			float Ratio = 1.f;
			if (R.kind == TEXT("Armor"))
			{
				FGreylineArmorRow AR;
				if (GreylineData::FindArmor(R.ref_id, AR) && AR.durability > 0) Ratio = (float)Dur / (float)AR.durability;
			}
			FInventoryItem It = GreylineData::MakeItem(R, FMath::Max(1, Stack), Ratio);
			if (R.max_uses > 0 && It.MaxDurability > 0.f)
			{
				// 门禁卡等使用次数物品：dur 存的是剩余次数绝对值，往返不丢次数
				It.Durability = FMath::Clamp((float)Dur, 0.f, It.MaxDurability);
			}
			Target.AddItemAuto(It);
		}
	}
}

void UGreylineProfileSubsystem::SaveProfile()
{
	TSharedPtr<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("version"), 1);
	Root->SetNumberField(TEXT("credits"), (double)Credits);
	Root->SetNumberField(TEXT("bag_level"), BagLevel);
	Root->SetNumberField(TEXT("safe_level"), SafeLevel);
	Root->SetNumberField(TEXT("stash_level"), StashLevel);
	Root->SetNumberField(TEXT("ammo_t556"), AmmoTier556);
	Root->SetNumberField(TEXT("ammo_t762"), AmmoTier762);
	Root->SetNumberField(TEXT("ammo_t9"), AmmoTier9);
	Root->SetNumberField(TEXT("med_pack"), MedPackLevel);
	Root->SetStringField(TEXT("primary1"), Primary1WeaponId);
	Root->SetStringField(TEXT("primary2"), Primary2WeaponId);
	Root->SetStringField(TEXT("pistol"), PistolWeaponId);
	Root->SetStringField(TEXT("vest"), VestArmorId);
	Root->SetStringField(TEXT("helmet"), HelmetArmorId);
	Root->SetNumberField(TEXT("vest_dur"), (double)VestDurability);
	Root->SetNumberField(TEXT("helmet_dur"), (double)HelmetDurability);
	Root->SetBoolField(TEXT("rookie_loaner"), bRookieLoanerActive);
	Root->SetStringField(TEXT("operator_id"), OperatorId);
	Root->SetNumberField(TEXT("total_raids"), TotalRaids);
	Root->SetNumberField(TEXT("total_extracts"), TotalExtracts);
	Root->SetNumberField(TEXT("total_kills"), TotalKills);
	Root->SetNumberField(TEXT("total_deaths"), TotalDeaths);
	Root->SetNumberField(TEXT("best_haul"), (double)BestHaulValue);
	Root->SetStringField(TEXT("difficulty"), DifficultyId);
	Root->SetNumberField(TEXT("training_level"), TrainingLevel);
	Root->SetNumberField(TEXT("medbay_level"), MedBayLevel);
	Root->SetArrayField(TEXT("att1"), MakeAttachmentArrayValue(AttachIdsSlot1));
	Root->SetArrayField(TEXT("att2"), MakeAttachmentArrayValue(AttachIdsSlot2));
	Root->SetArrayField(TEXT("att3"), MakeAttachmentArrayValue(AttachIdsSlot3));
	Root->SetArrayField(TEXT("red_codex"), MakeAttachmentArrayValue(RedCodexIds));
	Root->SetStringField(TEXT("raid_history"), RaidHistoryJson);
	WriteItemsArray(Root.ToSharedRef(), TEXT("stash"), StashBag);
	WriteItemsArray(Root.ToSharedRef(), TEXT("safe"), SafeBag);
	WriteItemsArray(Root.ToSharedRef(), TEXT("lobby_rig"), LobbyRigBag);
	WriteItemsArray(Root.ToSharedRef(), TEXT("lobby_main"), LobbyMainBag);

	FString Json;
	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Json);
	FJsonSerializer::Serialize(Root.ToSharedRef(), Writer);

	// 修复 WO-1000：原子写入（.tmp 写入校验 → 旧主档存 .bak → .tmp 替换主档）
	const FString MainPath = ProfileFilePath();
	const FString TmpPath = ProfileTempPath();
	const FString BakPath = ProfileBackupPath();
	if (FFileHelper::SaveStringToFile(Json, *TmpPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();
		if (PF.FileExists(*MainPath))
		{
			PF.CopyFile(*BakPath, *MainPath);
		}
		if (!PF.MoveFile(*MainPath, *TmpPath))
		{
			PF.CopyFile(*MainPath, *TmpPath);
			PF.DeleteFile(*TmpPath);
		}
	}
}

bool UGreylineProfileSubsystem::LoadProfile()
{
	auto TryParse = [&](const FString& Path, TSharedPtr<FJsonObject>& OutRoot) -> bool
	{
		FString Json;
		if (!FFileHelper::LoadFileToString(Json, *Path)) return false;
		TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Json);
		return FJsonSerializer::Deserialize(Reader, OutRoot) && OutRoot.IsValid();
	};

	TSharedPtr<FJsonObject> Root;
	// 严格优先读主文件 GreylineProfile.json，仅主文件缺失或损坏时回退 .bak（保 test_bridge.py 兼容）
	if (!TryParse(ProfileFilePath(), Root))
	{
		if (!TryParse(ProfileBackupPath(), Root)) return false;
		UE_LOG(LogTemp, Warning, TEXT("GreylineProfile primary missing/corrupt; restored from .bak"));
	}

	Credits = (int64)Root->GetNumberField(TEXT("credits"));
	BagLevel = FMath::Clamp((int32)Root->GetNumberField(TEXT("bag_level")), 1, 4);
	SafeLevel = FMath::Clamp((int32)Root->GetNumberField(TEXT("safe_level")), 1, 4);
	StashLevel = FMath::Clamp((int32)Root->GetNumberField(TEXT("stash_level")), 1, 4);
	Root->TryGetNumberField(TEXT("ammo_t556"), AmmoTier556);
	Root->TryGetNumberField(TEXT("ammo_t762"), AmmoTier762);
	Root->TryGetNumberField(TEXT("ammo_t9"), AmmoTier9);
	Root->TryGetNumberField(TEXT("med_pack"), MedPackLevel);
	Root->TryGetStringField(TEXT("primary1"), Primary1WeaponId);
	Root->TryGetStringField(TEXT("primary2"), Primary2WeaponId);
	Root->TryGetStringField(TEXT("pistol"), PistolWeaponId);
	Root->TryGetStringField(TEXT("vest"), VestArmorId);
	Root->TryGetStringField(TEXT("helmet"), HelmetArmorId);
	double VDur = -1.0, HDur = -1.0;
	if (Root->TryGetNumberField(TEXT("vest_dur"), VDur)) VestDurability = (float)VDur; else VestDurability = -1.f;
	if (Root->TryGetNumberField(TEXT("helmet_dur"), HDur)) HelmetDurability = (float)HDur; else HelmetDurability = -1.f;
	Root->TryGetBoolField(TEXT("rookie_loaner"), bRookieLoanerActive);
	Root->TryGetStringField(TEXT("operator_id"), OperatorId);
	Root->TryGetNumberField(TEXT("total_raids"), TotalRaids);
	Root->TryGetNumberField(TEXT("total_extracts"), TotalExtracts);
	Root->TryGetNumberField(TEXT("total_kills"), TotalKills);
	Root->TryGetNumberField(TEXT("total_deaths"), TotalDeaths);
	BestHaulValue = (int64)Root->GetNumberField(TEXT("best_haul"));
	Root->TryGetStringField(TEXT("difficulty"), DifficultyId);
	if (DifficultyId.IsEmpty()) DifficultyId = TEXT("D_NORMAL");
	Root->TryGetNumberField(TEXT("training_level"), TrainingLevel);
	Root->TryGetNumberField(TEXT("medbay_level"), MedBayLevel);
	TrainingLevel = FMath::Clamp(TrainingLevel, 0, 5);
	MedBayLevel = FMath::Clamp(MedBayLevel, 0, 5);
	ReadStringArray(Root.ToSharedRef(), TEXT("att1"), AttachIdsSlot1);
	ReadStringArray(Root.ToSharedRef(), TEXT("att2"), AttachIdsSlot2);
	ReadStringArray(Root.ToSharedRef(), TEXT("att3"), AttachIdsSlot3);
	ReadStringArray(Root.ToSharedRef(), TEXT("red_codex"), RedCodexIds);
	Root->TryGetStringField(TEXT("raid_history"), RaidHistoryJson);
	if (RaidHistoryJson.IsEmpty()) RaidHistoryJson = TEXT("[]");

	StashBag = FBagGrid();
	StashBag.Resize(GetStashW(), GetStashH());
	SafeBag = FBagGrid();
	SafeBag.Resize(GetSafeBagW(), GetSafeBagH());
	LobbyRigBag = FBagGrid();
	LobbyRigBag.Resize(4, 2);
	LobbyMainBag = FBagGrid();
	LobbyMainBag.Resize(GetMainBagW(), GetMainBagH());
	ReadItemsArray(Root.ToSharedRef(), TEXT("stash"), StashBag);
	ReadItemsArray(Root.ToSharedRef(), TEXT("safe"), SafeBag);
	ReadItemsArray(Root.ToSharedRef(), TEXT("lobby_rig"), LobbyRigBag);
	ReadItemsArray(Root.ToSharedRef(), TEXT("lobby_main"), LobbyMainBag);
	return true;
}

FString UGreylineProfileSubsystem::GetSummaryJson()
{
	EnsureLoaded();
	TSharedPtr<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("credits"), (double)Credits);
	Root->SetNumberField(TEXT("stash_items"), StashBag.Items.Num());
	Root->SetNumberField(TEXT("safe_items"), SafeBag.Items.Num());
	Root->SetNumberField(TEXT("total_raids"), TotalRaids);
	Root->SetNumberField(TEXT("total_extracts"), TotalExtracts);
	Root->SetNumberField(TEXT("total_kills"), TotalKills);
	Root->SetNumberField(TEXT("total_deaths"), TotalDeaths);
	Root->SetNumberField(TEXT("extract_rate"), TotalRaids > 0 ? (int32)(100 * TotalExtracts / TotalRaids) : 0);
	Root->SetNumberField(TEXT("red_codex_count"), RedCodexIds.Num());
	Root->SetArrayField(TEXT("red_codex"), MakeAttachmentArrayValue(RedCodexIds));
	Root->SetNumberField(TEXT("training_level"), TrainingLevel);
	Root->SetNumberField(TEXT("medbay_level"), MedBayLevel);
	Root->SetStringField(TEXT("difficulty"), DifficultyId);
	Root->SetStringField(TEXT("primary1"), Primary1WeaponId);
	Root->SetStringField(TEXT("primary2"), Primary2WeaponId);
	Root->SetStringField(TEXT("pistol"), PistolWeaponId);
	Root->SetStringField(TEXT("vest"), VestArmorId);
	Root->SetStringField(TEXT("helmet"), HelmetArmorId);
	Root->SetStringField(TEXT("operator"), OperatorId);
	Root->SetNumberField(TEXT("bag_level"), BagLevel);
	Root->SetNumberField(TEXT("safe_level"), SafeLevel);
	FString Out;
	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(Root.ToSharedRef(), Writer);
	return Out;
}
