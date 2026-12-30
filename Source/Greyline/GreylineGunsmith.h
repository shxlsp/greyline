#pragma once

#include "CoreMinimal.h"
#include "GreylineTypes.h"

/** 对应 data/attachments.csv 的一行配件配置（纯 C++ struct，不带 UHT 反射，避免并行编译冲突） */
struct FGreylineAttachmentRow
{
	FString attach_id;
	FString display_name;
	FString slot;                 // Optic / Muzzle / Grip / Mag / Stock
	FString compatible_calibers;  // "All" 或竖线分隔口径（如 5.56|9x19）
	int32 price = 0;
	int32 sell_value = 0;
	int32 mag_size_add = 0;
	float reload_mult = 1.f;
	float recoil_pitch_mult = 1.f;
	float recoil_yaw_mult = 1.f;
	float ads_time_mult = 1.f;
	float ads_spread_mult = 1.f;
	float hip_spread_mult = 1.f;
	float zoom_mult = 1.f;
	int32 silenced = 0;
	float weight_kg = 0.f;
	FString desc;
};

namespace GreylineGunsmith
{
	// 配件表缓存读取（首次调用读取工程 data/attachments.csv，进程内缓存）
	const TArray<FGreylineAttachmentRow>& GetAttachments();
	void ReloadAttachments();
	bool FindAttachment(const FString& AttachId, FGreylineAttachmentRow& Out);

	// 固定槽位顺序与中文名
	TArray<FString> GetSlotNames();
	FString SlotDisplayName(const FString& Slot);

	// 兼容性：槽位属于该武器允许槽位，且口径匹配（All 或竖线分隔包含武器口径）
	bool IsAttachmentCompatible(const FString& AttachId, const FString& WeaponId);
	bool IsSlotAllowedForWeapon(const FString& Slot, const FString& WeaponId);

	// 综合效果摘要（供 HUD 预览），如 "后坐 -22% | 换弹 +12% | 消音"
	FString BuildSummaryText(const TArray<FString>& AttachIds, const FString& WeaponId);

	// 武器分类（AR/SMG/SR/SG/HG），用于外观分化；CSV 缺列时回退到口径/ID 推断
	FString GetWeaponCategory(const FString& WeaponId);

	/**
	 * 纯计算（无世界、无渲染依赖，单测可安全调用）：从 BaseRow 非叠加地重算一行武器属性。
	 * 所有倍率在 BaseRow 基础上重新乘算，重复调用结果完全一致；mag_size 加 mag_size_add，
	 * 弹匣下限 1；ads_zoom 封顶 [1.05, 5.5]；消音器命中时初速乘 0.92。
	 * @param OutRow      重算后的武器行（输出）
	 * @param OutSilenced 任一消音配件命中时为 true
	 * @param OutWeightKg 配件合计重量（输出，不含枪体本身）
	 * @return 是否至少命中一件合法配件
	 */
	bool ComputeModifiedRow(const FGreylineWeaponRow& BaseRow, const TArray<FString>& AttachIds,
		FGreylineWeaponRow& OutRow, bool& OutSilenced, float& OutWeightKg);
}
