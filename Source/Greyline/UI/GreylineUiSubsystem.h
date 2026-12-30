#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "UI/GreylineUiTheme.h"
#include "GreylineUiSubsystem.generated.h"

class UGreylineUiViewModel;
class UTexture2D;

/**
 * UI 全局资源与 ViewModel 托管子系统（WO-1005）：
 * - 启动时加载 /Game/UI/DA_GreylineUiTheme（缺失时自动生成 C++ 默认回退主题）；
 * - 维护 UPROPERTY() IconCache，防止悬停同步卡顿与纹理被 GC；
 * - 管理逐页灰度切换标志 bUseUmgForMode[8]（0..6=现有 UiMode，7=3D 标题页）。
 */
UCLASS()
class UGreylineUiSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	UGreylineUiTheme* GetTheme() const { return ActiveTheme; }

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	UGreylineUiViewModel* GetViewModel() const { return ViewModel; }

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	UTexture2D* GetItemIcon(const FString& AssetId);

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	bool IsUmgActiveForMode(int32 UiMode) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	void SetUmgActiveForMode(int32 UiMode, bool bEnabled);

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	bool IsAnyUmgActive() const;

	UPROPERTY(BlueprintReadWrite, Category="Greyline|UI")
	EGreylineColorblindMode ColorblindMode = EGreylineColorblindMode::Default;

private:
	UPROPERTY() TObjectPtr<UGreylineUiTheme> ActiveTheme;
	UPROPERTY() TObjectPtr<UGreylineUiViewModel> ViewModel;
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> IconCache;

	bool bUseUmgForMode[8] = { false, false, false, false, false, false, false, false };
};
