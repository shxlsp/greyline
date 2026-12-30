#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GreylineTypes.generated.h"

UENUM()
enum class EGreylineFireMode : uint8
{
	Semi = 0,
	Auto = 1
};

/** 对应 data/weapons.csv */
USTRUCT()
struct FGreylineWeaponRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString weapon_id;
	UPROPERTY() FString caliber;
	UPROPERTY() int32 mag_size = 30;
	UPROPERTY() int32 rpm = 750;
	UPROPERTY() FString fire_modes;
	UPROPERTY() float ads_time_ms = 240.f;
	UPROPERTY() float hip_spread_deg = 2.2f;
	UPROPERTY() float ads_spread_deg = 0.35f;
	UPROPERTY() float recoil_pitch = 1.15f;
	UPROPERTY() float recoil_yaw = 0.42f;
	UPROPERTY() float recoil_recovery_deg_s = 9.5f;
	UPROPERTY() float muzzle_velocity_mps = 880.f;
	UPROPERTY() float reload_tactical_s = 2.1f;
	UPROPERTY() float reload_empty_s = 2.8f;
	UPROPERTY() float ads_zoom = 1.25f;
	UPROPERTY() float optimal_range_m = 70.f;
	UPROPERTY() FString category = TEXT("AR");
	UPROPERTY() FString attachment_slots = TEXT("Optic|Muzzle|Grip|Mag|Stock");
};

/** 对应 data/ammo.csv */
USTRUCT()
struct FGreylineAmmoRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString ammo_id;
	UPROPERTY() FString caliber;
	UPROPERTY() int32 pen_tier = 3;
	UPROPERTY() float base_damage = 28.f;
	UPROPERTY() float armor_damage_mult = 1.3f;
	UPROPERTY() float velocity_mps = 910.f;
};

/** 对应 data/items.csv */
USTRUCT()
struct FGreylineItemRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString item_id;
	UPROPERTY() FString display_name;
	UPROPERTY() FString kind;
	UPROPERTY() FString ref_id;
	UPROPERTY() int32 grid_w = 1;
	UPROPERTY() int32 grid_h = 1;
	UPROPERTY() float weight_kg = 0.1f;
	UPROPERTY() int32 buy_price = 0;
	UPROPERTY() int32 sell_value = 100;
	UPROPERTY() float heal_amount = 0.f;
	UPROPERTY() FString rarity = TEXT("Common");
	UPROPERTY() int32 max_stack = 1;
	UPROPERTY() int32 max_uses = 0;
};

/** 对应 data/armor.csv */
USTRUCT()
struct FGreylineArmorRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString armor_id;
	UPROPERTY() FString slot; // Helmet / Vest
	UPROPERTY() FString cover_zones; // Head 或 Torso
	UPROPERTY() int32 armor_tier = 2;
	UPROPERTY() int32 durability = 50;
	UPROPERTY() float move_speed_mult = 0.97f;
};

/** 对应 data/loot_tables.csv */
USTRUCT()
struct FGreylineLootTableRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString table_id;
	UPROPERTY() int32 min_rolls = 2;
	UPROPERTY() int32 max_rolls = 3;
	UPROPERTY() FString item_pool;
};

/** 对应 data/extraction_points.csv */
USTRUCT()
struct FGreylineExtractRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY() FString extract_id;
	UPROPERTY() FString display_name;
	UPROPERTY() FString kind;
	UPROPERTY() int32 channel_s = 10;
	UPROPERTY() int32 window_s = 0;
	UPROPERTY() float max_weight_kg = 0.f;
	UPROPERTY() int32 fee_in_raid = 0;
	UPROPERTY() int32 announce_to_all = 0;
	UPROPERTY() int32 enabled = 1;
};

/** 干员配置（data/operators.csv 简易行解析） */
struct FGreylineOperatorSpec
{
	FString operator_id;
	FString display_name;
	FString skill1_name;
	FString skill2_name;
	float skill1_cd = 18.f;
	float skill2_cd = 20.f;
	float speed_mult = 1.f;
	FString desc;
};

/** 两套手感盲测预设 */
struct FGunfeelPreset
{
	FString Label;
	float RecoilPitchMult;
	float RecoilYawMult;
	float RecoveryMult;
	float PosKickMult;
	float BloomMult;
	float BaseFOV;
	float ADSExtraZoom;
};

inline FGunfeelPreset GetGreylinePresetA()
{
	return { TEXT("Plan1"), 0.72f, 0.70f, 1.45f, 0.80f, 0.85f, 95.f, 1.0f };
}

inline FGunfeelPreset GetGreylinePresetB()
{
	return { TEXT("Plan2"), 1.25f, 1.40f, 0.85f, 1.35f, 1.15f, 100.f, 1.05f };
}

/** 局内/仓库中的一件物品实例（含堆叠、护甲耐久与格子坐标） */
USTRUCT(BlueprintType)
struct FInventoryItem
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Meta = (IgnoreForMemberInitializationTest)) FGuid Uid;
	UPROPERTY(BlueprintReadOnly) FString ItemId;
	UPROPERTY(BlueprintReadOnly) FString Name;
	UPROPERTY(BlueprintReadOnly) FString Kind; // Weapon / Ammo / Armor / Med / Loot
	UPROPERTY(BlueprintReadOnly) FString RefId;
	UPROPERTY(BlueprintReadOnly) FString Rarity = TEXT("Common");
	UPROPERTY(BlueprintReadOnly) int32 GridW = 1;
	UPROPERTY(BlueprintReadOnly) int32 GridH = 1;
	UPROPERTY(BlueprintReadOnly) int32 PosX = -1;
	UPROPERTY(BlueprintReadOnly) int32 PosY = -1;
	UPROPERTY(BlueprintReadOnly) int32 Stack = 1;
	UPROPERTY(BlueprintReadOnly) int32 MaxStack = 1;
	UPROPERTY(BlueprintReadOnly) float WeightKg = 0.1f; // 单件/单发重量
	UPROPERTY(BlueprintReadOnly) int32 SellValue = 100; // 单件回收价
	UPROPERTY(BlueprintReadOnly) float HealAmount = 0.f;
	UPROPERTY(BlueprintReadOnly) float Durability = 0.f; // 护甲耐久（非护甲忽略）
	UPROPERTY(BlueprintReadOnly) float MaxDurability = 0.f;

	FInventoryItem() { Uid = FGuid::NewGuid(); }
	float TotalWeight() const { return WeightKg * FMath::Max(1, Stack); }
	int64 TotalSellValue() const { return (int64)SellValue * (int64)FMath::Max(1, Stack); }
};

/** 格子背包：基于矩形占用检测，支持弹药/小物自动堆叠 */
USTRUCT(BlueprintType)
struct FBagGrid
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) int32 GridW = 6;
	UPROPERTY(BlueprintReadOnly) int32 GridH = 8;
	UPROPERTY(BlueprintReadOnly) TArray<FInventoryItem> Items;

	void Resize(int32 InW, int32 InH);
	bool CanPlace(const FInventoryItem& It, int32 X, int32 Y, const FGuid& IgnoreUid) const;
	bool TryAutoPlace(const FInventoryItem& It, int32& OutX, int32& OutY, const FGuid& IgnoreUid) const;
	int32 AddItemAuto(const FInventoryItem& NewIt); // 返回成功放入的数量
	bool RemoveByUid(const FGuid& Uid);
	FInventoryItem* FindByUid(const FGuid& Uid);
	const FInventoryItem* FindByUid(const FGuid& Uid) const;
	int32 IndexOfUid(const FGuid& Uid) const;
	float GetTotalWeight() const;
	int64 GetTotalSellValue() const;
	int32 GetAmmoCount(const FString& AmmoId, const FString& Caliber) const;
	int32 ConsumeAmmo(const FString& AmmoId, const FString& Caliber, int32 Want);
};

/** 单次命中结算输出 */
struct FGreylineHitOutcome
{
	float DamageDealt = 0.f;
	bool bHead = false;
	bool bPenetrated = false;
	bool bArmorHit = false;
	bool bArmorCracked = false;
	int32 ArmorTierHit = 0;
	bool bKilled = false;
	float KillTtkSec = -1.f;
};

/** 阵亡伤害溯源记录（16 条环形缓冲，供 Apex 风格 KIA 伤害明细卡读取） */
USTRUCT(BlueprintType)
struct FGreylineDamageLogEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString AttackerName;
	UPROPERTY(BlueprintReadOnly) FString FactionLabel;
	UPROPERTY(BlueprintReadOnly) FString Caliber;
	UPROPERTY(BlueprintReadOnly) int32 PenTier = 0;
	UPROPERTY(BlueprintReadOnly) FName Zone = NAME_None;
	UPROPERTY(BlueprintReadOnly) float HealthDamage = 0.f;
	UPROPERTY(BlueprintReadOnly) float ArmorDamage = 0.f;
	UPROPERTY(BlueprintReadOnly) bool bPenetrated = false;
	UPROPERTY(BlueprintReadOnly) bool bArmorBroken = false;
	UPROPERTY(BlueprintReadOnly) bool bIsExplosion = false;
	UPROPERTY(BlueprintReadOnly) float TimestampSec = 0.f;
};
