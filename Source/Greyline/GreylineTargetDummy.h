#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineTargetDummy.generated.h"

class UStaticMeshComponent;
class UMaterialInterface;

UCLASS()
class AGreylineTargetDummy : public AActor
{
	GENERATED_BODY()

public:
	AGreylineTargetDummy();

	virtual void Tick(float DeltaTime) override;
	// 返回本次受击后距离首次命中的时间（用于 TTK 统计；未击杀返回 -1）
	UFUNCTION(BlueprintCallable, Category="Greyline")
	float ApplyBulletDamage(float Damage, bool& bOutKilled);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ResetTarget();
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ConfigureTarget(float InDistanceMeters, bool bInCanStrafe, float InStrafePeriod);

	UPROPERTY(EditAnywhere, Category="Greyline") float MaxHP = 100.f;
	UPROPERTY(EditAnywhere, Category="Greyline") float DistanceMeters = 25.f;
	UPROPERTY(EditAnywhere, Category="Greyline") bool bCanStrafe = false;
	UPROPERTY(EditAnywhere, Category="Greyline") float StrafePeriod = 4.0f;

	float HP = 100.f;
	float ElapsedTime = 0.f;
	bool bMovingTargetsEnabled = true;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY() USceneComponent* BodyRoot;
	UPROPERTY() UMaterialInterface* MatBody;
	UPROPERTY() UMaterialInterface* MatHead;
	UPROPERTY() UMaterialInterface* MatFlash;
	UPROPERTY() TArray<UStaticMeshComponent*> BodyMeshes;

	FVector SpawnOrigin;
	float FlashTimer = 0.f;
	float DeadTimer = 0.f;
	float FirstHitTime = -1.f;
	bool bDead = false;

	void TintAll(UMaterialInterface* M);
};
