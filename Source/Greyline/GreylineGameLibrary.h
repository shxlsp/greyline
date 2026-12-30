#pragma once

#include "CoreMinimal.h"
#include "GreylineTypes.h"

class UFont;
class UFontFace;

/** 对应 data/difficulties.csv */
struct FGreylineDifficultySpec
{
	FString diff_id;
	FString display_name;
	FString desc;
	int64 entry_fee = 0;
	float ai_hp_mult = 1.f;
	float ai_dmg_mult = 1.f;
	float ai_acc_mult = 1.f;
	float loot_luck_mult = 1.f;
	int32 extra_squad_count = 0;
};

namespace GreylineData
{
	// CSV 缓存读取（首次调用读取工程 data/*.csv，进程内缓存）
	const TArray<FGreylineWeaponRow>& GetWeapons();
	const TArray<FGreylineAmmoRow>& GetAmmos();
	const TArray<FGreylineItemRow>& GetItems();
	const TArray<FGreylineArmorRow>& GetArmors();
	const TArray<FGreylineLootTableRow>& GetLootTables();
	const TArray<FGreylineExtractRow>& GetExtracts();
	const TArray<FGreylineOperatorSpec>& GetOperators();
	const TArray<FGreylineDifficultySpec>& GetDifficulties();
	void ReloadAll();
	void ReloadDifficulties();

	bool FindWeapon(const FString& WeaponId, FGreylineWeaponRow& Out);
	bool FindAmmo(const FString& AmmoId, FGreylineAmmoRow& Out);
	bool FindItem(const FString& ItemId, FGreylineItemRow& Out);
	bool FindItemByRef(const FString& Kind, const FString& RefId, FGreylineItemRow& Out);
	bool FindArmor(const FString& ArmorId, FGreylineArmorRow& Out);
	bool FindLootTable(const FString& TableId, FGreylineLootTableRow& Out);
	bool FindExtract(const FString& ExtractId, FGreylineExtractRow& Out);
	bool FindOperator(const FString& OperatorId, FGreylineOperatorSpec& Out);
	bool FindDifficulty(const FString& DiffId, FGreylineDifficultySpec& Out);

	FInventoryItem MakeItem(const FGreylineItemRow& Row, int32 Count = 1, float DurabilityRatio = 1.f);
	bool MakeItemById(const FString& ItemId, FInventoryItem& Out, int32 Count = 1, float DurabilityRatio = 1.f);
	FInventoryItem MakeWeaponItem(const FString& WeaponId, int32& OutSellValue); // 内部用 MakeWeaponItemSafe
	bool BuildWeaponItem(const FString& WeaponId, FInventoryItem& Out);
	bool BuildArmorItem(const FString& ArmorId, FInventoryItem& Out, float DurRatio = 1.f);

	// 与 tools/validate_data.py 完全一致的穿透与伤害公式
	float ComputeFalloffMult(float DistCm, float OptimalRangeCm);
	float ComputeBulletDamage(const FGreylineAmmoRow& Ammo, const FGreylineArmorRow* ArmorRow, float DurBefore,
		const FName& Zone, float DistCm, float OptRangeCm, bool& bOutPen, float& OutDurLoss);

	// 权重掉落表抽取
	TArray<FInventoryItem> RollLootTable(const FString& TableId);

	FLinearColor RarityColor(const FString& Rarity);
	FLinearColor TierColor(int32 Tier);
	FString FormatMoney(int64 Value);
	FString TierDisplayName(int32 Tier);

	// 中文字体（把导入的 FontFace 包装成运行时 UFont，用于 Canvas 与 Slate 中文绘制）
	UFont* GetCJKFont();
}
