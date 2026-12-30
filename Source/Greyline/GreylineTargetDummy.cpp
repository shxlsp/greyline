#include "GreylineTargetDummy.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Net/UnrealNetwork.h"

AGreylineTargetDummy::AGreylineTargetDummy()
{
	PrimaryActorTick.bCanEverTick = true;
	HP = MaxHP;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("DummyRoot"));
	BodyRoot = CreateDefaultSubobject<USceneComponent>(TEXT("BodyRoot"));
	BodyRoot->SetupAttachment(RootComponent);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> WhiteMatFinder(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> BaseMatFinder(TEXT("/Engine/BasicShapes/BasicShapeMaterial_Inst.BasicShapeMaterial_Inst"));

	MatBody = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_TargetBody.M_TargetBody"));
	if (!MatBody && WhiteMatFinder.Succeeded()) MatBody = WhiteMatFinder.Object;
	MatHead = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_TargetHead.M_TargetHead"));
	if (!MatHead)
	{
		if (BaseMatFinder.Succeeded()) MatHead = BaseMatFinder.Object;
		else MatHead = MatBody;
	}
	MatFlash = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_HitFlash.M_HitFlash"));
	if (!MatFlash) MatFlash = MatHead;

	if (!CubeFinder.Succeeded()) return;
	UStaticMesh* Cube = CubeFinder.Object;

	auto AddBox = [&](const TCHAR* Name, FVector Loc, FVector Scale, const FName& Tag, UMaterialInterface* M)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(BodyRoot);
		C->SetStaticMesh(Cube);
		C->SetRelativeLocation(Loc);
		C->SetRelativeScale3D(Scale);
		C->ComponentTags.Add(Tag);
		C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		C->SetCollisionResponseToAllChannels(ECR_Block);
		C->SetCollisionObjectType(ECC_WorldDynamic);
		if (M) C->SetMaterial(0, M);
		BodyMeshes.Add(C);
	};

	// 1.8m 人形立靶：头部 Z=163，胸腔 Z=124，骨盆 Z=86，腿 Z=38
	AddBox(TEXT("HeadBox"),   FVector(0.f, 0.f, 164.f), FVector(0.22f, 0.22f, 0.26f), TEXT("Head"), MatHead);
	AddBox(TEXT("TorsoBox"),  FVector(0.f, 0.f, 125.f), FVector(0.24f, 0.44f, 0.54f), TEXT("Torso"), MatBody);
	AddBox(TEXT("PelvisBox"), FVector(0.f, 0.f, 91.f),  FVector(0.22f, 0.38f, 0.14f), TEXT("Torso"), MatBody);
	AddBox(TEXT("LeftLeg"),   FVector(0.f, -10.f, 44.f), FVector(0.20f, 0.15f, 0.80f), TEXT("Limb"), MatBody);
	AddBox(TEXT("RightLeg"),  FVector(0.f, 10.f, 44.f),  FVector(0.20f, 0.15f, 0.80f), TEXT("Limb"), MatBody);
	AddBox(TEXT("LeftArm"),   FVector(0.f, -27.f, 126.f), FVector(0.16f, 0.10f, 0.50f), TEXT("Limb"), MatBody);
	AddBox(TEXT("RightArm"),  FVector(0.f, 27.f, 126.f),  FVector(0.16f, 0.10f, 0.50f), TEXT("Limb"), MatBody);
}

void AGreylineTargetDummy::BeginPlay()
{
	Super::BeginPlay();
	HP = MaxHP;
	SpawnOrigin = GetActorLocation();
}

void AGreylineTargetDummy::ConfigureTarget(float InDistanceMeters, bool bInCanStrafe, float InStrafePeriod)
{
	DistanceMeters = InDistanceMeters;
	bCanStrafe = bInCanStrafe;
	StrafePeriod = FMath::Max(1.f, InStrafePeriod);
	SpawnOrigin = GetActorLocation();
}

void AGreylineTargetDummy::TintAll(UMaterialInterface* M)
{
	if (!M) return;
	for (UStaticMeshComponent* C : BodyMeshes)
	{
		if (C) C->SetMaterial(0, M);
	}
}

float AGreylineTargetDummy::ApplyBulletDamage(float Damage, bool& bOutKilled)
{
	bOutKilled = false;
	if (!HasAuthority() || bDead) return -1.f;

	if (FirstHitTime < 0.f)
	{
		FirstHitTime = ElapsedTime;
	}
	HP = FMath::Max(0.f, HP - Damage);
	FlashTimer = 0.12f;
	TintAll(MatFlash);

	if (HP <= 0.f)
	{
		bDead = true;
		bOutKilled = true;
		DeadTimer = 0.f;
		float Ttk = FMath::Max(0.001f, ElapsedTime - FirstHitTime);
		FirstHitTime = -1.f;
		return Ttk;
	}
	return -1.f;
}

void AGreylineTargetDummy::ResetTarget()
{
	HP = MaxHP;
	bDead = false;
	DeadTimer = 0.f;
	FirstHitTime = -1.f;
	BodyRoot->SetRelativeRotation(FRotator::ZeroRotator);
	BodyRoot->SetRelativeLocation(FVector::ZeroVector);
	TintAll(MatBody);
}

void AGreylineTargetDummy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	ElapsedTime += DeltaTime;

	if (!bDead && bMovingTargetsEnabled && bCanStrafe)
	{
		// 横拉移动靶：沿靶机自身左右方向正弦往返，速度接近真人横拉
		float Omega = 2.f * PI / FMath::Max(1.f, StrafePeriod);
		float YOffset = 220.f * FMath::Sin(ElapsedTime * Omega);
		SetActorLocation(SpawnOrigin + GetActorRightVector() * YOffset);
	}

	if (FlashTimer > 0.f)
	{
		FlashTimer -= DeltaTime;
		if (FlashTimer <= 0.f)
		{
			TintAll(bDead ? MatHead : MatBody);
		}
	}

	if (bDead)
	{
		DeadTimer += DeltaTime;
		// 向后倒地并沉入底座复位前隐藏碰撞
		float Alpha = FMath::Clamp(DeadTimer / 0.28f, 0.f, 1.f);
		BodyRoot->SetRelativeRotation(FRotator(-85.f * Alpha, 0.f, 0.f));
		if (DeadTimer > 3.0f)
		{
			ResetTarget();
		}
	}
}
