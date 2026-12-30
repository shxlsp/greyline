#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "GreylineGameState.generated.h"

// 对局状态的复制载体：GameMode 只存在于服务端，客户端 HUD 需要的对局级状态放这里复制。
UCLASS()
class AGreylineGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	AGreylineGameState();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") bool bRaidStarted = false;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") bool bRaidEnded = false;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") float RaidTimeRemaining = 900.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") FString EndReason;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") FString EndTitleText;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") int32 ExtractedPlayerCount = 0;
	UPROPERTY(Replicated, BlueprintReadOnly, Category = "Greyline") int32 DeadPlayerCount = 0;
};