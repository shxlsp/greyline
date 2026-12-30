#pragma once

#include "CoreMinimal.h"

// 模式规则层接缝（通用资源三层中的「模式规则」层）。
// 这里只放与具体模式绑定、且可无头测试的纯判定函数：搜打撤的撤离条件、
// 结算去向等。通用核心（移动/武器/伤害/背包网格）不依赖本文件；
// 将来新增模式（如大灾变）时新增自己的规则头文件，不改核心结构。
namespace GreylineModeRules
{
	struct FExtractionContext
	{
		FString Kind;              // Regular / Switch / Weight / Paid / DropBackpack
		bool bSwitchOpen = false;
		float WindowRemaining = 0.f;
		float CarriedWeightKg = 0.f;
		float MaxWeightKg = 0.f;
		int64 Credits = 0;
		int32 FeeInRaid = 0;
		bool bMainBagEmpty = true;
		bool bPlayerDead = false;
	};

	// 撤离点当前是否开放（与玩家无关的部分）
	inline bool IsExtractionOpen(const FExtractionContext& C)
	{
		if (C.Kind == TEXT("Switch"))
		{
			return C.bSwitchOpen && C.WindowRemaining > 0.f;
		}
		return true;
	}

	// 玩家是否满足该撤离点的条件（服务端判定用；客户端只做提示预表现）
	inline bool CanPlayerExtract(const FExtractionContext& C)
	{
		if (C.bPlayerDead || !IsExtractionOpen(C)) return false;
		if (C.Kind == TEXT("Weight")) return C.CarriedWeightKg <= C.MaxWeightKg + 0.01f;
		if (C.Kind == TEXT("Paid")) return C.Credits >= C.FeeInRaid;
		if (C.Kind == TEXT("DropBackpack")) return C.bMainBagEmpty;
		return true;
	}

	// 拾取防重复的最小判定：容器内该格仍有物品且请求者存活、距离内，才允许转移。
	// 真正的物品转移在服务端单线程执行，转移后容器格立即扣减，第二个请求必然落空。
	inline bool CanTakeLoot(bool bPlayerDead, float DistanceCm, float MaxDistanceCm, int32 StackInSlot)
	{
		return !bPlayerDead && StackInSlot > 0 && DistanceCm <= MaxDistanceCm;
	}

	// 背包权威变更（用药/移安全箱/移回主背包/丢弃）的服务端最小校验：
	// 请求者存活且 Uid 合法才允许，物品归属与容量由服务端背包状态再判定。
	inline bool CanMutateBagItem(bool bPlayerDead, bool bUidValid)
	{
		return !bPlayerDead && bUidValid;
	}

	// 客户端上报的开镜进度不可信，服务端钳制到 0-1（NaN 按腰射处理）
	inline float ClampAdsAlpha(float InAdsAlpha)
	{
		if (!(InAdsAlpha >= 0.f)) return 0.f;
		return FMath::Min(InAdsAlpha, 1.f);
	}

	// 服务端射击散布（度）：腰射/开镜插值后叠加移动、蹲伏、冲刺修正。
	// bMovingFast/bCrouched/bSprinting 由服务端按角色速度与姿态推导，不采信客户端。
	inline float ComputeShotSpreadDeg(float HipSpreadDeg, float AdsSpreadDeg, float InAdsAlpha, float BloomMult,
		bool bMovingFast, bool bCrouched, bool bSprinting)
	{
		const float A = ClampAdsAlpha(InAdsAlpha);
		float Spread = FMath::Lerp(HipSpreadDeg, AdsSpreadDeg, A) * BloomMult;
		if (bMovingFast) Spread *= FMath::Lerp(1.45f, 1.15f, A);
		if (bCrouched) Spread *= 0.78f;
		if (bSprinting) Spread *= 2.2f;
		return Spread;
	}

	// 开火频率的服务端校验：两次射击间隔不得小于武器射速对应的间隔（留 15% 容差吸收网络抖动）
	inline bool IsShotTimingValid(double NowSec, double LastShotSec, float Rpm)
	{
		if (LastShotSec <= 0.0) return true;
		const double MinInterval = 60.0 / FMath::Max(30.f, Rpm) * 0.85;
		return (NowSec - LastShotSec) >= MinInterval;
	}
}