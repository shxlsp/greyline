#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineActivities.generated.h"

class AGreylineCharacter;
class AGreylineLootContainer;
class AGreylineExtractionPoint;
class AGreylineSmokeVolume;
class UStaticMeshComponent;
class UPointLightComponent;
struct FBagGrid;

// ==================== 地图标记（小地图 / 大地图共享） ====================
struct FGreylineMapMarker
{
	FVector Pos = FVector::ZeroVector;
	FString Kind;      // KeyRoom / Cipher / Airdrop / PaidExtract / DropExtract
	FString Label;     // 中文短名
	bool bActive = true;
};

namespace GreylineActivities
{
	// 返回带 "[F] " 前缀的最近可交互活动提示；无则返回空串
	FString GetNearestInteractPrompt(UWorld* World, AGreylineCharacter* P, float MaxDistCm = 400.f);

	// 执行最近的交互（刷卡 / 破译启动领取 / 开箱等），消费了交互返回 true
	bool TryInteractNearest(UWorld* World, AGreylineCharacter* P, float MaxDistCm = 400.f);

	// 收集当前世界所有活动标记
	void GetMapMarkers(UWorld* World, TArray<FGreylineMapMarker>& Out);
}

// ==================== 密钥房 Actor ====================
UCLASS()
class AGreylineKeyRoomActor : public AActor
{
	GENERATED_BODY()

public:
	AGreylineKeyRoomActor();

	virtual void BeginPlay() override;

	FString KeyRoomId;       // KR_ADMIN / KR_SUB / KR_QUAY
	FString DisplayName;
	FString CardRefId;       // 匹配背包物品 RefId
	FString CardItemId;      // 兼容匹配物品 ItemId
	FVector CenterPos;
	FVector DoorInteractPos; // 门外刷卡柱交互点
	FVector InsidePos;       // 房内安全传送点
	bool bUnlocked = false;

	void Setup(const FString& InId, const FString& InDisplayName, const FVector& InCenter,
		const FString& InCardRefId, const FString& InCardItemId);

	FVector GetInteractPos() const { return DoorInteractPos; }
	FString GetPrompt(AGreylineCharacter* P) const;
	bool TryInteract(AGreylineCharacter* P);
	void UnlockDoor();
	int32 GetLootBoxesLeft() const;
	void CollectBoxes(TArray<AGreylineLootContainer*>& Out) const;

private:
	UPROPERTY() TArray<AGreylineLootContainer*> Boxes;
	UPROPERTY() class USceneComponent* RootComp = nullptr;
	UPROPERTY() UStaticMeshComponent* DoorLeafComp = nullptr;
	UPROPERTY() UStaticMeshComponent* ReaderComp = nullptr;
	UPROPERTY() UPointLightComponent* RoomLight = nullptr;

	FVector DoorClosedLoc;
	FVector DoorOpenLoc;
	FVector ProbeCenter;

	void BuildVisual();
	void SpawnLootBoxes();
	int32 FindMatchingCard(AGreylineCharacter* P, FGuid& OutUid, FBagGrid*& OutBag) const;
};

// ==================== 曼德尔加密破译站 ====================
UCLASS()
class AGreylineCipherStationActor : public AActor
{
	GENERATED_BODY()

public:
	AGreylineCipherStationActor();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	bool bStarted = false;
	float Progress01 = 0.f;
	bool bFinished = false;
	bool bClaimed = false;
	FVector StationPos;

	void Setup(const FVector& InPos);
	FString GetPrompt(AGreylineCharacter* P) const;
	bool TryInteract(AGreylineCharacter* P);
	void Advance(float DeltaTime);
	void FinishNow();

private:
	UPROPERTY() class USceneComponent* RootComp = nullptr;
	UPROPERTY() UStaticMeshComponent* PillarComp = nullptr;
	UPROPERTY() UStaticMeshComponent* RingComp = nullptr;
	UPROPERTY() UStaticMeshComponent* CoreComp = nullptr;
	UPROPERTY() UPointLightComponent* CoreLight = nullptr;

	void BuildVisual();
	void StartCipher(AGreylineCharacter* P);
	void ClaimCore(AGreylineCharacter* P);
};

// ==================== 空投 Actor ====================
UCLASS()
class AGreylineAirdropActor : public AActor
{
	GENERATED_BODY()

public:
	enum class EState : uint8 { Falling, Landed, Opened };

	AGreylineAirdropActor();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	EState State = EState::Falling;
	FVector GroundPos;
	bool bOpened = false;
	TWeakObjectPtr<AGreylineLootContainer> LootBox;

	void Setup(const FVector& InGround, bool bInstant);
	FString GetPrompt(AGreylineCharacter* P) const;
	bool TryInteract(AGreylineCharacter* P);
	FVector GetBoxPos() const;

private:
	UPROPERTY() class USceneComponent* RootComp = nullptr;
	UPROPERTY() UStaticMeshComponent* CrateComp = nullptr;
	UPROPERTY() UStaticMeshComponent* ChuteComp = nullptr;
	UPROPERTY() UStaticMeshComponent* BeamComp = nullptr;
	UPROPERTY() AGreylineSmokeVolume* Smoke = nullptr;

	float FallElapsed = 0.f;
	static constexpr float FallDuration = 8.f;
	FVector FallStart;

	void BuildVisual();
	void OnLanded();
	void OpenCrate(AGreylineCharacter* P);
};

// ==================== 对局 Director（固定设施 + 空投 + 特遣小队 + 新撤离点） ====================
UCLASS()
class AGreylineDirectorActor : public AActor
{
	GENERATED_BODY()

public:
	AGreylineDirectorActor();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	// 由 GameMode 在 SpawnActor 后立刻调用；未调用时 BeginPlay 默认 1.0 倍率 / 0 小队也能正常运行
	void InitForRaid(float InLootLuckMult, int32 InExtraSquads, float InAiHpMult, float InAiDmgMult, float InAiAccMult);

	// 测试 / 查询接口（Python 反射调用）
	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetActivitySummaryJson();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool DebugUnlockKeyRoomForTest(const FString& DoorId);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool DebugSpawnAirdropNow();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool DebugFinishCipherNow();

	// 供 namespace 函数读取内部活动实体
	const TArray<AGreylineKeyRoomActor*>& GetKeyRooms() const { return KeyRooms; }
	const TArray<AGreylineCipherStationActor*>& GetCiphers() const { return Ciphers; }
	const TArray<AGreylineAirdropActor*>& GetAirdrops() const { return Airdrops; }
	AGreylineExtractionPoint* GetPaidExtract() const { return PaidExtract; }
	AGreylineExtractionPoint* GetDropExtract() const { return DropExtract; }

private:
	bool bInitialized = false;
	bool bFacilitiesBuilt = false;
	bool bSquadsSpawned = false;
	float LootLuckMult = 1.f;
	int32 ExtraSquads = 0;
	float AiHpMult = 1.f;
	float AiDmgMult = 1.f;
	float AiAccMult = 1.f;

	float AirdropTimer = 75.f;
	bool bAirdropActive = false;

	UPROPERTY() TArray<AGreylineKeyRoomActor*> KeyRooms;
	UPROPERTY() TArray<AGreylineCipherStationActor*> Ciphers;
	UPROPERTY() TArray<AGreylineAirdropActor*> Airdrops;
	UPROPERTY() AGreylineExtractionPoint* PaidExtract = nullptr;
	UPROPERTY() AGreylineExtractionPoint* DropExtract = nullptr;

	void BuildFacilities();
	void SpawnSquads();
	FVector TraceGround(const FVector& Probe) const;
	AGreylineKeyRoomActor* FindKeyRoom(const FString& DoorId) const;
	AGreylineCipherStationActor* FindCipherToFinish() const;
};
