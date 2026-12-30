#include "UI/GreylineUiViewModel.h"
#include "GreylineHUD.h"

#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"

FString UGreylineUiViewModel::ResolveLobbyTabAlias(const FString& InTab)
{
	if (InTab.Equals(TEXT("loadout"), ESearchCase::IgnoreCase)) return TEXT("loadout");
	if (InTab.Equals(TEXT("deploy"), ESearchCase::IgnoreCase)) return TEXT("loadout");
	if (InTab.Equals(TEXT("operators"), ESearchCase::IgnoreCase) || InTab.Equals(TEXT("operator"), ESearchCase::IgnoreCase)) return TEXT("operators");
	if (InTab.Equals(TEXT("archive"), ESearchCase::IgnoreCase) || InTab.Equals(TEXT("contracts"), ESearchCase::IgnoreCase) || InTab.Equals(TEXT("codex"), ESearchCase::IgnoreCase)) return TEXT("archive");
	return InTab;
}

void UGreylineUiViewModel::BindWorldContext(UWorld* InWorld)
{
	BoundWorld = InWorld;
}

void UGreylineUiViewModel::ExecuteCommand(const FString& Tag, const FString& Param)
{
	FString EffectiveParam = Param;
	if (Tag == TEXT("lobby_tab"))
	{
		EffectiveParam = ResolveLobbyTabAlias(Param);
	}

	OnCommandExecuted.Broadcast(Tag, EffectiveParam);

	// 零破坏转发到 AGreylineHUD 既有动作实现（随着 M11 逐页切换，新 UMG Widget 直接接管）
	if (UWorld* W = BoundWorld.Get())
	{
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(W, 0))
		{
			if (AGreylineHUD* H = Cast<AGreylineHUD>(PC->GetHUD()))
			{
				H->ExecuteHudAction(Tag, EffectiveParam);
			}
		}
	}
	OnStateDirty.Broadcast();
}
