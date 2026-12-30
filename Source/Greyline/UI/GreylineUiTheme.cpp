#include "UI/GreylineUiTheme.h"

#include "Engine/Font.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"

UGreylineUiTheme::UGreylineUiTheme()
{
}

FLinearColor UGreylineUiTheme::GetGearTierColor(int32 Tier, EGreylineColorblindMode Mode) const
{
	const int32 T = FMath::Clamp(Tier, 1, 6);
	if (Mode == EGreylineColorblindMode::Deuteranopia || Mode == EGreylineColorblindMode::Protanopia)
	{
		// 红绿色盲高对比方案（蓝-黄-白-橙-紫区分）
		switch (T)
		{
		case 1: return FLinearColor(0.80f, 0.82f, 0.85f, 1.f); // 灰白
		case 2: return FLinearColor(0.35f, 0.80f, 0.98f, 1.f); // 亮天蓝
		case 3: return FLinearColor(0.12f, 0.45f, 1.00f, 1.f); // 深科技蓝
		case 4: return FLinearColor(0.76f, 0.46f, 1.00f, 1.f); // 紫罗兰
		case 5: return FLinearColor(1.00f, 0.85f, 0.16f, 1.f); // 亮黄
		default: return FLinearColor(1.00f, 0.40f, 0.08f, 1.f);// 炽橙红
		}
	}
	if (Mode == EGreylineColorblindMode::Tritanopia)
	{
		// 蓝黄色盲高对比方案（红-青-粉-白区分）
		switch (T)
		{
		case 1: return FLinearColor(0.80f, 0.82f, 0.85f, 1.f);
		case 2: return FLinearColor(0.15f, 0.88f, 0.82f, 1.f);
		case 3: return FLinearColor(0.05f, 0.62f, 0.72f, 1.f);
		case 4: return FLinearColor(0.95f, 0.46f, 0.78f, 1.f);
		case 5: return FLinearColor(1.00f, 0.70f, 0.56f, 1.f);
		default: return FLinearColor(1.00f, 0.18f, 0.28f, 1.f);
		}
	}
	// Default: 严格对齐 02_ART_BIBLE_APEX_STYLE.md §2.2
	switch (T)
	{
	case 1: return FLinearColor(0.796f, 0.824f, 0.851f, 1.f); // #CBD2D9
	case 2: return FLinearColor(0.180f, 0.898f, 0.545f, 1.f); // #2EE58B
	case 3: return FLinearColor(0.208f, 0.655f, 1.000f, 1.f); // #35A7FF
	case 4: return FLinearColor(0.710f, 0.420f, 1.000f, 1.f); // #B56BFF
	case 5: return FLinearColor(1.000f, 0.722f, 0.180f, 1.f); // #FFB82E
	default: return FLinearColor(1.000f, 0.212f, 0.278f, 1.f);// #FF3647
	}
}

FLinearColor UGreylineUiTheme::GetItemRarityColor(const FString& Rarity, EGreylineColorblindMode Mode) const
{
	if (Rarity.Equals(TEXT("Red"), ESearchCase::IgnoreCase)) return GetGearTierColor(6, Mode);
	if (Rarity.Equals(TEXT("Gold"), ESearchCase::IgnoreCase)) return GetGearTierColor(5, Mode); // 兼容旧标签
	if (Rarity.Equals(TEXT("Epic"), ESearchCase::IgnoreCase)) return GetGearTierColor(4, Mode);
	if (Rarity.Equals(TEXT("Rare"), ESearchCase::IgnoreCase)) return GetGearTierColor(3, Mode);
	if (Rarity.Equals(TEXT("Uncommon"), ESearchCase::IgnoreCase)) return GetGearTierColor(2, Mode);
	return GetGearTierColor(1, Mode);
}

UGreylineUiTheme* UGreylineUiTheme::CreateDefaultFallback(UObject* Outer)
{
	UGreylineUiTheme* T = NewObject<UGreylineUiTheme>(Outer ? Outer : GetTransientPackage());
	T->DisplayFont = LoadObject<UFont>(nullptr, TEXT("/Game/UI/Fonts/F_Display.F_Display"));
	T->BodyFont = LoadObject<UFont>(nullptr, TEXT("/Game/UI/Fonts/F_Body.F_Body"));
	T->MatChamferPanel = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Materials/M_UI_ChamferPanel.M_UI_ChamferPanel"));
	T->MatArmorSegmentBar = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Materials/M_UI_ArmorSegmentBar.M_UI_ArmorSegmentBar"));
	T->MatRadialWheel = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Materials/M_UI_RadialWheel.M_UI_RadialWheel"));
	T->MatScopeOverlay = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Materials/M_UI_ScopeOverlay.M_UI_ScopeOverlay"));
	T->MatMinimapMask = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Materials/M_UI_MinimapMask.M_UI_MinimapMask"));
	return T;
}
