#include "GreylineActivities.h"
#include "GreylineWorldActors.h"
#include "GreylineEnemyAI.h"
#include "GreylineCharacter.h"
#include "GreylineGameLibrary.h"
#include "GreylineGameMode.h"
#include "GreylineApexVisual.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Policies/CondensedJsonPrintPolicy.h"

// ==================== 本地视觉工具 ====================
static UStaticMesh* GL_CubeMesh()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
}
static UStaticMesh* GL_CylMesh()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
}
static UStaticMesh* GL_SphereMesh()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
}
static UMaterialInterface* GL_Mat(const TCHAR* Path)
{
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Path);
	if (!M) M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	return M;
}
static UStaticMeshComponent* GL_AddMesh(AActor* Owner, USceneComponent* Root, const TCHAR* Name,
	UStaticMesh* Mesh, UMaterialInterface* Mat, const FVector& RelLoc, const FVector& Scale, bool bCollide)
{
	if (!Owner || !Root) return nullptr;
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner, Name);
	C->SetupAttachment(Root);
	C->RegisterComponent();
	if (Mesh) C->SetStaticMesh(Mesh);
	if (Mat) C->SetMaterial(0, Mat);
	C->SetRelativeLocation(RelLoc);
	C->SetRelativeScale3D(Scale);
	C->SetCastShadow(false);
	C->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	if (bCollide)
	{
		C->SetCollisionObjectType(ECC_WorldDynamic);
		C->SetCollisionResponseToAllChannels(ECR_Block);
	}
	return C;
}

static AGreylineRaidState* FindRaidState(UWorld* World)
{
	if (!World) return nullptr;
	for (TActorIterator<AGreylineRaidState> It(World); It; ++It) return *It;
	return nullptr;
}

static void PushRaidAnnounce(UWorld* World, const FString& Text, float Dur = 7.f)
{
	if (AGreylineRaidState* RS = FindRaidState(World)) RS->PushAnnouncement(Text, Dur);
}

// ==================== 密钥房 ====================

AGreylineKeyRoomActor::AGreylineKeyRoomActor()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(RootComp);
	RoomLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("RoomLight"));
	RoomLight->SetupAttachment(RootComp);
}

void AGreylineKeyRoomActor::Setup(const FString& InId, const FString& InDisplayName, const FVector& InCenter,
	const FString& InCardRefId, const FString& InCardItemId)
{
	KeyRoomId = InId;
	DisplayName = InDisplayName;
	CardRefId = InCardRefId;
	CardItemId = InCardItemId;
	CenterPos = InCenter;
	ProbeCenter = InCenter;
}

void AGreylineKeyRoomActor::BeginPlay()
{
	Super::BeginPlay();
	// 向下射线贴地
	FHitResult Hit;
	FVector Start(ProbeCenter.X, ProbeCenter.Y, 3000.f);
	FVector End(ProbeCenter.X, ProbeCenter.Y, -500.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(KeyRoomGround), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		CenterPos.Z = Hit.Location.Z;
	}
	SetActorLocation(CenterPos);
	DoorInteractPos = CenterPos + FVector(170.f, -380.f, 0.f);
	InsidePos = CenterPos + FVector(0.f, 60.f, 0.f);
	BuildVisual();
	SpawnLootBoxes();
}

void AGreylineKeyRoomActor::BuildVisual()
{
	UStaticMesh* Cube = GL_CubeMesh();
	UMaterialInterface* WallMat = GL_Mat(TEXT("/Game/Materials/M_BuildingDark.M_BuildingDark"));
	UMaterialInterface* DoorMat = GL_Mat(TEXT("/Game/Materials/M_SteelDark.M_SteelDark"));
	UMaterialInterface* SignMat = GL_Mat(TEXT("/Game/Materials/M_SignRed.M_SignRed"));
	if (KeyRoomId == TEXT("KR_SUB"))
	{
		WallMat = GL_Mat(TEXT("/Game/Materials/M_ContainerBlue.M_ContainerBlue"));
		SignMat = GL_Mat(TEXT("/Game/Materials/M_ContainerOlive.M_ContainerOlive"));
	}
	else if (KeyRoomId == TEXT("KR_QUAY"))
	{
		WallMat = GL_Mat(TEXT("/Game/Materials/M_TankOlive.M_TankOlive"));
		SignMat = GL_Mat(TEXT("/Game/Materials/M_SafetyYellow.M_SafetyYellow"));
	}

	const float H = 360.f;
	// 地板
	GL_AddMesh(this, RootComp, TEXT("Floor"), Cube, WallMat, FVector(0.f, 0.f, 5.f), FVector(8.f, 7.f, 0.1f), false);
	// 后墙（+Y）
	GL_AddMesh(this, RootComp, TEXT("WallBack"), Cube, WallMat, FVector(0.f, 340.f, H / 2.f), FVector(8.f, 0.2f, 3.6f), true);
	// 左右墙
	GL_AddMesh(this, RootComp, TEXT("WallL"), Cube, WallMat, FVector(-390.f, 0.f, H / 2.f), FVector(0.2f, 7.f, 3.6f), true);
	GL_AddMesh(this, RootComp, TEXT("WallR"), Cube, WallMat, FVector(390.f, 0.f, H / 2.f), FVector(0.2f, 7.f, 3.6f), true);
	// 正面墙（-Y），中间 2.4m 门洞
	GL_AddMesh(this, RootComp, TEXT("WallFrontL"), Cube, WallMat, FVector(-260.f, -340.f, H / 2.f), FVector(2.8f, 0.2f, 3.6f), true);
	GL_AddMesh(this, RootComp, TEXT("WallFrontR"), Cube, WallMat, FVector(260.f, -340.f, H / 2.f), FVector(2.8f, 0.2f, 3.6f), true);
	// 门楣
	GL_AddMesh(this, RootComp, TEXT("Lintel"), Cube, WallMat, FVector(0.f, -340.f, 300.f), FVector(2.4f, 0.2f, 1.2f), true);
	// 顶盖
	GL_AddMesh(this, RootComp, TEXT("Roof"), Cube, WallMat, FVector(0.f, 0.f, H), FVector(8.f, 7.f, 0.1f), false);
	// 顶部招牌：深钢牌面 + 窄发光灯线（不再整块高饱和发光面过曝）
	GL_AddMesh(this, RootComp, TEXT("Sign"), Cube, DoorMat, FVector(0.f, -345.f, 330.f), FVector(2.8f, 0.12f, 0.42f), false);
	// 门外刷卡柱
	ReaderComp = GL_AddMesh(this, RootComp, TEXT("Reader"), Cube, DoorMat, FVector(170.f, -380.f, 65.f), FVector(0.3f, 0.3f, 1.3f), true);

	// 金属门扇（关闭时在门洞正中，解锁后平移到侧墙）
	DoorLeafComp = GL_AddMesh(this, RootComp, TEXT("DoorLeaf"), Cube, DoorMat, FVector(0.f, -340.f, 160.f), FVector(2.4f, 0.16f, 3.2f), true);
	DoorClosedLoc = FVector(0.f, -340.f, 160.f);
	DoorOpenLoc = FVector(-300.f, -340.f, 160.f);

	// 门框两侧发光立柱灯带 + 顶沿轮廓灯 + 刷卡柱发光感应屏 + 室内金属地板贴面（无碰撞不影响行走）
	const bool bGoldRoom = (KeyRoomId == TEXT("KR_ADMIN"));
	// 写实工业门禁：非发光哑光警示黄钢边框与护条，仅保留小面积刷卡状态指示灯
	UMaterialInterface* TrimGlow = GreylineApex::Mat(bGoldRoom ? TEXT("M_ApexOrangeGlow") : TEXT("M_ApexCyanGlow"));
	UMaterialInterface* MatHazard = GL_Mat(TEXT("/Game/Materials/M_SafetyYellow.M_SafetyYellow"));
	UMaterialInterface* MatTrimSteel = GL_Mat(TEXT("/Game/Materials/M_GunMetal.M_GunMetal"));
	GL_AddMesh(this, RootComp, TEXT("DoorGlowL"), Cube, MatTrimSteel, FVector(-122.f, -352.f, 160.f), FVector(0.05f, 0.04f, 3.1f), false);
	GL_AddMesh(this, RootComp, TEXT("DoorGlowR"), Cube, MatTrimSteel, FVector(122.f, -352.f, 160.f), FVector(0.05f, 0.04f, 3.1f), false);
	GL_AddMesh(this, RootComp, TEXT("RoofGlowFront"), Cube, MatHazard, FVector(0.f, -353.f, 362.f), FVector(7.8f, 0.04f, 0.05f), false);
	GL_AddMesh(this, RootComp, TEXT("SignGlowLine"), Cube, MatHazard, FVector(0.f, -352.f, 346.f), FVector(2.3f, 0.02f, 0.035f), false);
	GL_AddMesh(this, RootComp, TEXT("RoofTrimFront"), Cube, DoorMat, FVector(0.f, -356.f, 370.f), FVector(8.3f, 0.3f, 0.18f), false);
	GL_AddMesh(this, RootComp, TEXT("ReaderScreen"), Cube, TrimGlow, FVector(170.f, -380.f, 134.f), FVector(0.24f, 0.24f, 0.035f), false);
	GL_AddMesh(this, RootComp, TEXT("FloorDeck"), Cube, GL_Mat(TEXT("/Game/Materials/M_SteelDark.M_SteelDark")), FVector(0.f, 0.f, 11.f), FVector(7.7f, 6.7f, 0.012f), false);
	GL_AddMesh(this, RootComp, TEXT("DoorStripeL"), Cube, MatHazard, FVector(-118.f, -342.f, 160.f), FVector(0.04f, 0.02f, 2.6f), false);

	RoomLight->SetRelativeLocation(FVector(0.f, 0.f, 260.f));
	RoomLight->SetLightColor(bGoldRoom ? FLinearColor(1.f, 0.78f, 0.45f) : FLinearColor(0.55f, 0.88f, 1.f));
	RoomLight->SetIntensity(620.f);
	RoomLight->SetAttenuationRadius(750.f);
	RoomLight->CastShadows = false;
}

void AGreylineKeyRoomActor::SpawnLootBoxes()
{
	struct FBoxDef { FVector Rel; FString Table; FString Title; };
	FBoxDef Defs[4] = {
		{ FVector(-180.f, 120.f, 0.f), TEXT("LT_VAULT"), TEXT("保险箱") },
		{ FVector(180.f, 120.f, 0.f), TEXT("LT_VAULT"), TEXT("保险箱") },
		{ FVector(-180.f, -100.f, 0.f), TEXT("LT_KEYROOM_CRATE"), TEXT("高级武器箱") },
		{ FVector(180.f, -100.f, 0.f), TEXT("LT_KEYROOM_CRATE"), TEXT("高级武器箱") },
	};
	for (const FBoxDef& D : Defs)
	{
		FVector Loc = CenterPos + D.Rel;
		Loc.Z += 30.f;
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AGreylineLootContainer* Box = GetWorld()->SpawnActor<AGreylineLootContainer>(AGreylineLootContainer::StaticClass(), Loc, FRotator::ZeroRotator, SP);
		if (Box)
		{
			Box->ConfigureLoot(D.Title, D.Table, 3);
			Boxes.Add(Box);
		}
	}
}

int32 AGreylineKeyRoomActor::FindMatchingCard(AGreylineCharacter* P, FGuid& OutUid, FBagGrid*& OutBag) const
{
	if (!P) return 0;
	FBagGrid* Bags[3] = { &P->MainBag, &P->RigBag, &P->SafeBag };
	for (FBagGrid* Bag : Bags)
	{
		for (FInventoryItem& It : Bag->Items)
		{
			const bool bKind = It.Kind.Equals(TEXT("Keycard"), ESearchCase::IgnoreCase);
			const bool bRef = It.RefId == CardRefId;
			const bool bItem = It.ItemId == CardItemId;
			if (bKind && (bRef || bItem) && It.Durability >= 1.f)
			{
				OutUid = It.Uid;
				OutBag = Bag;
				return FMath::Max(1, FMath::FloorToInt(It.Durability));
			}
		}
	}
	return 0;
}

FString AGreylineKeyRoomActor::GetPrompt(AGreylineCharacter* P) const
{
	if (bUnlocked) return TEXT("密钥室已开启");
	FGuid Uid;
	FBagGrid* Bag = nullptr;
	const int32 Uses = FindMatchingCard(P, Uid, Bag);
	if (Uses > 0)
	{
		return FString::Printf(TEXT("[F] 刷卡开启：%s（本卡剩余 %d 次）"), *DisplayName, Uses);
	}
	return FString::Printf(TEXT("缺少门禁卡（%s）"), *DisplayName);
}

void AGreylineKeyRoomActor::UnlockDoor()
{
	bUnlocked = true;
	if (DoorLeafComp)
	{
		DoorLeafComp->SetRelativeLocation(DoorOpenLoc);
		DoorLeafComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

bool AGreylineKeyRoomActor::TryInteract(AGreylineCharacter* P)
{
	if (bUnlocked) return true;
	FGuid Uid;
	FBagGrid* Bag = nullptr;
	if (FindMatchingCard(P, Uid, Bag) <= 0)
	{
		const FString Msg = FString::Printf(TEXT("缺少门禁卡：%s（商店可购买对应密钥卡）"), *DisplayName);
		P->QuickHintText = Msg;
		P->QuickHintTimer = 3.f;
		PushRaidAnnounce(GetWorld(), Msg, 5.f);
		return true;
	}
	FInventoryItem* Card = Bag ? Bag->FindByUid(Uid) : nullptr;
	if (!Card) return true;
	Card->Durability -= 1.f;
	if (Card->Durability <= 0.f) Bag->RemoveByUid(Uid);

	UnlockDoor();
	PushRaidAnnounce(GetWorld(), FString::Printf(TEXT("%s已解锁，高价值保险箱开放！"), *DisplayName), 7.f);
	return true;
}

int32 AGreylineKeyRoomActor::GetLootBoxesLeft() const
{
	int32 Left = 0;
	for (const AGreylineLootContainer* Box : Boxes)
	{
		if (Box && Box->Items.Num() > 0) ++Left;
	}
	return Left;
}

void AGreylineKeyRoomActor::CollectBoxes(TArray<AGreylineLootContainer*>& Out) const
{
	for (AGreylineLootContainer* Box : Boxes) if (Box) Out.Add(Box);
}

// ==================== 破译站 ====================

AGreylineCipherStationActor::AGreylineCipherStationActor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(RootComp);
	CoreLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("CoreLight"));
	CoreLight->SetupAttachment(RootComp);
}

void AGreylineCipherStationActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
}

void AGreylineCipherStationActor::Setup(const FVector& InPos)
{
	StationPos = InPos;
}

void AGreylineCipherStationActor::BeginPlay()
{
	Super::BeginPlay();
	FHitResult Hit;
	FVector Start(StationPos.X, StationPos.Y, 3000.f);
	FVector End(StationPos.X, StationPos.Y, -500.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CipherGround), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		StationPos.Z = Hit.Location.Z;
	}
	SetActorLocation(StationPos);
	BuildVisual();
}

void AGreylineCipherStationActor::BuildVisual()
{
	UStaticMesh* Cube = GL_CubeMesh();
	UStaticMesh* Cyl = GL_CylMesh();
	UMaterialInterface* BodyMat = GL_Mat(TEXT("/Game/Materials/M_GunMetal.M_GunMetal"));
	UMaterialInterface* GlowMat = GL_Mat(TEXT("/Game/Materials/M_SignRed.M_SignRed"));

	PillarComp = GL_AddMesh(this, RootComp, TEXT("Pillar"), Cube, BodyMat, FVector(0.f, 0.f, 90.f), FVector(0.5f, 0.5f, 1.8f), true);
	RingComp = GL_AddMesh(this, RootComp, TEXT("Ring"), Cyl, GlowMat, FVector(0.f, 0.f, 190.f), FVector(0.9f, 0.9f, 0.12f), false);
	CoreComp = GL_AddMesh(this, RootComp, TEXT("Core"), GL_SphereMesh(), GlowMat, FVector(0.f, 0.f, 120.f), FVector(0.35f, 0.35f, 0.35f), false);
	if (CoreComp) CoreComp->SetVisibility(false);

	// 科幻基座圆盘 + 三块外挑散热翼片 + 青色待机灯环（外观增强，碰撞核心不变）
	GL_AddMesh(this, RootComp, TEXT("BasePlinth"), Cyl, GL_Mat(TEXT("/Game/Materials/M_SteelDark.M_SteelDark")), FVector(0.f, 0.f, 6.f), FVector(1.5f, 1.5f, 0.12f), false);
	GL_AddMesh(this, RootComp, TEXT("BaseGlowRing"), Cyl, GreylineApex::Mat(TEXT("M_ApexCyanGlow")), FVector(0.f, 0.f, 12.5f), FVector(1.38f, 1.38f, 0.03f), false);
	for (int32 i = 0; i < 3; ++i)
	{
		const float Ang = i * 120.f * (3.14159265f / 180.f);
		if (UStaticMeshComponent* Fin = GL_AddMesh(this, RootComp, *FString::Printf(TEXT("Fin_%d"), i), Cube, BodyMat,
			FVector(FMath::Cos(Ang) * 48.f, FMath::Sin(Ang) * 48.f, 55.f), FVector(0.5f, 0.08f, 0.85f), false))
		{
			Fin->SetRelativeRotation(FRotator(0.f, i * 120.f, 0.f));
		}
	}

	CoreLight->SetRelativeLocation(FVector(0.f, 0.f, 140.f));
	CoreLight->SetLightColor(FLinearColor(1.f, 0.25f, 0.2f));
	CoreLight->SetIntensity(0.f);
	CoreLight->SetAttenuationRadius(500.f);
	CoreLight->CastShadows = false;
}

FString AGreylineCipherStationActor::GetPrompt(AGreylineCharacter* P) const
{
	if (bClaimed) return TEXT("加密匣已取走");
	if (bFinished) return TEXT("[F] 领取曼德尔加密核心");
	if (bStarted) return FString::Printf(TEXT("破译中：曼德尔加密匣 %.0f%%"), Progress01 * 100.f);
	return TEXT("[F] 开始破译曼德尔加密匣（需 25 秒，期间全图播报并引来附近敌人）");
}

void AGreylineCipherStationActor::StartCipher(AGreylineCharacter* P)
{
	bStarted = true;
	PushRaidAnnounce(GetWorld(), TEXT("警告：曼德尔加密破译已启动，全图位置暴露！"), 9.f);

	// 60m 内 AI 警觉并向本站位搜索
	if (UWorld* W = GetWorld())
	{
		for (TActorIterator<AGreylineEnemyAI> It(W); It; ++It)
		{
			AGreylineEnemyAI* E = *It;
			if (!E || E->IsDeadFlag()) continue;
			if (FVector::Dist(E->GetActorLocation(), StationPos) <= 6000.f)
			{
				E->AlertToLocation(StationPos);
			}
		}
	}
}

bool AGreylineCipherStationActor::TryInteract(AGreylineCharacter* P)
{
	if (bClaimed) return true;
	if (!bStarted)
	{
		StartCipher(P);
		return true;
	}
	if (!bFinished) return true;
	ClaimCore(P);
	return true;
}

void AGreylineCipherStationActor::Advance(float DeltaTime)
{
	if (!bStarted || bFinished || bClaimed) return;
	Progress01 = FMath::Clamp(Progress01 + DeltaTime / 25.f, 0.f, 1.f);
	if (Progress01 >= 1.f) FinishNow();
}

void AGreylineCipherStationActor::FinishNow()
{
	if (bFinished) return;
	bFinished = true;
	Progress01 = 1.f;
	if (CoreComp) CoreComp->SetVisibility(true);
	if (CoreLight) CoreLight->SetIntensity(5000.f);
	PushRaidAnnounce(GetWorld(), TEXT("曼德尔加密破译完成，核心已解锁！"), 9.f);
}

void AGreylineCipherStationActor::ClaimCore(AGreylineCharacter* P)
{
	if (!P) return;
	FInventoryItem Core;
	if (!GreylineData::MakeItemById(TEXT("L_CORE"), Core, 1))
	{
		// 数据尚未就绪时不卡交互
		bClaimed = true;
		return;
	}
	const int32 Added = P->AddItemToBags(Core, false);
	if (Added <= 0)
	{
		P->QuickHintText = TEXT("背包空间不足，请清理主背包后再取核心");
		P->QuickHintTimer = 3.f;
		PushRaidAnnounce(GetWorld(), P->QuickHintText, 5.f);
		return;
	}
	TArray<FInventoryItem> Secret = GreylineData::RollLootTable(TEXT("LT_SECRET_CRATE"));
	if (Secret.IsValidIndex(0)) P->AddItemToBags(Secret[0], false);
	bClaimed = true;
	if (CoreComp) CoreComp->SetVisibility(false);
	if (CoreLight) CoreLight->SetIntensity(0.f);
}

// ==================== 空投 ====================

AGreylineAirdropActor::AGreylineAirdropActor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(RootComp);
}

void AGreylineAirdropActor::Setup(const FVector& InGround, bool bInstant)
{
	GroundPos = InGround;
	FHitResult Hit;
	FVector Start(InGround.X, InGround.Y, 3000.f);
	FVector End(InGround.X, InGround.Y, -500.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AirdropGround), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		GroundPos.Z = Hit.Location.Z;
	}
	FallStart = GroundPos + FVector(0.f, 0.f, 6000.f);
	if (bInstant)
	{
		State = EState::Landed;
		SetActorLocation(GroundPos);
		OnLanded();
	}
	else
	{
		State = EState::Falling;
		SetActorLocation(FallStart);
	}
}

void AGreylineAirdropActor::BeginPlay()
{
	Super::BeginPlay();
	BuildVisual();
}

void AGreylineAirdropActor::BuildVisual()
{
	UStaticMesh* Cube = GL_CubeMesh();
	UStaticMesh* Cyl = GL_CylMesh();
	UMaterialInterface* BoxMat = GreylineApex::Mat(TEXT("M_ApexWhiteShell"));
	UMaterialInterface* StrapMat = GreylineApex::Mat(TEXT("M_ApexRedShell"));
	UMaterialInterface* DarkMat = GL_Mat(TEXT("/Game/Materials/M_SteelDark.M_SteelDark"));
	UMaterialInterface* ChuteMat = GL_Mat(TEXT("/Game/Materials/M_ContainerRed.M_ContainerRed"));
	UMaterialInterface* BeamMat = GL_Mat(TEXT("/Game/Materials/M_SignRed.M_SignRed"));

	CrateComp = GL_AddMesh(this, RootComp, TEXT("Crate"), Cube, BoxMat, FVector(0.f, 0.f, 40.f), FVector(1.1f, 0.8f, 0.7f), true);
	ChuteComp = GL_AddMesh(this, RootComp, TEXT("Chute"), Cyl, ChuteMat, FVector(0.f, 0.f, 130.f), FVector(1.4f, 1.4f, 0.18f), false);
	BeamComp = GL_AddMesh(this, RootComp, TEXT("Beam"), Cyl, BeamMat, FVector(0.f, 0.f, 200.f), FVector(0.5f, 0.5f, 3.8f), false);
	if (BeamComp) BeamComp->SetVisibility(false);

	// APEX 补给舱（Care Package）外观：白瓷舱体 + 红橙交叉束带 + 顶盖信标灯 + 底部四角着陆支腿（无碰撞）
	for (int32 sy = -1; sy <= 1; sy += 2)
	{
		GL_AddMesh(this, RootComp, *FString::Printf(TEXT("StrapY_%d"), sy), Cube, StrapMat, FVector(0.f, sy * 41.f, 40.f), FVector(0.16f, 0.02f, 0.72f), false);
		GL_AddMesh(this, RootComp, *FString::Printf(TEXT("StrapX_%d"), sy), Cube, StrapMat, FVector(sy * 56.f, 0.f, 40.f), FVector(0.02f, 0.16f, 0.72f), false);
		GL_AddMesh(this, RootComp, *FString::Printf(TEXT("LegF_%d"), sy), Cube, DarkMat, FVector(sy * 52.f, -32.f, 6.f), FVector(0.08f, 0.08f, 0.12f), false);
		GL_AddMesh(this, RootComp, *FString::Printf(TEXT("LegB_%d"), sy), Cube, DarkMat, FVector(sy * 52.f, 32.f, 6.f), FVector(0.08f, 0.08f, 0.12f), false);
	}
	GL_AddMesh(this, RootComp, TEXT("TopCap"), Cube, DarkMat, FVector(0.f, 0.f, 78.f), FVector(1.16f, 0.86f, 0.08f), false);
	GL_AddMesh(this, RootComp, TEXT("BeaconLamp"), Cyl, GreylineApex::Mat(TEXT("M_ApexOrangeGlow")), FVector(0.f, 0.f, 90.f), FVector(0.28f, 0.28f, 0.18f), false);
	GL_AddMesh(this, RootComp, TEXT("SideGlow"), Cube, GreylineApex::Mat(TEXT("M_ApexOrangeGlow")), FVector(0.f, -41.5f, 66.f), FVector(0.62f, 0.01f, 0.035f), false);
}

void AGreylineAirdropActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (State != EState::Falling) return;
	FallElapsed += DeltaTime;
	const float T = FMath::Clamp(FallElapsed / FallDuration, 0.f, 1.f);
	SetActorLocation(FMath::Lerp(FallStart, GroundPos, T));
	if (T >= 1.f) OnLanded();
}

void AGreylineAirdropActor::OnLanded()
{
	State = EState::Landed;
	if (BeamComp) BeamComp->SetVisibility(true);
	if (ChuteComp) ChuteComp->SetVisibility(false); // 落地后降落伞脱离，不再悬空一个圆盘
	// 红色信号烟
	if (UWorld* W = GetWorld())
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Smoke = W->SpawnActor<AGreylineSmokeVolume>(AGreylineSmokeVolume::StaticClass(), GroundPos, FRotator::ZeroRotator, SP);
		if (Smoke) Smoke->InitSmoke(60.f, 320.f);
	}
	PushRaidAnnounce(GetWorld(), TEXT("空投运输机抵达：红色信号烟已标记在地图，先到先得！"), 9.f);
}

FString AGreylineAirdropActor::GetPrompt(AGreylineCharacter* P) const
{
	if (State == EState::Opened) return TEXT("");
	if (State == EState::Falling) return TEXT("空投正在降落中…");
	return TEXT("[F] 开启空投补给箱");
}

bool AGreylineAirdropActor::TryInteract(AGreylineCharacter* P)
{
	if (State != EState::Landed || !P) return true;
	OpenCrate(P);
	return true;
}

FVector AGreylineAirdropActor::GetBoxPos() const
{
	return LootBox.IsValid() ? LootBox->GetActorLocation() : GroundPos;
}

void AGreylineAirdropActor::OpenCrate(AGreylineCharacter* P)
{
	State = EState::Opened;
	bOpened = true;

	FVector Loc = GroundPos;
	Loc.Z += 30.f;
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGreylineLootContainer* Box = GetWorld()->SpawnActor<AGreylineLootContainer>(AGreylineLootContainer::StaticClass(), Loc, FRotator::ZeroRotator, SP);
	if (!Box) return;
	Box->ConfigureLoot(TEXT("空投补给箱"), TEXT("LT_AIRDROP"), 3);

	// 保底 1 件大红（LT_RED_ONLY；表缺失时从物品目录按 Red 稀有度兜底抽一件）
	TArray<FInventoryItem> Reds = GreylineData::RollLootTable(TEXT("LT_RED_ONLY"));
	if (Reds.Num() == 0)
	{
		for (const FGreylineItemRow& R : GreylineData::GetItems())
		{
			if (R.rarity == TEXT("Red"))
			{
				FInventoryItem It;
				if (GreylineData::MakeItemById(R.item_id, It, 1)) { Reds.Add(It); }
				break;
			}
		}
	}
	if (Reds.IsValidIndex(0))
	{
		TArray<FInventoryItem> Combined = Box->Items;
		Combined.Append(Reds);
		Box->AddDeathLootItems(Combined, false);
	}
	LootBox = Box;
	if (CrateComp) CrateComp->SetVisibility(false);
	if (ChuteComp) ChuteComp->SetVisibility(false);
	if (BeamComp) BeamComp->SetVisibility(false);
	P->OpenLootUIFor(Box);
}

// ==================== Director ====================

AGreylineDirectorActor::AGreylineDirectorActor()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AGreylineDirectorActor::BeginPlay()
{
	Super::BeginPlay();
	const FString MapName = GetWorld()->GetMapName();
	if (MapName.Contains(TEXT("Range"))) return;
	BuildFacilities();
}

void AGreylineDirectorActor::InitForRaid(float InLootLuckMult, int32 InExtraSquads, float InAiHpMult, float InAiDmgMult, float InAiAccMult)
{
	bInitialized = true;
	LootLuckMult = InLootLuckMult;
	ExtraSquads = InExtraSquads;
	AiHpMult = InAiHpMult;
	AiDmgMult = InAiDmgMult;
	AiAccMult = InAiAccMult;
	AirdropTimer = 75.f;
	SpawnSquads();
}

FVector AGreylineDirectorActor::TraceGround(const FVector& Probe) const
{
	FHitResult Hit;
	FVector Start(Probe.X, Probe.Y, 3000.f);
	FVector End(Probe.X, Probe.Y, -500.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(DirectorGround), true);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		return FVector(Probe.X, Probe.Y, Hit.Location.Z);
	}
	return FVector(Probe.X, Probe.Y, 0.f);
}

void AGreylineDirectorActor::BuildFacilities()
{
	if (bFacilitiesBuilt) return;
	bFacilitiesBuilt = true;

	// 三座密钥房
	struct FRoomDef { FString Id; FString Display; FString CardRef; FString CardItem; FVector Center; };
	FRoomDef Rooms[3] = {
		{ TEXT("KR_ADMIN"), TEXT("行政密钥室"), TEXT("KR_ADMIN"), TEXT("KC_ADMIN"), FVector(13200.f, 8800.f, 0.f) },
		{ TEXT("KR_SUB"), TEXT("变电密钥室"), TEXT("KR_SUB"), TEXT("KC_SUB"), FVector(-14000.f, -6000.f, 0.f) },
		{ TEXT("KR_QUAY"), TEXT("码头密钥室"), TEXT("KR_QUAY"), TEXT("KC_QUAY"), FVector(13500.f, 11200.f, 0.f) },
	};
	for (const FRoomDef& R : Rooms)
	{
		AGreylineKeyRoomActor* Room = Cast<AGreylineKeyRoomActor>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineKeyRoomActor::StaticClass(), FTransform(R.Center), ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
		if (Room)
		{
			Room->Setup(R.Id, R.Display, R.Center, R.CardRef, R.CardItem);
			UGameplayStatics::FinishSpawningActor(Room, FTransform(R.Center));
			KeyRooms.Add(Room);
		}
	}

	// 两座破译站
	FVector CipherDefs[2] = { FVector(-6800.f, 6800.f, 0.f), FVector(7800.f, -9600.f, 0.f) };
	for (const FVector& C : CipherDefs)
	{
		AGreylineCipherStationActor* Cipher = Cast<AGreylineCipherStationActor>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineCipherStationActor::StaticClass(), FTransform(C), ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
		if (Cipher)
		{
			Cipher->Setup(C);
			UGameplayStatics::FinishSpawningActor(Cipher, FTransform(C));
			Ciphers.Add(Cipher);
		}
	}

	// 付费撤离 / 丢包撤离（SpawnActorDeferred 先设 ExtractId 再 FinishSpawningActor，保证 BeginPlay 读到 CSV 配置）
	auto SpawnExtract = [&](const FString& ExtractId, const FVector& Probe) -> AGreylineExtractionPoint*
	{
		AGreylineExtractionPoint* EP = Cast<AGreylineExtractionPoint>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineExtractionPoint::StaticClass(), FTransform::Identity, ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
		if (!EP) return nullptr;
		EP->ExtractId = ExtractId;
		UGameplayStatics::FinishSpawningActor(EP, FTransform(TraceGround(Probe)));
		EP->ConfigureFromCsv();
		return EP;
	};
	PaidExtract = SpawnExtract(TEXT("E_PAID"), FVector(-12000.f, 14500.f, 2.f));
	DropExtract = SpawnExtract(TEXT("E_DROP"), FVector(11800.f, 14200.f, 2.f));
}

void AGreylineDirectorActor::SpawnSquads()
{
	if (bSquadsSpawned) return;
	bSquadsSpawned = true;
	if (ExtraSquads <= 0 || !GetWorld()) return;

	AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
	const FVector PlayerLoc = P ? P->GetActorLocation() : FVector::ZeroVector;

	FVector Presets[4] = {
		FVector(12000.f, 13000.f, 0.f),
		FVector(-12000.f, 13000.f, 0.f),
		FVector(12000.f, -13000.f, 0.f),
		FVector(-12000.f, -13000.f, 0.f),
	};

	auto SpawnOne = [&](int32 Archetype, const FVector& Loc)
	{
		AGreylineEnemyAI* E = Cast<AGreylineEnemyAI>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineEnemyAI::StaticClass(), FTransform(Loc), ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
		if (!E) return;
		E->Archetype = Archetype;
		UGameplayStatics::FinishSpawningActor(E, FTransform(Loc));
		E->ApplyDifficultyScale(AiHpMult, AiDmgMult, AiAccMult);
	};

	for (int32 s = 0; s < ExtraSquads; ++s)
	{
		FVector Base = Presets[s % 4] + FVector(FMath::FRandRange(-1500.f, 1500.f), FMath::FRandRange(-1500.f, 1500.f), 0.f);
		if (P && FVector::Dist2D(Base, PlayerLoc) < 8000.f)
		{
			Base = FVector(-Base.X, -Base.Y, 0.f);
		}
		Base = TraceGround(Base);
		SpawnOne(1, Base);
		SpawnOne(3, Base + FVector(250.f, 120.f, 0.f));
		SpawnOne(3, Base + FVector(-250.f, -120.f, 0.f));
	}
}

AGreylineKeyRoomActor* AGreylineDirectorActor::FindKeyRoom(const FString& DoorId) const
{
	for (AGreylineKeyRoomActor* R : KeyRooms)
	{
		if (R && R->KeyRoomId == DoorId) return R;
	}
	return nullptr;
}

AGreylineCipherStationActor* AGreylineDirectorActor::FindCipherToFinish() const
{
	for (AGreylineCipherStationActor* C : Ciphers)
	{
		if (C && !C->bFinished) return C;
	}
	return nullptr;
}

void AGreylineDirectorActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const FString MapName = GetWorld()->GetMapName();
	if (MapName.Contains(TEXT("Range"))) return;

	for (AGreylineCipherStationActor* C : Ciphers)
	{
		if (C) C->Advance(DeltaTime);
	}

	if (!bInitialized) return;
	AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this));
	if (GM && !GM->bRaidStarted) return;

	if (!bAirdropActive)
	{
		AirdropTimer -= DeltaTime;
		if (AirdropTimer <= 0.f)
		{
			// 候选空投点，取一个当前没有未开启空投的位置
			FVector Candidates[3] = {
				FVector(-2500.f, -1500.f, 0.f),
				FVector(6200.f, -7800.f, 0.f),
				FVector(-6800.f, -6200.f, 0.f),
			};
			FVector Ground = TraceGround(Candidates[FMath::RandRange(0, 2)]);
			AGreylineAirdropActor* Drop = Cast<AGreylineAirdropActor>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineAirdropActor::StaticClass(), FTransform(Ground), ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
			if (Drop)
			{
				Drop->Setup(Ground, false);
				UGameplayStatics::FinishSpawningActor(Drop, FTransform(Ground));
				Airdrops.Add(Drop);
				bAirdropActive = true;
			}
		}
	}
	else
	{
		bool bAnyActive = false;
		for (AGreylineAirdropActor* A : Airdrops)
		{
			if (A && !A->bOpened) { bAnyActive = true; break; }
		}
		if (!bAnyActive)
		{
			bAirdropActive = false;
			AirdropTimer = 150.f;
		}
	}
}

FString AGreylineDirectorActor::GetActivitySummaryJson()
{
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();

	// 钥匙房
	TArray<TSharedPtr<FJsonValue>> RoomArr;
	for (const AGreylineKeyRoomActor* R : KeyRooms)
	{
		if (!R) continue;
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("id"), R->KeyRoomId);
		O->SetStringField(TEXT("display"), R->DisplayName);
		O->SetBoolField(TEXT("unlocked"), R->bUnlocked);
		O->SetNumberField(TEXT("door_x"), R->DoorInteractPos.X);
		O->SetNumberField(TEXT("door_y"), R->DoorInteractPos.Y);
		O->SetNumberField(TEXT("door_z"), R->DoorInteractPos.Z);
		O->SetNumberField(TEXT("inside_x"), R->InsidePos.X);
		O->SetNumberField(TEXT("inside_y"), R->InsidePos.Y);
		O->SetNumberField(TEXT("inside_z"), R->InsidePos.Z);
		O->SetNumberField(TEXT("loot_boxes_left"), R->GetLootBoxesLeft());
		RoomArr.Add(MakeShared<FJsonValueObject>(O));
	}
	Root->SetArrayField(TEXT("keyrooms"), RoomArr);

	// 破译站
	TArray<TSharedPtr<FJsonValue>> CipherArr;
	for (const AGreylineCipherStationActor* C : Ciphers)
	{
		if (!C) continue;
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetNumberField(TEXT("pos_x"), C->StationPos.X);
		O->SetNumberField(TEXT("pos_y"), C->StationPos.Y);
		O->SetNumberField(TEXT("pos_z"), C->StationPos.Z);
		O->SetBoolField(TEXT("started"), C->bStarted);
		O->SetNumberField(TEXT("progress01"), C->Progress01);
		O->SetBoolField(TEXT("finished"), C->bFinished);
		O->SetBoolField(TEXT("claimed"), C->bClaimed);
		CipherArr.Add(MakeShared<FJsonValueObject>(O));
	}
	Root->SetArrayField(TEXT("ciphers"), CipherArr);

	// 空投
	AGreylineAirdropActor* ActiveDrop = nullptr;
	for (AGreylineAirdropActor* A : Airdrops)
	{
		if (A && !A->bOpened) { ActiveDrop = A; break; }
	}
	TSharedRef<FJsonObject> Air = MakeShared<FJsonObject>();
	if (ActiveDrop)
	{
		Air->SetBoolField(TEXT("active"), true);
		Air->SetBoolField(TEXT("landed"), ActiveDrop->State == AGreylineAirdropActor::EState::Landed);
		Air->SetBoolField(TEXT("opened"), false);
		Air->SetNumberField(TEXT("x"), ActiveDrop->GroundPos.X);
		Air->SetNumberField(TEXT("y"), ActiveDrop->GroundPos.Y);
		Air->SetNumberField(TEXT("z"), ActiveDrop->GroundPos.Z);
		Air->SetNumberField(TEXT("next_in_s"), FMath::Max(0.f, AirdropTimer));
		FVector BoxPos = ActiveDrop->GetBoxPos();
		Air->SetNumberField(TEXT("box_x"), BoxPos.X);
		Air->SetNumberField(TEXT("box_y"), BoxPos.Y);
		Air->SetNumberField(TEXT("box_z"), BoxPos.Z);
	}
	else
	{
		Air->SetBoolField(TEXT("active"), false);
		Air->SetBoolField(TEXT("landed"), false);
		Air->SetBoolField(TEXT("opened"), true);
		Air->SetNumberField(TEXT("next_in_s"), FMath::Max(0.f, AirdropTimer));
	}
	Root->SetObjectField(TEXT("airdrop"), Air);

	Root->SetBoolField(TEXT("extra_squads_spawned"), bSquadsSpawned);

	if (PaidExtract)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		FVector L = PaidExtract->GetActorLocation();
		O->SetNumberField(TEXT("x"), L.X); O->SetNumberField(TEXT("y"), L.Y); O->SetNumberField(TEXT("z"), L.Z);
		Root->SetObjectField(TEXT("paid_extract"), O);
	}
	if (DropExtract)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		FVector L = DropExtract->GetActorLocation();
		O->SetNumberField(TEXT("x"), L.X); O->SetNumberField(TEXT("y"), L.Y); O->SetNumberField(TEXT("z"), L.Z);
		Root->SetObjectField(TEXT("drop_extract"), O);
	}

	FString Out;
	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(Root, Writer);
	return Out;
}

bool AGreylineDirectorActor::DebugUnlockKeyRoomForTest(const FString& DoorId)
{
	AGreylineKeyRoomActor* R = FindKeyRoom(DoorId);
	if (!R) return false;
	R->UnlockDoor();
	return true;
}

bool AGreylineDirectorActor::DebugSpawnAirdropNow()
{
	if (!GetWorld()) return false;
	FVector Ground = TraceGround(FVector(-2500.f, -1500.f, 0.f));
	AGreylineAirdropActor* Drop = Cast<AGreylineAirdropActor>(UGameplayStatics::BeginDeferredActorSpawnFromClass(GetWorld(), AGreylineAirdropActor::StaticClass(), FTransform(Ground), ESpawnActorCollisionHandlingMethod::AlwaysSpawn));
	if (!Drop) return false;
	Drop->Setup(Ground, true);
	UGameplayStatics::FinishSpawningActor(Drop, FTransform(Ground));
	Airdrops.Add(Drop);
	bAirdropActive = true;
	return true;
}

bool AGreylineDirectorActor::DebugFinishCipherNow()
{
	AGreylineCipherStationActor* C = FindCipherToFinish();
	if (!C) return false;
	C->FinishNow();
	return true;
}

// ==================== namespace 交互入口 ====================

static AGreylineDirectorActor* FindDirector(UWorld* World)
{
	if (!World) return nullptr;
	for (TActorIterator<AGreylineDirectorActor> It(World); It; ++It) return *It;
	return nullptr;
}

namespace GreylineActivities
{
	FString GetNearestInteractPrompt(UWorld* World, AGreylineCharacter* P, float MaxDistCm)
	{
		AGreylineDirectorActor* D = FindDirector(World);
		if (!D || !P || P->IsDead() || P->bInLobbyPreRaid) return TEXT("");

		FString Best;
		float BestDist = MaxDistCm;

		auto Consider = [&](const FVector& Pos, const FString& Prompt)
		{
			if (Prompt.IsEmpty()) return;
			const float d = FVector::Dist(P->GetActorLocation(), Pos);
			if (d <= BestDist) { BestDist = d; Best = Prompt; }
		};

		for (const AGreylineKeyRoomActor* R : D->GetKeyRooms())
		{
			if (R) Consider(R->GetInteractPos(), R->GetPrompt(P));
		}
		for (const AGreylineCipherStationActor* C : D->GetCiphers())
		{
			if (C) Consider(C->GetActorLocation(), C->GetPrompt(P));
		}
		for (const AGreylineAirdropActor* A : D->GetAirdrops())
		{
			if (A) Consider(A->GetActorLocation(), A->GetPrompt(P));
		}
		return Best;
	}

	bool TryInteractNearest(UWorld* World, AGreylineCharacter* P, float MaxDistCm)
	{
		AGreylineDirectorActor* D = FindDirector(World);
		if (!D || !P || P->IsDead() || P->bInLobbyPreRaid) return false;

		AActor* BestActor = nullptr;
		enum class ETarget { None, Room, Cipher, Airdrop } Target = ETarget::None;
		float BestDist = MaxDistCm;

		auto Consider = [&](AActor* A, const FVector& Pos, ETarget Kind)
		{
			if (!A) return;
			const float d = FVector::Dist(P->GetActorLocation(), Pos);
			if (d <= BestDist) { BestDist = d; BestActor = A; Target = Kind; }
		};

		for (AGreylineKeyRoomActor* R : D->GetKeyRooms())
		{
			if (R) Consider(R, R->GetInteractPos(), ETarget::Room);
		}
		for (AGreylineCipherStationActor* C : D->GetCiphers())
		{
			if (C) Consider(C, C->GetActorLocation(), ETarget::Cipher);
		}
		for (AGreylineAirdropActor* A : D->GetAirdrops())
		{
			if (A) Consider(A, A->GetActorLocation(), ETarget::Airdrop);
		}

		if (!BestActor) return false;
		switch (Target)
		{
		case ETarget::Room: return Cast<AGreylineKeyRoomActor>(BestActor)->TryInteract(P);
		case ETarget::Cipher: return Cast<AGreylineCipherStationActor>(BestActor)->TryInteract(P);
		case ETarget::Airdrop: return Cast<AGreylineAirdropActor>(BestActor)->TryInteract(P);
		default: return false;
		}
	}

	void GetMapMarkers(UWorld* World, TArray<FGreylineMapMarker>& Out)
	{
		AGreylineDirectorActor* D = FindDirector(World);
		if (!D) return;

		for (const AGreylineKeyRoomActor* R : D->GetKeyRooms())
		{
			if (!R) continue;
			FString Label = TEXT("密钥房");
			if (R->KeyRoomId == TEXT("KR_ADMIN")) Label = TEXT("蓝卡房");
			else if (R->KeyRoomId == TEXT("KR_SUB")) Label = TEXT("紫卡房");
			else if (R->KeyRoomId == TEXT("KR_QUAY")) Label = TEXT("金卡房");
			Out.Add({ R->GetInteractPos(), TEXT("KeyRoom"), Label, !R->bUnlocked });
		}
		for (const AGreylineCipherStationActor* C : D->GetCiphers())
		{
			if (!C) continue;
			Out.Add({ C->GetActorLocation(), TEXT("Cipher"), TEXT("加密匣"), !C->bClaimed });
		}
		for (const AGreylineAirdropActor* A : D->GetAirdrops())
		{
			if (!A) continue;
			Out.Add({ A->GetActorLocation(), TEXT("Airdrop"), TEXT("空投"), !A->bOpened });
		}
		if (AGreylineExtractionPoint* EP = D->GetPaidExtract())
		{
			Out.Add({ EP->GetActorLocation(), TEXT("PaidExtract"), TEXT("付费撤离"), true });
		}
		if (AGreylineExtractionPoint* EP = D->GetDropExtract())
		{
			Out.Add({ EP->GetActorLocation(), TEXT("DropExtract"), TEXT("丢包撤离"), true });
		}
	}
}
