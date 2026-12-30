#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineTypes.h"
#include "GreylineWorldActors.generated.h"

class UStaticMeshComponent;
class USceneComponent;
class UPointLightComponent;
class AGreylineCharacter;

// ==================== 物资箱 / 战利品箱 / 尸体盒 ====================
UCLASS()
class AGreylineLootContainer : public AActor
{
	GENERATED_BODY()

public:
	AGreylineLootContainer();

	virtual void BeginPlay() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ConfigureLoot(const FString& Title, const FString& TableId, int32 Tier);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void PopulateLoot();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 TakeItemToPlayer(AGreylineCharacter* Player, int32 Index);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 TakeAllToPlayer(AGreylineCharacter* Player);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetLootSummary();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetLootJson();

	void AddDeathLootItems(const TArray<FInventoryItem>& NewItems, bool bRebuildVisual);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetContainerTitle() const { return ContainerTitle; }

	UPROPERTY(Replicated, EditAnywhere, BlueprintReadOnly, Category="Greyline")
	FString ContainerTitle = TEXT("军用物资箱");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Greyline")
	FString LootTableId = TEXT("LT_TOOLBOX");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Greyline")
	int32 LootTier = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Greyline")
	float SearchTimeSec = 1.4f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bSearched = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Greyline")
	bool bIsCorpseBox = false;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bItemsPopulated = false;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	TArray<FInventoryItem> Items;

private:
	UPROPERTY() USceneComponent* RootComp;
	UPROPERTY() UStaticMeshComponent* BodyComp;
	UPROPERTY() UStaticMeshComponent* LidComp;
	UPROPERTY() UStaticMeshComponent* AccentComp;
	UPROPERTY() TArray<UStaticMeshComponent*> ExtraCrateParts;
	void BuildExtraCrateParts();

	void BuildVisual();
	void MergeStackableItems();
};

// ==================== 拉闸开关 ====================
UCLASS()
class AGreylineSwitch : public AActor
{
	GENERATED_BODY()

public:
	AGreylineSwitch();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline")
	FString ExtractId = TEXT("E_SWITCH");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline")
	FString SwitchLabel = TEXT("中央泵房撤离总闸");

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bActivated = false;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool ActivateSwitch(AActor* ByActor);

private:
	UPROPERTY() UStaticMeshComponent* CabinetComp;
	UPROPERTY() UStaticMeshComponent* LampComp;
};

// ==================== 撤离点 ====================
UCLASS()
class AGreylineExtractionPoint : public AActor
{
	GENERATED_BODY()

public:
	AGreylineExtractionPoint();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void OpenSwitchWindow();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool IsPlayerInside(AGreylineCharacter* P) const;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetStatusText() const { return StatusText; }

	// 动态生成（Director 用 SpawnActorDeferred 设置 ExtractId 后）可手动再调一次按 CSV 配置
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ConfigureFromCsv();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline")
	FString ExtractId = TEXT("E_REG_EAST");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline")
	float Radius = 650.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	FString DisplayName;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	FString Kind;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	float ChannelDuration = 10.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	float MaxWeightKg = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	int32 FeeInRaid = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bSwitchOpen = false;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	float WindowRemaining = 0.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	float CountdownRemaining = 0.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bCountdownActive = false;

private:
	UPROPERTY() USceneComponent* RootComp;
	UPROPERTY() UStaticMeshComponent* RingComp;
	UPROPERTY() UStaticMeshComponent* BeamComp;
	UPROPERTY() UPointLightComponent* Light;

	UPROPERTY(Replicated) FString StatusText;
	float ChannelStartValue = 10.f;
	// 服务端每名玩家独立撤离读条；已撤离集合防重复结算
	TMap<TWeakObjectPtr<AGreylineCharacter>, float> ChannelProgressByPlayer;
	TSet<TWeakObjectPtr<AGreylineCharacter>> ExtractedPlayers;
};

// ==================== 烟雾云（遮挡 AI 视线） ====================
UCLASS()
class AGreylineSmokeVolume : public AActor
{
	GENERATED_BODY()

public:
	AGreylineSmokeVolume();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void InitSmoke(float InLifeSec, float InRadius);

	static bool IsSegmentBlocked(UWorld* World, const FVector& A, const FVector& B);
	static TArray<AGreylineSmokeVolume*> GetActiveSmokes();

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	float LifeSec = 18.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	float Radius = 620.f;

private:
	UPROPERTY() TArray<UStaticMeshComponent*> Puffs;
	float Elapsed = 0.f;
	static TSet<TWeakObjectPtr<AGreylineSmokeVolume>> ActiveSet;
};

// ==================== 破片手雷 / 震撼闪弹 ====================
UCLASS()
class AGreylineGrenade : public AActor
{
	GENERATED_BODY()

public:
	AGreylineGrenade();

	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void InitGrenade(const FVector& InVelocity, AActor* InThrower, bool bFlash);

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FVector Velocity = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	bool bIsFlashbang = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	AActor* Thrower = nullptr;

private:
	UPROPERTY() UStaticMeshComponent* BallComp;
	float FuseSec = 2.4f;

	void Detonate();
};

// ==================== 对局状态与播报（AI / UI / Python 测试共享） ====================
UCLASS()
class AGreylineRaidState : public AActor
{
	GENERATED_BODY()

public:
	AGreylineRaidState();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	void PruneExpired();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void PushKillFeed(const FString& Text);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void PushAnnouncement(const FString& Text, float DurationSec = 7.f);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetRemainingKillFeedCount();

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	float RaidDurationSec = 900.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	float TimeRemainingSec = 900.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bRaidActive = false;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	bool bRaidEnded = false;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	FString RaidResult;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	int32 KillsByPlayer = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	int32 AILeftAlive = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	FString LastExtractName;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	int64 LastHaulValue = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	int64 LastLostValue = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	float RaidElapsedSec = 0.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	TArray<FString> KillFeed;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	TArray<FString> Announcements;

private:
	TArray<float> KillFeedExpire;
	TArray<float> AnnounceExpire;
};