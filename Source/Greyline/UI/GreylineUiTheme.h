#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GreylineUiTheme.generated.h"

class UFont;
class UMaterialInterface;
class USoundBase;

UENUM(BlueprintType)
enum class EGreylineColorblindMode : uint8
{
	Default = 0,
	Deuteranopia = 1,
	Protanopia = 2,
	Tritanopia = 3
};

/**
 * APEX 工业科幻 UI 主题配置资产（WO-1004）：
 * 唯一官方设计 Token 来源（严格分离 5 档物品稀有度与 6 档甲/弹等级），支持 4 套色盲配色方案。
 * 纯 C++ UUserWidget 启动时从 /Game/UI/DA_GreylineUiTheme 加载，缺失时自动回退 C++ 默认精调值。
 */
UCLASS(BlueprintType)
class UGreylineUiTheme : public UDataAsset
{
	GENERATED_BODY()

public:
	UGreylineUiTheme();

	// 核心背景与文本色板（02_ART_BIBLE_APEX_STYLE.md §2.3）
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor BgDeep = FLinearColor(0.043f, 0.059f, 0.082f, 0.90f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor BgElevated = FLinearColor(0.078f, 0.106f, 0.141f, 0.94f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor BorderSubtle = FLinearColor(1.f, 1.f, 1.f, 0.12f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor BorderActive = FLinearColor(1.f, 0.353f, 0.141f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor AccentOrange = FLinearColor(1.f, 0.353f, 0.141f, 1.f);      // #FF5A24
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor AccentCyan = FLinearColor(0.118f, 0.847f, 0.941f, 1.f);   // #1ED8F0
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor AccentYellow = FLinearColor(0.910f, 0.686f, 0.165f, 1.f); // #E8AF2A
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor TextPrimary = FLinearColor(0.949f, 0.961f, 0.973f, 1.f);  // #F2F5F8
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor TextSecondary = FLinearColor(0.561f, 0.616f, 0.678f, 1.f);// #8F9DAD
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor HealthWhite = FLinearColor(0.957f, 0.969f, 0.980f, 1.f);  // #F4F7FA
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor DamageLag = FLinearColor(1.f, 0.353f, 0.141f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colors") FLinearColor DangerRed = FLinearColor(1.f, 0.212f, 0.278f, 1.f);       // #FF3647

	// 字体与 UI 着色器材质引用
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Fonts") TObjectPtr<UFont> DisplayFont;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Fonts") TObjectPtr<UFont> BodyFont;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Materials") TObjectPtr<UMaterialInterface> MatChamferPanel;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Materials") TObjectPtr<UMaterialInterface> MatArmorSegmentBar;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Materials") TObjectPtr<UMaterialInterface> MatRadialWheel;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Materials") TObjectPtr<UMaterialInterface> MatScopeOverlay;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Materials") TObjectPtr<UMaterialInterface> MatMinimapMask;

	// UI 交互音效引用
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Audio") TObjectPtr<USoundBase> SfxHover;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Audio") TObjectPtr<USoundBase> SfxClick;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Audio") TObjectPtr<USoundBase> SfxAttachSnap;

	// 严格分离的查询接口：5 档物品稀有度 vs 6 档甲/弹等级（支持 4 套色盲模式）
	UFUNCTION(BlueprintCallable, Category="Greyline|Theme")
	FLinearColor GetItemRarityColor(const FString& Rarity, EGreylineColorblindMode Mode = EGreylineColorblindMode::Default) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Theme")
	FLinearColor GetGearTierColor(int32 Tier, EGreylineColorblindMode Mode = EGreylineColorblindMode::Default) const;

	// 静态安全默认构造（无需 .uasset 即可在单元测试或离线回退中使用）
	static UGreylineUiTheme* CreateDefaultFallback(UObject* Outer);
};
