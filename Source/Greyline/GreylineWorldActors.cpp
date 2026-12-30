#include "GreylineWorldActors.h"
#include "GreylineCharacter.h"
#include "GreylineEnemyAI.h"
#include "GreylineGameLibrary.h"
#include "GreylineGameMode.h"
#include "GreylineProfileSubsystem.h"
#include "GreylineApexVisual.h"

#include "Engine/GameInstance.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "DrawDebugHelpers.h"
#include "Sound/SoundBase.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Net/UnrealNetwork.h"
#include "GreylineModeRules.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

static UStaticMesh* GetCubeMeshGL()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
}
static UStaticMesh* GetSphereMeshGL()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
}
static UStaticMesh* GetCylMeshGL()
{
	return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
}
static UMaterialInterface* GetMatGL(const TCHAR* Path)
{
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Path);
	if (!M) M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	return M;
}
static void MakeWorldMesh(UStaticMeshComponent* C, UStaticMesh* M, UMaterialInterface* Mat)
{
	if (!C) return;
	if (M) C->SetStaticMesh(M);
	if (Mat) C->SetMaterial(0, Mat);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

// ==================== 物资箱 ====================

AGreylineLootContainer::AGreylineLootContainer()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetReplicateMovement(false);
	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(RootComp);

	BodyComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	BodyComp->SetupAttachment(RootComp);
	BodyComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	BodyComp->SetCollisionObjectType(ECC_WorldDynamic);
	BodyComp->SetCollisionResponseToAllChannels(ECR_Block);
	BodyComp->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	LidComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));
	LidComp->SetupAttachment(BodyComp);

	AccentComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Accent"));
	AccentComp->SetupAttachment(BodyComp);

	BuildVisual();
}

void AGreylineLootContainer::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority() && !bItemsPopulated) PopulateLoot(); // 物资只在服务端生成并复制
	BuildExtraCrateParts();
}

void AGreylineLootContainer::BuildVisual()
{
	UStaticMesh* Cube = GetCubeMeshGL();
	UMaterialInterface* BodyMat = GetMatGL(TEXT("/Game/Materials/M_CrateTool.M_CrateTool"));
	UMaterialInterface* AccentMat = GetMatGL(TEXT("/Game/Materials/M_RangeAccent.M_RangeAccent"));

	if (LootTableId == TEXT("LT_WEAPON_CASE")) { BodyMat = GetMatGL(TEXT("/Game/Materials/M_CrateWeapon.M_CrateWeapon")); }
	else if (LootTableId == TEXT("LT_MEDBOX")) { BodyMat = GetMatGL(TEXT("/Game/Materials/M_CrateMed.M_CrateMed")); }
	else if (LootTableId == TEXT("LT_FILECAB")) { BodyMat = GetMatGL(TEXT("/Game/Materials/M_CrateFile.M_CrateFile")); }
	else if (LootTableId == TEXT("LT_SAFE")) { BodyMat = GetMatGL(TEXT("/Game/Materials/M_CrateSafe.M_CrateSafe")); }
	else if (LootTableId == TEXT("LT_SHELF")) { BodyMat = GetMatGL(TEXT("/Game/Materials/M_Polymer.M_Polymer")); }

	MakeWorldMesh(BodyComp, Cube, BodyMat);
	MakeWorldMesh(LidComp, GreylineApex::MeshProc(TEXT("SM_ChamferCube"), Cube), bIsCorpseBox ? GetMatGL(TEXT("/Game/Materials/M_ApexDeathbox.M_ApexDeathbox")) : BodyMat);
	UMaterialInterface* LatchGlow = GetMatGL(TEXT("/Game/Materials/M_GunMetal.M_GunMetal"));
	MakeWorldMesh(AccentComp, GreylineApex::MeshProc(TEXT("SM_ChamferCube"), Cube), LatchGlow);

	// 为避免 Body 缩放污染子组件，Lid 和 Accent 改为挂 RootComp
	FVector BodyScale = FVector(0.76f, 0.52f, 0.52f);
	if (LootTableId == TEXT("LT_FILECAB")) BodyScale = FVector(0.58f, 0.58f, 1.25f);
	else if (LootTableId == TEXT("LT_SAFE")) BodyScale = FVector(0.56f, 0.56f, 0.62f);
	else if (LootTableId == TEXT("LT_WEAPON_CASE")) BodyScale = FVector(1.12f, 0.44f, 0.38f);
	if (bIsCorpseBox)
	{
		BodyScale = FVector(0.78f, 0.52f, 0.26f);
		MakeWorldMesh(BodyComp, Cube, GetMatGL(TEXT("/Game/Materials/M_ApexDeathbox.M_ApexDeathbox")));
	}

	BodyComp->SetRelativeLocation(FVector(0.f, 0.f, BodyScale.Z * 50.f));
	BodyComp->SetRelativeScale3D(BodyScale);

	if (LidComp->GetAttachParent() != RootComp) LidComp->SetupAttachment(RootComp);
	if (AccentComp->GetAttachParent() != RootComp) AccentComp->SetupAttachment(RootComp);
	LidComp->SetRelativeLocation(FVector(0.f, 0.f, BodyScale.Z * 100.f + 1.5f));
	LidComp->SetRelativeScale3D(FVector(BodyScale.X * 1.03f, BodyScale.Y * 1.03f, 0.032f));
	// 顶面发光锁扣状态灯条（未搜刮发亮，搜刮后变暗）
	AccentComp->SetRelativeLocation(FVector(BodyScale.X * 50.f + 0.8f, 0.f, BodyScale.Z * 50.f));
	AccentComp->SetRelativeScale3D(FVector(0.018f, BodyScale.Y * 0.42f, 0.06f));

	BodyComp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BodyComp->SetCollisionObjectType(ECC_WorldDynamic);
	BodyComp->SetCollisionResponseToAllChannels(ECR_Block);
	BuildExtraCrateParts();
}

void AGreylineLootContainer::BuildExtraCrateParts()
{
	for (UStaticMeshComponent* P : ExtraCrateParts) if (P) P->DestroyComponent();
	ExtraCrateParts.Reset();
	// 构造 CDO / 构造函数阶段（HasActorBegunPlay=false）不创建动态额外部件，只在 BeginPlay 及之后重建
	if (!GetWorld() || IsTemplate() || !RootComp || !HasActorBegunPlay()) return;

	UStaticMesh* Cube = GreylineApex::MeshProc(TEXT("SM_ChamferCube"));
	UStaticMesh* Cyl = GreylineApex::MeshCyl();
	UMaterialInterface* DarkSteel = GreylineApex::Mat(TEXT("M_SteelDark"));
	UMaterialInterface* WhiteShell = GreylineApex::Mat(TEXT("M_ApexWhiteShell"));
	UMaterialInterface* GoldMat = GreylineApex::Mat(TEXT("M_ApexGoldMetal"));
	UMaterialInterface* GlowCyan = GreylineApex::Mat(TEXT("M_GunMetal"));
	UMaterialInterface* GlowOrange = GreylineApex::Mat(TEXT("M_ApexGoldMetal"));

	float BodyScaleX = 0.76f, BodyScaleY = 0.52f, BodyScaleZ = 0.52f;
	if (LootTableId == TEXT("LT_FILECAB")) { BodyScaleX = 0.58f; BodyScaleY = 0.58f; BodyScaleZ = 1.25f; }
	else if (LootTableId == TEXT("LT_SAFE")) { BodyScaleX = 0.56f; BodyScaleY = 0.56f; BodyScaleZ = 0.62f; }
	else if (LootTableId == TEXT("LT_WEAPON_CASE")) { BodyScaleX = 1.12f; BodyScaleY = 0.44f; BodyScaleZ = 0.38f; }
	if (bIsCorpseBox) { BodyScaleX = 0.78f; BodyScaleY = 0.52f; BodyScaleZ = 0.26f; }
	const float HX = BodyScaleX * 50.f, HY = BodyScaleY * 50.f, H = BodyScaleZ * 100.f;
	UMaterialInterface* StripeMat = (bIsCorpseBox || LootTier >= 3) ? GlowOrange : GlowCyan;

	auto AddP = [&](UStaticMesh* M, UMaterialInterface* Mat, FVector Loc, FVector Scl, FRotator Rot = FRotator::ZeroRotator)
	{
		UStaticMeshComponent* C = GreylineApex::Part(this, RootComp, M, Mat, Loc, Scl, Rot, false, false);
		if (C) ExtraCrateParts.Add(C);
	};

	// 底部深钢护脚框与四角防撞立柱（把光板方块变成有框架结构的科幻硬箱）
	AddP(Cube, DarkSteel, FVector(0.f, 0.f, 2.5f), FVector(BodyScaleX + 0.03f, BodyScaleY + 0.03f, 0.05f));
	for (int32 sx = -1; sx <= 1; sx += 2)
	{
		for (int32 sy = -1; sy <= 1; sy += 2)
		{
			AddP(Cube, DarkSteel, FVector(sx * (HX - 1.2f), sy * (HY - 1.2f), H * 0.5f), FVector(0.055f, 0.055f, BodyScaleZ * 0.98f));
		}
	}
	// 侧面水平装饰色带与顶部白色/金属盖板边条
	AddP(Cube, bIsCorpseBox ? WhiteShell : DarkSteel, FVector(0.f, -(HY + 0.4f), H * 0.72f), FVector(BodyScaleX * 0.9f, 0.008f, 0.035f));
	AddP(Cube, bIsCorpseBox ? WhiteShell : DarkSteel, FVector(0.f, (HY + 0.4f), H * 0.72f), FVector(BodyScaleX * 0.9f, 0.008f, 0.035f));
	AddP(Cube, StripeMat, FVector(0.f, -(HY + 0.5f), H * 0.82f), FVector(BodyScaleX * 0.55f, 0.006f, 0.01f));

	if (bIsCorpseBox)
	{
		// APEX 标志性死亡盒（Deathbox）：橙红箱体 + 顶盖发光条 + 提手框
		AddP(Cube, GlowOrange, FVector(0.f, 0.f, H + 5.5f), FVector(BodyScaleX * 0.62f, 0.04f, 0.012f));
		AddP(Cube, WhiteShell, FVector(0.f, 0.f, H + 5.2f), FVector(0.06f, BodyScaleY * 0.92f, 0.012f));
	}
	else if (LootTableId == TEXT("LT_MEDBOX"))
	{
		// 医疗箱发光十字（顶面两条正交灯条）
		AddP(Cube, GlowCyan, FVector(0.f, 0.f, H + 3.6f), FVector(0.30f, 0.07f, 0.01f));
		AddP(Cube, GlowCyan, FVector(0.f, 0.f, H + 3.6f), FVector(0.07f, 0.30f, 0.01f));
	}
	else if (LootTableId == TEXT("LT_SAFE"))
	{
		// 保险箱正面圆形金库转盘锁 + 金色外圈
		AddP(Cyl, DarkSteel, FVector(HX + 2.2f, 0.f, H * 0.52f), FVector(0.28f, 0.28f, 0.035f), FRotator(90, 0, 0));
		AddP(Cyl, GoldMat, FVector(HX + 4.2f, 0.f, H * 0.52f), FVector(0.20f, 0.20f, 0.025f), FRotator(90, 0, 0));
		AddP(Cyl, DarkSteel, FVector(HX + 5.8f, 0.f, H * 0.52f), FVector(0.06f, 0.06f, 0.03f), FRotator(90, 0, 0));
	}
	else if (LootTableId == TEXT("LT_WEAPON_CASE") || LootTableId == TEXT("LT_KEYROOM_CRATE"))
	{
		// 武器箱顶面提手与两道束带
		AddP(Cube, DarkSteel, FVector(-HX * 0.45f, 0.f, H + 4.2f), FVector(0.05f, BodyScaleY * 0.96f, 0.018f));
		AddP(Cube, DarkSteel, FVector(HX * 0.45f, 0.f, H + 4.2f), FVector(0.05f, BodyScaleY * 0.96f, 0.018f));
	}
}

void AGreylineLootContainer::ConfigureLoot(const FString& Title, const FString& TableId, int32 Tier)
{
	if (!HasAuthority()) return;
	ContainerTitle = Title;
	LootTableId = TableId;
	LootTier = FMath::Clamp(Tier, 1, 3);
	bItemsPopulated = false;
	Items.Reset();
	BuildVisual();
	PopulateLoot();
}

void AGreylineLootContainer::MergeStackableItems()
{
	// 把掉落表抽出的弹药/绷带自动合并成整堆，避免列表过碎
	for (int32 i = Items.Num() - 1; i >= 0; --i)
	{
		for (int32 j = 0; j < i; ++j)
		{
			if (Items[i].ItemId == Items[j].ItemId && Items[j].MaxStack > 1 && Items[j].Stack < Items[j].MaxStack)
			{
				int32 Move = FMath::Min(Items[i].Stack, Items[j].MaxStack - Items[j].Stack);
				Items[j].Stack += Move;
				Items[i].Stack -= Move;
			}
		}
	}
	for (int32 i = Items.Num() - 1; i >= 0; --i)
	{
		if (Items[i].Stack <= 0) Items.RemoveAtSwap(i);
	}
}

void AGreylineLootContainer::PopulateLoot()
{
	if (!HasAuthority()) return;
	Items.Reset();
	TArray<FInventoryItem> Rolled = GreylineData::RollLootTable(LootTableId);
	Items.Append(Rolled);
	// 高级区物资箱额外补高穿弹药或医疗包提高收益密度
	if (LootTier >= 3 && LootTableId != TEXT("LT_SAFE"))
	{
		FInventoryItem Extra;
		if (GreylineData::MakeItemById(TEXT("I_MED_FIRSTAID"), Extra)) Items.Add(Extra);
	}
	MergeStackableItems();
	bItemsPopulated = true;
}

int32 AGreylineLootContainer::TakeItemToPlayer(AGreylineCharacter* Player, int32 Index)
{
	// 拾取只在服务端转移：校验距离/存活/格内有物，转移后立即扣减，防重复拾取
	if (!HasAuthority() || !Player || !Items.IsValidIndex(Index)) return 0;
	const float Dist = FVector::Dist(Player->GetActorLocation(), GetActorLocation());
	if (!GreylineModeRules::CanTakeLoot(Player->IsDead(), Dist, 600.f, Items[Index].Stack)) return 0;
	FInventoryItem Copy = Items[Index];
	Copy.Uid = FGuid::NewGuid();
	int32 Added = Player->AddItemToBags(Copy, true);
	if (Added <= 0) return 0;
	Items[Index].Stack -= Added;
	if (Items[Index].Stack <= 0) Items.RemoveAt(Index);
	bSearched = true;
	return Added;
}

int32 AGreylineLootContainer::TakeAllToPlayer(AGreylineCharacter* Player)
{
	if (!HasAuthority() || !Player) return 0;
	int32 Total = 0;
	for (int32 i = Items.Num() - 1; i >= 0; --i)
	{
		Total += TakeItemToPlayer(Player, i);
	}
	bSearched = true;
	return Total;
}

void AGreylineLootContainer::AddDeathLootItems(const TArray<FInventoryItem>& NewItems, bool bRebuildVisual)
{
	if (!HasAuthority()) return;
	Items.Reset();
	Items.Append(NewItems);
	bItemsPopulated = true;
	MergeStackableItems();
	if (bRebuildVisual) BuildVisual();
}

FString AGreylineLootContainer::GetLootSummary()
{
	FString S = ContainerTitle + TEXT(": ");
	for (int32 i = 0; i < Items.Num(); ++i)
	{
		if (i > 0) S += TEXT(" | ");
		S += Items[i].Name;
		if (Items[i].Stack > 1) S += FString::Printf(TEXT("x%d"), Items[i].Stack);
	}
	return S;
}

FString AGreylineLootContainer::GetLootJson()
{
	TArray<TSharedPtr<FJsonValue>> Arr;
	for (const FInventoryItem& It : Items)
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("item_id"), It.ItemId);
		O->SetStringField(TEXT("name"), It.Name);
		O->SetStringField(TEXT("kind"), It.Kind);
		O->SetNumberField(TEXT("stack"), It.Stack);
		O->SetNumberField(TEXT("sell_value"), It.SellValue);
		O->SetNumberField(TEXT("grid_w"), It.GridW);
		O->SetNumberField(TEXT("grid_h"), It.GridH);
		Arr.Add(MakeShared<FJsonValueObject>(O));
	}
	TSharedPtr<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetArrayField(TEXT("items"), Arr);
	FString Out;
	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(Root.ToSharedRef(), Writer);
	return Out;
}

// ==================== 拉闸开关 ====================

AGreylineSwitch::AGreylineSwitch()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetReplicateMovement(false);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	CabinetComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cabinet"));
	CabinetComp->SetupAttachment(RootComponent);
	CabinetComp->SetRelativeScale3D(FVector(0.56f, 0.24f, 1.15f));
	CabinetComp->SetRelativeLocation(FVector(0.f, 0.f, 57.5f));
	CabinetComp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	CabinetComp->SetCollisionObjectType(ECC_WorldDynamic);
	CabinetComp->SetCollisionResponseToAllChannels(ECR_Block);
	CabinetComp->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	LampComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lamp"));
	LampComp->SetupAttachment(CabinetComp);
	LampComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

bool AGreylineSwitch::ActivateSwitch(AActor* ByActor)
{
	(void)ByActor;
	if (!HasAuthority()) return false;
	if (bActivated) return false;
	bActivated = true;

	int32 Opened = 0;
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineExtractionPoint::StaticClass(), Found);
	for (AActor* A : Found)
	{
		if (AGreylineExtractionPoint* EP = Cast<AGreylineExtractionPoint>(A))
		{
			if (EP->ExtractId == ExtractId || ExtractId.IsEmpty()) { EP->OpenSwitchWindow(); Opened++; }
		}
	}

	UStaticMesh* Cube = GetCubeMeshGL();
	UMaterialInterface* GreenMat = GetMatGL(TEXT("/Game/Materials/M_ExtractGreen.M_ExtractGreen"));
	if (LampComp && Cube)
	{
		LampComp->SetStaticMesh(Cube);
		LampComp->SetMaterial(0, GreenMat);
		LampComp->SetRelativeLocation(FVector(56.f, 0.f, 30.f));
		LampComp->SetRelativeScale3D(FVector(0.3f, 0.4f, 0.15f));
	}

	for (TActorIterator<AGreylineRaidState> It(GetWorld()); It; ++It)
	{
		It->PushAnnouncement(FString::Printf(TEXT("全图播报：%s已开启！拉闸撤离窗口 %d 秒倒计时！"), *SwitchLabel, 120), 9.f);
	}
	UE_LOG(LogTemp, Display, TEXT("Greyline Switch activated (%s), opened extracts=%d"), *ExtractId, Opened);
	return true;
}

// ==================== 撤离点 ====================

AGreylineExtractionPoint::AGreylineExtractionPoint()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(false);
	RootComp = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(RootComp);

	RingComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ring"));
	RingComp->SetupAttachment(RootComp);
	MakeWorldMesh(RingComp, GetCylMeshGL(), GetMatGL(TEXT("/Game/Materials/M_ExtractGreen.M_ExtractGreen")));
	RingComp->SetRelativeScale3D(FVector(6.5f, 6.5f, 0.03f)); // 直径 650cm 圆环底面
	RingComp->SetRelativeLocation(FVector(0.f, 0.f, 3.f));

	BeamComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Beam"));
	BeamComp->SetupAttachment(RootComp);
	MakeWorldMesh(BeamComp, GetCylMeshGL(), GetMatGL(TEXT("/Game/Materials/M_ExtractBeam.M_ExtractBeam")));
	BeamComp->SetRelativeScale3D(FVector(1.6f, 1.6f, 38.f)); // 高耸绿色光柱方便远距离识别
	BeamComp->SetRelativeLocation(FVector(0.f, 0.f, 1900.f));

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComp);
	Light->SetRelativeLocation(FVector(0.f, 0.f, 200.f));
	Light->SetLightColor(FLinearColor(0.2f, 1.f, 0.35f));
	Light->SetIntensity(6000.f);
	Light->SetAttenuationRadius(1200.f);
	Light->CastShadows = false;
}

void AGreylineExtractionPoint::ConfigureFromCsv()
{
	FGreylineExtractRow R;
	if (GreylineData::FindExtract(ExtractId, R))
	{
		DisplayName = R.display_name;
		Kind = R.kind;
		ChannelDuration = (float)R.channel_s;
		ChannelStartValue = ChannelDuration;
		MaxWeightKg = R.max_weight_kg;
		FeeInRaid = R.fee_in_raid;
	}
	else
	{
		DisplayName = ExtractId;
		Kind = TEXT("Regular");
		ChannelDuration = 10.f;
	}
}

void AGreylineExtractionPoint::BeginPlay()
{
	Super::BeginPlay();
	ConfigureFromCsv();
	if (HasAuthority() && FParse::Param(FCommandLine::Get(), TEXT("GreylineNetSelfTest")))
	{
		ChannelDuration = FMath::Min(ChannelDuration, 2.f);
	}
}

void AGreylineExtractionPoint::OpenSwitchWindow()
{
	if (!HasAuthority()) return;
	FGreylineExtractRow R;
	if (GreylineData::FindExtract(ExtractId, R)) WindowRemaining = (float)R.window_s;
	else WindowRemaining = 120.f;
	bSwitchOpen = true;
}

bool AGreylineExtractionPoint::IsPlayerInside(AGreylineCharacter* P) const
{
	if (!P) return false;
	FVector L = P->GetActorLocation();
	FVector O = GetActorLocation();
	float D2 = FVector::Dist2D(L, O);
	return (D2 <= Radius && FMath::Abs(L.Z - O.Z) < 500.f);
}

void AGreylineExtractionPoint::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Kind.IsEmpty() || ChannelDuration <= 0.f) ConfigureFromCsv();
	// 撤离判定只在服务端：逐名玩家独立读条，条件走模式规则层纯函数；客户端靠复制状态显示
	if (!HasAuthority()) return;
	if (Kind == TEXT("Switch") && bSwitchOpen)
	{
		WindowRemaining = FMath::Max(0.f, WindowRemaining - DeltaTime);
	}
	UGreylineProfileSubsystem* Prof = nullptr;
	if (UGameInstance* GI = GetWorld() ? GetGameInstance() : nullptr) Prof = GI->GetSubsystem<UGreylineProfileSubsystem>();

	float BestRemaining = 0.f;
	bool bAnyChanneling = false;
	TArray<TWeakObjectPtr<AGreylineCharacter>> Finished;
	for (TActorIterator<AGreylineCharacter> It(GetWorld()); It; ++It)
	{
		AGreylineCharacter* P = *It;
		TWeakObjectPtr<AGreylineCharacter> Key(P);
		if (ExtractedPlayers.Contains(Key)) continue;
		GreylineModeRules::FExtractionContext Ctx;
		Ctx.Kind = Kind;
		Ctx.bSwitchOpen = bSwitchOpen;
		Ctx.WindowRemaining = WindowRemaining;
		Ctx.CarriedWeightKg = P->GetCarriedWeightKg();
		Ctx.MaxWeightKg = MaxWeightKg;
		Ctx.Credits = Prof ? Prof->Credits : 0;
		Ctx.FeeInRaid = FeeInRaid;
		Ctx.bMainBagEmpty = (P->MainBag.Items.Num() == 0);
		Ctx.bPlayerDead = P->IsDead();
		if (IsPlayerInside(P) && GreylineModeRules::CanPlayerExtract(Ctx))
		{
			float& Progress = ChannelProgressByPlayer.FindOrAdd(Key);
			Progress += DeltaTime;
			bAnyChanneling = true;
			BestRemaining = FMath::Max(BestRemaining, ChannelDuration - Progress);
			if (Progress >= ChannelDuration) Finished.Add(Key);
		}
		else ChannelProgressByPlayer.Remove(Key);
	}
	for (const TWeakObjectPtr<AGreylineCharacter>& Key : Finished)
	{
		AGreylineCharacter* P = Key.Get();
		ChannelProgressByPlayer.Remove(Key);
		if (!P || ExtractedPlayers.Contains(Key)) continue;
		ExtractedPlayers.Add(Key);
		// Paid 撤离扣费写服务端本地档案（Prof 为服务端 ProfileSubsystem）；
		// 联机档案同步未做前保留此标注，公测前须改为按玩家账号结算，勿在客户端扣费。
		if (Kind == TEXT("Paid") && Prof)
		{
			Prof->Credits -= FeeInRaid;
			Prof->SaveProfile();
		}
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] extraction complete player=%s point=%s kind=%s"),
			*P->GetName(), *GetName(), *Kind);
		if (AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this)))
		{
			GM->HandlePlayerExtracted(P, this);
		}
	}
	bCountdownActive = bAnyChanneling;
	CountdownRemaining = bAnyChanneling ? FMath::Max(0.f, BestRemaining) : 0.f;
	if (bAnyChanneling)
		StatusText = FString::Printf(TEXT("撤离读条中 %.1f 秒（请留在圈内）"), CountdownRemaining);
	else if (Kind == TEXT("Switch") && !bSwitchOpen)
		StatusText = TEXT("未开启（需前往行政楼拉闸开启120秒窗口）");
	else if (Kind == TEXT("Switch") && WindowRemaining <= 0.f)
		StatusText = TEXT("撤离窗口已关闭");
	else if (Kind == TEXT("Weight"))
		StatusText = FString::Printf(TEXT("开放中 · 限重 %.0fkg（超重无法撤离）"), MaxWeightKg);
	else if (Kind == TEXT("Switch"))
		StatusText = FString::Printf(TEXT("窗口开启中 · 剩余 %d 秒"), FMath::CeilToInt(WindowRemaining));
	else if (Kind == TEXT("Paid"))
		StatusText = FString::Printf(TEXT("付费撤离 · 撤离扣费 %d 哈夫币"), FeeInRaid);
	else if (Kind == TEXT("DropBackpack"))
		StatusText = TEXT("丢包撤离 · 清空主背包后即可撤离");
	else
		StatusText = TEXT("常驻开放 · 进入绿圈读条撤离");
}

// ==================== 烟雾云 ====================

TSet<TWeakObjectPtr<AGreylineSmokeVolume>> AGreylineSmokeVolume::ActiveSet;

AGreylineSmokeVolume::AGreylineSmokeVolume()
{
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AGreylineSmokeVolume::BeginPlay()
{
	Super::BeginPlay();
	ActiveSet.Add(this);
}

void AGreylineSmokeVolume::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ActiveSet.Remove(this);
	Super::EndPlay(EndPlayReason);
}

void AGreylineSmokeVolume::InitSmoke(float InLifeSec, float InRadius)
{
	LifeSec = InLifeSec;
	Radius = InRadius;
	Elapsed = 0.f;

	for (UStaticMeshComponent* P : Puffs) if (P) P->DestroyComponent();
	Puffs.Reset();

	UStaticMesh* Sphere = GetSphereMeshGL();
	UMaterialInterface* SmokeMat = GetMatGL(TEXT("/Game/Materials/M_SmokePuff.M_SmokePuff"));
	if (!Sphere) return;

	const int32 N = 7;
	for (int32 i = 0; i < N; ++i)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, MakeUniqueObjectName(this, UStaticMeshComponent::StaticClass(), TEXT("SmokePuff")));
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		MakeWorldMesh(C, Sphere, SmokeMat);
		C->SetCastShadow(false);
		FVector Off(0.f, 0.f, 0.f);
		if (i > 0)
		{
			float Ang = (i - 1) * (2.f * PI / 6.f);
			Off = FVector(FMath::Cos(Ang) * Radius * 0.46f, FMath::Sin(Ang) * Radius * 0.46f, (i % 2 == 0) ? 90.f : -40.f);
		}
		C->SetRelativeLocation(Off);
		C->SetRelativeScale3D(FVector(Radius * 1.5f / 100.f, Radius * 1.5f / 100.f, Radius * 1.25f / 100.f));
		Puffs.Add(C);
	}
}

void AGreylineSmokeVolume::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Elapsed += DeltaTime;
	if (Elapsed >= LifeSec)
	{
		Destroy();
		return;
	}
	if (LifeSec - Elapsed < 3.f)
	{
		float S = FMath::Clamp((LifeSec - Elapsed) / 3.f, 0.f, 1.f);
		for (UStaticMeshComponent* C : Puffs) if (C) C->SetVisibility(S > 0.25f);
	}
}

bool AGreylineSmokeVolume::IsSegmentBlocked(UWorld* World, const FVector& A, const FVector& B)
{
	(void)World;
	for (auto ItSet = ActiveSet.CreateIterator(); ItSet; ++ItSet) { if (!ItSet->IsValid()) ItSet.RemoveCurrent(); }
	for (const TWeakObjectPtr<AGreylineSmokeVolume>& Weak : ActiveSet)
	{
		if (!Weak.IsValid()) continue;
		AGreylineSmokeVolume* S = Weak.Get();
		if (!S) continue;
		FVector Closest = FMath::ClosestPointOnSegment(S->GetActorLocation(), A, B);
		float D = FVector::Dist(Closest, S->GetActorLocation());
		if (D < S->Radius * 0.78f) return true;
	}
	return false;
}

TArray<AGreylineSmokeVolume*> AGreylineSmokeVolume::GetActiveSmokes()
{
	TArray<AGreylineSmokeVolume*> Out;
	for (const auto& W : ActiveSet) if (W.IsValid()) Out.Add(W.Get());
	return Out;
}

// ==================== 手雷 / 闪光弹 ====================

AGreylineGrenade::AGreylineGrenade()
{
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	BallComp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ball"));
	BallComp->SetupAttachment(RootComponent);
	MakeWorldMesh(BallComp, GetSphereMeshGL(), GetMatGL(TEXT("/Game/Materials/M_GunMetal.M_GunMetal")));
	BallComp->SetRelativeScale3D(FVector(0.14f, 0.14f, 0.16f));
	BallComp->SetCastShadow(true);
}

void AGreylineGrenade::InitGrenade(const FVector& InVelocity, AActor* InThrower, bool bFlash)
{
	Velocity = InVelocity;
	Thrower = InThrower;
	bIsFlashbang = bFlash;
	FuseSec = bFlash ? 1.8f : 2.5f;
	if (bFlash && BallComp)
	{
		BallComp->SetMaterial(0, GetMatGL(TEXT("/Game/Materials/M_HitFlash.M_HitFlash")));
	}
}

void AGreylineGrenade::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	float Step = DeltaTime;
	// 固定步长细分防止高速穿地
	const int32 SubSteps = 4;
	Step /= SubSteps;
	for (int32 s = 0; s < SubSteps; ++s)
	{
		Velocity.Z -= 980.f * Step;
		FVector P0 = GetActorLocation();
		FVector P1 = P0 + Velocity * Step;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrenadeTrace), true);
		Params.AddIgnoredActor(this);
		if (Thrower) Params.AddIgnoredActor(Thrower);
		if (GetWorld()->LineTraceSingleByChannel(Hit, P0, P1, ECC_Visibility, Params))
		{
			FVector Normal = Hit.ImpactNormal;
			Velocity = FMath::GetReflectionVector(Velocity, Normal) * 0.38f;
			if (Normal.Z > 0.7f) Velocity *= FVector(0.7f, 0.7f, 1.f);
			SetActorLocation(Hit.Location + Normal * 3.f, false, nullptr, ETeleportType::None);
		}
		else
		{
			SetActorLocation(P1, false, nullptr, ETeleportType::None);
		}
	}

	FuseSec -= DeltaTime;
	if (FuseSec <= 0.f) Detonate();
}

void AGreylineGrenade::Detonate()
{
	FVector Center = GetActorLocation();
	if (!GetWorld()) { Destroy(); return; }

	if (bIsFlashbang)
	{
		USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_ExtractBeep.S_ExtractBeep"));
		if (Snd) UGameplayStatics::PlaySoundAtLocation(this, Snd, Center, 1.2f, 0.6f);
		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineEnemyAI::StaticClass(), Found);
		for (AActor* A : Found)
		{
			if (AGreylineEnemyAI* E = Cast<AGreylineEnemyAI>(A))
			{
				if (!E->IsDeadFlag() && FVector::Dist(Center, E->GetActorLocation()) < 1500.f) E->ApplyFlashStun(6.5f);
			}
		}
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (AGreylineCharacter* P = Cast<AGreylineCharacter>(PC->GetPawn()))
			{
				float D = FVector::Dist(Center, P->GetActorLocation());
				if (D < 1800.f) P->FlashScreenTimer = FMath::Clamp(1.3f - D / 2200.f, 0.3f, 1.2f);
			}
		}
	}
	else
	{
		USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_Explosion.S_Explosion"));
		if (Snd) UGameplayStatics::PlaySoundAtLocation(this, Snd, Center, 1.3f, FMath::FRandRange(0.95f, 1.05f));
		// 爆炸扬尘烟团
		AGreylineSmokeVolume* Dust = GetWorld()->SpawnActor<AGreylineSmokeVolume>(AGreylineSmokeVolume::StaticClass(), Center, FRotator::ZeroRotator);
		if (Dust) Dust->InitSmoke(4.5f, 300.f);
		DrawDebugSphere(GetWorld(), Center, 800.f, 24, FColor::Orange, false, 0.5f, 0, 4.f);

		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineEnemyAI::StaticClass(), Found);
		for (AActor* A : Found)
		{
			if (AGreylineEnemyAI* E = Cast<AGreylineEnemyAI>(A))
			{
				if (E->IsDeadFlag()) continue;
				float D = FVector::Dist(Center, E->GetActorLocation());
				if (D > 900.f) continue;
				FHitResult Hit;
				FCollisionQueryParams Params(SCENE_QUERY_STAT(GrenadeLos), true);
				Params.AddIgnoredActor(this);
				Params.AddIgnoredActor(E);
				bool bWall = GetWorld()->LineTraceSingleByChannel(Hit, Center + FVector(0, 0, 20), E->GetActorLocation() + FVector(0, 0, 90), ECC_Visibility, Params);
				float CoverMult = bWall ? 0.15f : 1.f;
				float Dmg = 175.f * (1.f - D / 1000.f) * CoverMult;
				E->ApplyExplosionDamage(Dmg, Thrower);
			}
		}
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (AGreylineCharacter* P = Cast<AGreylineCharacter>(PC->GetPawn()))
			{
				if (!P->IsDead())
				{
					float D = FVector::Dist(Center, P->GetActorLocation());
					if (D < 900.f)
					{
						float Dmg = 95.f * (1.f - D / 1000.f);
						P->ReceiveDirectExplosionDamage(Dmg, Thrower);
						P->ExplosionScreenShake = 1.f;
					}
				}
			}
		}
	}

	Destroy();
}

// ==================== RaidState ====================

AGreylineRaidState::AGreylineRaidState()
{
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AGreylineRaidState::PruneExpired()
{
	float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	for (int32 i = KillFeed.Num() - 1; i >= 0 && i < KillFeedExpire.Num(); --i)
	{
		if (Now > KillFeedExpire[i]) { KillFeed.RemoveAt(i); KillFeedExpire.RemoveAt(i); }
	}
	for (int32 i = Announcements.Num() - 1; i >= 0 && i < AnnounceExpire.Num(); --i)
	{
		if (Now > AnnounceExpire[i]) { Announcements.RemoveAt(i); AnnounceExpire.RemoveAt(i); }
	}
}

void AGreylineRaidState::PushKillFeed(const FString& Text)
{
	KillFeed.Add(Text);
	KillFeedExpire.Add(GetWorld() ? GetWorld()->GetTimeSeconds() + 10.f : 0.f);
	while (KillFeed.Num() > 5) { KillFeed.RemoveAt(0); KillFeedExpire.RemoveAt(0); }
}

void AGreylineRaidState::PushAnnouncement(const FString& Text, float DurationSec)
{
	Announcements.Add(Text);
	AnnounceExpire.Add((GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f) + DurationSec);
	while (Announcements.Num() > 4) { Announcements.RemoveAt(0); AnnounceExpire.RemoveAt(0); }
}

int32 AGreylineRaidState::GetRemainingKillFeedCount()
{
	PruneExpired();
	return KillFeed.Num();
}

// ==================== 联机复制 ====================

void AGreylineLootContainer::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineLootContainer, ContainerTitle);
	DOREPLIFETIME(AGreylineLootContainer, bSearched);
	DOREPLIFETIME(AGreylineLootContainer, bItemsPopulated);
	DOREPLIFETIME(AGreylineLootContainer, Items);
}

void AGreylineSwitch::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineSwitch, bActivated);
}

void AGreylineExtractionPoint::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineExtractionPoint, DisplayName);
	DOREPLIFETIME(AGreylineExtractionPoint, Kind);
	DOREPLIFETIME(AGreylineExtractionPoint, bSwitchOpen);
	DOREPLIFETIME(AGreylineExtractionPoint, WindowRemaining);
	DOREPLIFETIME(AGreylineExtractionPoint, CountdownRemaining);
	DOREPLIFETIME(AGreylineExtractionPoint, bCountdownActive);
	DOREPLIFETIME(AGreylineExtractionPoint, StatusText);
}

void AGreylineRaidState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineRaidState, RaidDurationSec);
	DOREPLIFETIME(AGreylineRaidState, TimeRemainingSec);
	DOREPLIFETIME(AGreylineRaidState, bRaidActive);
	DOREPLIFETIME(AGreylineRaidState, bRaidEnded);
	DOREPLIFETIME(AGreylineRaidState, RaidResult);
	DOREPLIFETIME(AGreylineRaidState, KillsByPlayer);
	DOREPLIFETIME(AGreylineRaidState, AILeftAlive);
	DOREPLIFETIME(AGreylineRaidState, LastExtractName);
	DOREPLIFETIME(AGreylineRaidState, LastHaulValue);
	DOREPLIFETIME(AGreylineRaidState, LastLostValue);
	DOREPLIFETIME(AGreylineRaidState, RaidElapsedSec);
	DOREPLIFETIME(AGreylineRaidState, KillFeed);
	DOREPLIFETIME(AGreylineRaidState, Announcements);
}