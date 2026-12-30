#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GreylineTypes.h"
#include "GreylineEnemyAI.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class AGreylineCharacter;

UCLASS()
class AGreylineEnemyAI : public ACharacter
{
	GENERATED_BODY()

public:
	AGreylineEnemyAI();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// Archetype: 0=普通士兵 1=精英护卫 2=首领·铁砧
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline")
	int32 Archetype = 0;

	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FString DisplayName;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline")
	FString StateLabel = TEXT("巡逻");

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool IsDeadFlag() const { return bIsDead; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetHealth() const { return Health; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetMaxHealth() const { return MaxHealth; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetVestTier() const { return VestTier; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetHelmetTier() const { return HelmetTier; }

	// 难度倍率（只作用一次，内部 bDifficultyApplied 防重复）；默认 1.0 时手感与原版完全一致
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyDifficultyScale(float HpMult, float DmgMult, float AccMult);

	// 被活动事件（破译站/枪声等）唤醒：进入警觉并前往该位置搜索，不透视锁敌
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void AlertToLocation(const FVector& Loc);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyFlashStun(float Sec);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyExplosionDamage(float Dmg, AActor* InInstigator);

	FGreylineHitOutcome ReceivePlayerBullet(const FGreylineAmmoRow& Ammo, const FName& Zone, float DistCm, float InOptRangeCm, AGreylineCharacter* Player);

	// 玩家开枪广播枪声，半径内 AI 进入警觉并向枪声点搜索
	UFUNCTION(BlueprintCallable, Category="Greyline")
	static void NotifyGunshotSound(UWorld* World, const FVector& Loc, float RadiusCm, AActor* Shooter);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FVector GetMuzzleWorldPos() const;

private:
	UPROPERTY() UStaticMeshComponent* HeadMesh;
	UPROPERTY() UStaticMeshComponent* HelmetMesh;
	UPROPERTY() UStaticMeshComponent* VestMesh;
	UPROPERTY() UStaticMeshComponent* TorsoMesh;
	UPROPERTY() UStaticMeshComponent* LegL;
	UPROPERTY() UStaticMeshComponent* LegR;
	UPROPERTY() UStaticMeshComponent* ArmL;
	UPROPERTY() UStaticMeshComponent* ArmR;
	UPROPERTY() UStaticMeshComponent* GunVisual;
	UPROPERTY() UPointLightComponent* MuzzleLight;

	// APEX 风格外骨骼装甲与科幻装备装饰部件（不参与碰撞，随身体/腿部一起运动）
	UPROPERTY() TArray<UStaticMeshComponent*> ExtraRigParts;
	UPROPERTY() TArray<UMaterialInterface*> ExtraRigOrigMats;
	bool bApexRigBuilt = false;
	void BuildApexRig();

	UPROPERTY(Replicated) bool bIsDead = false;
	bool bDeathProcessed = false;
	UPROPERTY(Replicated) float Health = 95.f;
	UPROPERTY(Replicated) float MaxHealth = 95.f;
	int32 VestTier = 2, HelmetTier = 2;
	float VestDur = 50.f, VestMaxDur = 50.f;
	float HelmetDur = 40.f, HelmetMaxDur = 40.f;
	float FlashStunTimer = 0.f;
	float HitFlashTimer = 0.f;
	float MuzzleLightTimer = 0.f;
	float FirstHitTime = -1.f;

	FGreylineAmmoRow Ammo;
	float OptRangeCm = 3800.f;
	float SightRangeCm = 8500.f;
	float BaseAccuracy = 0.18f;
	float ReactionDelayBase = 0.45f;
	float FireRangeLimitCm = 8500.f;
	int32 BurstLength = 4;

	bool bAlerted = false;
	bool bHasLOS = false;
	bool bDifficultyApplied = false;
	float DamageScaleMult = 1.f;
	float PerceptionTimer = 0.f;
	float ReactionTimer = 0.f;
	float BurstCooldown = 1.f;
	float ShotIntervalTimer = 0.f;
	int32 BurstRemaining = 0;
	float StrafeTimer = 0.f;
	float StrafeSign = 1.f;
	float PatrolTimer = 0.f;
	FVector HomePos = FVector::ZeroVector;
	FVector PatrolTarget = FVector::ZeroVector;
	FVector LastKnownTargetPos = FVector::ZeroVector;
	float ObstacleTimer = 0.f;
	FVector AvoidDir = FVector::ZeroVector;
	float AnimWalkPhase = 0.f;

	UMaterialInterface* BasePropMat = nullptr;
	UMaterialInterface* VestTierMat = nullptr;
	UMaterialInterface* HelmetTierMat = nullptr;
	UMaterialInterface* HitFlashMat = nullptr;

	void ConfigureByArchetype();
	void UpdatePerception(float DeltaTime, AGreylineCharacter* P);
	void UpdateCombatMovement(float DeltaTime, AGreylineCharacter* P);
	void FireOneRoundAt(AGreylineCharacter* P);
	void Die(AActor* InInstigator);
	FVector GetBodyAimPoint(const AGreylineCharacter* P) const;
};