#include "GreylineEnemyAI.h"
#include "GreylineCharacter.h"
#include "GreylineWeapon.h"
#include "GreylineGameLibrary.h"
#include "GreylineWorldActors.h"
#include "GreylineGameMode.h"
#include "GreylineApexVisual.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/Material.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "DrawDebugHelpers.h"
#include "Net/UnrealNetwork.h"

AGreylineEnemyAI::AGreylineEnemyAI()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(true); // AI 只在服务端思考，位置/血量复制
	SetNetUpdateFrequency(30.f);
	GetCapsuleComponent()->InitCapsuleSize(32.f, 90.f);
	// 胶囊负责移动碰撞，Visibility 放行给头/胸/四肢细分碰撞盒以便精确打头
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	GetCapsuleComponent()->SetCollisionObjectType(ECC_Pawn);
	GetCapsuleComponent()->SetCollisionResponseToAllChannels(ECR_Block);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->MaxWalkSpeed = 240.f;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	GetCharacterMovement()->bUseControllerDesiredRotation = false;
	GetCharacterMovement()->MaxStepHeight = 45.f;

	auto MakeBox = [&](const TCHAR* Name, const FVector& RelPos, const FVector& Scale, FName Tag, bool bCollide) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		M->SetupAttachment(GetCapsuleComponent());
		M->SetRelativeLocation(RelPos);
		M->SetRelativeScale3D(Scale);
		UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (Cube) M->SetStaticMesh(Cube);
		if (!Tag.IsNone()) M->ComponentTags.Add(Tag);
		M->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		M->SetCollisionObjectType(ECC_WorldDynamic);
		M->SetCollisionResponseToAllChannels(bCollide ? ECR_Block : ECR_Ignore);
		if (!bCollide) M->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		return M;
	};

	TorsoMesh = MakeBox(TEXT("Torso"), FVector(0.f, 0.f, 14.f), FVector(0.32f, 0.52f, 0.62f), TEXT("Torso"), true);
	VestMesh = MakeBox(TEXT("Vest"), FVector(0.6f, 0.f, 14.f), FVector(0.36f, 0.56f, 0.46f), NAME_None, false);
	HeadMesh = MakeBox(TEXT("Head"), FVector(0.f, 0.f, 63.f), FVector(0.25f, 0.24f, 0.26f), TEXT("Head"), true);
	HelmetMesh = MakeBox(TEXT("Helmet"), FVector(-1.5f, 0.f, 71.f), FVector(0.31f, 0.30f, 0.20f), NAME_None, false);
	LegL = MakeBox(TEXT("LegL"), FVector(0.f, -13.f, -52.f), FVector(0.22f, 0.19f, 0.72f), TEXT("Limb"), true);
	LegR = MakeBox(TEXT("LegR"), FVector(0.f, 13.f, -52.f), FVector(0.22f, 0.19f, 0.72f), TEXT("Limb"), true);
	ArmL = MakeBox(TEXT("ArmL"), FVector(4.f, -30.f, 18.f), FVector(0.18f, 0.15f, 0.50f), TEXT("Limb"), true);
	ArmR = MakeBox(TEXT("ArmR"), FVector(16.f, 23.f, 24.f), FVector(0.36f, 0.15f, 0.16f), TEXT("Limb"), true);
	GunVisual = MakeBox(TEXT("EnemyRifle"), FVector(36.f, 16.f, 30.f), FVector(0.56f, 0.06f, 0.09f), NAME_None, false);

	MuzzleLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("MuzzleLight"));
	MuzzleLight->SetupAttachment(GetCapsuleComponent());
	MuzzleLight->SetRelativeLocation(FVector(68.f, 16.f, 32.f));
	MuzzleLight->SetLightColor(FLinearColor(1.f, 0.72f, 0.25f));
	MuzzleLight->SetIntensity(0.f);
	MuzzleLight->SetAttenuationRadius(900.f);
}

FVector AGreylineEnemyAI::GetMuzzleWorldPos() const
{
	return MuzzleLight ? MuzzleLight->GetComponentLocation() : (GetActorLocation() + FVector(0, 0, 135.f));
}

void AGreylineEnemyAI::BuildApexRig()
{
	if (bApexRigBuilt) return;
	if (!GetWorld() || IsTemplate() || !HasActorBegunPlay()) return;
	bApexRigBuilt = true;

	USceneComponent* Cap = GetCapsuleComponent();
	if (!Cap) return;
	UStaticMesh* Cyl = GreylineApex::MeshCyl();

	// 写实特战干员：低饱和军规色织物 + 哑光复合甲片 + 深色枪铁，彻底去掉霓虹灯条与发光外骨骼框
	FLinearColor UniformCol(0.019f, 0.022f, 0.017f, 1.f);
	FLinearColor PlateCol(0.024f, 0.027f, 0.031f, 1.f);
	if (Archetype == 1) { UniformCol = FLinearColor(0.028f, 0.032f, 0.028f); PlateCol = FLinearColor(0.048f, 0.058f, 0.072f); }
	else if (Archetype == 2) { UniformCol = FLinearColor(0.024f, 0.026f, 0.03f); PlateCol = FLinearColor(0.042f, 0.046f, 0.054f); }
	else if (Archetype == 3) { UniformCol = FLinearColor(0.032f, 0.036f, 0.042f); PlateCol = FLinearColor(0.06f, 0.068f, 0.08f); }

	UMaterialInterface* MatFabric = GreylineApex::TintBase(this, TEXT("M_FabricMat"), UniformCol);
	UMaterialInterface* MatWebbing = GreylineApex::TintBase(this, TEXT("M_FabricMat"), UniformCol * 0.6f);
	UMaterialInterface* MatPlate = GreylineApex::TintMetal(this, PlateCol, 0.08f, 0.74f);
	UMaterialInterface* Carbon = GreylineApex::Mat(TEXT("M_ApexDarkCarbon"));
	UMaterialInterface* GunMat = GreylineApex::Mat(TEXT("M_GunMetal"));
	UMaterialInterface* MatPoly = GreylineApex::Mat(TEXT("M_Polymer"));
	UMaterialInterface* MatVisor = GreylineApex::TintMetal(this, FLinearColor(0.045f, 0.06f, 0.075f), 0.90f, 0.14f);
	UMaterialInterface* Invis = GreylineApex::InvisibleMat();

	UStaticMesh* MeshLimb = GreylineApex::MeshProc(TEXT("SM_LimbShell"));
	UStaticMesh* MeshBevel = GreylineApex::MeshProc(TEXT("SM_ChamferCube"));

	auto AddMesh = [&](USceneComponent* Parent, UStaticMesh* M, UMaterialInterface* Mat, FVector Pos, FVector Scl, FRotator Rot = FRotator::ZeroRotator) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* C = GreylineApex::Part(this, Parent, M, Mat, Pos, Scl, Rot, false, false);
		if (C)
		{
			C->SetCastShadow(true);
			C->ComponentTags.AddUnique(TEXT("ApexOperatorPart"));
			ExtraRigParts.Add(C);
			ExtraRigOrigMats.Add(Mat);
		}
		return C;
	};

	auto HideCollisionVisual = [&](UStaticMeshComponent* C)
	{
		if (!C) return;
		if (Invis) C->SetMaterial(0, Invis);
		C->SetCastShadow(false);
	};
	// 保留原碰撞方盒的尺寸/碰撞开关/Head/Limb/Torso 标签，仅把其渲染外观隐藏
	HideCollisionVisual(TorsoMesh);
	HideCollisionVisual(VestMesh);
	HideCollisionVisual(LegL);
	HideCollisionVisual(LegR);
	HideCollisionVisual(ArmL);
	HideCollisionVisual(ArmR);

	// 抵消父缩放挂外观子件（Offset 单位 cm，Scale 单位 m，适配 1m 包络的 LimbShell/ChamferCube）
	auto LimbOn = [&](UStaticMeshComponent* Parent, UStaticMesh* M, UMaterialInterface* Mat, FVector OffCm, FVector SclM, FRotator Rot = FRotator::ZeroRotator)
	{
		if (!Parent) return;
		FVector LS = Parent->GetRelativeScale3D();
		LS.X = FMath::Abs(LS.X) > 0.001f ? LS.X : 1.f;
		LS.Y = FMath::Abs(LS.Y) > 0.001f ? LS.Y : 1.f;
		LS.Z = FMath::Abs(LS.Z) > 0.001f ? LS.Z : 1.f;
		AddMesh(Parent, M, Mat, OffCm / LS, SclM / LS, Rot);
	};

	for (UStaticMeshComponent* Leg : { LegL, LegR })
	{
		if (!Leg) continue;
		LimbOn(Leg, MeshLimb, MatFabric, FVector(0.f, 0.f, 0.f), FVector(0.205f, 0.192f, 0.70f));
		LimbOn(Leg, MeshLimb, MatPoly, FVector(7.5f, 0.f, -12.f), FVector(0.05f, 0.088f, 0.12f), FRotator(0.f, 0.f, -90.f)); // 椭圆护膝贴合腿面
		LimbOn(Leg, MeshLimb, MatWebbing, FVector(0.f, 0.f, -2.f), FVector(0.20f, 0.19f, 0.035f)); // 环形大腿束带
		LimbOn(Leg, MeshLimb, MatPoly, FVector(5.5f, 0.f, -32.5f), FVector(0.185f, 0.165f, 0.27f), FRotator(0.f, 90.f, 0.f));  // 哑光圆头作战靴
	}

	// 战术持枪姿势双臂（直接挂 Cap，从肩到肘再到握把/护木上的手，不再下垂木偶臂）
	auto ArmSeg = [&](FVector A, FVector B, float ThickM)
	{
		FVector Dv = B - A;
		float L = Dv.Size();
		FRotator R = FQuat::FindBetweenVectors(FVector(0.f, 0.f, 1.f), Dv.GetSafeNormal()).Rotator();
		AddMesh(Cap, MeshLimb, MatFabric, (A + B) * 0.5f, FVector(ThickM, ThickM, (L + 9.f) / 100.f), R);
	};
	// -Y 为左侧（左臂托护木），+Y 为右侧（右臂扣握把）：非交叉持枪站姿，圆润肩袖衔接避免球关节人偶感
	ArmSeg(FVector(-2.f, 22.f, 34.f), FVector(8.f, 28.f, 19.f), 0.105f);
	ArmSeg(FVector(8.f, 28.f, 19.f), FVector(29.5f, 5.5f, 21.5f), 0.096f);
	ArmSeg(FVector(-2.f, -22.f, 34.f), FVector(24.f, -25.f, 18.f), 0.105f);
	ArmSeg(FVector(24.f, -25.f, 18.f), FVector(54.f, 5.0f, 26.f), 0.094f);
	AddMesh(Cap, MeshLimb, MatFabric, FVector(-2.f, 21.5f, 33.5f), FVector(0.122f, 0.118f, 0.125f));
	AddMesh(Cap, MeshLimb, MatFabric, FVector(-2.f, -21.5f, 33.5f), FVector(0.122f, 0.118f, 0.125f));
	AddMesh(Cap, MeshLimb, MatPoly, FVector(29.8f, 5.5f, 21.5f), FVector(0.088f, 0.088f, 0.095f));  // 握把处战术手套
	AddMesh(Cap, MeshLimb, MatPoly, FVector(54.f, 5.0f, 26.f), FVector(0.09f, 0.09f, 0.10f));      // 护木处战术手套

	// 椭圆布料内衬胸廓（内嵌在曲面胸甲内不会穿出）+ 连续曲面胸背板甲（含 MOLLE 织带与附包）
	AddMesh(Cap, MeshLimb, MatFabric, FVector(-0.5f, 0.f, 14.f), FVector(0.265f, 0.32f, 0.62f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_ChestPlate")), MatPlate, FVector(0.f, 0.f, 0.f), FVector(1.06f, 1.06f, 1.08f));

	// 腰封与腰部附包、立领护颈
	AddMesh(Cap, Cyl, MatWebbing, FVector(0.f, 0.f, -11.f), FVector(0.30f, 0.34f, 0.065f));
	for (float Py : {-12.f, -4.f, 4.f, 12.f})
	{
		AddMesh(Cap, MeshBevel, MatWebbing, FVector(13.6f, Py, -9.5f), FVector(0.06f, 0.066f, 0.11f));
	}
	AddMesh(Cap, Cyl, MatWebbing, FVector(0.f, 0.f, 45.f), FVector(0.22f, 0.26f, 0.10f));

	// 织物战术背包与电台细节（全部消光材质）
	AddMesh(Cap, MeshBevel, MatWebbing, FVector(-19.5f, 0.f, 19.f), FVector(0.14f, 0.33f, 0.38f));
	AddMesh(Cap, MeshBevel, MatWebbing, FVector(-27.f, 0.f, 29.f), FVector(0.06f, 0.27f, 0.12f));
	AddMesh(Cap, Cyl, Carbon, FVector(-25.f, -8.f, 19.f), FVector(0.055f, 0.055f, 0.26f));
	AddMesh(Cap, Cyl, Carbon, FVector(-4.f, -10.f, 53.f), FVector(0.008f, 0.008f, 0.16f));

	// 头部：头套球 + 曲面战术头盔壳 + 包绕深色护目镜 + 耳机
	if (HeadMesh)
	{
		UMaterialInterface* HoodFabric = GreylineApex::TintBase(this, TEXT("M_FabricMat"), FLinearColor(0.055f, 0.06f, 0.068f));
		HeadMesh->SetStaticMesh(GreylineApex::MeshSph());
		HeadMesh->SetRelativeScale3D(FVector(0.21f, 0.205f, 0.225f));
		HeadMesh->SetRelativeLocation(FVector(0.4f, 0.f, 62.5f));
		HeadMesh->SetMaterial(0, HoodFabric);
		HeadMesh->SetCastShadow(true);
	}
	if (HelmetMesh)
	{
		HelmetMesh->SetStaticMesh(GreylineApex::MeshProc(TEXT("SM_TacticalHelmet")));
		HelmetMesh->SetRelativeLocation(FVector(-0.6f, 0.f, 64.0f));
		HelmetMesh->SetRelativeRotation(FRotator::ZeroRotator);
		HelmetMesh->SetRelativeScale3D(FVector(1.04f, 1.04f, 1.02f));
		HelmetMesh->SetMaterial(0, MatPlate);
		HelmetMesh->SetVisibility(true);
		HelmetMesh->SetCastShadow(true);
	}
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_GoggleLens")), MatVisor, FVector(0.8f, 0.f, 61.2f), FVector(1.0f, 0.98f, 1.0f));
	for (float Sgn : {-1.f, 1.f})
	{
		AddMesh(Cap, Cyl, MatPoly, FVector(0.f, Sgn * 12.2f, 62.6f), FVector(0.042f, 0.042f, 0.028f), FRotator(0.f, 0.f, 90.f));
	}

	// AI 手持精模步枪（纯视觉，AI 命中仍走原 Hitscan）
	const float RY = 5.5f, RZ = 30.f;
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_AR_Receiver")), GunMat, FVector(39.f, RY, RZ), FVector(1.35f, 1.35f, 1.35f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_AR_Handguard")), MatPoly, FVector(62.5f, RY, RZ + 0.5f), FVector(1.35f, 1.35f, 1.35f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_AR_Stock")), MatPoly, FVector(16.f, RY, RZ + 0.2f), FVector(1.1f, 1.2f, 1.15f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_CurvedMag")), MatPoly, FVector(38.f, RY, RZ - 4.4f), FVector(1.25f, 1.25f, 1.25f));
	AddMesh(Cap, MeshBevel, MatPoly, FVector(31.5f, RY, RZ - 9.f), FVector(0.042f, 0.032f, 0.10f), FRotator(20.f, 0.f, 0.f));
	AddMesh(Cap, Cyl, GunMat, FVector(88.f, RY, RZ + 0.4f), FVector(0.024f, 0.024f, 0.20f), FRotator(90.f, 0.f, 0.f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_Suppressor")), GunMat, FVector(102.f, RY, RZ + 0.4f), FVector(0.65f, 0.8f, 0.8f));
	AddMesh(Cap, GreylineApex::MeshProc(TEXT("SM_ScopeHousing")), Carbon, FVector(40.f, RY, RZ + 6.8f), FVector(0.72f, 0.72f, 0.72f));
	if (GunVisual) GunVisual->SetVisibility(false);
	if (MuzzleLight) MuzzleLight->SetRelativeLocation(FVector(112.f, RY, RZ + 0.4f));
}

void AGreylineEnemyAI::ConfigureByArchetype()
{
	HelmetMesh->ComponentTags.Reset(); // 头盔外壳不拦射线，子弹打在 Head 上自然吃头盔甲判定（命中头部范围由 HeadMesh 覆盖）
	VestMesh->ComponentTags.Reset();   // 防弹衣外壳不拦射线，交给 Torso 结算（避免打到甲外面被算两次）
	// 把 Vest 和 Helmet 设为纯视觉（上面已 NoCollision，这里确保标签清空避免误认）

	if (Archetype == 1)
	{
		DisplayName = TEXT("精英重装护卫");
		MaxHealth = 135.f; Health = MaxHealth;
		VestTier = 4; VestMaxDur = 95.f; VestDur = 85.f;
		HelmetTier = 3; HelmetMaxDur = 55.f; HelmetDur = 50.f;
		GreylineData::FindAmmo(TEXT("A556_T3"), Ammo);
		Ammo.base_damage = 24.f;
		OptRangeCm = 4500.f; SightRangeCm = 10500.f;
		BaseAccuracy = 0.22f; ReactionDelayBase = 0.32f;
		FireRangeLimitCm = 9500.f; BurstLength = 5;
	}
	else if (Archetype == 2)
	{
		DisplayName = TEXT("首领·铁砧");
		MaxHealth = 240.f; Health = MaxHealth;
		VestTier = 5; VestMaxDur = 115.f; VestDur = 110.f;
		HelmetTier = 4; HelmetMaxDur = 70.f; HelmetDur = 68.f;
		GreylineData::FindAmmo(TEXT("A762_T4"), Ammo);
		Ammo.base_damage = 31.f;
		OptRangeCm = 5000.f; SightRangeCm = 12000.f;
		BaseAccuracy = 0.27f; ReactionDelayBase = 0.26f;
		FireRangeLimitCm = 11000.f; BurstLength = 5;
	}
	else if (Archetype == 3)
	{
		static const TArray<FString> Calls = { TEXT("黑狐小队·斥候"), TEXT("毒蛇雇佣兵·突击手"), TEXT("灰狼雇佣兵·射手"), TEXT("夜枭雇佣兵·突击手") };
		DisplayName = Calls[FMath::RandRange(0, Calls.Num() - 1)];
		MaxHealth = 118.f; Health = MaxHealth;
		VestTier = (FMath::RandBool() ? 4 : 5); VestMaxDur = 100.f; VestDur = 92.f;
		HelmetTier = 4; HelmetMaxDur = 60.f; HelmetDur = 56.f;
		GreylineData::FindAmmo(TEXT("A556_T3"), Ammo);
		Ammo.base_damage = 23.f;
		OptRangeCm = 4200.f; SightRangeCm = 10000.f;
		BaseAccuracy = 0.20f; ReactionDelayBase = 0.36f;
		FireRangeLimitCm = 9000.f; BurstLength = 5;
	}
	else
	{
		DisplayName = TEXT("灰港守备兵");
		MaxHealth = 95.f; Health = MaxHealth;
		VestTier = 2; VestMaxDur = 65.f; VestDur = 50.f;
		HelmetTier = 2; HelmetMaxDur = 45.f; HelmetDur = 40.f;
		GreylineData::FindAmmo(TEXT("A556_T2"), Ammo);
		Ammo.base_damage = 21.f;
		OptRangeCm = 3800.f; SightRangeCm = 8800.f;
		BaseAccuracy = 0.17f; ReactionDelayBase = 0.48f;
		FireRangeLimitCm = 8200.f; BurstLength = 4;
	}

	UMaterialInterface* Basic = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	BasePropMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PropColor.M_PropColor"));
	if (!BasePropMat) BasePropMat = Basic;
	HitFlashMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_HitFlash.M_HitFlash"));
	if (!HitFlashMat) HitFlashMat = BasePropMat;

	UMaterial* BaseM = Cast<UMaterial>(BasePropMat);
	if (BaseM)
	{
		auto Tinted = [&](FLinearColor C) -> UMaterialInterface*
		{
			UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(BaseM, this);
			D->SetVectorParameterValue(TEXT("Color"), C);
			return D;
		};
		// 战术头套/护面深灰碳黑 + 深色系作战服，避免“肉色方块头/彩色塑料方块躯干”观感
		UMaterialInterface* SkinMat = GreylineApex::TintMetal(this, FLinearColor(0.08f, 0.095f, 0.12f), 0.42f, 0.38f);
		UMaterialInterface* ClothMat = Tinted(Archetype == 2 ? FLinearColor(0.11f, 0.12f, 0.15f) : (Archetype == 1 ? FLinearColor(0.12f, 0.16f, 0.19f) : (Archetype == 3 ? FLinearColor(0.13f, 0.15f, 0.19f) : FLinearColor(0.17f, 0.20f, 0.24f))));
		HeadMesh->SetMaterial(0, SkinMat);
		LegL->SetMaterial(0, ClothMat); LegR->SetMaterial(0, ClothMat);
		ArmL->SetMaterial(0, ClothMat); ArmR->SetMaterial(0, ClothMat);
		TorsoMesh->SetMaterial(0, ClothMat);
		GunVisual->SetMaterial(0, Tinted(FLinearColor(0.08f, 0.09f, 0.1f)));

		VestTierMat = GreylineApex::TintMetal(this, GreylineData::TierColor(VestTier), 0.62f, 0.30f);
		HelmetTierMat = GreylineApex::TintMetal(this, GreylineData::TierColor(HelmetTier), 0.65f, 0.28f);
		// 底衣与头盔球壳统一用深碳/战术布色，等级色只出现在外挂金属护甲板上（去乐高塑料块感）
		VestMesh->SetMaterial(0, SkinMat);
		HelmetMesh->SetMaterial(0, SkinMat);
	}
	BuildApexRig();
	if (bApexRigBuilt) { if (UMaterialInterface* InvisM = GreylineApex::InvisibleMat()) { for (UStaticMeshComponent* C : { TorsoMesh, VestMesh, LegL, LegR, ArmL, ArmR }) { if (C) { C->SetMaterial(0, InvisM); C->SetCastShadow(false); } } } }
	ReactionTimer = ReactionDelayBase + FMath::FRandRange(0.f, 0.25f);
	HomePos = GetActorLocation();
	PatrolTarget = HomePos;
	StrafeSign = FMath::RandBool() ? 1.f : -1.f;
}

void AGreylineEnemyAI::BeginPlay()
{
	Super::BeginPlay();
	ConfigureByArchetype();
}

void AGreylineEnemyAI::ApplyFlashStun(float Sec)
{
	if (bIsDead) return;
	FlashStunTimer = FMath::Max(FlashStunTimer, Sec);
	StateLabel = TEXT("受闪眩晕");
	GetCharacterMovement()->StopMovementImmediately();
}

void AGreylineEnemyAI::ApplyDifficultyScale(float HpMult, float DmgMult, float AccMult)
{
	if (bDifficultyApplied) return;
	bDifficultyApplied = true;
	if (HpMult > 0.f)
	{
		MaxHealth *= HpMult;
		Health *= HpMult;
	}
	DamageScaleMult = (DmgMult > 0.f) ? DmgMult : 1.f;
	if (AccMult > 0.f) BaseAccuracy *= AccMult;
}

void AGreylineEnemyAI::AlertToLocation(const FVector& Loc)
{
	if (bIsDead) return;
	bAlerted = true;
	bHasLOS = false;
	LastKnownTargetPos = Loc;
	if (StateLabel == TEXT("巡逻")) StateLabel = TEXT("警觉");
}

FVector AGreylineEnemyAI::GetBodyAimPoint(const AGreylineCharacter* P) const
{
	if (!P) return GetActorLocation() + FVector(0, 0, 120.f);
	return P->GetActorLocation() + FVector(0, 0, 42.f);
}

void AGreylineEnemyAI::UpdatePerception(float DeltaTime, AGreylineCharacter* P)
{
	PerceptionTimer -= DeltaTime;
	if (PerceptionTimer > 0.f) return;
	PerceptionTimer = 0.15f;

	bHasLOS = false;
	if (!P || P->IsDead() || P->bInLobbyPreRaid) return;
	FVector MyEye = GetActorLocation() + FVector(0, 0, 64.f);
	FVector TargetEye = P->GetActorLocation() + FVector(0, 0, 50.f);
	float Dist = FVector::Dist(MyEye, TargetEye);
	if (Dist > SightRangeCm) return;

	// 脚步声听觉：玩家高速冲刺/滑铲靠近时，AI 起疑转向声源方向（仍需 LOS 才开枪，不透视锁敌）
	if (FlashStunTimer <= 0.f && !P->IsFootstepSilent())
	{
		float PlayerSpeed = P->GetVelocity().Size2D();
		if (PlayerSpeed > 560.f && Dist < 1050.f)
		{
			bAlerted = true;
			bHasLOS = false;
			LastKnownTargetPos = P->GetActorLocation();
			return;
		}
	}

	FVector ToP = (TargetEye - MyEye).GetSafeNormal();
	float Dot = FVector::DotProduct(GetActorForwardVector(), ToP);
	float ConeCos = bAlerted ? -0.15f : 0.45f; // 警觉后半视野 225°，平静时正前方约 126°
	if (Dot < ConeCos) return;

	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AISight), true);
	Params.AddIgnoredActor(this);
	if (P->GetCurrentWeapon()) Params.AddIgnoredActor(P->GetCurrentWeapon());
	bool bBlocked = GetWorld()->LineTraceSingleByChannel(Hit, MyEye, TargetEye, ECC_Visibility, Params);
	if (bBlocked && Hit.GetActor() != P) return;
	if (AGreylineSmokeVolume::IsSegmentBlocked(GetWorld(), MyEye, TargetEye)) return;

	bHasLOS = true;
	if (!bAlerted)
	{
		bAlerted = true;
		ReactionTimer = ReactionDelayBase + FMath::FRandRange(0.f, 0.22f);
	}
	LastKnownTargetPos = P->GetActorLocation();
}

void AGreylineEnemyAI::UpdateCombatMovement(float DeltaTime, AGreylineCharacter* P)
{
	if (FlashStunTimer > 0.f)
	{
		GetCharacterMovement()->StopMovementImmediately();
		FlashStunTimer = FMath::Max(0.f, FlashStunTimer - DeltaTime);
		StateLabel = TEXT("受闪眩晕");
		return;
	}

	if (!P || P->IsDead())
	{
		// 无目标：缓慢原地警戒
		StateLabel = TEXT("警戒");
		return;
	}

	FVector ToTarget = P->GetActorLocation() - GetActorLocation();
	float Dist = ToTarget.Size2D();
	FVector DesiredDir = FVector::ZeroVector;

	// 障碍规避
	ObstacleTimer -= DeltaTime;
	if (ObstacleTimer <= 0.f)
	{
		ObstacleTimer = 0.28f;
		FHitResult HitF;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AIAvoid), true);
		Params.AddIgnoredActor(this);
		GetWorld()->LineTraceSingleByChannel(HitF, GetActorLocation() + FVector(0, 0, 10.f), GetActorLocation() + DesiredDir.GetSafeNormal2D() * 240.f, ECC_Visibility, Params);
		AvoidDir = FVector::ZeroVector;
	}

	if (bAlerted && bHasLOS)
	{
		StateLabel = TEXT("交火");
		FRotator TargetRot = FRotator(0.f, ToTarget.Rotation().Yaw, 0.f);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), TargetRot, DeltaTime, 7.f));

		// 理想交火距离带 16~48m：远则压进、近则拉开，中间左右横拉枪线
		if (Dist > 5200.f) DesiredDir = ToTarget.GetSafeNormal2D();
		else if (Dist < 1600.f) DesiredDir = -ToTarget.GetSafeNormal2D();
		else
		{
			StrafeTimer -= DeltaTime;
			if (StrafeTimer <= 0.f) { StrafeTimer = FMath::FRandRange(1.2f, 2.6f); StrafeSign = -StrafeSign; }
			FVector Right = FVector::CrossProduct(FVector::UpVector, ToTarget.GetSafeNormal2D());
			DesiredDir = (Right * StrafeSign * 0.85f + ToTarget.GetSafeNormal2D() * (FMath::FRand() - 0.5f) * 0.3f).GetSafeNormal();
		}
		GetCharacterMovement()->MaxWalkSpeed = (Archetype == 2) ? 320.f : (Archetype == 1 ? 295.f : 255.f);

		if (ReactionTimer > 0.f) ReactionTimer -= DeltaTime;
		// 开火节奏
		if (BurstRemaining > 0)
		{
			ShotIntervalTimer -= DeltaTime;
			if (ShotIntervalTimer <= 0.f)
			{
				ShotIntervalTimer = (Archetype == 2) ? 0.10f : 0.125f;
				BurstRemaining--;
				FireOneRoundAt(P);
			}
		}
		else if (ReactionTimer <= 0.f && Dist <= FireRangeLimitCm)
		{
			BurstCooldown -= DeltaTime;
			if (BurstCooldown <= 0.f)
			{
				BurstRemaining = BurstLength + FMath::RandRange(-1, 1);
				BurstCooldown = FMath::FRandRange(0.85f, 1.65f) * (FlashStunTimer > 0.f ? 2.f : 1.f);
			}
		}
	}
	else if (bAlerted)
	{
		StateLabel = TEXT("追搜");
		FVector ToLast = LastKnownTargetPos - GetActorLocation();
		if (ToLast.Size2D() > 350.f) DesiredDir = ToLast.GetSafeNormal2D();
		if (DesiredDir.SizeSquared() > 0.01f)
		{
			FRotator TargetRot = FRotator(0.f, DesiredDir.Rotation().Yaw, 0.f);
			SetActorRotation(FMath::RInterpTo(GetActorRotation(), TargetRot, DeltaTime, 5.f));
		}
		GetCharacterMovement()->MaxWalkSpeed = 275.f;
	}
	else
	{
		StateLabel = TEXT("巡逻");
		PatrolTimer -= DeltaTime;
		if (PatrolTimer <= 0.f || FVector::Dist2D(GetActorLocation(), PatrolTarget) < 180.f)
		{
			PatrolTimer = FMath::FRandRange(5.f, 11.f);
			PatrolTarget = HomePos + FVector(FMath::FRandRange(-1800.f, 1800.f), FMath::FRandRange(-1800.f, 1800.f), 0.f);
		}
		FVector ToPat = PatrolTarget - GetActorLocation();
		if (ToPat.Size2D() > 160.f) DesiredDir = ToPat.GetSafeNormal2D() * 0.6f;
		if (DesiredDir.SizeSquared() > 0.01f)
		{
			FRotator TargetRot = FRotator(0.f, DesiredDir.Rotation().Yaw, 0.f);
			SetActorRotation(FMath::RInterpTo(GetActorRotation(), TargetRot, DeltaTime, 3.f));
		}
		GetCharacterMovement()->MaxWalkSpeed = 165.f;
	}

	// 前进 3m 有墙则向侧向绕行
	if (DesiredDir.SizeSquared() > 0.05f)
	{
		FHitResult WallHit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AIWall), false, this);
		FVector Start = GetActorLocation();
		bool bWall = GetWorld()->LineTraceSingleByChannel(WallHit, Start, Start + DesiredDir.GetSafeNormal2D() * 320.f, ECC_Visibility, Params);
		if (bWall) DesiredDir = (DesiredDir.RotateAngleAxis(StrafeSign * 72.f, FVector::UpVector)).GetSafeNormal2D();
		AddMovementInput(DesiredDir.GetSafeNormal2D(), DesiredDir.Size());
	}

	// 腿部摆动动画（简易程序化走姿）
	float Speed = GetVelocity().Size2D();
	AnimWalkPhase += DeltaTime * (Speed > 20.f ? (Speed * 0.038f) : 0.f);
	float LegSwing = FMath::Sin(AnimWalkPhase) * FMath::Clamp(Speed / 260.f, 0.f, 1.f) * 28.f;
	LegL->SetRelativeRotation(FRotator(LegSwing, 0.f, 0.f));
	LegR->SetRelativeRotation(FRotator(-LegSwing, 0.f, 0.f));
}

void AGreylineEnemyAI::FireOneRoundAt(AGreylineCharacter* P)
{
	if (bIsDead || !P || P->IsDead()) return;
	FVector Muzzle = GetMuzzleWorldPos();
	FVector TargetPt = P->GetActorLocation() + FVector(0, 0, FMath::FRandRange(25.f, 66.f));
	float DistCm = FVector::Dist(Muzzle, TargetPt);

	// 命中率随距离、玩家滑铲/冲刺动态衰减（APEX 高速目标难命中）
	float PlayerSpeed = P->GetVelocity().Size2D();
	float HitProb = BaseAccuracy * FMath::Clamp(1.1f - DistCm / 11500.f, 0.14f, 1.0f);
	if (P->bIsSliding || PlayerSpeed > 520.f) HitProb *= 0.55f;
	if (AGreylineSmokeVolume::IsSegmentBlocked(GetWorld(), Muzzle, TargetPt)) HitProb *= 0.1f;

	bool bHitRoll = FMath::FRand() < HitProb;
	// 视线被墙挡住绝不穿墙命中
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AIShot), true);
	Params.AddIgnoredActor(this);
	FVector Dir = (TargetPt - Muzzle).GetSafeNormal();
	FVector EndPt = TargetPt;
	if (bHitRoll)
	{
		if (GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, TargetPt, ECC_Visibility, Params) && Hit.GetActor() != P)
		{
			bHitRoll = false;
			EndPt = Hit.ImpactPoint;
		}
	}
	else
	{
		// 打偏：在目标附近 0.8~2.5m 画可见曳光线
		FVector Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal();
		FVector Off = Side * FMath::FRandRange(85.f, 240.f) * (FMath::RandBool() ? 1.f : -1.f) + FVector(0, 0, FMath::FRandRange(-40.f, 120.f));
		EndPt = TargetPt + Off;
		if (GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, EndPt, ECC_Visibility, Params)) EndPt = Hit.ImpactPoint;
	}

	DrawDebugLine(GetWorld(), Muzzle, EndPt, bHitRoll ? FColor(255, 160, 40) : FColor(255, 210, 90), false, 0.10f, 0, 1.6f);
	MuzzleLight->SetIntensity(45000.f);
	MuzzleLightTimer = 0.045f;

	USoundBase* Snd = LoadObject<USoundBase>(nullptr, Archetype == 2 ? TEXT("/Game/Audio/S_AK762.S_AK762") : TEXT("/Game/Audio/S_AR556.S_AR556"));
	if (Snd) UGameplayStatics::PlaySoundAtLocation(this, Snd, Muzzle, 0.55f, FMath::FRandRange(0.92f, 1.08f));

	if (bHitRoll)
	{
		float ZRoll = FMath::FRand();
		FName Zone = (ZRoll < 0.12f) ? TEXT("Head") : ((ZRoll < 0.68f) ? TEXT("Torso") : TEXT("Limb"));
		FGreylineAmmoRow AmmoScaled = Ammo;
		AmmoScaled.base_damage = Ammo.base_damage * DamageScaleMult;
		P->ApplyIncomingBullet(AmmoScaled, Zone, DistCm, OptRangeCm, this);
	}
}

FGreylineHitOutcome AGreylineEnemyAI::ReceivePlayerBullet(const FGreylineAmmoRow& InAmmo, const FName& Zone, float DistCm, float InOptRangeCm, AGreylineCharacter* Player)
{
	FGreylineHitOutcome Out;
	if (!HasAuthority() || bIsDead) return Out;

	const FGreylineArmorRow* UseArmor = nullptr;
	float* DurPtr = nullptr;
	FGreylineArmorRow AR;
	if (Zone == TEXT("Head"))
	{
		AR.armor_id = TEXT("AI_Helm"); AR.armor_tier = HelmetTier; AR.durability = (int32)HelmetMaxDur; AR.slot = TEXT("Helmet");
		UseArmor = &AR; DurPtr = &HelmetDur;
	}
	else if (Zone == TEXT("Torso"))
	{
		AR.armor_id = TEXT("AI_Vest"); AR.armor_tier = VestTier; AR.durability = (int32)VestMaxDur; AR.slot = TEXT("Vest");
		UseArmor = &AR; DurPtr = &VestDur;
	}

	if (FirstHitTime < 0.f) FirstHitTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	bool bPen = false;
	float DurLoss = 0.f;
	float Dmg = GreylineData::ComputeBulletDamage(InAmmo, UseArmor, DurPtr ? *DurPtr : 0.f, Zone, DistCm, InOptRangeCm, bPen, DurLoss);
	Health -= Dmg;
	if (DurPtr) *DurPtr = FMath::Max(0.f, *DurPtr - DurLoss);

	Out.DamageDealt = Dmg;
	Out.bHead = (Zone == TEXT("Head"));
	Out.bPenetrated = bPen;
	Out.bKilled = (Health <= 0.f);
	Out.KillTtkSec = Out.bKilled ? FMath::Max(0.05f, (GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f) - FirstHitTime) : -1.f;

	HitFlashTimer = 0.10f;
	bAlerted = true; // 被打立即警觉
	if (Player) LastKnownTargetPos = Player->GetActorLocation();
	StrafeSign = -StrafeSign; // 受击后短暂横移变向，避免站桩

	if (Out.bKilled) Die(Player);
	return Out;
}

void AGreylineEnemyAI::ApplyExplosionDamage(float Dmg, AActor* InInstigator)
{
	if (!HasAuthority() || bIsDead) return;
	if (FirstHitTime < 0.f) FirstHitTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	Health -= Dmg;
	bAlerted = true;
	if (Health <= 0.f) Die(InInstigator);
}

void AGreylineEnemyAI::Die(AActor* InInstigator)
{
	if (bIsDead || bDeathProcessed) return;
	bIsDead = true;
	bDeathProcessed = true;
	Health = 0.f;
	StateLabel = TEXT("已淘汰");

	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	for (UStaticMeshComponent* C : { TorsoMesh, VestMesh, HeadMesh, HelmetMesh, LegL, LegR, ArmL, ArmR, GunVisual })
	{
		if (C) C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	if (MuzzleLight) MuzzleLight->SetIntensity(0.f);

	// 倒地表现：身体前扑侧翻并下沉
	SetActorRotation(GetActorRotation() + FRotator(82.f, 0.f, 26.f));
	AddActorWorldOffset(FVector(0.f, 0.f, -56.f), false, nullptr, ETeleportType::TeleportPhysics);

	// 生成尸体物资盒：它的枪、护甲（按剩余耐久）、弹药与战利品
	if (UWorld* W = GetWorld())
	{
		FVector BoxLoc = GetActorLocation() + FVector(0, 0, 68.f);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AGreylineLootContainer* Box = W->SpawnActor<AGreylineLootContainer>(AGreylineLootContainer::StaticClass(), BoxLoc, FRotator::ZeroRotator, SP);
		if (Box)
		{
			Box->bIsCorpseBox = true;
			Box->ConfigureLoot(DisplayName + TEXT(" 的装备包"), TEXT(""), Archetype + 1);
			Box->Items.Reset();
			Box->bItemsPopulated = true;

			TArray<FInventoryItem> Loot;
			FInventoryItem It;
			FString GunId = (Archetype == 2) ? TEXT("W_AK762") : ((Archetype == 1) ? TEXT("W_M4A1") : (Archetype == 3 ? TEXT("W_VECTOR") : TEXT("W_AR556")));
			if (GreylineData::BuildWeaponItem(GunId, It)) Loot.Add(It);

			FGreylineItemRow ItemRow;
			if (GreylineData::FindItemByRef(TEXT("Ammo"), Ammo.ammo_id, ItemRow)) Loot.Add(GreylineData::MakeItem(ItemRow, 60));
			if (GreylineData::FindItemByRef(TEXT("Ammo"), Ammo.ammo_id, ItemRow)) Loot.Add(GreylineData::MakeItem(ItemRow, 45));

			float VestRatio = (VestMaxDur > 0.f) ? (VestDur / VestMaxDur) : 1.f;
			FString VestId = (VestTier >= 5) ? TEXT("V_HEAVY_5") : ((VestTier == 4) ? TEXT("V_PLATE_4") : TEXT("V_CARRIER_3"));
			if (Archetype == 0) VestId = TEXT("V_VEST_2");
			if (GreylineData::BuildArmorItem(VestId, It, VestRatio)) Loot.Add(It);

			TArray<FInventoryItem> TableLoot = GreylineData::RollLootTable(Archetype >= 1 ? TEXT("LT_WEAPON_CASE") : TEXT("LT_TOOLBOX"));
			Loot.Append(TableLoot);
			if (Archetype == 2)
			{
				FInventoryItem Gold, Card;
				if (GreylineData::MakeItemById(TEXT("L_GOLD_BAR"), Gold, 1)) Loot.Add(Gold);
				if (FMath::RandBool() && GreylineData::MakeItemById(TEXT("L_KEYCARD"), Card, 1)) Loot.Add(Card);
			}
			else if (Archetype == 3)
			{
				FInventoryItem Rich;
				if (GreylineData::MakeItemById(FMath::RandBool() ? TEXT("L_GOLD_BAR") : TEXT("L_GOLDW"), Rich, 1)) Loot.Add(Rich);
			}
			Box->AddDeathLootItems(Loot, false);
		}

		// 修复 WO-1000：严格归属检查，只有玩家本人（或玩家投掷的手雷）淘汰才计入玩家击杀
		if (AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(W, 0)))
		{
			if (InInstigator == P || (InInstigator && InInstigator->GetOwner() == P))
			{
				P->NotifyPlayerKill(DisplayName);
			}
		}
	}
}

void AGreylineEnemyAI::NotifyGunshotSound(UWorld* World, const FVector& Loc, float RadiusCm, AActor* Shooter)
{
	if (!World) return;
	for (TActorIterator<AGreylineEnemyAI> It(World); It; ++It)
	{
		AGreylineEnemyAI* AI = *It;
		if (!AI || AI->IsDeadFlag()) continue;
		if (FVector::Dist(AI->GetActorLocation(), Loc) <= RadiusCm)
		{
			AI->bAlerted = true;
			AI->LastKnownTargetPos = Loc;
			AI->bHasLOS = false;
			// 朝枪声方向警戒（不立刻透视锁玩家）
			FVector Dir = (Loc - AI->GetActorLocation()).GetSafeNormal2D();
			if (Dir.SizeSquared() > 0.01f && !AI->bHasLOS) AI->SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
		}
	}
}

void AGreylineEnemyAI::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bIsDead) return;

	if (MuzzleLightTimer > 0.f)
	{
		MuzzleLightTimer -= DeltaTime;
		if (MuzzleLightTimer <= 0.f && MuzzleLight) MuzzleLight->SetIntensity(0.f);
	}
	if (HitFlashTimer > 0.f)
	{
		HitFlashTimer -= DeltaTime;
		if (HitFlashTimer <= 0.f)
		{
			for (int32 i = 0; i < ExtraRigParts.Num(); ++i)
			{
				if (ExtraRigParts[i] && ExtraRigOrigMats.IsValidIndex(i) && ExtraRigOrigMats[i]) ExtraRigParts[i]->SetMaterial(0, ExtraRigOrigMats[i]);
			}
			// 头盔材质恢复为哑光甲片，且绝不覆盖透明隐藏碰撞盒的材质
			if (HelmetMesh) HelmetMesh->SetMaterial(0, GreylineApex::TintMetal(this, FLinearColor(0.20f, 0.22f, 0.24f), 0.32f, 0.48f));
		}
		else if (HitFlashMat)
		{
			for (UStaticMeshComponent* P : ExtraRigParts) if (P) P->SetMaterial(0, HitFlashMat);
		}
	}

	if (!HasAuthority()) return; // AI 思考只在服务端，多人锁定最近存活玩家
	AGreylineCharacter* P = nullptr;
	{
		float BestD = 1e18f;
		for (TActorIterator<AGreylineCharacter> It(GetWorld()); It; ++It)
		{
			if (It->IsDead()) continue;
			const float D = FVector::Dist(GetActorLocation(), It->GetActorLocation());
			if (D < BestD) { BestD = D; P = *It; }
		}
	}
	// 大厅高空观察位与靶场中 AI 不主动索敌（玩家开枪才会引起注意）
	if (P && (P->bInLobbyPreRaid || P->bSandboxInfiniteAmmo)) bHasLOS = false;
	else UpdatePerception(DeltaTime, P);

	UpdateCombatMovement(DeltaTime, P);
}

void AGreylineEnemyAI::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineEnemyAI, bIsDead);
	DOREPLIFETIME(AGreylineEnemyAI, Health);
	DOREPLIFETIME(AGreylineEnemyAI, MaxHealth);
	DOREPLIFETIME(AGreylineEnemyAI, StateLabel);
}