#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GreylineTypes.h"
#include "GreylineProfileSubsystem.generated.h"

class AGreylineCharacter;

UCLASS()
class UGreylineProfileSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	void EnsureLoaded();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	void SaveProfile();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool LoadProfile();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	void ResetProfileToDefaults();

	// 起装预设：0 新兵轻装(4.5万) 1 精英特战(12.8万) 2 重装猛攻(29.5万)
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool ApplyKitPreset(int32 PresetIdx);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool ClaimFreeRookieKit();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool BuyCatalogItem(const FString& ItemId);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool SellStashItemByUidString(const FString& UidStr);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int32 SellAllLootInStash();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool EquipFromStashByUidString(const FString& UidStr);

	// Slot: 1=主武器1 2=主武器2 3=手枪 4=背心 5=头盔
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UnequipSlotToStash(int32 SlotIdx);

	// 战前打包：仓库 ↔ 出征胸挂/主包/安全箱（WO-1000）
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool MoveStashItemToLobbyBag(const FString& UidStr, const FString& TargetBagKey);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool MoveLobbyBagItemToStash(const FString& UidStr, const FString& SourceBagKey);

	// 大厅修甲（WO-1000：持久化耐久 + 付费修满）
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int64 GetEquippedArmorRepairCost() const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool RepairEquippedArmor();

	// 静态纯计算供单测验证（防堆叠刷钱 / 溢出折现公式 / 大红图鉴过滤）
	static int64 ComputeCatalogBuyCost(const FGreylineItemRow& Row, int32 StackCount);
	static int64 ComputeOverflowPayout(int64 FullSellValue, int32 TotalStack, int32 AddedCount);
	static bool IsRedCodexEligible(const FInventoryItem& It);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UpgradeBag();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UpgradeSafeBox();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UpgradeStash();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UpgradeTraining();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool UpgradeMedBay();

	// 统一升级接口（Kind：0=主包扩容 1=安全箱 2=仓库 3=训练中心 4=医疗站）
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int32 GetUpgradeLevel(int32 Kind) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int32 GetUpgradeMaxLevel(int32 Kind) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int64 GetUpgradeCost(int32 Kind) const;

	// 难度选择
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool SelectDifficulty(const FString& InDiffId);

	// 配件存取（槽位 1=主武器1 2=主武器2 3=手枪）
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	TArray<FString> GetAttachmentsForSlot(int32 SlotIdx) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool BuyAndInstallAttachment(int32 SlotIdx, const FString& AttachId);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int64 GetAttachmentNetCost(int32 SlotIdx, const FString& AttachId) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	bool RemoveAttachment(int32 SlotIdx, const FString& SlotName);

	// 战绩图鉴
	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	FString GetRaidHistoryJson() const;

	void RecordRaidResult(const FString& Reason, int64 Haul, int64 SafeValue, int32 Kills, float DurationSec, const FString& ExtraTitle);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	void SelectOperator(const FString& InOperatorId);

	// 结算：返回本次带出总价值与溢出折现额
	void SettleRaidSuccess(AGreylineCharacter* Player, int64& OutHaulValue, int64& OutOverflowSold);
	void SettleRaidFailure(AGreylineCharacter* Player, int64& OutLostValue);

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	FString GetSummaryJson();

	UFUNCTION(BlueprintCallable, Category="Greyline|Profile")
	int64 GetCredits() const { return Credits; }

	// 背包与仓库尺寸规则
	int32 GetMainBagW() const { return (BagLevel == 1) ? 6 : (BagLevel == 2 ? 7 : (BagLevel == 3 ? 8 : 9)); }
	int32 GetMainBagH() const { return (BagLevel == 1) ? 8 : (BagLevel == 2 ? 9 : (BagLevel == 3 ? 10 : 11)); }
	int32 GetSafeBagW() const { return (SafeLevel == 1) ? 2 : (SafeLevel == 2 ? 3 : (SafeLevel == 3 ? 3 : 4)); }
	int32 GetSafeBagH() const { return (SafeLevel == 1) ? 2 : (SafeLevel == 2 ? 2 : (SafeLevel == 3 ? 3 : 4)); }
	int32 GetStashW() const { return (StashLevel == 1) ? 14 : (StashLevel == 2 ? 18 : (StashLevel == 3 ? 24 : 28)); }
	int32 GetStashH() const { return (StashLevel == 1) ? 12 : (StashLevel == 2 ? 14 : (StashLevel == 3 ? 16 : 18)); }

	// 公开字段供 C++ 直接高效读写（UI / 角色同步）
	int64 Credits = 450000;
	int32 BagLevel = 1;
	int32 SafeLevel = 1;
	int32 StashLevel = 1;
	int32 AmmoTier556 = 3;
	int32 AmmoTier762 = 3;
	int32 AmmoTier9 = 2;
	int32 MedPackLevel = 1;
	FString Primary1WeaponId = TEXT("W_AR556");
	FString Primary2WeaponId = TEXT("W_SMG9");
	FString PistolWeaponId = TEXT("W_P92");
	FString VestArmorId = TEXT("V_CARRIER_3");
	FString HelmetArmorId = TEXT("H_MIL_3");
	float VestDurability = -1.f;   // -1 表示满耐久（向后兼容旧档）
	float HelmetDurability = -1.f; // -1 表示满耐久（向后兼容旧档）
	bool bRookieLoanerActive = false; // 免费救济装标记（防反复领装备卖钱）
	FString OperatorId = TEXT("OP_ASSAULT");
	int32 TotalRaids = 0;
	int32 TotalExtracts = 0;
	int32 TotalKills = 0;
	int32 TotalDeaths = 0;
	int64 BestHaulValue = 0;
	int32 LastKitCost = 0;
	bool bAutoDeployNextLevel = false; // 点“再行动一局”时重开地图后直接潜入、跳过大厅

	// 行动难度（默认普通行动，0 入场费）
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	FString DifficultyId = TEXT("D_NORMAL");

	// 改枪台配件（槽位 1/2/3，对应主武器1/主武器2/手枪）
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	TArray<FString> AttachIdsSlot1;
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	TArray<FString> AttachIdsSlot2;
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	TArray<FString> AttachIdsSlot3;

	// 特勤处升级等级（训练中心 / 医疗站）
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	int32 TrainingLevel = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	int32 MedBayLevel = 0;

	// 大红收藏图鉴
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	TArray<FString> RedCodexIds;

	// 最近战绩（JSON 数组字符串，最多 10 局）
	UPROPERTY(BlueprintReadOnly, Category="Greyline|Profile")
	FString RaidHistoryJson = TEXT("[]");

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FBagGrid StashBag;
	FBagGrid SafeBag;
	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FBagGrid LobbyRigBag;
	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FBagGrid LobbyMainBag;

private:
	bool bLoaded = false;
	void BootstrapNewProfile();
	bool SpendUpgrade(int32 Kind);
	const FString& WeaponIdForSlot(int32 SlotIdx) const;
	TArray<FString>& AttachArrayForSlot(int32 SlotIdx);
	void WriteItemsArray(TSharedRef<FJsonObject> Root, const TCHAR* Key, const FBagGrid& Bag) const;
	void ReadItemsArray(const TSharedRef<FJsonObject>& Root, const TCHAR* Key, FBagGrid& Target) const;
};
