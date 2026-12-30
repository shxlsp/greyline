#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineLobbyStageActor.generated.h"

class USceneComponent;
class UStaticMeshComponent;
class UCameraComponent;
class UPointLightComponent;

/**
 * 可复用 3D 实景大厅与武器改枪转台 Actor（WO-1053 定型，M11/M13 零冲突直接复用！）：
 * - 包含 4 个电影级相机机位（0=标题海景 / 1=干员部署台 / 2=3D改枪转台 / 3=大红陈列墙）；
 * - 支持鼠标拖拽 360° 旋枪预览、实时切换配件模型（红点/消音/高倍镜等）。
 */
UCLASS()
class AGreylineLobbyStageActor : public AActor
{
	GENERATED_BODY()

public:
	AGreylineLobbyStageActor();

	virtual void Tick(float DeltaTime) override;

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	void SetCameraPreset(int32 PresetIdx, bool bInstant = false);

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	void AddTurntableYaw(float DeltaDeg);

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	void SetTurntableWeaponMesh(class UStaticMesh* WeaponMesh, class UStaticMesh* OpticMesh, class UStaticMesh* MuzzleMesh);

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	void TogglePreviewRedDot(bool bShow);

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	void TogglePreviewSuppressor(bool bShow);

	UFUNCTION(BlueprintCallable, Category="Greyline|Stage")
	UCameraComponent* GetStageCamera() const { return StageCamera; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<USceneComponent> RootComp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<USceneComponent> WeaponPivot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<UStaticMeshComponent> WeaponMeshComp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<UStaticMeshComponent> OpticMeshComp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<UStaticMeshComponent> MuzzleMeshComp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Greyline|Stage")
	TObjectPtr<UCameraComponent> StageCamera;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline|Stage")
	bool bAutoRotateTurntable = true;

private:
	int32 ActivePreset = 2;
	float TurntableYaw = -32.f;
	FVector TargetCamLoc = FVector(-140.f, -110.f, 45.f);
	FRotator TargetCamRot = FRotator(-14.f, 38.f, 0.f);
	float TargetFov = 46.f;
};
