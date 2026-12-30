#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GreylineTypes.h"
#include "GreylineGameMode.generated.h"

class AGreylineCharacter;
class AGreylineExtractionPoint;
class AGreylineLootContainer;

UCLASS()
class AGreylineGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AGreylineGameMode();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void PostLogin(APlayerController* NewPlayer) override;
	void SyncGameState();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void DeployFromLobby();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void OpenRangeMap();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void OpenMainMapLobby();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void RestartRaidImmediate();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void HandlePlayerExtracted(AGreylineCharacter* P, AGreylineExtractionPoint* Point);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void HandlePlayerKilled(AGreylineCharacter* P, AActor* Killer);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void HandlePlayerMia();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void SetGameSetting(const FString& Key, const FString& Value);

	// 状态（HUD 读取）
	UPROPERTY(BlueprintReadOnly, Category="Greyline") bool bSandboxMode = false;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") bool bRaidStarted = false;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") bool bRaidEnded = false;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float RaidDurationSec = 900.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float RaidTimeRemaining = 900.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float RaidElapsedSec = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FString EndReason;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FString EndTitleText;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int64 LastHaulValue = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int64 LastOverflowSold = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int64 LastLostValue = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int64 LastSafeValue = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int32 LastExtractKills = 0;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float LastExtractDuration = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") TArray<FGreylineDamageLogEntry> LastDamageRecap;

	// 大厅提示 / 行动难度显示 / 全局设置（测试直接读写）
	UPROPERTY(BlueprintReadWrite, Category="Greyline") FString LobbyNotice;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FString DifficultyDisplayText = TEXT("普通行动");
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float MouseSensitivityMult = 1.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float FovSetting = 95.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float MasterVolumeMult = 1.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FString QualityPreset = TEXT("High");

private:
	float AutoDeployDelay = -1.f;
	int32 ExtractedCount = 0;
	int32 DeadCount = 0;
	bool IsMultiplayer() const;
	int32 CountAlivePlayers() const;
	void RefreshPlayerCursorMode(AGreylineCharacter* P, bool bShowCursor);
	void SaveGameSettings();
	void LoadGameSettings();
};