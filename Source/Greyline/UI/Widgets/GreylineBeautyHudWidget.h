#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GreylineBeautyHudWidget.generated.h"

class UTextBlock;
class UImage;
class UBorder;
class UMaterialInstanceDynamic;
class UGreylineUiTheme;

/**
 * 纯 C++ 声明式 UUserWidget 生产级 Apex 局内 HUD 样板（WO-1052，零 Python .uasset，纯文本可 diff！）：
 * - 左下角：分段式护甲条（M_UI_ArmorSegmentBar + 掉甲橘红拖尾残影）+ 粗体生命数值 + 干员状态徽章；
 * - 右下角：大号当前弹药 / 备弹 + 口径穿深徽章 + 武器名；
 * - 顶部：紧凑倒计时与状态标；
 * - 中心：动态准星与护甲色跳字弹窗。
 */
UCLASS()
class UGreylineBeautyHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UFUNCTION(BlueprintCallable, Category="Greyline|HUD")
	void PushDamageNumber(float Amount, int32 ArmorTier, bool bCracked, bool bHeadshot);

	UFUNCTION(BlueprintCallable, Category="Greyline|HUD")
	static UGreylineBeautyHudWidget* SpawnForPlayer(APlayerController* PC);

protected:
	UPROPERTY() TObjectPtr<UGreylineUiTheme> Theme;
	UPROPERTY() TObjectPtr<UImage> ArmorBarImg;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ArmorBarMid;
	UPROPERTY() TObjectPtr<UImage> HpBarFill;
	UPROPERTY() TObjectPtr<UTextBlock> HpNumberText;
	UPROPERTY() TObjectPtr<UTextBlock> ArmorLabelText;
	UPROPERTY() TObjectPtr<UTextBlock> WeaponNameText;
	UPROPERTY() TObjectPtr<UTextBlock> AmmoMagText;
	UPROPERTY() TObjectPtr<UTextBlock> AmmoResText;
	UPROPERTY() TObjectPtr<UTextBlock> CaliberBadgeText;
	UPROPERTY() TObjectPtr<UTextBlock> TimerText;
	UPROPERTY() TObjectPtr<UTextBlock> DamagePopupText;

private:
	float ArmorLagRatio = 1.f;
	float PopupTimer = 0.f;
	bool bBuilt = false;
};
