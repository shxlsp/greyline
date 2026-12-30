#pragma once

#include "CoreMinimal.h"
#include "UObject/NoExportTypes.h"
#include "GreylineTypes.h"
#include "GreylineUiViewModel.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnGreylineUiCommand, const FString&, Tag, const FString&, Param);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnGreylineUiStateDirty);

/**
 * 纯 C++ UI MVVM 数据/命令中心（WO-1005）：
 * 1. 所有纯 C++ UUserWidget 统一通过本 ViewModel 订阅状态并派发命令；
 * 2. 100% 兼容历史 test_bridge.py Tag（包含 lobby_tab 旧别名映射 loadout/operators/archive）；
 * 3. AGreylineHUD::TestClickButton 直接转发至 ExecuteCommand。
 */
UCLASS(BlueprintType)
class UGreylineUiViewModel : public UObject
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintAssignable, Category="Greyline|UI")
	FOnGreylineUiCommand OnCommandExecuted;

	UPROPERTY(BlueprintAssignable, Category="Greyline|UI")
	FOnGreylineUiStateDirty OnStateDirty;

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	void ExecuteCommand(const FString& Tag, const FString& Param);

	UFUNCTION(BlueprintCallable, Category="Greyline|UI")
	void NotifyStateDirty() { OnStateDirty.Broadcast(); }

	// 兼容旧 lobby_tab 别名映射到 V1.0 标准分页名
	static FString ResolveLobbyTabAlias(const FString& InTab);

	// 绑定当前宿主 World 与 HUD（由 UGreylineUiSubsystem 初始化）
	void BindWorldContext(UWorld* InWorld);

private:
	TWeakObjectPtr<UWorld> BoundWorld;
};
