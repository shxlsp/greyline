#include "GreylineWeapon.h"
#include "GreylineCharacter.h"
#include "GreylineTargetDummy.h"
#include "GreylineEnemyAI.h"
#include "GreylineGameLibrary.h"
#include "GreylineGunsmith.h"
#include "GreylineApexVisual.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/DataTable.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "DrawDebugHelpers.h"
#include "Misc/FileHelper.h"
#include "Engine/Engine.h"
#include "Net/UnrealNetwork.h"
#include "GreylineModeRules.h"

static UMaterialInterface* LoadMatSafe(const TCHAR* CustomPath, UMaterialInterface* Fallback)
{
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, CustomPath);
	return M ? M : Fallback;
}

static bool LoadWeaponRowFromCsv(const FString& WId, FGreylineWeaponRow& OutRow)
{
	// 修复 WO-1000：直接走 GreylineData 内存缓存，不再每次切枪/初始化读盘建 Transient DataTable
	if (GreylineData::FindWeapon(WId, OutRow)) return true;
	UE_LOG(LogTemp, Warning, TEXT("Greyline: weapon row not found in cache: %s"), *WId);
	return false;
}

static bool LoadAmmoRowForCaliber(const FString& Caliber, const FString& PreferredAmmoId, FGreylineAmmoRow& OutRow)
{
	// 修复 WO-1000：直接走 GreylineData 内存缓存
	if (!PreferredAmmoId.IsEmpty() && GreylineData::FindAmmo(PreferredAmmoId, OutRow) && OutRow.caliber == Caliber)
	{
		return true;
	}
	for (const FGreylineAmmoRow& R : GreylineData::GetAmmos())
	{
		if (R.caliber == Caliber) { OutRow = R; return true; }
	}
	return false;
}

AGreylineWeapon::AGreylineWeapon()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(false); // 挂在角色相机下随角色复制，不单独复制移动
	SetNetUpdateFrequency(20.f);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("WeaponRoot"));

	PosePivot = CreateDefaultSubobject<USceneComponent>(TEXT("PosePivot"));
	PosePivot->SetupAttachment(RootComponent);

	MagPivot = CreateDefaultSubobject<USceneComponent>(TEXT("MagPivot"));
	MagPivot->SetupAttachment(PosePivot);
	MagPivot->SetRelativeLocation(FVector(6.f, 0.f, -5.f));

	BoltPivot = CreateDefaultSubobject<USceneComponent>(TEXT("BoltPivot"));
	BoltPivot->SetupAttachment(PosePivot);
	BoltPivot->SetRelativeLocation(FVector(-2.f, 2.8f, 1.5f));

	MuzzlePoint = CreateDefaultSubobject<USceneComponent>(TEXT("MuzzlePoint"));
	MuzzlePoint->SetupAttachment(PosePivot);

	SightPoint = CreateDefaultSubobject<USceneComponent>(TEXT("SightPoint"));
	SightPoint->SetupAttachment(PosePivot);

	FlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FlashLight"));
	FlashLight->SetupAttachment(MuzzlePoint);
	FlashLight->SetIntensity(0.f);
	FlashLight->SetLightColor(FLinearColor(1.f, 0.72f, 0.32f));
	FlashLight->SetAttenuationRadius(260.f);
	FlashLight->CastShadows = false;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeF(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylF(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphF(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> BaseMF(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (CubeF.Succeeded()) CubeMesh = CubeF.Object;
	if (CylF.Succeeded()) CylinderMesh = CylF.Object;
	if (SphF.Succeeded()) SphereMesh = SphF.Object;
	MatGunMetal = BaseMF.Succeeded() ? BaseMF.Object : nullptr;
	MatPolymer = MatGunMetal;
	MatAccent = MatGunMetal;
	MatRedDot = MatGunMetal;
	MatGlass = MatGunMetal;
}

void AGreylineWeapon::BeginPlay()
{
	Super::BeginPlay();
	if (!HasAuthority() && !WeaponId.IsEmpty() && GunParts.Num() == 0) OnRep_WeaponId();
}

void AGreylineWeapon::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineWeapon, WeaponId);
	DOREPLIFETIME(AGreylineWeapon, ReplicatedAmmoId);
	DOREPLIFETIME(AGreylineWeapon, AmmoInMag);
	DOREPLIFETIME(AGreylineWeapon, ReserveAmmo);
	DOREPLIFETIME(AGreylineWeapon, FireMode);
	DOREPLIFETIME(AGreylineWeapon, AttachedIds);
}

void AGreylineWeapon::OnRep_WeaponId()
{
	if (WeaponId.IsEmpty()) return;
	AGreylineCharacter* OC = Cast<AGreylineCharacter>(GetOwner());
	USceneComponent* AttachTo = OC ? Cast<USceneComponent>(OC->GetFirstPersonCamera()) : nullptr;
	const int32 SavedMag = AmmoInMag;
	InitWeapon(WeaponId, ReplicatedAmmoId, AttachTo, false);
	AmmoInMag = SavedMag;
	if (AttachedIds.Num() > 0) ApplyAttachments(AttachedIds);
}

void AGreylineWeapon::OnRep_AmmoId()
{
	if (!ReplicatedAmmoId.IsEmpty()) SetAmmoType(ReplicatedAmmoId);
}

void AGreylineWeapon::OnRep_AttachedIds()
{
	if (!WeaponId.IsEmpty()) ApplyAttachments(AttachedIds);
}

void AGreylineWeapon::InitWeapon(const FString& InWeaponId, const FString& InAmmoId, USceneComponent* AttachTo, bool bInIsPistol)
{
	WeaponId = InWeaponId;
	bIsPistol = bInIsPistol;

	// 先清理旧枪体网格（切枪重建时复用同一 Actor）
	for (UStaticMeshComponent* Part : GunParts)
	{
		if (Part) Part->DestroyComponent();
	}
	GunParts.Reset();

	if (!LoadWeaponRowFromCsv(WeaponId, Row))
	{
		Row.weapon_id = WeaponId;
		Row.mag_size = 30;
		Row.rpm = 750;
	}
	BaseCategory = GreylineGunsmith::GetWeaponCategory(WeaponId);
	if (bInIsPistol || BaseCategory == TEXT("HG")) bIsPistol = true;
	AttachedIds.Reset();
	bSilenced = false;
	ClearAttachmentParts();

	FString PreferredAmmo = InAmmoId;
	if (PreferredAmmo.IsEmpty())
	{
		PreferredAmmo = (Row.caliber == TEXT("5.56")) ? TEXT("A556_T3") : ((Row.caliber == TEXT("7.62")) ? TEXT("A762_T3") : TEXT("A9_T3"));
	}
	if (!LoadAmmoRowForCaliber(Row.caliber, PreferredAmmo, Ammo))
	{
		Ammo.base_damage = 28.f;
		Ammo.caliber = Row.caliber;
	}
	ReplicatedAmmoId = Ammo.ammo_id;

	UMaterialInterface* Basic = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	MatGunMetal = LoadMatSafe(TEXT("/Game/Materials/M_GunMetal.M_GunMetal"), Basic);
	MatPolymer = LoadMatSafe(TEXT("/Game/Materials/M_Polymer.M_Polymer"), Basic);
	MatAccent = LoadMatSafe(TEXT("/Game/Materials/M_RailAccent.M_RailAccent"), Basic);
	MatRedDot = LoadMatSafe(TEXT("/Game/Materials/M_RedDot.M_RedDot"), Basic);
	MatGlass = LoadMatSafe(TEXT("/Game/Materials/M_OpticsGlass.M_OpticsGlass"), Basic);

	BuildWeaponGeometry();

	if (AttachTo)
	{
		AttachToComponent(AttachTo, FAttachmentTransformRules::KeepRelativeTransform);
	}
	SetActorRelativeLocation(FVector::ZeroVector);
	SetActorRelativeRotation(FRotator::ZeroRotator);
	PosePivot->SetRelativeLocation(FVector(26.f, 10.f, -12.f));
	PosePivot->SetRelativeRotation(FRotator::ZeroRotator);

	AmmoInMag = Row.mag_size;
	ReserveAmmo = Row.mag_size * 5;
	bHasChamberedRound = true;
	bReloading = false;
	ADSAlpha = 0.f;
	SprintAlpha = 0.f;
	FireMode = Row.fire_modes.Contains(TEXT("Auto")) ? EGreylineFireMode::Auto : EGreylineFireMode::Semi;
	ADSDurationSec = FMath::Max(0.05f, Row.ads_time_ms / 1000.f);
}

UStaticMeshComponent* AGreylineWeapon::AddPart(const FString& PartName, bool bCylinder, const FVector& LocalPos, const FVector& LocalScale, const FRotator& LocalRot, UMaterialInterface* Mat, USceneComponent* ParentComp)
{
	USceneComponent* Parent = ParentComp ? ParentComp : PosePivot;
	UStaticMeshComponent* SMC = NewObject<UStaticMeshComponent>(this, FName(*PartName));
	SMC->SetupAttachment(Parent);
	SMC->RegisterComponent();
	SMC->SetStaticMesh(bCylinder ? CylinderMesh : CubeMesh);
	SMC->SetRelativeLocation(LocalPos);
	SMC->SetRelativeRotation(LocalRot);
	SMC->SetRelativeScale3D(LocalScale);
	if (Mat) SMC->SetMaterial(0, Mat);

	// 原生第一人称渲染：防枪管插墙，使用独立第一人称 FOV
	SMC->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	SMC->SetCastShadow(false);
	SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GunParts.Add(SMC);
	return SMC;
}

void AGreylineWeapon::BuildWeaponGeometry()
{
	// 自定义精模部件快捷挂载（复用 AddPart 注册到 GunParts/第一人称渲染/无碰撞，再替换静态网格）
	auto AddM = [&](const TCHAR* MeshName, const FVector& Loc, const FVector& Scl, const FRotator& Rot, UMaterialInterface* Mat, USceneComponent* Parent = nullptr) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* C = AddPart(FString::Printf(TEXT("Proc_%s_%d"), MeshName, GunParts.Num()), false, Loc, Scl, Rot, Mat, Parent);
		if (C) C->SetStaticMesh(GreylineApex::MeshProc(MeshName, CubeMesh));
		return C;
	};

	// 写实枪族表面工艺：深色阳极氧化金属机匣 + 哑光军规聚合物，不再用高饱和荧光色与橙色胶带
	FString Cat = BaseCategory;
	FLinearColor ShellCol(0.072f, 0.078f, 0.088f, 1.f);
	FLinearColor NeonCol(0.20f, 0.86f, 1.f, 1.f);
	FLinearColor AccentCol(0.12f, 0.13f, 0.14f, 1.f);
	if (WeaponId == TEXT("W_AR556")) { ShellCol = FLinearColor(0.105f, 0.078f, 0.048f); }        // AR556 深哑军规 FDE 护木（低反射不泛白）
	else if (WeaponId == TEXT("W_M4A1") || WeaponId == TEXT("W_SCAR17") || WeaponId == TEXT("W_AUG")) { ShellCol = FLinearColor(0.095f, 0.11f, 0.09f); }
	else if (WeaponId == TEXT("W_AK762") || WeaponId == TEXT("W_AK74U")) { ShellCol = FLinearColor(0.11f, 0.062f, 0.035f); AccentCol = FLinearColor(0.10f, 0.06f, 0.035f); }
	else if (Cat == TEXT("SR")) { ShellCol = FLinearColor(0.07f, 0.085f, 0.07f); }               // 狙击深橄榄哑光
	else if (Cat == TEXT("SG")) { ShellCol = FLinearColor(0.08f, 0.085f, 0.092f); }
	else if (Cat == TEXT("SMG")) { ShellCol = FLinearColor(0.055f, 0.06f, 0.068f); }

	UMaterialInterface* MatShell = GreylineApex::TintMetal(this, ShellCol, 0.24f, 0.58f);
	UMaterialInterface* MatNeon = GreylineApex::Glow(this, NeonCol, 3.0f);
	UMaterialInterface* MatStripe = GreylineApex::TintMetal(this, AccentCol, 0.62f, 0.40f);
	UMaterialInterface* MatLens = GreylineApex::Mat(TEXT("M_ApexOpticLens"));

	if (bIsPistol)
	{
		// 写实重型手枪：金属倒角套筒 + 下挂附件 + 哑光握把护片，去掉发光条
		AddPart(TEXT("Slide"), false, FVector(8.f, 0.f, 1.6f), FVector(0.23f, 0.033f, 0.038f), FRotator::ZeroRotator, MatGunMetal);
		AddPart(TEXT("SlideBevelL"), false, FVector(8.f, -1.65f, 2.9f), FVector(0.22f, 0.008f, 0.026f), FRotator(0, 0, -28.f), MatShell);
		AddPart(TEXT("SlideBevelR"), false, FVector(8.f, 1.65f, 2.9f), FVector(0.22f, 0.008f, 0.026f), FRotator(0, 0, 28.f), MatShell);
		AddPart(TEXT("SlideAccent"), false, FVector(7.f, -1.72f, 1.8f), FVector(0.13f, 0.004f, 0.012f), FRotator::ZeroRotator, MatShell);
		AddPart(TEXT("Frame"), false, FVector(7.5f, 0.f, -1.2f), FVector(0.22f, 0.031f, 0.018f), FRotator::ZeroRotator, MatPolymer);
		AddPart(TEXT("Compensator"), false, FVector(18.5f, 0.f, 0.6f), FVector(0.055f, 0.034f, 0.042f), FRotator::ZeroRotator, MatGunMetal);
		AddPart(TEXT("UnderBarrelLight"), false, FVector(14.5f, 0.f, -3.1f), FVector(0.05f, 0.024f, 0.024f), FRotator::ZeroRotator, MatGunMetal);
		AddPart(TEXT("TacLightLens"), false, FVector(17.f, 0.f, -3.1f), FVector(0.008f, 0.02f, 0.02f), FRotator::ZeroRotator, MatLens);
		AddPart(TEXT("Grip"), false, FVector(1.5f, 0.f, -8.5f), FVector(0.042f, 0.03f, 0.115f), FRotator(20.f, 0.f, 0.f), MatPolymer);
		AddPart(TEXT("GripPanel"), false, FVector(2.6f, -1.55f, -8.5f), FVector(0.03f, 0.004f, 0.08f), FRotator(20.f, 0.f, 0.f), MatPolymer);
		AddPart(TEXT("MagBase"), false, FVector(0.6f, 0.f, -14.f), FVector(0.05f, 0.034f, 0.012f), FRotator(20.f, 0.f, 0.f), MatGunMetal, MagPivot);
		MagPivot->SetRelativeLocation(FVector::ZeroVector);

		MuzzlePoint->SetRelativeLocation(FVector(21.f, 0.f, 1.6f));
		AddPart(TEXT("RearSight"), false, FVector(-1.5f, 0.f, 3.9f), FVector(0.016f, 0.028f, 0.014f), FRotator::ZeroRotator, MatPolymer);
		AddPart(TEXT("FrontSight"), false, FVector(16.5f, 0.f, 3.85f), FVector(0.01f, 0.01f, 0.014f), FRotator::ZeroRotator, MatPolymer);
		AddPart(TEXT("MicroDotBase"), false, FVector(7.f, 0.f, 4.2f), FVector(0.036f, 0.032f, 0.010f), FRotator::ZeroRotator, MatGunMetal);
		SightPoint->SetRelativeLocation(FVector(7.f, 0.f, 5.35f));
		AddPart(TEXT("OpticLeftP"), false, FVector(7.f, -1.45f, 4.85f), FVector(0.032f, 0.005f, 0.018f), FRotator::ZeroRotator, MatGunMetal);
		AddPart(TEXT("OpticRightP"), false, FVector(7.f, 1.45f, 4.85f), FVector(0.032f, 0.005f, 0.018f), FRotator::ZeroRotator, MatGunMetal);
		AddPart(TEXT("OpticTopP"), false, FVector(7.f, 0.f, 5.75f), FVector(0.034f, 0.032f, 0.004f), FRotator::ZeroRotator, MatGunMetal);
		UStaticMeshComponent* Dot = AddPart(TEXT("RedDot"), false, FVector(0.f, 0.f, 0.f), FVector(0.003f, 0.003f, 0.003f), FRotator::ZeroRotator, MatRedDot, SightPoint);
		if (Dot) Dot->SetStaticMesh(SphereMesh);
		return;
	}

	float GunLenScale = 1.f;
	float BarrelRad = 0.021f;
	bool bPump = false;
	if (Cat == TEXT("SR")) { GunLenScale = 1.32f; BarrelRad = 0.024f; }
	else if (Cat == TEXT("SG")) { GunLenScale = 1.05f; BarrelRad = 0.034f; bPump = true; }
	else if (Cat == TEXT("SMG")) { GunLenScale = 0.80f; }
	if (WeaponId == TEXT("W_VECTOR")) GunLenScale = 0.72f;
	else if (WeaponId == TEXT("W_SMG9")) GunLenScale = 0.84f;
	else if (WeaponId == TEXT("W_SR25")) GunLenScale = 1.18f;
	auto X = [GunLenScale](float V) { return V * GunLenScale; };
	float MagTiltDeg = (WeaponId == TEXT("W_AK762")) ? -20.f : -7.f;
	UMaterialInterface* MagMat = (WeaponId == TEXT("W_AK762")) ? MatShell : MatPolymer;

	// 一体锻造曲面机匣（含顶轨 Z=4.4cm、弹匣井与拉机柄）替代多块方砖堆叠
	AddM(TEXT("SM_AR_Receiver"), FVector(0.f, 0.f, 0.f), FVector(GunLenScale, 1.f, 1.f), FRotator::ZeroRotator, MatGunMetal);
	// 抛壳窗暗色金属护片与机匣固定销细节
	AddPart(TEXT("BrandPlate"), false, FVector(-4.f, -2.26f, 0.6f), FVector(0.045f, 0.004f, 0.014f), FRotator::ZeroRotator, MatGunMetal);
	AddPart(TEXT("EjectionPort"), false, FVector(4.5f, 2.24f, 1.0f), FVector(0.065f, 0.004f, 0.016f), FRotator::ZeroRotator, MatGunMetal);

	// 镂空护圈（倒角细条）
	AddPart(TEXT("TrigGuardBtm"), false, FVector(-5.f, 0.f, -6.4f), FVector(0.06f, 0.012f, 0.005f), FRotator::ZeroRotator, MatGunMetal);
	AddPart(TEXT("TrigGuardF"), false, FVector(-2.2f, 0.f, -5.2f), FVector(0.006f, 0.012f, 0.026f), FRotator(20.f, 0.f, 0.f), MatGunMetal);

	// 一体倒角护木（带 M-LOK 节段、顶轨与底部附件轨，顶面精确贴合 Z=4.4）
	AddM(TEXT("SM_AR_Handguard"), FVector(X(23.f), 0.f, 0.4f), FVector(GunLenScale, 1.f, 1.f), FRotator::ZeroRotator, MatShell);
	// 深钢色窄环箍替代亮橙塑料环
	AddPart(TEXT("HGClampRear"), false, FVector(X(13.5f), 0.f, 0.4f), FVector(0.012f, 0.048f, 0.048f), FRotator::ZeroRotator, MatGunMetal);
	AddPart(TEXT("HGClampFront"), false, FVector(X(32.5f), 0.f, 0.4f), FVector(0.012f, 0.047f, 0.047f), FRotator::ZeroRotator, MatGunMetal);

	// 枪管与枪口（局部 X 延长匹配护木）
	AddPart(TEXT("Barrel"), true, FVector(X(45.f), 0.f, 0.3f), FVector(BarrelRad, BarrelRad, X(0.34f)), FRotator(90.f, 0.f, 0.f), MatGunMetal);
	AddPart(TEXT("BarrelJacket"), true, FVector(X(37.f), 0.f, 0.3f), FVector(BarrelRad * 1.35f, BarrelRad * 1.35f, X(0.10f)), FRotator(90.f, 0.f, 0.f), MatGunMetal);
	AddPart(TEXT("MuzzleBrake"), true, FVector(X(62.f), 0.f, 0.3f), FVector(0.030f, 0.030f, 0.045f), FRotator(90.f, 0.f, 0.f), MatGunMetal);
	AddPart(TEXT("MuzzleRing"), true, FVector(X(63.5f), 0.f, 0.3f), FVector(0.032f, 0.032f, 0.006f), FRotator(90.f, 0.f, 0.f), MatGunMetal);
	MuzzlePoint->SetRelativeLocation(FVector(X(65.f), 0.f, 0.3f));

	if (bPump)
	{
		AddPart(TEXT("PumpTube"), true, FVector(X(24.f), 0.f, -3.2f), FVector(0.026f, 0.026f, X(0.36f)), FRotator(90.f, 0.f, 0.f), MatGunMetal);
		AddPart(TEXT("PumpForeEnd"), false, FVector(X(21.f), 0.f, -3.3f), FVector(X(0.17f), 0.052f, 0.048f), FRotator::ZeroRotator, MatPolymer);
	}

	// 曲面弧形弹匣（单件连续曲线放样，挂在 MagPivot 随换弹下拔）
	const FRotator MagCurveRot(MagTiltDeg * 0.4f, 0.f, 0.f);
	AddM(TEXT("SM_CurvedMag"), FVector(0.f, 0.f, -3.3f), FVector(1.f, 1.f, 1.f), MagCurveRot, MagMat, MagPivot);
	FVector PlatePos = MagCurveRot.RotateVector(FVector(1.9f, 0.f, -10.9f)) + FVector(0.f, 0.f, -3.3f);
	AddPart(TEXT("MagPlate"), false, PlatePos, FVector(0.062f, 0.031f, 0.011f), FRotator(MagTiltDeg * 0.4f - 6.f, 0.f, 0.f), MatGunMetal, MagPivot);

	// 人体工学倒角握把与一体曲面枪托
	AddPart(TEXT("PistolGrip"), false, FVector(-5.5f, 0.f, -8.6f), FVector(0.044f, 0.031f, 0.098f), FRotator(22.f, 0.f, 0.f), MatPolymer);
	AddPart(TEXT("BufferTube"), true, FVector(-14.f, 0.f, 0.2f), FVector(0.026f, 0.026f, 0.14f), FRotator(90.f, 0.f, 0.f), MatGunMetal);
	AddM(TEXT("SM_AR_Stock"), FVector(-19.5f, 0.f, 0.2f), FVector(1.f, 1.f, 1.f), FRotator::ZeroRotator, MatPolymer);

	// 拉机柄（在 BoltPivot 下随退壳运动）
	AddPart(TEXT("ChargingHandle"), false, FVector(0.f, -0.4f, 0.f), FVector(0.026f, 0.024f, 0.012f), FRotator::ZeroRotator, MatGunMetal, BoltPivot);

	// 默认瞄具：实心护罩全息镜壳 + 半透镜片 + 小红点（打 BaseOptic 标签供装配件时替换）
	SightPoint->SetRelativeLocation(FVector(13.f, 0.f, 7.2f));
	UStaticMeshComponent* OM = AddPart(TEXT("OpticMount"), false, FVector(13.f, 0.f, 4.72f), FVector(0.044f, 0.032f, 0.0065f), FRotator::ZeroRotator, MatGunMetal);
	UStaticMeshComponent* OH = AddM(TEXT("SM_HCOGHood"), FVector(13.f, 0.f, 7.2f), FVector(1.f, 1.f, 1.f), FRotator::ZeroRotator, MatGunMetal);
	UStaticMeshComponent* OG = AddPart(TEXT("OpticGlass"), false, FVector(13.f, 0.f, 7.2f), FVector(0.0015f, 0.034f, 0.036f), FRotator::ZeroRotator, MatGlass);
	for (UStaticMeshComponent* OP : { OM, OH, OG }) if (OP) OP->ComponentTags.Add(TEXT("BaseOptic"));

	// 折叠机械准星（低矮倒角件，不挡光轴）
	AddPart(TEXT("RearBuis"), false, FVector(-6.f, 0.f, 4.8f), FVector(0.016f, 0.032f, 0.008f), FRotator::ZeroRotator, MatPolymer);
	AddPart(TEXT("FrontBuis"), false, FVector(31.f, 0.f, 4.8f), FVector(0.014f, 0.028f, 0.008f), FRotator::ZeroRotator, MatPolymer);

	UStaticMeshComponent* Dot = AddPart(TEXT("RedDot"), false, FVector(0.f, 0.f, 0.f), FVector(0.0028f, 0.0028f, 0.0028f), FRotator::ZeroRotator, MatRedDot, SightPoint);
	if (Dot) { Dot->SetStaticMesh(SphereMesh); Dot->ComponentTags.Add(TEXT("BaseOptic")); }
}

void AGreylineWeapon::SetADS(bool bNewADS) { bADS = bNewADS; if (bNewADS) bSprinting = false; }
void AGreylineWeapon::DebugSetAdsInstantForTest(bool bOn)
{
	bForceAdsTestMode = bOn;
	bSprinting = false;
	bReloading = false;
	bTriggerHeld = false;
	GunKickBack = 0.f;
	GunKickPitch = 0.f;
	SprintAlpha = 0.f;
	bADS = bOn;
	ADSAlpha = bOn ? 1.f : 0.f;
	ApplyPose(1.f / 60.f);
}
void AGreylineWeapon::SetSprint(bool bNewSprint) { bSprinting = bNewSprint; }
void AGreylineWeapon::SetBreath(bool bNewBreath) { bHoldingBreath = bNewBreath; }
void AGreylineWeapon::SetMoveState(bool bFast, bool bCrouch) { bMovingFast = bFast; bCrouched = bCrouch; }

void AGreylineWeapon::PullTrigger()
{
	bTriggerHeld = true;
	bSemiShotDoneThisPress = false;
}

void AGreylineWeapon::ReleaseTrigger()
{
	bTriggerHeld = false;
	bSemiShotDoneThisPress = false;
}

void AGreylineWeapon::ToggleFireMode()
{
	if (Row.fire_modes.Contains(TEXT("Auto")))
	{
		FireMode = (FireMode == EGreylineFireMode::Auto) ? EGreylineFireMode::Semi : EGreylineFireMode::Auto;
	}
	else
	{
		FireMode = EGreylineFireMode::Semi;
	}
}

void AGreylineWeapon::SetAmmoType(const FString& InAmmoId)
{
	if (InAmmoId.IsEmpty()) return;
	FGreylineAmmoRow NewAmmo;
	if (LoadAmmoRowForCaliber(Row.caliber, InAmmoId, NewAmmo)) { Ammo = NewAmmo; ReplicatedAmmoId = Ammo.ammo_id; }
}

void AGreylineWeapon::ApplyAttachments(const TArray<FString>& InAttachIds)
{
	// 非叠加：先从目录取回基础行，再重算倍率/弹匣/消音，避免重复安装时数值叠加
	FGreylineWeaponRow FreshRow;
	if (!GreylineData::FindWeapon(WeaponId, FreshRow)) FreshRow = Row;

	bool bNewSilenced = false;
	float WeightKg = 0.f;
	GreylineGunsmith::ComputeModifiedRow(FreshRow, InAttachIds, Row, bNewSilenced, WeightKg);
	BaseCategory = GreylineGunsmith::GetWeaponCategory(WeaponId);
	AttachedIds = InAttachIds;
	bSilenced = bNewSilenced;

	ADSDurationSec = FMath::Max(0.05f, Row.ads_time_ms / 1000.f);
	AmmoInMag = FMath::Clamp(AmmoInMag, 0, FMath::Max(1, Row.mag_size));

	ClearAttachmentParts();
	BuildAttachmentVisuals();
}

void AGreylineWeapon::ClearAttachmentParts()
{
	for (UStaticMeshComponent* Part : AttachmentParts)
	{
		if (Part) Part->DestroyComponent();
	}
	AttachmentParts.Reset();
}

void AGreylineWeapon::BuildAttachmentVisuals()
{
	// 每次重建配件先复位默认全息瞄具与默认光轴位置，再按已装配件决定隐藏与瞄准高度
	for (UStaticMeshComponent* P : GunParts)
	{
		if (P && P->ComponentHasTag(TEXT("BaseOptic"))) P->SetVisibility(true);
	}
	if (SightPoint) SightPoint->SetRelativeLocation(bIsPistol ? FVector(7.f, 0.f, 5.35f) : FVector(13.f, 0.f, 7.2f));

	if (AttachedIds.Num() == 0) return;

	FGreylineAttachmentRow OpticRow, MuzzleRow, GripRow, MagRow, StockRow;
	bool bHasOptic = false, bHasMuzzle = false, bHasGrip = false, bHasMag = false, bHasStock = false;
	for (const FString& Id : AttachedIds)
	{
		FGreylineAttachmentRow A;
		if (!GreylineGunsmith::FindAttachment(Id, A)) continue;
		if (A.slot == TEXT("Optic")) { OpticRow = A; bHasOptic = true; }
		else if (A.slot == TEXT("Muzzle")) { MuzzleRow = A; bHasMuzzle = true; }
		else if (A.slot == TEXT("Grip")) { GripRow = A; bHasGrip = true; }
		else if (A.slot == TEXT("Mag")) { MagRow = A; bHasMag = true; }
		else if (A.slot == TEXT("Stock")) { StockRow = A; bHasStock = true; }
	}

	UMaterialInterface* MatLens = GreylineApex::Mat(TEXT("M_ApexOpticLens"));
	UMaterialInterface* MatScopeBody = GreylineApex::TintMetal(this, FLinearColor(0.075f, 0.085f, 0.095f), 0.78f, 0.34f);

	auto MakeAttachPart = [&](const FName& PartName, bool bCylinder, const FVector& LocalPos, const FVector& LocalScale,
		const FRotator& LocalRot, UMaterialInterface* Mat, USceneComponent* ParentComp = nullptr, bool bScopeGroup = false, UStaticMesh* CustomMesh = nullptr) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* SMC = NewObject<UStaticMeshComponent>(this, PartName);
		SMC->SetupAttachment(ParentComp ? ParentComp : PosePivot);
		SMC->RegisterComponent();
		SMC->SetStaticMesh(CustomMesh ? CustomMesh : (bCylinder ? CylinderMesh : GreylineApex::MeshProc(TEXT("SM_ChamferCube"), CubeMesh)));
		SMC->SetRelativeLocation(LocalPos);
		SMC->SetRelativeRotation(LocalRot);
		SMC->SetRelativeScale3D(LocalScale);
		if (Mat) SMC->SetMaterial(0, Mat);
		SMC->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		SMC->SetCastShadow(false);
		SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (bScopeGroup) SMC->ComponentTags.Add(TEXT("ScopeHideOnADS"));
		AttachmentParts.Add(SMC);
		return SMC;
	};

	// 枪口：车削带锁紧环消音器 / 金属制退器（无亮橙尾环）
	if (bHasMuzzle)
	{
		const bool bSil = MuzzleRow.silenced != 0;
		const FVector MLoc = MuzzlePoint ? MuzzlePoint->GetRelativeLocation() : FVector(45.f, 0.f, 0.3f);
		const float LenCm = bSil ? 18.f : 9.f;
		const float LenScale = LenCm / 18.f;
		const float RadScale = bSil ? 0.92f : 0.78f;
		MakeAttachPart(TEXT("Att_Muzzle"), false, MLoc + FVector(LenCm * 0.5f - 2.5f, 0.f, 0.f), FVector(LenScale, RadScale, RadScale),
			FRotator::ZeroRotator, MatGunMetal, nullptr, false, GreylineApex::MeshProc(TEXT("SM_Suppressor"), CylinderMesh));
	}

	// 瞄具：低倍为实心切角全息护罩 + 半透镜片，高倍为车削变倍镜筒；全部去掉霓虹发光饰条
	// 开镜时镜框/镜筒打 ScopeHideOnADS 隐藏，只保留 SightPoint 原点的小红点准星
	if (bHasOptic)
	{
		for (UStaticMeshComponent* P : GunParts)
		{
			if (P && P->ComponentHasTag(TEXT("BaseOptic"))) P->SetVisibility(false);
		}
		const float Zoom = FMath::Clamp(OpticRow.zoom_mult, 1.f, 5.5f);
		const float RailZ = 4.4f;
		float SightZ = 8.75f;
		if (Zoom < 2.2f)
		{
			const float MountH = 1.5f;
			const float OpticZ = RailZ + MountH + 2.85f; // 护罩底 -2.85 精确落在底座立柱顶面
			const float CenterX = 13.f;
			SightZ = OpticZ + 0.35f; // 内窗中心略偏上
			MakeAttachPart(TEXT("Att_OpticMount"), false, FVector(CenterX, 0.f, RailZ + MountH * 0.5f), FVector(0.042f, 0.026f, MountH / 100.f), FRotator::ZeroRotator, MatScopeBody, nullptr, true);
			MakeAttachPart(TEXT("Att_OpticBasePlate"), false, FVector(CenterX, 0.f, RailZ + 0.25f), FVector(0.056f, 0.038f, 0.005f), FRotator::ZeroRotator, MatScopeBody, nullptr, true);
			MakeAttachPart(TEXT("Att_HCOGHood"), false, FVector(CenterX, 0.f, OpticZ), FVector(1.f, 1.f, 1.f), FRotator::ZeroRotator, MatScopeBody, nullptr, true, GreylineApex::MeshProc(TEXT("SM_HCOGHood"), CubeMesh));
			MakeAttachPart(TEXT("Att_OpticGlass"), false, FVector(CenterX, 0.f, SightZ), FVector(0.0016f, 0.034f, 0.036f), FRotator::ZeroRotator, MatGlass, nullptr, true);
			MakeAttachPart(TEXT("Att_HoloDot"), true, FVector::ZeroVector, FVector(0.0022f, 0.0022f, 0.0022f), FRotator::ZeroRotator, MatRedDot, SightPoint, false, SphereMesh);
		}
		else
		{
			const float T = FMath::Clamp((Zoom - 1.f) / 4.5f, 0.f, 1.f);
			const float RadFactor = FMath::Lerp(0.90f, 1.22f, T);
			const float LenFactor = FMath::Lerp(0.86f, 1.45f, T);
			const float MountHCm = 1.35f;
			const float TubeRadCm = 1.32f * RadFactor;
			const float BellRadCm = 2.08f * RadFactor;
			const float OpticZ = RailZ + MountHCm + TubeRadCm;
			const float LenCm = 22.f * LenFactor;
			const float CenterX = 13.f;
			SightZ = OpticZ;
			UMaterialInterface* MatDarkGlass = GreylineApex::TintMetal(this, FLinearColor(0.010f, 0.018f, 0.026f), 0.92f, 0.08f);

			MakeAttachPart(TEXT("Att_OpticMount"), false, FVector(CenterX, 0.f, RailZ + MountHCm * 0.5f), FVector(0.062f, 0.026f, MountHCm / 100.f), FRotator::ZeroRotator, MatScopeBody, nullptr, true);
			MakeAttachPart(TEXT("Att_OpticBody"), false, FVector(CenterX, 0.f, OpticZ), FVector(LenFactor, RadFactor, RadFactor), FRotator::ZeroRotator, MatGunMetal, nullptr, true, GreylineApex::MeshProc(TEXT("SM_ScopeHousing"), CylinderMesh));
			// 后端目镜深色镀膜玻璃面（遮挡车削件平底盖，腰射不再是大灰饼）与前物镜镀膜片
			MakeAttachPart(TEXT("Att_OpticEyeGlass"), true, FVector(CenterX - 10.62f * LenFactor, 0.f, OpticZ), FVector(0.023f * RadFactor, 0.023f * RadFactor, 0.004f), FRotator(90.f, 0.f, 0.f), MatDarkGlass, nullptr, true);
			MakeAttachPart(TEXT("Att_OpticLens"), true, FVector(CenterX + 11.46f * LenFactor, 0.f, OpticZ), FVector(0.0185f * RadFactor, 0.0185f * RadFactor, 0.004f), FRotator(90.f, 0.f, 0.f), MatLens, nullptr, true);
			MakeAttachPart(TEXT("Att_OpticADSReticle"), true, FVector::ZeroVector, FVector(0.0011f, 0.0011f, 0.0011f), FRotator::ZeroRotator, MatRedDot, SightPoint, false, SphereMesh);
		}
		if (SightPoint) SightPoint->SetRelativeLocation(FVector(13.f, 0.f, SightZ));
	}

	// 扩容弹匣：接在弧形弹匣底部下方的加长节
	if (bHasMag && MagRow.mag_size_add > 0)
	{
		const float ExtH = 0.022f + FMath::Min(0.022f, MagRow.mag_size_add * 0.0010f);
		MakeAttachPart(TEXT("Att_ExtMag"), false, FVector(2.1f, 0.f, -15.4f), FVector(0.062f, 0.030f, ExtH),
			FRotator(-10.f, 0.f, 0.f), MatPolymer, MagPivot);
	}

	// 前握把：护木下方斜角短握把
	if (bHasGrip)
	{
		MakeAttachPart(TEXT("Att_ForeGrip"), false, FVector(20.f, 0.f, -4.2f), FVector(0.034f, 0.026f, 0.058f),
			FRotator(16.f, 0.f, 0.f), MatPolymer);
		MakeAttachPart(TEXT("Att_ForeGripBand"), false, FVector(19.6f, 0.f, -6.7f), FVector(0.037f, 0.028f, 0.007f),
			FRotator(16.f, 0.f, 0.f), MatGunMetal);
	}

	// 枪托配件：安装在骨架枪托上方的贴腮托垫
	if (bHasStock)
	{
		MakeAttachPart(TEXT("Att_Stock"), false, FVector(-21.f, 0.f, 3.1f), FVector(0.13f, 0.046f, 0.024f),
			FRotator::ZeroRotator, MatPolymer);
	}
}

int32 AGreylineWeapon::GetDisplayReserveAmmo() const
{
	AGreylineCharacter* OC = Cast<AGreylineCharacter>(GetOwner());
	if (OC && OC->bSandboxInfiniteAmmo) return FMath::Max(ReserveAmmo, 150);
	if (OC) return OC->GetReserveAmmoCountForWeapon(const_cast<AGreylineWeapon*>(this));
	return ReserveAmmo;
}

void AGreylineWeapon::StartReload()
{
	AGreylineCharacter* OC = Cast<AGreylineCharacter>(GetOwner());
	if (OC && !OC->bSandboxInfiniteAmmo) ReserveAmmo = OC->GetReserveAmmoCountForWeapon(this);
	if (bReloading || ReserveAmmo <= 0 || AmmoInMag >= Row.mag_size + (bHasChamberedRound ? 1 : 0)) return;
	if (AmmoInMag == Row.mag_size && !bHasChamberedRound) return;

	bReloading = true;
	ReloadElapsed = 0.f;
	// 有膛内弹且弹匣未打空：战术换弹保留膛内一发（容量 mag_size+1）；空仓换弹无膛内保留
	bool bEmptyReload = (AmmoInMag <= 0);
	ReloadDuration = bEmptyReload ? Row.reload_empty_s : Row.reload_tactical_s;
	if (OC) ReloadDuration /= FMath::Max(0.5f, OC->GetReloadSpeedMult());
	UE_LOG(LogTemp, Display, TEXT("Greyline Reload start (%s) duration=%.2fs"), bEmptyReload ? TEXT("EMPTY") : TEXT("TACTICAL"), ReloadDuration);

	// 换弹音效（文件存在才播）
	FString SndPath = TEXT("/Game/Audio/S_Reload.S_Reload");
	USoundBase* Snd = LoadObject<USoundBase>(nullptr, *SndPath);
	if (Snd) UGameplayStatics::PlaySoundAtLocation(this, Snd, GetActorLocation(), 0.9f, 1.f, 0.f);
}

void AGreylineWeapon::PerformReloadFinish()
{
	if (!HasAuthority()) return; // 客户端只播动作，弹药由服务端结算后复制校正
	bool bWasEmpty = (AmmoInMag <= 0);
	int32 MaxCap = Row.mag_size + (bWasEmpty ? 0 : 1);
	// 弹匣从 0 起重新压满到 mag_size；若战术换弹且旧膛内弹仍保留，枪内总弹量 +1
	int32 DesiredInWeapon = bWasEmpty ? Row.mag_size : FMath::Min(Row.mag_size + 1, AmmoInMag + ReserveAmmo);
	int32 NeedFromReserve = DesiredInWeapon - AmmoInMag;
	if (NeedFromReserve > ReserveAmmo) NeedFromReserve = ReserveAmmo;
	AGreylineCharacter* OC = Cast<AGreylineCharacter>(GetOwner());
	if (OC && !OC->bSandboxInfiniteAmmo)
	{
		int32 Taken = OC->ConsumeBagAmmoForReload(this, NeedFromReserve);
		AmmoInMag = FMath::Min(DesiredInWeapon, AmmoInMag + Taken);
		ReserveAmmo = OC->GetReserveAmmoCountForWeapon(this);
	}
	else
	{
		AmmoInMag += NeedFromReserve;
		ReserveAmmo -= NeedFromReserve;
	}
	bHasChamberedRound = (AmmoInMag > 0);
	(void)MaxCap;
}

void AGreylineWeapon::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// 计时推进
	float ADSRate = (ADSDurationSec > 0.f) ? (DeltaTime / ADSDurationSec) : 1.f;
	float AdsTarget = (bADS && !bReloading && !bSprinting) ? 1.f : 0.f;
	if (bForceAdsTestMode) { bADS = true; bReloading = false; bSprinting = false; AdsTarget = 1.f; ADSRate = 1.f; SprintAlpha = 0.f; }
	ADSAlpha = FMath::Clamp(ADSAlpha + (AdsTarget > ADSAlpha ? ADSRate : -ADSRate * 1.15f), 0.f, 1.f);
	SprintAlpha = FMath::Clamp(SprintAlpha + (bSprinting ? DeltaTime * 7.f : -DeltaTime * 9.f), 0.f, 1.f);
	BreathAlpha = FMath::Clamp(BreathAlpha + (bHoldingBreath && ADSAlpha > 0.7f ? DeltaTime * 5.f : -DeltaTime * 5.f), 0.f, 1.f);

	// 散布 bloom 衰减
	float RecoverySpeed = Row.recoil_recovery_deg_s * GetActivePreset().RecoveryMult;
	CurrentBloomDeg = FMath::Max(0.f, CurrentBloomDeg - RecoverySpeed * 0.35f * DeltaTime);

	// 枪口火光与拉机柄回弹
	if (MuzzleFlashTimer > 0.f)
	{
		MuzzleFlashTimer -= DeltaTime;
		if (MuzzleFlashTimer <= 0.f) FlashLight->SetIntensity(0.f);
	}
	BoltOffset = FMath::FInterpTo(BoltOffset, 0.f, DeltaTime, 28.f);

	if (Cooldown > 0.f) Cooldown -= DeltaTime;

	// 换弹逻辑与弹匣运动
	if (bReloading)
	{
		ReloadElapsed += DeltaTime;
		if (ReloadElapsed >= ReloadDuration)
		{
			PerformReloadFinish();
			bReloading = false;
		}
	}

	// 扣扳机开火（Server Authoritative 伤害在 ExecuteSingleShot 内检查）
	if (bTriggerHeld && !bReloading && SprintAlpha < 0.5f && Cooldown <= 0.f)
	{
		bool bCanFireMode = (FireMode == EGreylineFireMode::Auto) || (!bSemiShotDoneThisPress);
		if (bCanFireMode)
		{
			ExecuteSingleShot(Cast<AGreylineCharacter>(GetOwner()));
			bSemiShotDoneThisPress = true;
			Cooldown = 60.f / FMath::Max(30.f, Row.rpm);
		}
	}

	ApplyPose(DeltaTime);
}

void AGreylineWeapon::ApplyPose(float DeltaTime)
{
	if (!PosePivot) return;

	const float SightZ = SightPoint ? SightPoint->GetRelativeLocation().Z : 7.2f;
	const float SightX = SightPoint ? SightPoint->GetRelativeLocation().X : 13.f;

	// 腰射位置 vs 开镜位置（ADS 目标让 SightPoint 精确落在相机正前方光轴 X=22cm 处，实现 100% 红点居中）
	// 腰射位置适度前移，保证骨架枪托完整处于近裁剪面之外、枪身比例舒展接近 APEX 第一人称构图
	FVector HipLoc = bIsPistol ? FVector(30.f, 8.5f, -10.f) : FVector(38.f, 10.5f, -12.f);
	FVector AdsLoc = FVector(22.f - SightX, 0.f, -SightZ);
	FVector Loc = FMath::Lerp(HipLoc, AdsLoc, ADSAlpha);
	FRotator Rot = FMath::Lerp(FRotator(0.f, -2.5f, 0.f), FRotator::ZeroRotator, ADSAlpha);

	// 冲刺收枪姿态：压低枪身、枪口向左下压
	FVector SprintLoc = FVector(20.f, 6.f, -17.f);
	FRotator SprintRot = FRotator(-20.f, -24.f, 8.f);
	Loc = FMath::Lerp(Loc, SprintLoc, SprintAlpha);
	Rot = FMath::Lerp(Rot, SprintRot, SprintAlpha);

	// 呼吸与走路微摆（ADS 时减弱，屏息时几乎归零；Sprint 时增强）
	float T = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	float SwayScale = FMath::Lerp(1.f, 0.22f, ADSAlpha) * FMath::Lerp(1.f, 0.12f, BreathAlpha) + SprintAlpha * 2.f;
	float BreathAmp = (bHoldingBreath && BreathAlpha > 0.6f) ? 0.02f : 0.18f;
	Rot.Pitch += FMath::Sin(T * 2.3f) * BreathAmp * SwayScale;
	Rot.Yaw += FMath::Cos(T * 1.7f) * BreathAmp * 0.8f * SwayScale;
	if (bMovingFast && !bADS)
	{
		Loc.Z += FMath::Sin(T * 9.f) * 0.45f * SwayScale;
		Loc.Y += FMath::Cos(T * 4.5f) * 0.35f * SwayScale;
	}

	// 后坐力弹簧：枪身后顶 + 枪口上跳 + 回弹（不靠纯插值，带弹性回落）
	float SpringK = 65.f * GetActivePreset().RecoveryMult;
	GunKickBack = FMath::FInterpTo(GunKickBack, 0.f, DeltaTime, SpringK * 0.4f);
	GunKickPitch = FMath::FInterpTo(GunKickPitch, 0.f, DeltaTime, SpringK * 0.4f);
	Loc.X -= GunKickBack * FMath::Lerp(1.f, 0.65f, ADSAlpha);
	Rot.Pitch += GunKickPitch * FMath::Lerp(1.f, 0.7f, ADSAlpha);

	// 换弹动作曲线：前 30% 弹匣下拔并枪身前倾 → 60% 重新上弹匣 → 80% 拉机柄/空仓挂机复位
	if (bReloading)
	{
		float P = GetReloadProgress01();
		float MagDrop = 0.f;
		if (P < 0.30f) MagDrop = FMath::SmoothStep(0.f, 1.f, P / 0.30f);
		else if (P < 0.58f) MagDrop = 1.f - 0.6f * FMath::SmoothStep(0.f, 1.f, (P - 0.30f) / 0.28f);
		else if (P < 0.75f) MagDrop = 0.4f * (1.f - FMath::SmoothStep(0.f, 1.f, (P - 0.58f) / 0.17f));
		else MagDrop = 0.f;
		MagPivot->SetRelativeLocation(FVector(6.f, 0.f, -5.f - MagDrop * 12.f));
		MagPivot->SetRelativeRotation(FRotator(0.f, 0.f, -MagDrop * 14.f));
		float Dip = FMath::Sin(PI * FMath::Clamp(P, 0.f, 1.f));
		Loc.Z -= Dip * 4.5f;
		Rot.Pitch -= Dip * 9.f;
		Rot.Roll += Dip * 14.f; // 侧倾露弹匣井，符合战术换弹姿势
		if (P > 0.78f && P < 0.9f)
		{
			BoltOffset = FMath::Max(BoltOffset, 3.5f * FMath::Sin((P - 0.78f) / 0.12f * PI));
		}
	}
	else
	{
		MagPivot->SetRelativeLocation(FVector(6.f, 0.f, -5.f));
		MagPivot->SetRelativeRotation(FRotator::ZeroRotator);
	}

	PosePivot->SetRelativeLocation(Loc);
	PosePivot->SetRelativeRotation(Rot);
	if (BoltPivot)
	{
		BoltPivot->SetRelativeLocation(FVector(-2.f - BoltOffset, 2.8f, 1.5f));
	}
	// 安装倍镜后完全开镜时隐藏镜筒实体件，避免相机透过实体后盖看不到放大画面（保留放大 FOV 清晰视野）
	const bool bShowScopeBody = (ADSAlpha < 0.72f);
	for (UStaticMeshComponent* Part : AttachmentParts)
	{
		if (Part && Part->ComponentHasTag(TEXT("ScopeHideOnADS")) && Part->IsVisible() != bShowScopeBody)
		{
			Part->SetVisibility(bShowScopeBody);
		}
	}
}

void AGreylineWeapon::ExecuteSingleShot(AGreylineCharacter* OwnerChar)
{
	// 拥有者客户端：只做预表现（后坐力/火光/枪声/本地弹匣预测），命中与伤害由服务端结算。
	if (!HasAuthority())
	{
		if (!OwnerChar || !OwnerChar->IsLocallyControlled()) return;
		if (AmmoInMag <= 0)
		{
			USoundBase* DrySnd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_DryFire.S_DryFire"));
			if (DrySnd) UGameplayStatics::PlaySoundAtLocation(this, DrySnd, GetActorLocation(), 0.7f, 1.f);
			if (ReserveAmmo > 0) OwnerChar->ServerStartReload();
			return;
		}
		FVector CamLoc, CamDir;
		OwnerChar->GetAimViewPoint(CamLoc, CamDir);
		AmmoInMag = FMath::Max(0, AmmoInMag - 1); // 本地预测，服务端复制值到达后校正
		OwnerChar->ServerFireShot(CamLoc, CamDir, ADSAlpha);
		PlayShotPresentation(OwnerChar, false, false);
		return;
	}
	FVector CamLoc, CamDir;
	if (OwnerChar) OwnerChar->GetAimViewPoint(CamLoc, CamDir);
	else { CamLoc = GetActorLocation(); CamDir = GetActorForwardVector(); }
	ServerExecuteShot(OwnerChar, CamLoc, CamDir, ADSAlpha);
}

bool AGreylineWeapon::ServerExecuteShot(AGreylineCharacter* OwnerChar, const FVector& InOrigin, const FVector& InDirection, float InAdsAlpha)
{
	if (!HasAuthority() || !OwnerChar || OwnerChar->IsDead()) return false;
	if (bReloading) return false;
	const double NowSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	if (!GreylineModeRules::IsShotTimingValid(NowSec, LastServerShotTimeSec, (float)Row.rpm)) return false;
	if (AmmoInMag <= 0)
	{
		if (ReserveAmmo > 0) StartReload();
		return false;
	}
	LastServerShotTimeSec = NowSec;
	AmmoInMag = FMath::Max(0, AmmoInMag - 1);
	bHasChamberedRound = (AmmoInMag > 0);
	ShotCounter++;
	ShotsFired++;

	// 校验客户端上报射线起点必须在射手头部附近，防隔墙/瞬移射线
	FVector HeadLoc = OwnerChar->GetActorLocation() + FVector(0.f, 0.f, 64.f);
	FVector CamLoc = (FVector::Dist(InOrigin, HeadLoc) <= 120.f) ? InOrigin : HeadLoc;
	FVector CamDir = InDirection.GetSafeNormal();
	if (CamDir.IsNearlyZero()) CamDir = OwnerChar->GetActorForwardVector();

	const bool bShotgun = (Row.caliber == TEXT("12g"));
	const int32 PelletCount = bShotgun ? 8 : 1;
	const float PelletDmgMult = bShotgun ? 0.16f : 1.f;
	const float SpreadMult = bShotgun ? 1.8f : 1.f;

	FGunfeelPreset Preset = GetActivePreset();
	// ADS 进度采信客户端上报但钳制 0-1；移动/蹲伏/冲刺一律服务端按角色速度与姿态推导
	// （阈值与本地 SetMoveState 一致：>55cm/s 视为移动；>520cm/s 且未开镜视为冲刺/滑铲）
	const float ServerAdsAlpha = GreylineModeRules::ClampAdsAlpha(InAdsAlpha >= 0.f ? InAdsAlpha : ADSAlpha);
	const float ServerSpeed2D = OwnerChar->GetVelocity().Size2D();
	const bool bServerMovingFast = ServerSpeed2D > 55.f;
	const bool bServerCrouched = OwnerChar->IsCrouched();
	const bool bServerSprinting = ServerSpeed2D > 520.f && ServerAdsAlpha < 0.5f;
	float BaseSpread = GreylineModeRules::ComputeShotSpreadDeg(Row.hip_spread_deg, Row.ads_spread_deg,
		ServerAdsAlpha, Preset.BloomMult, bServerMovingFast, bServerCrouched, bServerSprinting);
	BaseSpread *= SpreadMult;
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] server shot player=%s ads=%.2f spread=%.3f moving=%d crouched=%d sprinting=%d"),
		*OwnerChar->GetName(), ServerAdsAlpha, BaseSpread, bServerMovingFast ? 1 : 0, bServerCrouched ? 1 : 0, bServerSprinting ? 1 : 0);
	float TotalSpreadDeg = BaseSpread + CurrentBloomDeg;

	FRotationMatrix FullMat(CamDir.Rotation());
	FVector RightVec = FullMat.GetScaledAxis(EAxis::Y);
	FVector UpVec = FullMat.GetScaledAxis(EAxis::Z);
	const float TraceRangeCm = 25000.f;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GreylineBullet), true);
	Params.AddIgnoredActor(OwnerChar);
	Params.AddIgnoredActor(this);

	bool bDidHitTarget = false;
	bool bHead = false;
	bool bKilled = false;
	TSet<AActor*> KilledThisShot;
	FGreylineAmmoRow PelletAmmo = Ammo;
	PelletAmmo.base_damage *= PelletDmgMult;

	for (int32 PelletIdx = 0; PelletIdx < PelletCount; ++PelletIdx)
	{
		float AngleRad = FMath::DegreesToRadians(TotalSpreadDeg) * FMath::Sqrt(FMath::FRand());
		float Phi = FMath::FRandRange(0.f, 2.f * PI);
		FVector ShotDir = (CamDir + RightVec * FMath::Cos(Phi) * FMath::Tan(AngleRad) + UpVec * FMath::Sin(Phi) * FMath::Tan(AngleRad)).GetSafeNormal();
		FHitResult Hit;
		bool bBlocked = GetWorld() && GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, CamLoc + ShotDir * TraceRangeCm, ECC_Visibility, Params);
		FVector ImpactPoint = bBlocked ? Hit.ImpactPoint : (CamLoc + ShotDir * TraceRangeCm);
		AActor* HitActor = bBlocked ? Hit.GetActor() : nullptr;
		if (HitActor && KilledThisShot.Contains(HitActor)) continue;
		if (bBlocked)
		{
			auto ZoneFromHit = [&]() -> FName
			{
				if (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Head"))) return TEXT("Head");
				if (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Limb"))) return TEXT("Limb");
				return TEXT("Torso");
			};
			if (AGreylineTargetDummy* Dummy = Cast<AGreylineTargetDummy>(HitActor))
			{
				FName Tag = ZoneFromHit();
				float ZoneMult = (Tag == TEXT("Head")) ? 2.2f : ((Tag == TEXT("Limb")) ? 0.65f : 1.0f);
				float DistCm = FVector::Dist(CamLoc, ImpactPoint);
				float OptCm = Row.optimal_range_m * 100.f;
				float FalloffMult = 1.f;
				if (DistCm > OptCm) FalloffMult = 1.f - 0.3f * FMath::Clamp((DistCm - OptCm) / (OptCm * 1.2f), 0.f, 1.f);
				float FinalDmg = PelletAmmo.base_damage * ZoneMult * FalloffMult;
				bool bPelletKilled = false;
				float PelletTtk = Dummy->ApplyBulletDamage(FinalDmg, bPelletKilled);
				bDidHitTarget = true;
				bHead |= (Tag == TEXT("Head"));
				if (bPelletKilled) { bKilled = true; KilledThisShot.Add(Dummy); }
				OwnerChar->RecordTargetDamage(FinalDmg, Tag == TEXT("Head"), bPelletKilled, PelletTtk);
			}
			else if (AGreylineEnemyAI* Enemy = Cast<AGreylineEnemyAI>(HitActor))
			{
				if (Enemy->IsDeadFlag()) continue;
				FName Tag = ZoneFromHit();
				float DistCm = FVector::Dist(CamLoc, ImpactPoint);
				FGreylineHitOutcome Out = Enemy->ReceivePlayerBullet(PelletAmmo, Tag, DistCm, Row.optimal_range_m * 100.f, OwnerChar);
				if (Out.DamageDealt > 0.f) bDidHitTarget = true;
				bHead |= Out.bHead;
				if (Out.bKilled) { bKilled = true; KilledThisShot.Add(Enemy); }
				OwnerChar->RecordTargetDamage(Out.DamageDealt, Out.bHead, Out.bKilled, Out.KillTtkSec);
			}
			else if (AGreylineCharacter* Victim = Cast<AGreylineCharacter>(HitActor))
			{
				// PvP：命中其他玩家，部位按命中高度判定
				if (Victim == OwnerChar || Victim->IsDead()) continue;
				float RelZ = ImpactPoint.Z - Victim->GetActorLocation().Z;
				FName Tag = (RelZ > 52.f) ? TEXT("Head") : ((RelZ < -28.f) ? TEXT("Limb") : TEXT("Torso"));
				float DistCm = FVector::Dist(CamLoc, ImpactPoint);
				const float HealthBefore = Victim->GetHealth();
				Victim->ApplyIncomingBullet(PelletAmmo, Tag, DistCm, Row.optimal_range_m * 100.f, OwnerChar);
				const float Dealt = FMath::Max(0.f, HealthBefore - Victim->GetHealth());
				if (Dealt > 0.f) bDidHitTarget = true;
				bHead |= (Tag == TEXT("Head"));
				if (Victim->IsDead()) { bKilled = true; KilledThisShot.Add(Victim); }
				OwnerChar->RecordTargetDamage(Dealt, Tag == TEXT("Head"), Victim->IsDead(), -1.f);
				UE_LOG(LogTemp, Display, TEXT("[GreylineNet] PvP hit shooter=%s victim=%s zone=%s dmg=%.1f victimHP=%.1f"),
					*OwnerChar->GetName(), *Victim->GetName(), *Tag.ToString(), Dealt, Victim->GetHealth());
			}
		}
		if (GetWorld() && GetNetMode() != NM_DedicatedServer)
		{
			FVector MuzzleLoc = MuzzlePoint ? MuzzlePoint->GetComponentLocation() : GetActorLocation();
			DrawDebugLine(GetWorld(), MuzzleLoc, ImpactPoint, FColor(255, 205, 80), false, 0.05f, 0, 0.8f);
			DrawDebugPoint(GetWorld(), ImpactPoint, 6.f, bDidHitTarget ? FColor::Red : FColor::Yellow, false, 0.45f);
		}
	}

	if (bDidHitTarget) { ShotsHit++; if (bHead) Headshots++; if (bKilled) Kills++; }
	OwnerChar->ClientShotResult(bDidHitTarget, bKilled);
	if (MuzzlePoint)
	{
		float HearRadius = (BaseCategory == TEXT("HG")) ? 4200.f : 9500.f;
		if (bSilenced) HearRadius *= 0.35f;
		AGreylineEnemyAI::NotifyGunshotSound(GetWorld(), MuzzlePoint->GetComponentLocation(), HearRadius, OwnerChar);
	}
	if (OwnerChar->IsLocallyControlled()) PlayShotPresentation(OwnerChar, bDidHitTarget, bKilled);
	return true;
}

void AGreylineWeapon::PlayShotPresentation(AGreylineCharacter* OwnerChar, bool bHitTarget, bool bKilledTarget)
{
	if (GetNetMode() == NM_DedicatedServer) return;
	FGunfeelPreset Preset = GetActivePreset();
	ShotCounter++;
	ShotsFired++;
	if (bHitTarget)
	{
		USoundBase* HitSnd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_HitMarker.S_HitMarker"));
		if (HitSnd) UGameplayStatics::PlaySound2D(this, HitSnd, 0.55f, 1.f);
		if (bKilledTarget)
		{
			USoundBase* KillSnd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_KillConfirm.S_KillConfirm"));
			if (KillSnd) UGameplayStatics::PlaySound2D(this, KillSnd, 0.85f, 1.f);
		}
	}
	float VerticalKick = Row.recoil_pitch * Preset.RecoilPitchMult;
	float SwayPhase = (ShotCounter % 12) / 12.f * 2.f * PI;
	float HorizBase = Row.recoil_yaw * (0.45f * FMath::Sin(SwayPhase) + FMath::FRandRange(-0.45f, 0.45f));
	PendingKickPitch += VerticalKick * FMath::FRandRange(0.88f, 1.12f) * FMath::Lerp(1.f, 0.85f, ADSAlpha);
	PendingKickYaw += HorizBase * Preset.RecoilYawMult * FMath::Lerp(1.f, 0.8f, ADSAlpha);
	GunKickBack = FMath::Min(4.2f, GunKickBack + 1.35f * Preset.PosKickMult);
	GunKickPitch = FMath::Min(7.5f, GunKickPitch + 1.8f * Preset.PosKickMult);
	CurrentBloomDeg = FMath::Min(2.4f, CurrentBloomDeg + 0.26f * Preset.BloomMult);
	BoltOffset = 2.8f;
	MuzzleFlashTimer = 0.04f;
	const bool bSil = bSilenced;
	FlashLight->SetIntensity(bSil ? 2200.f : 6500.f);
	FlashLight->SetAttenuationRadius(bSil ? 120.f : 260.f);
	FString SoundAssetPath = TEXT("/Game/Audio/S_AR556.S_AR556");
	if (WeaponId == TEXT("W_SMG9")) SoundAssetPath = TEXT("/Game/Audio/S_SMG9.S_SMG9");
	else if (WeaponId == TEXT("W_VECTOR")) SoundAssetPath = TEXT("/Game/Audio/S_VECTOR.S_VECTOR");
	else if (BaseCategory == TEXT("HG")) SoundAssetPath = TEXT("/Game/Audio/S_P92.S_P92");
	else if (WeaponId == TEXT("W_AK762")) SoundAssetPath = TEXT("/Game/Audio/S_AK762.S_AK762");
	else if (WeaponId == TEXT("W_SR25") || BaseCategory == TEXT("SR")) SoundAssetPath = TEXT("/Game/Audio/S_SR25.S_SR25");
	else if (BaseCategory == TEXT("SMG")) SoundAssetPath = TEXT("/Game/Audio/S_SMG9.S_SMG9");
	USoundBase* FireSnd = LoadObject<USoundBase>(nullptr, *SoundAssetPath);
	const float SndPitch = bSil ? 0.65f : FMath::FRandRange(0.94f, 1.06f);
	const float SndVolume = bSil ? 0.5f : 1.f;
	if (FireSnd && MuzzlePoint)
	{
		UGameplayStatics::PlaySoundAtLocation(this, FireSnd, MuzzlePoint->GetComponentLocation(), SndVolume, SndPitch, 0.f);
	}
	(void)OwnerChar;
}

float AGreylineWeapon::ConsumePendingKickPitch() { float V = PendingKickPitch; PendingKickPitch = 0.f; return V; }
float AGreylineWeapon::ConsumePendingKickYaw() { float V = PendingKickYaw; PendingKickYaw = 0.f; return V; }

float AGreylineWeapon::GetCurrentFOV(float HipFOV) const
{
	FGunfeelPreset P = GetActivePreset();
	float BaseHip = P.BaseFOV;
	float Zoom = FMath::Max(1.02f, Row.ads_zoom * P.ADSExtraZoom);
	float AdsFOV = FMath::Max(18.f, BaseHip / Zoom); // 大倍镜 FOV 不低于 18 度，避免穿模
	float FOV = FMath::Lerp(BaseHip, AdsFOV, ADSAlpha);
	FOV += SprintAlpha * 8.f; // 冲刺拉视野营造速度感
	return FOV;
}

float AGreylineWeapon::GetEffectiveSpreadDeg() const
{
	FGunfeelPreset P = GetActivePreset();
	float S = FMath::Lerp(Row.hip_spread_deg, Row.ads_spread_deg, ADSAlpha) * P.BloomMult;
	if (bMovingFast) S *= FMath::Lerp(1.45f, 1.15f, ADSAlpha);
	if (bCrouched) S *= 0.78f;
	if (SprintAlpha > 0.2f) S *= 2.2f;
	return S + CurrentBloomDeg;
}

void AGreylineWeapon::RecordShotResult(bool bHit, bool bHead, bool bKilled, float KillTTKSeconds)
{
	(void)bHit; (void)bHead; (void)bKilled; (void)KillTTKSeconds;
}