#include "GreylineLobbyStageActor.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

AGreylineLobbyStageActor::AGreylineLobbyStageActor()
{
	PrimaryActorTick.bCanEverTick = true;

	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("StageRoot"));
	RootComponent = RootComp;

	WeaponPivot = CreateDefaultSubobject<USceneComponent>(TEXT("WeaponPivot"));
	WeaponPivot->SetupAttachment(RootComp);
	WeaponPivot->SetRelativeLocation(FVector(0.f, 0.f, 110.f));

	WeaponMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WeaponMesh"));
	WeaponMeshComp->SetupAttachment(WeaponPivot);
	WeaponMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	WeaponMeshComp->SetCastShadow(false);

	OpticMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("OpticMesh"));
	OpticMeshComp->SetupAttachment(WeaponMeshComp);
	OpticMeshComp->SetRelativeLocation(FVector(2.0f, 0.f, 4.9f)); // 对齐 SOCKET_Optic
	OpticMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	OpticMeshComp->SetCastShadow(false);

	MuzzleMeshComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MuzzleMesh"));
	MuzzleMeshComp->SetupAttachment(WeaponMeshComp);
	MuzzleMeshComp->SetRelativeLocation(FVector(50.0f, 0.f, 1.5f)); // 对齐 SOCKET_Muzzle
	MuzzleMeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MuzzleMeshComp->SetCastShadow(false);

	StageCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("StageCamera"));
	StageCamera->SetupAttachment(RootComp);
	StageCamera->SetRelativeLocation(FVector(12.f, -135.f, 128.f));
	StageCamera->SetRelativeRotation(FRotator(-8.f, 88.f, 0.f));
	StageCamera->FieldOfView = 42.f;

	SetCameraPreset(2, true);
}

void AGreylineLobbyStageActor::SetCameraPreset(int32 PresetIdx, bool bInstant)
{
	ActivePreset = FMath::Clamp(PresetIdx, 0, 3);
	switch (ActivePreset)
	{
	case 0: // 标题远景
		TargetCamLoc = FVector(-460.f, -520.f, 260.f);
		TargetCamRot = FRotator(-14.f, 46.f, 0.f);
		TargetFov = 58.f;
		break;
	case 1: // 干员部署台
		TargetCamLoc = FVector(210.f, -310.f, 145.f);
		TargetCamRot = FRotator(-6.f, 126.f, 0.f);
		TargetFov = 50.f;
		break;
	case 2: // 3D 改枪工作台
		TargetCamLoc = FVector(12.f, -118.f, 122.f);
		TargetCamRot = FRotator(-6.f, 88.f, 0.f);
		TargetFov = 42.f;
		break;
	default: // 3D 大红陈列墙
		TargetCamLoc = FVector(0.f, -260.f, 155.f);
		TargetCamRot = FRotator(-4.f, 90.f, 0.f);
		TargetFov = 48.f;
		break;
	}
	if (bInstant && StageCamera)
	{
		StageCamera->SetRelativeLocation(TargetCamLoc);
		StageCamera->SetRelativeRotation(TargetCamRot);
		StageCamera->FieldOfView = TargetFov;
	}
}

void AGreylineLobbyStageActor::AddTurntableYaw(float DeltaDeg)
{
	TurntableYaw += DeltaDeg;
	if (WeaponPivot) WeaponPivot->SetRelativeRotation(FRotator(0.f, TurntableYaw, 0.f));
}

void AGreylineLobbyStageActor::SetTurntableWeaponMesh(UStaticMesh* WeaponMesh, UStaticMesh* OpticMesh, UStaticMesh* MuzzleMesh)
{
	if (WeaponMeshComp) WeaponMeshComp->SetStaticMesh(WeaponMesh);
	if (OpticMeshComp) OpticMeshComp->SetStaticMesh(OpticMesh);
	if (MuzzleMeshComp) MuzzleMeshComp->SetStaticMesh(MuzzleMesh);
}

void AGreylineLobbyStageActor::TogglePreviewRedDot(bool bShow)
{
	if (OpticMeshComp) OpticMeshComp->SetVisibility(bShow);
}

void AGreylineLobbyStageActor::TogglePreviewSuppressor(bool bShow)
{
	if (MuzzleMeshComp) MuzzleMeshComp->SetVisibility(bShow);
}

void AGreylineLobbyStageActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bAutoRotateTurntable && ActivePreset == 2 && WeaponPivot)
	{
		TurntableYaw = FMath::Fmod(TurntableYaw + DeltaTime * 16.f, 360.f);
		WeaponPivot->SetRelativeRotation(FRotator(0.f, TurntableYaw, 0.f));
	}
	if (StageCamera)
	{
		StageCamera->SetRelativeLocation(FMath::VInterpTo(StageCamera->GetRelativeLocation(), TargetCamLoc, DeltaTime, 6.f));
		StageCamera->SetRelativeRotation(FMath::RInterpTo(StageCamera->GetRelativeRotation(), TargetCamRot, DeltaTime, 6.f));
		StageCamera->FieldOfView = FMath::FInterpTo(StageCamera->FieldOfView, TargetFov, DeltaTime, 6.f);
	}
}
