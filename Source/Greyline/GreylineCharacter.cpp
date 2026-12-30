#include "GreylineCharacter.h"
#include "GreylineWeapon.h"
#include "GreylineTargetDummy.h"
#include "GreylineEnemyAI.h"
#include "GreylineWorldActors.h"
#include "GreylineGameLibrary.h"
#include "GreylineProfileSubsystem.h"
#include "GreylineGameMode.h"
#include "GreylineGunsmith.h"
#include "GreylineActivities.h"
#include "GreylineApexVisual.h"
#include "GreylineModeRules.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputModifiers.h"
#include "Engine/Engine.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Components/StaticMeshComponent.h"
#include "Net/UnrealNetwork.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AGreylineCharacter::AGreylineCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(true); // ACharacter 移动复制 + 客户端预测
	SetNetUpdateFrequency(60.f);
	SetMinNetUpdateFrequency(20.f);
	SetNetCullDistanceSquared(40000.f * 40000.f); // 210m 图内玩家须全图复制（出生点相距可达 244m，默认 150m 会互相不可见）；30-60 人相关性调优后续卡

	bUseControllerRotationYaw = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	GetCapsuleComponent()->InitCapsuleSize(32.f, 90.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block); // Pawn 预设默认忽略 Visibility，服务端开火射线打不中玩家；PvP/AI 视线都需要胶囊挡 Visibility

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = 430.f;
	Move->MaxWalkSpeedCrouched = 215.f;
	Move->JumpZVelocity = 440.f;
	Move->AirControl = 0.42f;
	Move->bOrientRotationToMovement = false;
	CrouchedEyeHeight = 42.f;

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(0.f, 0.f, 64.f));
	FirstPersonCamera->FieldOfView = 95.f;
	FirstPersonCamera->SetEnableFirstPersonFieldOfView(true);
	FirstPersonCamera->SetFirstPersonFieldOfView(74.f);
	FirstPersonCamera->SetEnableFirstPersonScale(false);
}

void AGreylineCharacter::CreateInputAssets()
{
	IMC = NewObject<UInputMappingContext>(this);
	InputActions.Reset();

	auto MakeAxis = [&](const TCHAR* Name) -> UInputAction*
	{
		UInputAction* A = NewObject<UInputAction>(this, FName(Name));
		A->ValueType = EInputActionValueType::Axis1D;
		InputActions.Add(A);
		return A;
	};
	auto MakeBool = [&](const TCHAR* Name) -> UInputAction*
	{
		UInputAction* A = NewObject<UInputAction>(this, FName(Name));
		A->ValueType = EInputActionValueType::Boolean;
		InputActions.Add(A);
		return A;
	};
	auto BindKey = [&](UInputAction* A, const FKey& K, bool bNeg)
	{
		FEnhancedActionKeyMapping& M = IMC->MapKey(A, K);
		if (bNeg) M.Modifiers.Add(NewObject<UInputModifierNegate>(IMC));
	};

	UInputAction* A0 = MakeAxis(TEXT("IA_MoveForward"));
	BindKey(A0, EKeys::W, false);
	FEnhancedActionKeyMapping& SMap = IMC->MapKey(A0, EKeys::S);
	SMap.Modifiers.Add(NewObject<UInputModifierNegate>(IMC));

	UInputAction* A1 = MakeAxis(TEXT("IA_MoveRight")); BindKey(A1, EKeys::D, false);
	FEnhancedActionKeyMapping& AMap = IMC->MapKey(A1, EKeys::A);
	AMap.Modifiers.Add(NewObject<UInputModifierNegate>(IMC));

	UInputAction* A2 = MakeAxis(TEXT("IA_LookYaw")); BindKey(A2, EKeys::MouseX, false);
	UInputAction* A3 = MakeAxis(TEXT("IA_LookPitch")); BindKey(A3, EKeys::MouseY, false);
	UInputAction* A4 = MakeBool(TEXT("IA_Jump")); BindKey(A4, EKeys::SpaceBar, false);
	UInputAction* A5 = MakeBool(TEXT("IA_Fire")); BindKey(A5, EKeys::LeftMouseButton, false);
	UInputAction* A6 = MakeBool(TEXT("IA_ADS")); BindKey(A6, EKeys::RightMouseButton, false);
	UInputAction* A7 = MakeBool(TEXT("IA_Sprint")); BindKey(A7, EKeys::LeftShift, false);
	UInputAction* A8 = MakeBool(TEXT("IA_Reload")); BindKey(A8, EKeys::R, false);
	UInputAction* A9 = MakeBool(TEXT("IA_FireMode")); BindKey(A9, EKeys::B, false);
	UInputAction* A10 = MakeBool(TEXT("IA_CrouchSlide")); BindKey(A10, EKeys::C, false); BindKey(A10, EKeys::LeftControl, false);
	UInputAction* A11 = MakeBool(TEXT("IA_LeanL")); BindKey(A11, EKeys::Q, false);
	UInputAction* A12 = MakeBool(TEXT("IA_LeanR")); BindKey(A12, EKeys::E, false);
	UInputAction* A13 = MakeBool(TEXT("IA_Slot1")); BindKey(A13, EKeys::One, false);
	UInputAction* A14 = MakeBool(TEXT("IA_Slot2")); BindKey(A14, EKeys::Two, false);
	UInputAction* A15 = MakeBool(TEXT("IA_Slot3")); BindKey(A15, EKeys::Three, false);
	UInputAction* A16 = MakeBool(TEXT("IA_Preset")); BindKey(A16, EKeys::F1, false);
	UInputAction* A17 = MakeBool(TEXT("IA_MoveTargets")); BindKey(A17, EKeys::F2, false);
	UInputAction* A18 = MakeBool(TEXT("IA_ResetTargets")); BindKey(A18, EKeys::F3, false);
	UInputAction* A19 = MakeBool(TEXT("IA_Skill1")); BindKey(A19, EKeys::X, false);
	UInputAction* A20 = MakeBool(TEXT("IA_Skill2")); BindKey(A20, EKeys::V, false);
	UInputAction* A21 = MakeBool(TEXT("IA_Frag")); BindKey(A21, EKeys::G, false);
	UInputAction* A22 = MakeBool(TEXT("IA_Interact")); BindKey(A22, EKeys::F, false);
	UInputAction* A23 = MakeBool(TEXT("IA_QuickHeal")); BindKey(A23, EKeys::H, false);
	UInputAction* A24 = MakeBool(TEXT("IA_Bag")); BindKey(A24, EKeys::Tab, false);
	UInputAction* A25 = MakeBool(TEXT("IA_Map")); BindKey(A25, EKeys::M, false);
	UInputAction* A26 = MakeBool(TEXT("IA_Pause")); BindKey(A26, EKeys::Escape, false);
	UInputAction* A27 = MakeBool(TEXT("IA_CycleGun")); BindKey(A27, EKeys::F4, false);
	UInputAction* A28 = MakeBool(TEXT("IA_CycleAmmo")); BindKey(A28, EKeys::T, false);
	UInputAction* A29 = MakeBool(TEXT("IA_Inspect")); BindKey(A29, EKeys::I, false);
}

void AGreylineCharacter::BeginPlay()
{
	Super::BeginPlay();
	CreateInputAssets();

	// 武器只在服务端生成并复制给客户端，避免每个客户端各生成一份本地武器
	if (HasAuthority())
	{
		const TArray<FString> DefIds = { TEXT("W_AR556"), TEXT("W_SMG9"), TEXT("W_P92") };
		for (int32 i = 0; i < DefIds.Num(); ++i) SpawnWeaponForSlot(i, DefIds[i], TEXT(""));
		SetArmorLoadout(TEXT("V_CARRIER_3"), TEXT("H_MIL_3"));
		EquipWeaponSlot(0);
	}

	MainBag.Resize(6, 8);
	RigBag.Resize(4, 2);
	SafeBag.Resize(2, 2);
}

UGreylineProfileSubsystem* AGreylineCharacter::GetProfile() const
{
	if (UGameInstance* GI = GetGameInstance()) return GI->GetSubsystem<UGreylineProfileSubsystem>();
	return nullptr;
}

void AGreylineCharacter::SpawnWeaponForSlot(int32 SlotIdx, const FString& WeaponId, const FString& AmmoId)
{
	if (!HasAuthority()) return;
	while (!Weapons.IsValidIndex(SlotIdx)) Weapons.Add(nullptr);
	AGreylineWeapon* W = Weapons[SlotIdx];
	if (CurrentWeapon && (CurrentWeapon == W || WeaponId.IsEmpty())) CurrentWeapon = nullptr;
	if (W)
	{
		W->ReleaseTrigger();
		W->Destroy();
	}
	Weapons[SlotIdx] = nullptr;
	if (WeaponId.IsEmpty()) return;

	FActorSpawnParameters SP;
	SP.Owner = this;
	AGreylineWeapon* NW = GetWorld()->SpawnActor<AGreylineWeapon>(AGreylineWeapon::StaticClass(), FTransform::Identity, SP);
	if (NW)
	{
		// 修复 WO-1000：按武器类别 HG 判定全部手枪（W_P92/W_G18/W_DEAGLE），不再写死 W_P92
		const bool bPistolCat = (GreylineGunsmith::GetWeaponCategory(WeaponId) == TEXT("HG"));
		NW->InitWeapon(WeaponId, AmmoId, FirstPersonCamera, bPistolCat);
		NW->SetActorHiddenInGame(true);
		NW->SetActorTickEnabled(false);
		Weapons[SlotIdx] = NW;
	}
}

void AGreylineCharacter::SetArmorLoadout(const FString& InVestId, const FString& InHelmetId)
{
	VestArmorId = InVestId;
	HelmetArmorId = InHelmetId;
	bHasVest = !InVestId.IsEmpty() && GreylineData::FindArmor(InVestId, VestRow);
	bHasHelmet = !InHelmetId.IsEmpty() && GreylineData::FindArmor(InHelmetId, HelmetRow);
	VestDur = bHasVest ? (float)VestRow.durability : 0.f;
	HelmetDur = bHasHelmet ? (float)HelmetRow.durability : 0.f;
}

void AGreylineCharacter::ApplyLoadoutFromProfile()
{
	if (!HasAuthority()) return; // 配装结算在服务端（客户端档案同步为后续卡）
	UGreylineProfileSubsystem* P = GetProfile();
	if (!P) return;
	P->EnsureLoaded();

	bSandboxInfiniteAmmo = false;
	bIsBleeding = false;
	bDead = false;
	bUsingMed = false;
	BoostTimer = 0.f;
	ManualAmmoHoldTimer = 0.f;
	ReconPulseTimer = 0.f;
	// 每局开局清干净所有疼痛/针剂/潜行/减伤计时器，防下局残留
	bPainEffect = false;
	PainImmuneTimer = 0.f;
	StimSpeedTimer = 0.f;
	StimReloadTimer = 0.f;
	DamageResistTimer = 0.f;
	ShadowStealthTimer = 0.f;
	RegenTimer = 0.f;
	RegenPerSec = 0.f;
	// 医疗站等级：MaxHealth = 100 + MedBayLevel*5；默认 0 级仍是 100，不破坏旧手感
	MaxHealth = 100.f + (float)P->MedBayLevel * 5.f;
	Health = MaxHealth;
	OperatorId = P->OperatorId;
	SetArmorLoadout(P->VestArmorId, P->HelmetArmorId);
	// 恢复持久化护甲耐久（WO-1000：-1 表示满耐久）
	if (bHasVest && P->VestDurability >= 0.f) VestDur = FMath::Clamp(P->VestDurability, 0.f, (float)VestRow.durability);
	if (bHasHelmet && P->HelmetDurability >= 0.f) HelmetDur = FMath::Clamp(P->HelmetDurability, 0.f, (float)HelmetRow.durability);
	DamageLog.Reset();

	MainBag.Resize(P->GetMainBagW(), P->GetMainBagH());
	RigBag.Resize(4, 2);
	SafeBag.Resize(P->GetSafeBagW(), P->GetSafeBagH());
	// 每次重新配装必须清空主背包与胸挂旧物品，否则大厅初始化与潜入两次调用会重复塞两遍弹药药品
	MainBag.Items.Reset();
	RigBag.Items.Reset();
	SafeBag.Items.Reset();
	for (const FInventoryItem& It : P->SafeBag.Items)
	{
		FInventoryItem C = It; C.PosX = -1; C.PosY = -1;
		SafeBag.AddItemAuto(C);
	}
	// 带入大厅战前打包的胸挂与主包物资（如门禁卡、护甲插板、高级弹药、针剂）
	for (const FInventoryItem& It : P->LobbyRigBag.Items)
	{
		FInventoryItem C = It; C.PosX = -1; C.PosY = -1;
		RigBag.AddItemAuto(C);
	}
	for (const FInventoryItem& It : P->LobbyMainBag.Items)
	{
		FInventoryItem C = It; C.PosX = -1; C.PosY = -1;
		MainBag.AddItemAuto(C);
	}

	SpawnWeaponForSlot(0, P->Primary1WeaponId, TEXT(""));
	SpawnWeaponForSlot(1, P->Primary2WeaponId, TEXT(""));
	SpawnWeaponForSlot(2, P->PistolWeaponId, TEXT(""));

	// 应用档案里保存的配件（三槽对应 Weapons[0/1/2]）
	for (int32 i = 0; i < 3; ++i)
	{
		if (Weapons.IsValidIndex(i) && Weapons[i])
		{
			Weapons[i]->ApplyAttachments(P->GetAttachmentsForSlot(i + 1));
		}
	}

	auto FillAmmoForGun = [&](int32 Slot, int32 TierPref)
	{
		AGreylineWeapon* W = Weapons.IsValidIndex(Slot) ? Weapons[Slot] : nullptr;
		if (!W || W->WeaponId.IsEmpty()) return;
		// 修复 WO-1000：动态遍历 GreylineData::GetAmmos() 支持全部 8 种口径，不再把 .45/12g/.338/.50/9x39 误塞 9x19
		FString AmmoId;
		int32 BestDelta = 999;
		for (const FGreylineAmmoRow& AR : GreylineData::GetAmmos())
		{
			if (AR.caliber != W->Row.caliber) continue;
			const int32 Delta = FMath::Abs(AR.pen_tier - FMath::Clamp(TierPref, 1, 5));
			if (Delta < BestDelta || (Delta == BestDelta && AR.pen_tier > TierPref))
			{
				BestDelta = Delta;
				AmmoId = AR.ammo_id;
			}
		}
		if (AmmoId.IsEmpty()) return;
		W->SetAmmoType(AmmoId);
		// 若玩家战前背包已自带该口径弹药，不再重复塞入
		if (GetReserveAmmoCountForWeapon(W) >= W->Row.mag_size) return;
		FGreylineItemRow ItemRow;
		if (GreylineData::FindItemByRef(TEXT("Ammo"), AmmoId, ItemRow))
		{
			int32 WantRounds = W->Row.mag_size * 3;
			while (WantRounds > 0)
			{
				FInventoryItem AmmoIt = GreylineData::MakeItem(ItemRow, FMath::Min(ItemRow.max_stack, WantRounds));
				int32 Put = AddItemToBags(AmmoIt, true);
				if (Put <= 0) break;
				WantRounds -= Put;
			}
		}
	};
	auto PrefTierForWeapon = [&](const FString& Wid) -> int32
	{
		if (Wid == TEXT("W_AK762") || Wid == TEXT("W_SR25")) return P->AmmoTier762;
		FGreylineWeaponRow WR;
		if (GreylineData::FindWeapon(Wid, WR) && WR.caliber == TEXT("9x19")) return P->AmmoTier9;
		return P->AmmoTier556;
	};
	FillAmmoForGun(0, PrefTierForWeapon(P->Primary1WeaponId));
	FillAmmoForGun(1, PrefTierForWeapon(P->Primary2WeaponId));
	FillAmmoForGun(2, P->AmmoTier9);

	const TArray<FString> MedSmall = { TEXT("I_MED_BANDAGE"), TEXT("I_MED_FIRSTAID") };
	const TArray<FString> MedMid = { TEXT("I_MED_BANDAGE"), TEXT("I_MED_IFAK"), TEXT("I_MED_FIRSTAID") };
	const TArray<FString> MedBig = { TEXT("I_MED_ADV"), TEXT("I_MED_IFAK"), TEXT("I_MED_FIRSTAID"), TEXT("I_MED_BANDAGE") };
	const TArray<FString>& MList = (P->MedPackLevel <= 0) ? MedSmall : ((P->MedPackLevel == 1) ? MedMid : MedBig);
	for (const FString& Mid : MList)
	{
		FInventoryItem It;
		if (GreylineData::MakeItemById(Mid, It, 1)) AddItemToBags(It, true);
	}
	GrenadeCount = 2 + P->MedPackLevel;

	EquipWeaponSlot(0);
}

void AGreylineCharacter::SetupForSandboxRange()
{
	if (!HasAuthority()) return;
	bSandboxInfiniteAmmo = true;
	bInLobbyPreRaid = false;
	MaxHealth = 100.f;
	Health = MaxHealth;
	bIsBleeding = false;
	bDead = false;
	bUsingMed = false;
	bPainEffect = false;
	PainImmuneTimer = 0.f;
	StimSpeedTimer = 0.f;
	StimReloadTimer = 0.f;
	DamageResistTimer = 0.f;
	ShadowStealthTimer = 0.f;
	RegenTimer = 0.f;
	RegenPerSec = 0.f;
	OperatorId = TEXT("OP_ASSAULT");
	SetArmorLoadout(TEXT("V_CARRIER_3"), TEXT("H_MIL_3"));
	MainBag.Resize(6, 8);
	RigBag.Resize(4, 2);
	SafeBag.Resize(2, 2);
	SpawnWeaponForSlot(0, TEXT("W_AR556"), TEXT("A556_T3"));
	SpawnWeaponForSlot(1, TEXT("W_AK762"), TEXT("A762_T3"));
	SpawnWeaponForSlot(2, TEXT("W_P92"), TEXT("A9_T3"));
	GrenadeCount = 99;
	EquipWeaponSlot(0);
}

void AGreylineCharacter::EnsureInputContextMapped()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !PC->IsLocalController() || !IMC) return;
	if (ULocalPlayer* LP = PC->GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Sub = LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			if (!Sub->HasMappingContext(IMC))
			{
				FModifyContextOptions Opts;
				Opts.bIgnoreAllPressedKeysUntilRelease = false;
				Sub->AddMappingContext(IMC, 0, Opts);
			}
		}
	}
}

void AGreylineCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	if (!IMC) CreateInputAssets();
	EnsureInputContextMapped();

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		if (InputActions.Num() >= 30)
		{
			EIC->BindAction(InputActions[0], ETriggerEvent::Triggered, this, &AGreylineCharacter::OnMoveForward);
			EIC->BindAction(InputActions[1], ETriggerEvent::Triggered, this, &AGreylineCharacter::OnMoveRight);
			EIC->BindAction(InputActions[2], ETriggerEvent::Triggered, this, &AGreylineCharacter::OnLookYaw);
			EIC->BindAction(InputActions[3], ETriggerEvent::Triggered, this, &AGreylineCharacter::OnLookPitch);
			EIC->BindAction(InputActions[4], ETriggerEvent::Started, this, &AGreylineCharacter::OnJumpStarted);
			EIC->BindAction(InputActions[4], ETriggerEvent::Completed, this, &AGreylineCharacter::OnJumpStopped);
			EIC->BindAction(InputActions[4], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnJumpStopped);
			EIC->BindAction(InputActions[5], ETriggerEvent::Started, this, &AGreylineCharacter::OnFireStarted);
			EIC->BindAction(InputActions[5], ETriggerEvent::Completed, this, &AGreylineCharacter::OnFireStopped);
			EIC->BindAction(InputActions[5], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnFireStopped);
			EIC->BindAction(InputActions[6], ETriggerEvent::Started, this, &AGreylineCharacter::OnADSStarted);
			EIC->BindAction(InputActions[6], ETriggerEvent::Completed, this, &AGreylineCharacter::OnADSStopped);
			EIC->BindAction(InputActions[6], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnADSStopped);
			EIC->BindAction(InputActions[7], ETriggerEvent::Started, this, &AGreylineCharacter::OnSprintStarted);
			EIC->BindAction(InputActions[7], ETriggerEvent::Completed, this, &AGreylineCharacter::OnSprintStopped);
			EIC->BindAction(InputActions[7], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnSprintStopped);
			EIC->BindAction(InputActions[8], ETriggerEvent::Started, this, &AGreylineCharacter::OnReload);
			EIC->BindAction(InputActions[9], ETriggerEvent::Started, this, &AGreylineCharacter::OnFireMode);
			EIC->BindAction(InputActions[10], ETriggerEvent::Started, this, &AGreylineCharacter::OnCrouchOrSlide);
			EIC->BindAction(InputActions[11], ETriggerEvent::Started, this, &AGreylineCharacter::OnLeanLeftStart);
			EIC->BindAction(InputActions[11], ETriggerEvent::Completed, this, &AGreylineCharacter::OnLeanLeftStop);
			EIC->BindAction(InputActions[11], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnLeanLeftStop);
			EIC->BindAction(InputActions[12], ETriggerEvent::Started, this, &AGreylineCharacter::OnLeanRightStart);
			EIC->BindAction(InputActions[12], ETriggerEvent::Completed, this, &AGreylineCharacter::OnLeanRightStop);
			EIC->BindAction(InputActions[12], ETriggerEvent::Canceled, this, &AGreylineCharacter::OnLeanRightStop);
			EIC->BindAction(InputActions[13], ETriggerEvent::Started, this, &AGreylineCharacter::OnSlot1);
			EIC->BindAction(InputActions[14], ETriggerEvent::Started, this, &AGreylineCharacter::OnSlot2);
			EIC->BindAction(InputActions[15], ETriggerEvent::Started, this, &AGreylineCharacter::OnSlot3);
			EIC->BindAction(InputActions[16], ETriggerEvent::Started, this, &AGreylineCharacter::OnPresetKey);
			EIC->BindAction(InputActions[17], ETriggerEvent::Started, this, &AGreylineCharacter::OnMoveTargetsKey);
			EIC->BindAction(InputActions[18], ETriggerEvent::Started, this, &AGreylineCharacter::OnResetTargetsKey);
			EIC->BindAction(InputActions[19], ETriggerEvent::Started, this, &AGreylineCharacter::OnSkill1Key);
			EIC->BindAction(InputActions[20], ETriggerEvent::Started, this, &AGreylineCharacter::OnSkill2Key);
			EIC->BindAction(InputActions[21], ETriggerEvent::Started, this, &AGreylineCharacter::OnFragKey);
			EIC->BindAction(InputActions[22], ETriggerEvent::Started, this, &AGreylineCharacter::OnInteractKey);
			EIC->BindAction(InputActions[23], ETriggerEvent::Started, this, &AGreylineCharacter::OnQuickHealKey);
			EIC->BindAction(InputActions[24], ETriggerEvent::Started, this, &AGreylineCharacter::OnBagKey);
			EIC->BindAction(InputActions[25], ETriggerEvent::Started, this, &AGreylineCharacter::OnMapKey);
			EIC->BindAction(InputActions[26], ETriggerEvent::Started, this, &AGreylineCharacter::OnPauseKey);
			EIC->BindAction(InputActions[27], ETriggerEvent::Started, this, &AGreylineCharacter::OnCycleSandboxGun);
			EIC->BindAction(InputActions[28], ETriggerEvent::Started, this, &AGreylineCharacter::OnCycleAmmoTypeKey);
			EIC->BindAction(InputActions[29], ETriggerEvent::Started, this, &AGreylineCharacter::OnInspectKey);
		}
	}
}

// ==================== 背包与物品操作 ====================

int32 AGreylineCharacter::AddItemToBags(const FInventoryItem& It, bool bPreferRigForConsumables)
{
	if (!HasAuthority()) return 0; // 背包变更只在服务端
	if (It.Stack <= 0) return 0;
	FInventoryItem Copy = It;
	Copy.PosX = -1; Copy.PosY = -1;

	if (bPreferRigForConsumables)
	{
		int32 A = RigBag.AddItemAuto(Copy);
		int32 Left = It.Stack - A;
		if (Left > 0) Left -= MainBag.AddItemAuto(Copy);
		return It.Stack - FMath::Max(0, Left);
	}
	else
	{
		int32 A = MainBag.AddItemAuto(Copy);
		int32 Left = It.Stack - A;
		if (Left > 0) Left -= RigBag.AddItemAuto(Copy);
		return It.Stack - FMath::Max(0, Left);
	}
}

float AGreylineCharacter::GetCarriedWeightKg() const
{
	float W = MainBag.GetTotalWeight() + RigBag.GetTotalWeight();
	for (const AGreylineWeapon* Wp : Weapons)
	{
		if (!Wp) continue;
		FGreylineItemRow R;
		if (GreylineData::FindItemByRef(TEXT("Weapon"), Wp->WeaponId, R)) W += R.weight_kg;
	}
	return W;
}

int64 AGreylineCharacter::GetCarriedLootValue() const
{
	return MainBag.GetTotalSellValue() + RigBag.GetTotalSellValue();
}

int32 AGreylineCharacter::GetReserveAmmoCountForWeapon(AGreylineWeapon* W) const
{
	if (!W) return 0;
	return RigBag.GetAmmoCount(W->Ammo.ammo_id, W->Row.caliber) + MainBag.GetAmmoCount(W->Ammo.ammo_id, W->Row.caliber);
}

int32 AGreylineCharacter::ConsumeBagAmmoForReload(AGreylineWeapon* W, int32 Want)
{
	if (!W || Want <= 0) return 0;
	int32 GotRig = RigBag.ConsumeAmmo(W->Ammo.ammo_id, W->Row.caliber, Want);
	int32 Left = Want - GotRig;
	int32 GotMain = (Left > 0) ? MainBag.ConsumeAmmo(W->Ammo.ammo_id, W->Row.caliber, Left) : 0;
	return GotRig + GotMain;
}

float AGreylineCharacter::GetReloadSpeedMult() const
{
	float Mult = (BoostTimer > 0.f) ? 1.30f : 1.f;
	if (StimReloadTimer > 0.f) Mult *= 1.0f / 0.75f; // 战斗兴奋剂：换弹时间 ×0.75
	return Mult;
}

FInventoryItem* AGreylineCharacter::FindBagItemMutable(const FString& UidStr, FBagGrid*& OutBag)
{
	FGuid G;
	if (!FGuid::Parse(UidStr, G)) { OutBag = nullptr; return nullptr; }
	FBagGrid* Bags[3] = { &MainBag, &RigBag, &SafeBag };
	for (FBagGrid* B : Bags)
	{
		if (FInventoryItem* It = B->FindByUid(G)) { OutBag = B; return It; }
	}
	OutBag = nullptr;
	return nullptr;
}

bool AGreylineCharacter::StartUseMedItemByUid(const FString& UidStr)
{
	if (bDead || bUsingMed) return false;
	if (!HasAuthority())
	{
		// 客户端只发请求：服务端校验存活/Uid/药品类型后推进用药并结算，进度复制回拥有者
		FGuid G;
		if (!FGuid::Parse(UidStr, G)) return false;
		ServerUseMedItem(UidStr);
		return true;
	}
	FBagGrid* Bag = nullptr;
	FInventoryItem* It = FindBagItemMutable(UidStr, Bag);
	if (!It || !Bag || It->Kind != TEXT("Med")) return false;

	const FString Ref = It->RefId;
	// 修复 WO-1000：护甲纳米插板 ARMOR_PLATE 不走回血快键，需经轮盘/专用修甲调用
	if (Ref == TEXT("ARMOR_PLATE")) return false;
	const bool bIsStim = (Ref == TEXT("STIM_SPEED") || Ref == TEXT("STIM_ADREN"));
	const bool bIsPain = (Ref == TEXT("PAIN"));
	const bool bIsSurgery = (Ref == TEXT("SURGERY"));
	const bool bSelfContained = bIsStim || bIsPain || bIsSurgery;
	// 针剂/止疼/手术包即使满血也允许使用；普通药品满血且无流血时拒绝
	if (!bSelfContained && Health >= MaxHealth - 0.5f && !bIsBleeding) return false;

	if (bIsPain) MedUseDuration = 1.5f;
	else if (bIsSurgery) MedUseDuration = 4.5f;
	else if (bIsStim) MedUseDuration = 1.5f;
	else MedUseDuration = (It->HealAmount <= 25.f) ? 1.8f : ((It->HealAmount <= 60.f) ? 3.5f : 5.5f);
	MedUseElapsed = 0.f;
	bUsingMed = true;
	UsingMedUid = It->Uid;
	return true;
}

bool AGreylineCharacter::UseQuickHeal()
{
	if (bDead || bUsingMed) return false;
	if (Health >= MaxHealth - 0.5f && !bIsBleeding) return false;

	FBagGrid* Bags[2] = { &RigBag, &MainBag };
	FInventoryItem* Best = nullptr;
	float BestScore = -1e9f;
	float Need = MaxHealth - Health;
	for (FBagGrid* B : Bags)
	{
		for (FInventoryItem& It : B->Items)
		{
			if (It.Kind != TEXT("Med") || It.RefId == TEXT("ARMOR_PLATE")) continue;
			float Score = -FMath::Abs(It.HealAmount - Need) - It.TotalWeight() * 0.5f;
			if (bIsBleeding && (It.HealAmount <= 25.f || It.HealAmount >= 80.f)) Score += 60.f;
			if (It.HealAmount > Need + 35.f) Score -= 25.f;
			if (Score > BestScore) { BestScore = Score; Best = &It; }
		}
	}
	if (!Best) return false;
	return StartUseMedItemByUid(Best->Uid.ToString());
}

void AGreylineCharacter::FinishMedUse()
{
	if (!HasAuthority()) return; // 用药结算只在服务端
	bUsingMed = false;
	FBagGrid* Bag = nullptr;
	FInventoryItem* It = FindBagItemMutable(UsingMedUid.ToString(), Bag);
	if (!It || !Bag) return;

	const FString Ref = It->RefId;
	if (Ref == TEXT("PAIN"))
	{
		// 止疼药：清除疼痛并免疫 40 秒
		bPainEffect = false;
		PainImmuneTimer = 40.f;
	}
	else if (Ref == TEXT("SURGERY"))
	{
		// 手术包：回血 + 清流血 + 清疼痛 + 免疫 60 秒
		Health = FMath::Min(MaxHealth, Health + It->HealAmount);
		bIsBleeding = false;
		bPainEffect = false;
		PainImmuneTimer = 60.f;
	}
	else if (Ref == TEXT("STIM_SPEED"))
	{
		// 速度针：30 秒移速 +12%
		StimSpeedTimer = 30.f;
	}
	else if (Ref == TEXT("STIM_ADREN"))
	{
		// 战斗兴奋剂：25 秒换弹时间 ×0.75
		StimReloadTimer = 25.f;
	}
	else
	{
		Health = FMath::Min(MaxHealth, Health + It->HealAmount);
		if (It->HealAmount <= 25.f || It->HealAmount >= 80.f) bIsBleeding = false;
	}

	USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_Heal.S_Heal"));
	if (Snd) UGameplayStatics::PlaySound2D(this, Snd, 0.8f, 1.f);

	It->Stack -= 1;
	if (It->Stack <= 0) Bag->RemoveByUid(It->Uid);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] med use finished player=%s ref=%s health=%.1f"), *GetName(), *Ref, Health);
}

bool AGreylineCharacter::UseSelectedBagItem()
{
	return StartUseMedItemByUid(SelectedBagItemUidStr);
}

bool AGreylineCharacter::MoveSelectedBagItemToSafe()
{
	if (!HasAuthority())
	{
		if (SelectedBagItemUidStr.IsEmpty()) return false;
		ServerMoveBagItemToSafe(SelectedBagItemUidStr);
		SelectedBagItemUidStr = TEXT("");
		return true;
	}
	FGuid G;
	if (!FGuid::Parse(SelectedBagItemUidStr, G)) return false;
	for (FBagGrid* B : TArray<FBagGrid*>{ &MainBag, &RigBag })
	{
		const FInventoryItem* Found = B->FindByUid(G);
		if (!Found) continue;
		FInventoryItem ToMove = *Found;
		ToMove.PosX = -1; ToMove.PosY = -1;
		FBagGrid SrcCopy = *B;
		FBagGrid SafeCopy = SafeBag;
		SrcCopy.RemoveByUid(G);
		int32 Added = SafeCopy.AddItemAuto(ToMove);
		if (Added != ToMove.Stack) return false;
		*B = SrcCopy;
		SafeBag = SafeCopy;
		SelectedBagItemUidStr = TEXT("");
		USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_Loot.S_Loot"));
		if (Snd) UGameplayStatics::PlaySound2D(this, Snd, 0.6f, 1.f);
		return true;
	}
	return false;
}

bool AGreylineCharacter::MoveSelectedBagItemToMain()
{
	if (!HasAuthority())
	{
		if (SelectedBagItemUidStr.IsEmpty()) return false;
		ServerMoveBagItemToMain(SelectedBagItemUidStr);
		SelectedBagItemUidStr = TEXT("");
		return true;
	}
	FGuid G;
	if (!FGuid::Parse(SelectedBagItemUidStr, G)) return false;
	FBagGrid* Src = nullptr;
	if (SafeBag.FindByUid(G)) Src = &SafeBag;
	else if (RigBag.FindByUid(G)) Src = &RigBag;
	if (!Src) return false;

	const FInventoryItem* Found = Src->FindByUid(G);
	FInventoryItem ToMove = *Found;
	ToMove.PosX = -1; ToMove.PosY = -1;
	FBagGrid SrcCopy = *Src;
	FBagGrid MainCopy = MainBag;
	SrcCopy.RemoveByUid(G);
	int32 Added = MainCopy.AddItemAuto(ToMove);
	if (Added != ToMove.Stack) return false;
	*Src = SrcCopy;
	MainBag = MainCopy;
	return true;
}

bool AGreylineCharacter::DropSelectedBagItem()
{
	if (!HasAuthority())
	{
		if (SelectedBagItemUidStr.IsEmpty()) return false;
		ServerDropBagItem(SelectedBagItemUidStr);
		SelectedBagItemUidStr = TEXT("");
		return true;
	}
	FGuid G;
	if (!FGuid::Parse(SelectedBagItemUidStr, G)) return false;
	FInventoryItem Drop;
	bool bFound = false;
	for (FBagGrid* B : TArray<FBagGrid*>{ &MainBag, &RigBag, &SafeBag })
	{
		if (B->FindByUid(G)) { Drop = *B->FindByUid(G); B->RemoveByUid(G); bFound = true; break; }
	}
	if (!bFound) return false;

	FActorSpawnParameters SP;
	FVector Loc = GetActorLocation() + GetActorForwardVector() * 110.f + FVector(0, 0, 10.f);
	AGreylineLootContainer* Box = GetWorld()->SpawnActor<AGreylineLootContainer>(AGreylineLootContainer::StaticClass(), Loc, FRotator::ZeroRotator, SP);
	if (Box)
	{
		Box->bIsCorpseBox = true;
		Box->ConfigureLoot(TEXT("丢弃的物品包"), TEXT(""), 1);
		Box->Items.Reset();
		Box->bItemsPopulated = true;
		Box->AddDeathLootItems(TArray<FInventoryItem>{ Drop }, false);
	}
	SelectedBagItemUidStr = TEXT("");
	return true;
}

// ==================== 伤害与结算 ====================

void AGreylineCharacter::PushDamageLogEntry(const FGreylineDamageLogEntry& Entry)
{
	DamageLog.Add(Entry);
	while (DamageLog.Num() > 16) DamageLog.RemoveAt(0);
}

void AGreylineCharacter::ApplyIncomingBullet(const FGreylineAmmoRow& Ammo, const FName& Zone, float DistCm, float OptRangeCm, AActor* Attacker)
{
	if (!HasAuthority()) return; // 伤害判定只在服务端
	if (bDead || bSandboxInfiniteAmmo) return;

	const FGreylineArmorRow* UseArmor = nullptr;
	float* DurPtr = nullptr;
	if (Zone == TEXT("Head") && bHasHelmet) { UseArmor = &HelmetRow; DurPtr = &HelmetDur; }
	else if (Zone == TEXT("Torso") && bHasVest) { UseArmor = &VestRow; DurPtr = &VestDur; }

	const float DurBefore = DurPtr ? *DurPtr : 0.f;
	bool bPen = false;
	float DurLoss = 0.f;
	float Dmg = GreylineData::ComputeBulletDamage(Ammo, UseArmor, DurBefore, Zone, DistCm, OptRangeCm, bPen, DurLoss);
	if (DamageResistTimer > 0.f) Dmg *= 0.8f; // 支援干员强心激素减伤 20%
	Health = FMath::Max(0.f, Health - Dmg);
	bool bBrokenNow = false;
	if (DurPtr)
	{
		*DurPtr = FMath::Max(0.f, *DurPtr - DurLoss);
		if (DurBefore > 0.f && *DurPtr <= 0.f) bBrokenNow = true;
	}

	// 记录 16 条伤害溯源缓冲（WO-1000，供 Apex 风格 KIA 伤害明细卡）
	{
		FGreylineDamageLogEntry LogEntry;
		if (const AGreylineEnemyAI* Enemy = Cast<AGreylineEnemyAI>(Attacker))
		{
			LogEntry.AttackerName = Enemy->DisplayName;
			LogEntry.FactionLabel = (Enemy->Archetype == 2) ? TEXT("铁砧卫队") : ((Enemy->Archetype == 1 || Enemy->Archetype == 3) ? TEXT("黑曜石 PMC") : TEXT("赫利俄斯安保"));
		}
		else
		{
			LogEntry.AttackerName = Attacker ? Attacker->GetName() : TEXT("未知火力");
			LogEntry.FactionLabel = TEXT("敌方");
		}
		LogEntry.Caliber = Ammo.caliber;
		LogEntry.PenTier = Ammo.pen_tier;
		LogEntry.Zone = Zone;
		LogEntry.HealthDamage = Dmg;
		LogEntry.ArmorDamage = DurPtr ? FMath::Min(DurBefore, DurLoss) : 0.f;
		LogEntry.bPenetrated = bPen;
		LogEntry.bArmorBroken = bBrokenNow;
		LogEntry.TimestampSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		PushDamageLogEntry(LogEntry);
	}

	DamageFlashTimer = 0.38f;
	if (Attacker) LastDamageDirYaw = (Attacker->GetActorLocation() - GetActorLocation()).Rotation().Yaw;
	if (!bIsBleeding && (Zone == TEXT("Limb") || (!bPen && UseArmor))) bIsBleeding = (FMath::FRand() < 0.32f);

	// 疼痛：单次受击 ≥28 或概率触发；免疫期内不再叠加，减速封顶 -8%（在 Tick 速度计算处落地）
	if (PainImmuneTimer <= 0.f && !bPainEffect && (Dmg >= 28.f || FMath::FRand() < 0.25f))
	{
		bPainEffect = true;
	}

	if (Health <= 0.f)
	{
		bDead = true;
		if (AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this))) GM->HandlePlayerKilled(this, Attacker);
	}
}

void AGreylineCharacter::ReceiveDirectExplosionDamage(float Dmg, AActor* Attacker)
{
	if (!HasAuthority()) return;
	if (bDead || bSandboxInfiniteAmmo) return;
	Health = FMath::Max(0.f, Health - Dmg);
	{
		FGreylineDamageLogEntry LogEntry;
		LogEntry.AttackerName = Attacker ? Attacker->GetName() : TEXT("爆炸冲击");
		LogEntry.FactionLabel = TEXT("爆炸");
		LogEntry.Zone = TEXT("Torso");
		LogEntry.HealthDamage = Dmg;
		LogEntry.bIsExplosion = true;
		LogEntry.bPenetrated = true;
		LogEntry.TimestampSec = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
		PushDamageLogEntry(LogEntry);
	}
	DamageFlashTimer = 0.6f;
	if (FMath::FRand() < 0.5f) bIsBleeding = true;
	if (Health <= 0.f)
	{
		bDead = true;
		if (AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this))) GM->HandlePlayerKilled(this, Attacker);
	}
}

void AGreylineCharacter::ApplyRawDamageForTest(float Dmg)
{
	bSandboxInfiniteAmmo = false;
	DamageFlashTimer = 0.38f;
	Health = FMath::Max(0.f, Health - Dmg);
	if (Health <= 0.f && !bDead)
	{
		bDead = true;
		if (AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this))) GM->HandlePlayerKilled(this, nullptr);
	}
}

void AGreylineCharacter::DebugSetAdsForTest(bool bNewHold)
{
	bInputADSHold = bNewHold;
}

float AGreylineCharacter::DebugGetAdsAlpha() const
{
	return CurrentWeapon ? CurrentWeapon->ADSAlpha : -1.f;
}

int32 AGreylineCharacter::DebugGetAmmoInMag() const
{
	return CurrentWeapon ? CurrentWeapon->AmmoInMag : -1;
}

// 供自动化验收调用与真实键位完全相同的处理函数
void AGreylineCharacter::DebugInvokeAction(const FString& ActionName)
{
	if (ActionName == TEXT("sprint_start")) OnSprintStarted();
	else if (ActionName == TEXT("sprint_stop")) OnSprintStopped();
	else if (ActionName == TEXT("slide")) OnCrouchOrSlide();
	else if (ActionName == TEXT("jump")) OnJumpStarted();
	else if (ActionName == TEXT("jump_stop")) OnJumpStopped();
	else if (ActionName == TEXT("reload")) OnReload();
	else if (ActionName == TEXT("fire_mode")) OnFireMode();
	else if (ActionName == TEXT("fire_start")) OnFireStarted();
	else if (ActionName == TEXT("fire_stop")) OnFireStopped();
	else if (ActionName == TEXT("lean_l_start")) OnLeanLeftStart();
	else if (ActionName == TEXT("lean_l_stop")) OnLeanLeftStop();
	else if (ActionName == TEXT("lean_r_start")) OnLeanRightStart();
	else if (ActionName == TEXT("lean_r_stop")) OnLeanRightStop();
	else if (ActionName == TEXT("cycle_gun")) OnCycleSandboxGun();
	else if (ActionName == TEXT("mobility_start")) DebugStartMobilityTest();
	else if (ActionName == TEXT("mobility_next")) DebugAdvanceMobilityTest();
	else if (ActionName == TEXT("damage_arc"))
	{
		DamageFlashTimer = 6.0f;
		float BaseYaw = GetController() ? GetController()->GetControlRotation().Yaw : GetActorRotation().Yaw;
		LastDamageDirYaw = BaseYaw + 12.f;
		Health = FMath::Max(15.f, Health - 18.f);
	}
}
void AGreylineCharacter::RecordTargetDamage(float Damage, bool bHead, bool bKilled, float KillTtk)
{
	LastDamageDealt = Damage;
	if (bKilled)
	{
		LastKillTTK = KillTtk;
		if (CurrentWeapon) CurrentWeapon->LastKillTTK = KillTtk;
	}
	HitMarkerTimer = 0.16f;
	bHitMarkerKill = bKilled;
}

void AGreylineCharacter::NotifyPlayerKill(const FString& VictimName)
{
	TotalKills++;
	UE_LOG(LogTemp, Display, TEXT("Player eliminated %s (total kills=%d)"), *VictimName, TotalKills);
	for (TActorIterator<AGreylineRaidState> It(GetWorld()); It; ++It)
	{
		It->KillsByPlayer++;
		It->PushKillFeed(FString::Printf(TEXT("你 [淘汰了] %s"), *VictimName));
	}
}

// ==================== 干员技能与手雷 ====================

float AGreylineCharacter::GetSkill1CdMax() const
{
	FGreylineOperatorSpec S;
	return GreylineData::FindOperator(OperatorId, S) ? S.skill1_cd : 18.f;
}
float AGreylineCharacter::GetSkill2CdMax() const
{
	FGreylineOperatorSpec S;
	return GreylineData::FindOperator(OperatorId, S) ? S.skill2_cd : 20.f;
}

bool AGreylineCharacter::CastSkill1()
{
	if (bDead || bInLobbyPreRaid || Skill1Cd > 0.f) return false;
	Skill1Cd = GetSkill1CdMax();

	if (OperatorId == TEXT("OP_MEDIC"))
	{
		Health = FMath::Min(MaxHealth, Health + 35.f);
		bIsBleeding = false;
		RegenTimer = 4.f;
		RegenPerSec = 8.f;
	}
	else if (OperatorId == TEXT("OP_RECON"))
	{
		ReconPulseTimer = 8.f;
	}
	else if (OperatorId == TEXT("OP_ENGINEER"))
	{
		// 工程·磐石：正前方 330cm 生成 3.6m×1.4m×0.4m 碰撞矮墙，20 秒后销毁
		FVector CamLoc, CamDir;
		GetAimViewPoint(CamLoc, CamDir);
		const FVector Fwd = CamDir.GetSafeNormal2D();
		FVector Loc = GetActorLocation() + Fwd * 330.f + FVector(0.f, 0.f, 70.f);
		FActorSpawnParameters SP;
		SP.Owner = this;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Barrier = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), Loc, FRotator::ZeroRotator, SP);
		if (Barrier)
		{
			Barrier->SetActorRotation(FRotator(0.f, GetActorRotation().Yaw, 0.f));
			UStaticMeshComponent* BlockMesh = NewObject<UStaticMeshComponent>(Barrier, TEXT("BarrierMesh"));
			BlockMesh->SetupAttachment(Barrier->GetRootComponent());
			BlockMesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube")));
			BlockMesh->SetRelativeScale3D(FVector(0.4f, 3.6f, 1.4f));
			if (UMaterialInterface* BMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_SteelDark.M_SteelDark"))) BlockMesh->SetMaterial(0, BMat);
			BlockMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			BlockMesh->SetCollisionResponseToAllChannels(ECollisionResponse::ECR_Block);
			BlockMesh->RegisterComponent();
			DeployedBarriers.Add(Barrier);
			BarrierTimers.Add(20.f);
		}
	}
	else if (OperatorId == TEXT("OP_SUPPORT"))
	{
		// 支援·长风：立即回血 35 + 清流血疼痛 + 8 秒每秒回 4 点
		Health = FMath::Min(MaxHealth, Health + 35.f);
		bIsBleeding = false;
		bPainEffect = false;
		RegenTimer = 8.f;
		RegenPerSec = 4.f;
	}
	else if (OperatorId == TEXT("OP_SHADOW"))
	{
		// 渗透·夜枭：12 秒移速 +15% 且脚步无声
		ShadowStealthTimer = 12.f;
	}
	else
	{
		BoostTimer = 6.f;
	}
	return true;
}

bool AGreylineCharacter::CastSkill2()
{
	if (bDead || bInLobbyPreRaid || Skill2Cd > 0.f) return false;
	Skill2Cd = GetSkill2CdMax();

	FVector CamLoc, CamDir;
	GetAimViewPoint(CamLoc, CamDir);

	if (OperatorId == TEXT("OP_RECON"))
	{
		AGreylineGrenade* G = GetWorld()->SpawnActor<AGreylineGrenade>(AGreylineGrenade::StaticClass(), CamLoc + CamDir * 60.f, FRotator::ZeroRotator);
		if (G) G->InitGrenade(CamDir * 1450.f + FVector(0, 0, 180.f), this, true);
	}
	else if (OperatorId == TEXT("OP_MEDIC"))
	{
		FVector Right = FVector::CrossProduct(FVector::UpVector, CamDir).GetSafeNormal();
		FVector Center = GetActorLocation() + CamDir.GetSafeNormal2D() * 850.f;
		for (int32 i = -1; i <= 1; ++i)
		{
			AGreylineSmokeVolume* S = GetWorld()->SpawnActor<AGreylineSmokeVolume>(AGreylineSmokeVolume::StaticClass(), Center + Right * (i * 700.f), FRotator::ZeroRotator);
			if (S) S->InitSmoke(18.f, 650.f);
		}
	}
	else if (OperatorId == TEXT("OP_ENGINEER"))
	{
		// 工程·磐石：遥控高爆雷，延时 1.2 秒在前方爆炸，范围伤害附近 AI
		FVector BlastLoc = CamLoc + CamDir * 600.f;
		DelayedBlasts.Add({ BlastLoc, 1.2f });
	}
	else if (OperatorId == TEXT("OP_SUPPORT"))
	{
		// 支援·长风：强心激素——20 秒加速、15 秒换弹强化、15 秒减伤 20%
		StimSpeedTimer = 20.f;
		StimReloadTimer = 15.f;
		DamageResistTimer = 15.f;
	}
	else if (OperatorId == TEXT("OP_SHADOW"))
	{
		// 渗透·夜枭：电磁脉冲——28 米内所有 AI 闪白眩晕 5 秒并被侦察标记
		const FVector SelfLoc = GetActorLocation();
		for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
		{
			if (It->IsDeadFlag()) continue;
			if (FVector::Dist(SelfLoc, It->GetActorLocation()) <= 2800.f)
			{
				It->ApplyFlashStun(5.f);
			}
		}
		ReconPulseTimer = 12.f;
	}
	else
	{
		FVector LandPt = CamLoc + CamDir * 900.f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(SmokeTrace), true);
		Params.AddIgnoredActor(this);
		GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, LandPt, ECC_Visibility, Params);
		FVector SmokePos = Hit.bBlockingHit ? (Hit.ImpactPoint - CamDir * 100.f) : LandPt;
		AGreylineSmokeVolume* S = GetWorld()->SpawnActor<AGreylineSmokeVolume>(AGreylineSmokeVolume::StaticClass(), SmokePos, FRotator::ZeroRotator);
		if (S) S->InitSmoke(18.f, 600.f);
	}
	return true;
}

bool AGreylineCharacter::ThrowFragGrenade()
{
	if (bDead || bInLobbyPreRaid || IsUiModalOpen()) return false;
	if (GrenadeCount <= 0 && !bSandboxInfiniteAmmo) return false;
	if (!bSandboxInfiniteAmmo) GrenadeCount--;

	FVector CamLoc, CamDir;
	GetAimViewPoint(CamLoc, CamDir);
	AGreylineGrenade* G = GetWorld()->SpawnActor<AGreylineGrenade>(AGreylineGrenade::StaticClass(), CamLoc + CamDir * 60.f, FRotator::ZeroRotator);
	if (G) G->InitGrenade(CamDir * 1550.f + FVector(0, 0, 220.f), this, false);
	return true;
}

// ==================== UI 与搜刮交互 ====================

void AGreylineCharacter::CloseAllUI()
{
	if (bInLobbyPreRaid || bDead || UiMode == 6) return;
	UiMode = 0;
	OpenedContainer = nullptr;
	SearchingContainer = nullptr;
	EndInspect();
}

void AGreylineCharacter::ToggleInventoryUI()
{
	if (bDead || bInLobbyPreRaid) return;
	if (UiMode == 2 || UiMode == 3) UiMode = 0;
	else { UiMode = 2; OpenedContainer = nullptr; }
}

void AGreylineCharacter::ToggleMapUI()
{
	if (bDead || bInLobbyPreRaid) return;
	if (UiMode == 4) UiMode = 0;
	else UiMode = 4;
}

void AGreylineCharacter::TogglePauseUI()
{
	if (bInLobbyPreRaid) return;
	if (UiMode == 0) UiMode = 5;
	else if (UiMode != 6) CloseAllUI();
}

void AGreylineCharacter::OpenLootUIFor(AGreylineLootContainer* C)
{
	if (!C) return;
	C->bSearched = true;
	OpenedContainer = C;
	SearchingContainer = nullptr;
	bIsSliding = false;
	UiMode = 3;
}

bool AGreylineCharacter::InteractSearch()
{
	if (bDead || bInLobbyPreRaid) return false;
	if (UiMode != 0) { CloseAllUI(); return true; }

	TArray<AActor*> Switches;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineSwitch::StaticClass(), Switches);
	for (AActor* A : Switches)
	{
		if (AGreylineSwitch* SW = Cast<AGreylineSwitch>(A))
		{
			if (FVector::Dist(GetActorLocation(), SW->GetActorLocation()) < 320.f && !SW->bActivated)
			{
				if (HasAuthority()) SW->ActivateSwitch(this); else ServerActivateSwitch(SW);
				return true;
			}
		}
	}

	// 活动交互优先：钥匙门刷卡 / 破译站 / 空投箱等，消费了交互即返回
	if (GreylineActivities::TryInteractNearest(GetWorld(), this, 400.f)) return true;

	// 正在搜刮读条时，玩家没走远（450cm 内）不切换目标打断
	if (SearchingContainer && FVector::Dist(GetActorLocation(), SearchingContainer->GetActorLocation()) < 450.f) return true;

	AGreylineLootContainer* Best = nullptr;
	float BestScore = 1e9f;
	FVector CamLoc, CamDir;
	GetAimViewPoint(CamLoc, CamDir);
	TArray<AActor*> Boxes;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineLootContainer::StaticClass(), Boxes);
	for (AActor* A : Boxes)
	{
		AGreylineLootContainer* B = Cast<AGreylineLootContainer>(A);
		if (!B || B->Items.Num() == 0) continue;
		FVector To = B->GetActorLocation() - GetActorLocation();
		float D = To.Size();
		if (D > 360.f) continue;
		float Dot = FVector::DotProduct(CamDir, To.GetSafeNormal());
		float Score = D - Dot * 80.f;
		if (Score < BestScore) { BestScore = Score; Best = B; }
	}
	if (!Best) return false;

	if (Best->bSearched) OpenLootUIFor(Best);
	else { SearchingContainer = Best; SearchTimer = 0.f; }
	return true;
}

void AGreylineCharacter::FinishSearchContainer()
{
	AGreylineLootContainer* C = SearchingContainer;
	SearchingContainer = nullptr;
	if (!C) return;
	LootContainersSearchedCount++;
	USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_Loot.S_Loot"));
	if (Snd) UGameplayStatics::PlaySound2D(this, Snd, 0.85f, 1.f);
	OpenLootUIFor(C);
}

FString AGreylineCharacter::GetNearbyInteractHint() const
{
	if (bDead || bInLobbyPreRaid || IsUiModalOpen()) return TEXT("");

	FString ActivityPrompt = GreylineActivities::GetNearestInteractPrompt(GetWorld(), const_cast<AGreylineCharacter*>(this), 400.f);
	if (!ActivityPrompt.IsEmpty()) return ActivityPrompt;

	FVector CamLoc, CamDir;
	GetAimViewPoint(CamLoc, CamDir);
	AGreylineLootContainer* Best = nullptr;
	float BestScore = 1e9f;
	TArray<AActor*> Boxes;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineLootContainer::StaticClass(), Boxes);
	for (AActor* A : Boxes)
	{
		AGreylineLootContainer* B = Cast<AGreylineLootContainer>(A);
		if (!B || B->Items.Num() == 0) continue;
		float D = FVector::Dist(GetActorLocation(), B->GetActorLocation());
		if (D > 360.f) continue;
		FVector To = B->GetActorLocation() - GetActorLocation();
		float Dot = FVector::DotProduct(CamDir, To.GetSafeNormal());
		float Score = D - Dot * 80.f;
		if (Score < BestScore) { BestScore = Score; Best = B; }
	}
	if (Best)
	{
		return Best->bSearched ? TEXT("[F] 打开装备包/物资箱") : FString::Printf(TEXT("[F] 搜刮 %s"), *Best->ContainerTitle);
	}

	TArray<AActor*> Switches;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineSwitch::StaticClass(), Switches);
	for (AActor* A : Switches)
	{
		if (AGreylineSwitch* SW = Cast<AGreylineSwitch>(A))
		{
			if (!SW->bActivated && FVector::Dist(GetActorLocation(), SW->GetActorLocation()) < 320.f)
				return TEXT("[F] 拉闸开启撤离");
		}
	}
	return TEXT("");
}

void AGreylineCharacter::EquipWeaponSlot(int32 SlotIndex)
{
	EndInspect();
	if (!HasAuthority())
	{
		ServerEquipWeaponSlot(SlotIndex);
		if (Weapons.IsValidIndex(SlotIndex) && Weapons[SlotIndex])
		{
			for (int32 i = 0; i < Weapons.Num(); ++i)
			{
				if (!Weapons[i]) continue;
				Weapons[i]->SetActorHiddenInGame(i != SlotIndex || bInLobbyPreRaid);
				Weapons[i]->SetActorTickEnabled(i == SlotIndex);
			}
			CurrentWeapon = Weapons[SlotIndex];
			ActiveWeaponIdx = SlotIndex;
		}
		return;
	}
	int32 TargetIdx = (Weapons.IsValidIndex(SlotIndex) && Weapons[SlotIndex]) ? SlotIndex : -1;
	if (TargetIdx < 0)
	{
		for (int32 i = 0; i < Weapons.Num(); ++i)
		{
			if (Weapons[i]) { TargetIdx = i; break; }
		}
	}
	if (TargetIdx < 0)
	{
		CurrentWeapon = nullptr;
		ActiveWeaponIdx = -1;
		return;
	}
	ActiveWeaponIdx = TargetIdx;
	for (int32 i = 0; i < Weapons.Num(); ++i)
	{
		if (!Weapons[i]) continue;
		bool bActive = (i == TargetIdx);
		Weapons[i]->ReleaseTrigger();
		Weapons[i]->SetADS(false);
		Weapons[i]->SetActorHiddenInGame(!bActive || bInLobbyPreRaid);
		Weapons[i]->SetActorTickEnabled(bActive);
	}
	CurrentWeapon = Weapons[TargetIdx];
}

void AGreylineCharacter::SwitchFeelPreset()
{
	for (AGreylineWeapon* W : Weapons) if (W) W->TogglePreset();
}

void AGreylineCharacter::ToggleMovingTargets()
{
	bMovingTargetsEnabled = !bMovingTargetsEnabled;
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineTargetDummy::StaticClass(), Found);
	for (AActor* A : Found) if (AGreylineTargetDummy* D = Cast<AGreylineTargetDummy>(A)) D->bMovingTargetsEnabled = bMovingTargetsEnabled;
}

void AGreylineCharacter::ResetRangeTargets()
{
	LastKillTTK = -1.f;
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineTargetDummy::StaticClass(), Found);
	for (AActor* A : Found) if (AGreylineTargetDummy* D = Cast<AGreylineTargetDummy>(A)) D->ResetTarget();
	for (AGreylineWeapon* W : Weapons) if (W) { W->ShotsFired = 0; W->ShotsHit = 0; W->Headshots = 0; W->Kills = 0; W->LastKillTTK = -1.f; }
}

void AGreylineCharacter::DebugTeleport(float X, float Y, float Z)
{
	SetActorLocation(FVector(X, Y, Z), false, nullptr, ETeleportType::TeleportPhysics);
}

void AGreylineCharacter::DebugAimAt(float X, float Y, float Z)
{
	FVector Eye = FirstPersonCamera->GetComponentLocation();
	FRotator R = (FVector(X, Y, Z) - Eye).Rotation();
	if (AController* C = GetController()) C->SetControlRotation(R);
	ViewKickOffset = FVector2D::ZeroVector;
	FirstPersonCamera->SetRelativeRotation(FRotator(R.Pitch, 0.f, 0.f));
}

void AGreylineCharacter::DebugSetYawPitch(float Yaw, float Pitch)
{
	FRotator R(Pitch, Yaw, 0.f);
	if (AController* C = GetController()) C->SetControlRotation(R);
	ViewKickOffset = FVector2D::ZeroVector;
}

void AGreylineCharacter::DebugGiveItem(const FString& ItemId, int32 Count)
{
	FGreylineItemRow R;
	if (!GreylineData::FindItem(ItemId, R)) return;
	FInventoryItem It = GreylineData::MakeItem(R, FMath::Max(1, Count));
	AddItemToBags(It, It.Kind == TEXT("Ammo") || It.Kind == TEXT("Med"));
}

bool AGreylineCharacter::DebugFireSingleShot()
{
	if (!CurrentWeapon || bDead || IsUiModalOpen()) return false;
	CurrentWeapon->ExecuteSingleShot(this);
	return true;
}

bool AGreylineCharacter::DebugActivateNearestSwitch()
{
	float BestD = 1e9f;
	AGreylineSwitch* Best = nullptr;
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineSwitch::StaticClass(), Found);
	for (AActor* A : Found)
	{
		float D = FVector::Dist(GetActorLocation(), A->GetActorLocation());
		if (D < BestD) { BestD = D; Best = Cast<AGreylineSwitch>(A); }
	}
	if (Best) { Best->ActivateSwitch(this); return true; }
	return false;
}

void AGreylineCharacter::DebugOpenLootModalFirst()
{
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), AGreylineLootContainer::StaticClass(), Found);
	if (Found.Num() > 0)
	{
		if (AGreylineLootContainer* C = Cast<AGreylineLootContainer>(Found[0])) OpenLootUIFor(C);
	}
}

float AGreylineCharacter::GetSearchProgress01() const { return SearchingContainer ? FMath::Clamp(SearchTimer / FMath::Max(0.1f, SearchingContainer->SearchTimeSec), 0.f, 1.f) : -1.f; }

float AGreylineCharacter::GetBaseFOV() const
{
	if (const AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this)))
	{
		if (!FMath::IsNearlyEqual(GM->FovSetting, 95.f)) return GM->FovSetting;
	}
	return 95.f;
}

// ==================== 弹种切换 / 检视 / 状态文本 ====================

void AGreylineCharacter::CycleAmmoType()
{
	if (bDead || bInLobbyPreRaid || IsUiModalOpen()) return;
	if (!CurrentWeapon) return;
	const FString Caliber = CurrentWeapon->Row.caliber;
	if (Caliber.IsEmpty()) return;

	const FString CurId = CurrentWeapon->Ammo.ammo_id;
	TArray<FGreylineAmmoRow> AllAmmo;
	auto Collect = [&](const FBagGrid& B)
	{
		for (const FInventoryItem& It : B.Items)
		{
			if (It.Kind != TEXT("Ammo")) continue;
			FGreylineAmmoRow AR;
			bool bFound = GreylineData::FindAmmo(It.RefId, AR);
			if (!bFound) bFound = GreylineData::FindAmmo(It.ItemId, AR);
			if (!bFound || AR.caliber != Caliber) continue;
			bool bDup = false;
			for (const FGreylineAmmoRow& E : AllAmmo) if (E.ammo_id == AR.ammo_id) { bDup = true; break; }
			if (!bDup) AllAmmo.Add(AR);
		}
	};
	Collect(RigBag);
	Collect(MainBag);

	if (AllAmmo.Num() <= 1)
	{
		QuickHintText = TEXT("备弹中没有其他弹种");
		QuickHintTimer = 3.f;
		return;
	}
	AllAmmo.Sort([](const FGreylineAmmoRow& A, const FGreylineAmmoRow& B) { return A.pen_tier < B.pen_tier; });
	int32 CurIdx = AllAmmo.IndexOfByPredicate([&](const FGreylineAmmoRow& A) { return A.ammo_id == CurId; });
	int32 NextIdx = (CurIdx == INDEX_NONE) ? 0 : ((CurIdx + 1) % AllAmmo.Num());
	const FString NewId = AllAmmo[NextIdx].ammo_id;
	CurrentWeapon->SetAmmoType(NewId);
	ManualAmmoHoldTimer = 25.f;
	QuickHintText = FString::Printf(TEXT("切换弹种：%s"), *NewId);
	QuickHintTimer = 3.f;
}

void AGreylineCharacter::OnCycleAmmoTypeKey() { CycleAmmoType(); }

void AGreylineCharacter::StartInspectBestLoot()
{
	if (bDead || bInLobbyPreRaid) return;
	FInventoryItem* Best = nullptr;
	bool bBestLoot = false;
	auto Scan = [&](FBagGrid& B)
	{
		for (FInventoryItem& It : B.Items)
		{
			const bool bIsLoot = (It.Kind == TEXT("Loot"));
			if (!Best) { Best = &It; bBestLoot = bIsLoot; continue; }
			if (bIsLoot && !bBestLoot) { Best = &It; bBestLoot = true; continue; }
			if (bIsLoot == bBestLoot && It.TotalSellValue() > Best->TotalSellValue()) Best = &It;
		}
	};
	Scan(MainBag);
	Scan(RigBag);
	Scan(SafeBag);
	if (!Best) return;

	EndInspect();
	InspectedItem = *Best;
	InspectItemTimer = 5.f;

	// 悬浮展示藏品：八面晶核 + 悬浮外框 + 全息底座光环，位于镜头左前方（右侧留给估值卡片）
	FVector CamLoc, CamDir;
	GetAimViewPoint(CamLoc, CamDir);
	FVector Right = FVector::CrossProduct(FVector::UpVector, CamDir).GetSafeNormal();
	FVector Pos = CamLoc + CamDir * 85.f + Right * (-20.f) + FVector(0.f, 0.f, 4.f);
	FActorSpawnParameters SP;
	SP.Owner = this;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	InspectActor = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Pos, FRotator::ZeroRotator, SP);
	if (InspectActor && InspectActor->GetRootComponent()) InspectActor->GetRootComponent()->SetMobility(EComponentMobility::Movable);
	if (InspectActor)
	{
		USceneComponent* Root = InspectActor->GetRootComponent();
		const bool bRed = (InspectedItem.Rarity == TEXT("Red"));
		const FLinearColor GlowC = bRed ? FLinearColor(1.f, 0.18f, 0.12f) : FLinearColor(0.2f, 0.85f, 1.f);
		UMaterialInterface* CrystalGlow = GreylineApex::Glow(InspectActor, GlowC, 0.85f);
		UMaterialInterface* GoldFrame = bRed ? GreylineApex::TintMetal(InspectActor, FLinearColor(0.85f, 0.58f, 0.18f), 0.85f, 0.24f)
			: GreylineApex::TintMetal(InspectActor, FLinearColor(0.62f, 0.70f, 0.80f), 0.85f, 0.24f);
		UMaterialInterface* DarkBase = GreylineApex::TintMetal(InspectActor, FLinearColor(0.08f, 0.10f, 0.13f), 0.7f, 0.32f);

		auto AddI = [&](UStaticMesh* M, UMaterialInterface* Mat, FVector Loc, FVector Scl, FRotator Rot = FRotator::ZeroRotator)
		{
			UStaticMeshComponent* C = GreylineApex::Part(InspectActor, Root, M, Mat, Loc, Scl, Rot, true, false);
			return C;
		};
		UStaticMesh* Cone = GreylineApex::MeshCone();
		UStaticMesh* Cube = GreylineApex::MeshCube();
		UStaticMesh* Cyl = GreylineApex::MeshCyl();
		// 上锥 + 下倒锥底面贴合在 Z=0，组成闭合的八角双锥晶核（饱和度深红宝石，不冲成粉白）
		if (Cone)
		{
			AddI(Cone, CrystalGlow, FVector(0.f, 0.f, 3.2f), FVector(0.075f, 0.075f, 0.064f));
			AddI(Cone, CrystalGlow, FVector(0.f, 0.f, -3.2f), FVector(0.075f, 0.075f, 0.064f), FRotator(180.f, 0.f, 0.f));
		}
		else
		{
			AddI(Cyl, CrystalGlow, FVector(0.f, 0.f, 0.f), FVector(0.08f, 0.08f, 0.12f));
		}
		// 深枪铁细方框外护架 + 四个金角短卡扣
		const float FX = 5.4f, FZ = 8.2f;
		AddI(Cube, DarkBase, FVector(0.f, 0.f, FZ), FVector(0.118f, 0.008f, 0.008f));
		AddI(Cube, DarkBase, FVector(0.f, 0.f, -FZ), FVector(0.118f, 0.008f, 0.008f));
		AddI(Cube, DarkBase, FVector(-FX, 0.f, 0.f), FVector(0.008f, 0.008f, 0.172f));
		AddI(Cube, DarkBase, FVector(FX, 0.f, 0.f), FVector(0.008f, 0.008f, 0.172f));
		for (float Sx : {-1.f, 1.f})
		{
			for (float Sz : {-1.f, 1.f})
			{
				AddI(Cube, GoldFrame, FVector(Sx * FX, -0.002f, Sz * FZ), FVector(0.02f, 0.01f, 0.02f));
			}
		}
		// 悬浮全息底座光盘
		AddI(Cyl, DarkBase, FVector(0.f, 0.f, -10.5f), FVector(0.10f, 0.10f, 0.012f));
		AddI(Cyl, CrystalGlow, FVector(0.f, 0.f, -9.8f), FVector(0.075f, 0.075f, 0.004f));
	}
}

void AGreylineCharacter::EndInspect()
{
	InspectItemTimer = 0.f;
	if (InspectActor)
	{
		InspectActor->Destroy();
		InspectActor = nullptr;
	}
}

void AGreylineCharacter::TickInspect(float DeltaTime)
{
	if (InspectItemTimer <= 0.f) return;
	InspectItemTimer = FMath::Max(0.f, InspectItemTimer - DeltaTime);
	if (InspectActor)
	{
		FVector CamLoc, CamDir;
		GetAimViewPoint(CamLoc, CamDir);
		FVector Right = FVector::CrossProduct(FVector::UpVector, CamDir).GetSafeNormal();
		FVector Pos = CamLoc + CamDir * 85.f + Right * (-20.f) + FVector(0.f, 0.f, 4.f);
		InspectActor->SetActorLocation(Pos);
		FRotator R = InspectActor->GetActorRotation();
		R.Yaw += DeltaTime * 45.f;
		InspectActor->SetActorRotation(R);
	}
	if (InspectItemTimer <= 0.f) EndInspect();
}

void AGreylineCharacter::TickDelayedBlasts(float DeltaTime)
{
	for (int32 i = DelayedBlasts.Num() - 1; i >= 0; --i)
	{
		DelayedBlasts[i].Timer -= DeltaTime;
		if (DelayedBlasts[i].Timer > 0.f) continue;
		const FVector Loc = DelayedBlasts[i].Loc;
		for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
		{
			if (It->IsDeadFlag()) continue;
			if (FVector::Dist(Loc, It->GetActorLocation()) <= 600.f) It->ApplyExplosionDamage(60.f, this);
		}
		AGreylineSmokeVolume* S = GetWorld()->SpawnActor<AGreylineSmokeVolume>(AGreylineSmokeVolume::StaticClass(), Loc, FRotator::ZeroRotator);
		if (S) S->InitSmoke(1.5f, 300.f);
		DelayedBlasts.RemoveAt(i);
	}
}

void AGreylineCharacter::TickBarriers(float DeltaTime)
{
	for (int32 i = DeployedBarriers.Num() - 1; i >= 0; --i)
	{
		if (!DeployedBarriers[i]) continue;
		BarrierTimers[i] -= DeltaTime;
		if (BarrierTimers[i] <= 0.f)
		{
			DeployedBarriers[i]->Destroy();
			DeployedBarriers.RemoveAt(i);
			BarrierTimers.RemoveAt(i);
		}
	}
}

FString AGreylineCharacter::GetStatusSummaryText() const
{
	TArray<FString> Parts;
	if (bIsBleeding) Parts.Add(TEXT("流血中（按H或背包选绷带）"));
	if (bPainEffect) Parts.Add(TEXT("疼痛·移速微降"));
	if (PainImmuneTimer > 0.f) Parts.Add(FString::Printf(TEXT("止痛免疫 %.0fs"), PainImmuneTimer));
	if (StimSpeedTimer > 0.f) Parts.Add(FString::Printf(TEXT("肾上腺素加速 %.0fs"), StimSpeedTimer));
	if (StimReloadTimer > 0.f) Parts.Add(FString::Printf(TEXT("换弹强化 %.0fs"), StimReloadTimer));
	if (DamageResistTimer > 0.f) Parts.Add(FString::Printf(TEXT("减伤 %.0fs"), DamageResistTimer));
	if (ShadowStealthTimer > 0.f) Parts.Add(TEXT("潜行·脚步无声"));
	if (Parts.Num() == 0) Parts.Add(TEXT("健康"));
	return FString::Join(Parts, TEXT(" / "));
}

void AGreylineCharacter::OnInspectKey() { StartInspectBestLoot(); }

void AGreylineCharacter::GetAimViewPoint(FVector& OutLoc, FVector& OutDir) const
{
	OutLoc = FirstPersonCamera->GetComponentLocation();
	OutDir = FirstPersonCamera->GetForwardVector();
}

void AGreylineCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	EnsureInputContextMapped();
	TickNetSelfTest(DeltaTime);

	if (bDead) EndInspect();

	if (ManualAmmoHoldTimer > 0.f) ManualAmmoHoldTimer = FMath::Max(0.f, ManualAmmoHoldTimer - DeltaTime);
	if (HitMarkerTimer > 0.f) HitMarkerTimer = FMath::Max(0.f, HitMarkerTimer - DeltaTime);
	if (FlashScreenTimer > 0.f) FlashScreenTimer = FMath::Max(0.f, FlashScreenTimer - DeltaTime);
	if (ExplosionScreenShake > 0.f) ExplosionScreenShake = FMath::Max(0.f, ExplosionScreenShake - DeltaTime * 2.5f);
	if (DamageFlashTimer > 0.f) DamageFlashTimer = FMath::Max(0.f, DamageFlashTimer - DeltaTime);

	if (Skill1Cd > 0.f) Skill1Cd = FMath::Max(0.f, Skill1Cd - DeltaTime);
	if (Skill2Cd > 0.f) Skill2Cd = FMath::Max(0.f, Skill2Cd - DeltaTime);
	if (BoostTimer > 0.f) BoostTimer = FMath::Max(0.f, BoostTimer - DeltaTime);
	if (ReconPulseTimer > 0.f) ReconPulseTimer = FMath::Max(0.f, ReconPulseTimer - DeltaTime);
	if (PainImmuneTimer > 0.f) PainImmuneTimer = FMath::Max(0.f, PainImmuneTimer - DeltaTime);
	if (StimSpeedTimer > 0.f) StimSpeedTimer = FMath::Max(0.f, StimSpeedTimer - DeltaTime);
	if (StimReloadTimer > 0.f) StimReloadTimer = FMath::Max(0.f, StimReloadTimer - DeltaTime);
	if (DamageResistTimer > 0.f) DamageResistTimer = FMath::Max(0.f, DamageResistTimer - DeltaTime);
	if (ShadowStealthTimer > 0.f) ShadowStealthTimer = FMath::Max(0.f, ShadowStealthTimer - DeltaTime);
	if (QuickHintTimer > 0.f) QuickHintTimer = FMath::Max(0.f, QuickHintTimer - DeltaTime);
	TickDelayedBlasts(DeltaTime);
	TickBarriers(DeltaTime);
	TickInspect(DeltaTime);

	if (SearchingContainer)
	{
		SearchTimer += DeltaTime;
		if (SearchingContainer->Items.Num() == 0) SearchingContainer = nullptr;
		else if (SearchTimer >= SearchingContainer->SearchTimeSec) FinishSearchContainer();
	}

	if (bUsingMed && HasAuthority())
	{
		MedUseElapsed += DeltaTime * (GetVelocity().Size2D() > 280.f ? 0.65f : 1.f);
		if (MedUseElapsed >= MedUseDuration) FinishMedUse();
	}

	if (HasAuthority() && RegenTimer > 0.f)
	{
		RegenTimer -= DeltaTime;
		Health = FMath::Min(MaxHealth, Health + RegenPerSec * DeltaTime);
	}
	if (HasAuthority() && bIsBleeding && !bDead)
	{
		BleedTickAccum += DeltaTime;
		if (BleedTickAccum >= 1.f)
		{
			BleedTickAccum = 0.f;
			Health = FMath::Max(1.f, Health - 2.5f);
		}
	}

	if (bDead)
	{
		if (CurrentWeapon) CurrentWeapon->ReleaseTrigger();
		return;
	}

	// 自动把背包中同口径最高穿深子弹设为当前弹种（胸挂优先，再背包）
	if (ManualAmmoHoldTimer <= 0.f && CurrentWeapon && !CurrentWeapon->bReloading && CurrentWeapon->Row.caliber.Len() > 0)
	{
		FGreylineAmmoRow BestAmmo = CurrentWeapon->Ammo;
		auto CheckBagAmmo = [&](const FBagGrid& B)
		{
			for (const FInventoryItem& It : B.Items)
			{
				if (It.Kind != TEXT("Ammo")) continue;
				FGreylineAmmoRow AR;
				if (GreylineData::FindAmmo(It.RefId, AR) && AR.caliber == CurrentWeapon->Row.caliber && AR.pen_tier > BestAmmo.pen_tier)
				{
					BestAmmo = AR;
				}
			}
		};
		CheckBagAmmo(RigBag);
		CheckBagAmmo(MainBag);
		if (BestAmmo.ammo_id != CurrentWeapon->Ammo.ammo_id) CurrentWeapon->SetAmmoType(BestAmmo.ammo_id);
	}

	float CurrentSpeed = GetVelocity().Size2D();
	float CarriedW = GetCarriedWeightKg();
	float WeightMult = 1.f;
	if (CarriedW > 60.f) WeightMult = 0.67f;
	else if (CarriedW > 40.f) WeightMult = 0.91f - (CarriedW - 40.f) * 0.012f;
	else if (CarriedW > 25.f) WeightMult = 1.f - (CarriedW - 25.f) * 0.006f;

	float ArmorMoveMult = bHasVest ? VestRow.move_speed_mult : 1.f;
	FGreylineOperatorSpec OpSpec;
	float OpSpeedMult = GreylineData::FindOperator(OperatorId, OpSpec) ? OpSpec.speed_mult : 1.f;
	float SpeedBase = 430.f * ArmorMoveMult * WeightMult * OpSpeedMult;

	// 训练中心 +2%/级（每次从基础速度重算，不累积叠加）；针剂/潜行/疼痛分别乘算
	// 修复 WO-1000：疼痛下限 0.90 仅限制疼痛本身，不再抹杀负重与重甲移速惩罚！
	int32 TrainingLv = 0;
	if (const UGreylineProfileSubsystem* P = GetProfile()) TrainingLv = P->TrainingLevel;
	float TrainingMult = 1.f + 0.02f * TrainingLv;
	float StimMult = (StimSpeedTimer > 0.f) ? 1.12f : 1.f;
	float ShadowMult = (ShadowStealthTimer > 0.f) ? 1.15f : 1.f;
	float PainMult = bPainEffect ? FMath::Max(0.90f, 0.92f) : 1.f;
	SpeedBase *= TrainingMult * StimMult * ShadowMult * PainMult;

	bool bUiBlock = IsUiModalOpen() || bInLobbyPreRaid;
	bool bActualSprint = (!bUiBlock && bInputSprint && !bInputADSHold && CarriedW <= 55.f && !bCrouchToggled && !IsCrouched() && CurrentSpeed > 150.f);

	if (SlideTimer > 0.f && !bUiBlock)
	{
		SlideTimer = FMath::Max(0.f, SlideTimer - DeltaTime);
		GetCharacterMovement()->GroundFriction = 1.8f;
		AddMovementInput(SlideDir, 1.f);
		if (SlideTimer <= 0.f)
		{
			bIsSliding = false;
			bCrouchToggled = false;
			UnCrouch();
			GetCharacterMovement()->GroundFriction = 8.f;
		}
	}
	else
	{
		bIsSliding = false;
		GetCharacterMovement()->GroundFriction = 8.f;
	}

	float TargetSpeed = SpeedBase;
	if (bIsSliding) TargetSpeed = 980.f;
	else if (bActualSprint) TargetSpeed = SpeedBase * 1.62f;
	else if (bInputADSHold && !bUiBlock) TargetSpeed = SpeedBase * 0.55f;
	else if (IsCrouched()) TargetSpeed = SpeedBase * 0.50f;
	else if (BoostTimer > 0.f) TargetSpeed = SpeedBase * 1.28f;
	if (bUsingMed) TargetSpeed *= 0.55f;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->MaxWalkSpeed = FMath::FInterpTo(Move->MaxWalkSpeed, TargetSpeed, DeltaTime, 14.f);
	}

	if (CurrentWeapon)
	{
		CurrentWeapon->SetActorHiddenInGame(bInLobbyPreRaid);
		if (!bSandboxInfiniteAmmo) CurrentWeapon->ReserveAmmo = GetReserveAmmoCountForWeapon(CurrentWeapon);
		CurrentWeapon->SetMoveState(CurrentSpeed > 55.f, IsCrouched());
		CurrentWeapon->SetADS(!bUiBlock && bInputADSHold && !bIsSliding);
		CurrentWeapon->SetSprint(bActualSprint || bIsSliding);
		bool bBreathHold = !bUiBlock && bInputSprint && bInputADSHold && BreathStamina > 0.06f;
		CurrentWeapon->SetBreath(bBreathHold);
		if (bBreathHold) BreathStamina = FMath::Max(0.f, BreathStamina - DeltaTime / 5.5f);
		else BreathStamina = FMath::Min(1.f, BreathStamina + DeltaTime / 7.5f);

		float KP = CurrentWeapon->ConsumePendingKickPitch();
		float KY = CurrentWeapon->ConsumePendingKickYaw();
		ViewKickOffset.X = FMath::Clamp(ViewKickOffset.X + KP, -30.f, 26.f);
		ViewKickOffset.Y = FMath::Clamp(ViewKickOffset.Y + KY, -18.f, 18.f);
		float Rec = CurrentWeapon->Row.recoil_recovery_deg_s * CurrentWeapon->GetActivePreset().RecoveryMult;
		ViewKickOffset *= FMath::Exp(-Rec * 0.85f * DeltaTime);

		float TargetFOV = CurrentWeapon->GetCurrentFOV(GetBaseFOV()) + (BoostTimer > 0.f ? 7.f : 0.f) + (bIsSliding ? 6.f : 0.f);
		FirstPersonCamera->FieldOfView = FMath::FInterpTo(FirstPersonCamera->FieldOfView, TargetFOV, DeltaTime, 16.f);
	}

	float TargetEyeZ = (bIsSliding || IsCrouched()) ? (bIsSliding ? 30.f : 42.f) : 64.f;
	float CamRelZ = FMath::FInterpTo(FirstPersonCamera->GetRelativeLocation().Z, TargetEyeZ, DeltaTime, 12.f);

	float TargetLean = bUiBlock ? 0.f : (bInputLeanLeft ? -1.f : (bInputLeanRight ? 1.f : 0.f));
	CurrentLeanAlpha = FMath::FInterpTo(CurrentLeanAlpha, TargetLean, DeltaTime, 10.f);
	float LeanRollDeg = CurrentLeanAlpha * 11.5f + (bIsSliding ? 5.5f : 0.f);
	float LeanOffsetY = CurrentLeanAlpha * -11.f;

	FirstPersonCamera->SetRelativeLocation(FVector(0.f, LeanOffsetY, CamRelZ));

	float T = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	float AdsA = CurrentWeapon ? CurrentWeapon->ADSAlpha : 0.f;
	float BreathAmp = FMath::Lerp(0.14f, 0.015f, (bInputSprint && bInputADSHold) ? 1.f : 0.f) * (0.35f + AdsA);
	float SwayPitch = FMath::Sin(T * 1.8f) * BreathAmp;
	float SwayYaw = FMath::Cos(T * 1.35f) * BreathAmp * 0.7f;

	float ControllerPitch = GetControlRotation().Pitch;
	float Shake = ExplosionScreenShake * FMath::Sin(T * 55.f) * 1.8f;
	FRotator CamLocalRot = FRotator(ControllerPitch + ViewKickOffset.X + SwayPitch + Shake, ViewKickOffset.Y + SwayYaw, LeanRollDeg);
	FirstPersonCamera->SetRelativeRotation(CamLocalRot);
	TickMobilityTest(DeltaTime);
}

void AGreylineCharacter::DebugStartMobilityTest()
{
	MobilityTestResultJson = TEXT("");
	MobilityTestSpeedBefore = 0.f;
	MobilityTestSpeedDuring = 0.f;
	if (bIsSliding) { bIsSliding = false; SlideTimer = 0.f; }
	bCrouchToggled = false;
	UnCrouch();
	bInputSprint = true;
	MobilityTestStep = 0;
}

void AGreylineCharacter::DebugAdvanceMobilityTest()
{
	if (MobilityTestStep == 2) MobilityTestStep = 21;
}

void AGreylineCharacter::TickMobilityTest(float DeltaTime)
{
	if (MobilityTestStep < 0) return;
	auto Speed2D = [this]() {
		FVector V = GetCharacterMovement()->Velocity;
		return FMath::Sqrt(V.X * V.X + V.Y * V.Y);
	};

	if (MobilityTestStep == 0)
	{
		// 屋顶平台起速，同帧立即触发滑铲（不跨帧，避免低帧率下刹车减速度抹掉初速度）
		FVector Origin(0.f, -16500.f, 3452.f);
		SetActorLocation(Origin, false, nullptr, ETeleportType::TeleportPhysics);
		// 四个方向做 25m 障碍检测，选最空旷的方向冲滑
		float BestFree = -1.f, BestYaw = 90.f;
		for (float Yaw : {90.f, 0.f, -90.f, 180.f})
		{
			FVector Dir = FRotator(0.f, Yaw, 0.f).Vector();
			FHitResult Hit;
			FCollisionQueryParams Params; Params.AddIgnoredActor(this);
			bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Origin + FVector(0,0,20.f), Origin + FVector(0,0,20.f) + Dir * 2500.f, ECC_Visibility, Params);
			float FreeD = bHit ? Hit.Distance : 2500.f;
			if (FreeD > BestFree) { BestFree = FreeD; BestYaw = Yaw; }
		}
		if (GetController()) GetController()->SetControlRotation(FRotator(-6.f, BestYaw, 0.f));
		SetActorRotation(FRotator(0.f, BestYaw, 0.f));
		SlideDir = FRotator(0.f, BestYaw, 0.f).Vector();
		GetCharacterMovement()->Velocity = SlideDir * 700.f;
		MobilityTestSpeedBefore = GetVelocity().Size2D();
		bInputSprint = true;
		OnCrouchOrSlide();
		if (bIsSliding)
		{
			SlideTimer = FMath::Max(SlideTimer, 0.65f);
			MobilityTestSpeedDuring = GetVelocity().Size2D();
			MobilityTestStep = 2;
		}
		else
		{
			MobilityTestResultJson = FString::Printf(TEXT("{\"sliding_triggered\":false,\"speed_before\":%.1f}"), MobilityTestSpeedBefore);
			bInputSprint = false;
			MobilityTestStep = -1;
		}
	}
	else if (MobilityTestStep == 2)
	{
		// 保持滑铲推进与姿态供外部截图，外部确认后调 mobility_next 进入跳铲取消
		SlideTimer = FMath::Max(SlideTimer, 0.65f);
		SlideDir = FRotator(0.f, GetActorRotation().Yaw, 0.f).Vector();
		GetCharacterMovement()->Velocity = FVector(SlideDir.X * 980.f, SlideDir.Y * 980.f, 0.f);
		float Sp = GetVelocity().Size2D();
		MobilityTestSpeedDuring = FMath::Max(MobilityTestSpeedDuring, Sp);
		MobilityTestResultJson = FString::Printf(
			TEXT("{\"phase\":\"sliding\",\"speed_before\":%.1f,\"slide_speed\":%.1f,\"is_sliding\":%s,\"eye_rel_z\":%.1f,\"max_walk_speed\":%.1f,\"fov\":%.1f}"),
			MobilityTestSpeedBefore, Sp, bIsSliding ? TEXT("true") : TEXT("false"),
			FirstPersonCamera ? FirstPersonCamera->GetRelativeLocation().Z : -1.f,
			GetCharacterMovement()->MaxWalkSpeed, FirstPersonCamera ? FirstPersonCamera->FieldOfView : 0.f);
	}
	else if (MobilityTestStep == 21)
	{
		MobilityTestWasSlidingAtJump = bIsSliding;
		MobilityTestJumpStartZ = GetActorLocation().Z;
		OnJumpStarted();
		MobilityTestAfterJumpSliding = bIsSliding;
		MobilityTestStep = 22;
	}
	else if (MobilityTestStep == 22)
	{
		// 物理步已推进一帧，测量真实离地状态与抬升高度
		float ZVel = GetCharacterMovement()->Velocity.Z;
		bool bFalling = GetCharacterMovement()->IsFalling();
		float RiseCm = GetActorLocation().Z - MobilityTestJumpStartZ;
		MobilityTestResultJson = FString::Printf(
			TEXT("{\"sliding_triggered\":true,\"speed_before_slide\":%.1f,\"slide_speed_peak\":%.1f,\"jump_cancel_was_sliding\":%s,\"jump_cancel_after_sliding\":%s,\"vel_z_after_jump\":%.1f,\"is_falling_airborne\":%s,\"rise_cm_after_jump\":%.1f}"),
			MobilityTestSpeedBefore, MobilityTestSpeedDuring,
			MobilityTestWasSlidingAtJump ? TEXT("true") : TEXT("false"),
			MobilityTestAfterJumpSliding ? TEXT("true") : TEXT("false"), ZVel,
			bFalling ? TEXT("true") : TEXT("false"), RiseCm);
		bInputSprint = false;
		MobilityTestStep = -1;
	}
}

void AGreylineCharacter::OnMoveForward(const FInputActionValue& Value)
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid || SlideTimer > 0.f) return;
	float V = Value.Get<float>();
	if (!FMath::IsNearlyZero(V)) AddMovementInput(GetActorForwardVector(), V);
}
void AGreylineCharacter::OnMoveRight(const FInputActionValue& Value)
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid || SlideTimer > 0.f) return;
	float V = Value.Get<float>();
	if (!FMath::IsNearlyZero(V)) AddMovementInput(GetActorRightVector(), V);
}
void AGreylineCharacter::OnLookYaw(const FInputActionValue& Value)
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return;
	float V = Value.Get<float>();
	// 修复 WO-1000：精确焦距缩放公式 tan(CurFOV/2) / tan(BaseFOV/2)，配合 bEnableFOVScaling=False 杜绝双重缩放
	const float BaseFovRad = FMath::DegreesToRadians(FMath::Clamp(GetBaseFOV(), 60.f, 120.f) * 0.5f);
	const float CurFovRad = FirstPersonCamera ? FMath::DegreesToRadians(FMath::Clamp(FirstPersonCamera->FieldOfView, 15.f, 120.f) * 0.5f) : BaseFovRad;
	const float FOVScale = FMath::Clamp(FMath::Tan(CurFovRad) / FMath::Max(0.01f, FMath::Tan(BaseFovRad)), 0.15f, 1.25f);
	float SensMult = 1.f;
	if (const AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this))) SensMult = GM->MouseSensitivityMult;
	AddControllerYawInput(V * 0.045f * FOVScale * SensMult);
}
void AGreylineCharacter::OnLookPitch(const FInputActionValue& Value)
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return;
	float V = Value.Get<float>();
	const float BaseFovRad = FMath::DegreesToRadians(FMath::Clamp(GetBaseFOV(), 60.f, 120.f) * 0.5f);
	const float CurFovRad = FirstPersonCamera ? FMath::DegreesToRadians(FMath::Clamp(FirstPersonCamera->FieldOfView, 15.f, 120.f) * 0.5f) : BaseFovRad;
	const float FOVScale = FMath::Clamp(FMath::Tan(CurFovRad) / FMath::Max(0.01f, FMath::Tan(BaseFovRad)), 0.15f, 1.25f);
	float SensMult = 1.f;
	if (const AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(this))) SensMult = GM->MouseSensitivityMult;
	AddControllerPitchInput(V * 0.045f * FOVScale * SensMult);
}

void AGreylineCharacter::OnJumpStarted()
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return;
	if (bIsSliding && SlideTimer > 0.f)
	{
		SlideTimer = 0.f; bIsSliding = false; bCrouchToggled = false; GetCharacterMovement()->GroundFriction = 8.f;
		UnCrouch();
		LaunchCharacter(FVector(0.f, 0.f, 470.f) + GetVelocity().GetSafeNormal2D() * 160.f, true, false);
		return;
	}
	Jump();
}
void AGreylineCharacter::OnJumpStopped() { StopJumping(); }
void AGreylineCharacter::OnFireStarted() { if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return; EndInspect(); if (CurrentWeapon) CurrentWeapon->PullTrigger(); }
void AGreylineCharacter::OnFireStopped() { if (CurrentWeapon) CurrentWeapon->ReleaseTrigger(); }
void AGreylineCharacter::OnADSStarted() { if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return; bInputADSHold = true; }
void AGreylineCharacter::OnADSStopped() { bInputADSHold = false; }
void AGreylineCharacter::OnSprintStarted() { if (bDead || IsUiModalOpen()) return; bInputSprint = true; }
void AGreylineCharacter::OnSprintStopped() { bInputSprint = false; }
void AGreylineCharacter::OnReload() { if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return; if (CurrentWeapon) CurrentWeapon->StartReload(); if (!HasAuthority()) ServerStartReload(); }
void AGreylineCharacter::OnFireMode() { if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return; if (CurrentWeapon) CurrentWeapon->ToggleFireMode(); if (!HasAuthority()) ServerToggleFireMode(); }

void AGreylineCharacter::OnCrouchOrSlide()
{
	if (bDead || IsUiModalOpen() || bInLobbyPreRaid) return;
	float CarriedW = GetCarriedWeightKg();
	float Speed = GetVelocity().Size2D();
	if ((bInputSprint || Speed > 480.f) && Speed > 450.f && CarriedW <= 40.f && !bIsSliding)
	{
		SlideTimer = 0.72f;
		bIsSliding = true;
		SlideDir = GetActorForwardVector().GetSafeNormal2D();
		Crouch();
		bCrouchToggled = true;
	}
	else
	{
		bCrouchToggled = !bCrouchToggled;
		if (bCrouchToggled) Crouch(); else UnCrouch();
	}
}
void AGreylineCharacter::OnLeanLeftStart() { bInputLeanLeft = true; }
void AGreylineCharacter::OnLeanLeftStop() { bInputLeanLeft = false; }
void AGreylineCharacter::OnLeanRightStart() { bInputLeanRight = true; }
void AGreylineCharacter::OnLeanRightStop() { bInputLeanRight = false; }
void AGreylineCharacter::OnSlot1() { if (!bDead && !IsUiModalOpen()) EquipWeaponSlot(0); }
void AGreylineCharacter::OnSlot2() { if (!bDead && !IsUiModalOpen()) EquipWeaponSlot(1); }
void AGreylineCharacter::OnSlot3() { if (!bDead && !IsUiModalOpen()) EquipWeaponSlot(2); }
void AGreylineCharacter::OnPresetKey() { SwitchFeelPreset(); }
void AGreylineCharacter::OnMoveTargetsKey() { if (bSandboxInfiniteAmmo) ToggleMovingTargets(); }
void AGreylineCharacter::OnResetTargetsKey() { if (bSandboxInfiniteAmmo) ResetRangeTargets(); }

TArray<FString> AGreylineCharacter::GetSandboxGunPool() const
{
	static const FString Fixed[] = {
		TEXT("W_AR556"), TEXT("W_M4A1"), TEXT("W_AK762"), TEXT("W_VECTOR"),
		TEXT("W_SR25"), TEXT("W_SMG9"), TEXT("W_P92")
	};
	TArray<FString> Pool;
	for (const FString& Id : Fixed) Pool.Add(Id);
	for (const FGreylineWeaponRow& R : GreylineData::GetWeapons())
	{
		if (!Pool.Contains(R.weapon_id)) Pool.Add(R.weapon_id);
	}
	return Pool;
}

void AGreylineCharacter::OnCycleSandboxGun()
{
	if (!bSandboxInfiniteAmmo || bDead || IsUiModalOpen()) return;
	const TArray<FString> Pool = GetSandboxGunPool();
	if (Pool.Num() == 0) return;
	int32 CurIdx = (Weapons.Num() > 0 && Weapons[0]) ? Pool.IndexOfByKey(Weapons[0]->WeaponId) : INDEX_NONE;
	int32 NextIdx = (CurIdx == INDEX_NONE) ? 0 : ((CurIdx + 1) % Pool.Num());
FString NextId = Pool[NextIdx];
	SpawnWeaponForSlot(0, NextId, TEXT(""));
	EquipWeaponSlot(0);
	UE_LOG(LogTemp, Display, TEXT("Sandbox weapon switched to %s"), *NextId);
}

void AGreylineCharacter::OnSkill1Key() { if (!IsUiModalOpen()) CastSkill1(); }
void AGreylineCharacter::OnSkill2Key() { if (!IsUiModalOpen()) CastSkill2(); }
void AGreylineCharacter::OnFragKey() { ThrowFragGrenade(); }
void AGreylineCharacter::OnInteractKey() { InteractSearch(); }
void AGreylineCharacter::OnQuickHealKey() { UseQuickHeal(); }
void AGreylineCharacter::OnBagKey() { ToggleInventoryUI(); }
void AGreylineCharacter::OnMapKey() { ToggleMapUI(); }
void AGreylineCharacter::OnPauseKey()
{
	if (bInLobbyPreRaid) return;
	TogglePauseUI();
}

// ==================== 联机复制与 RPC ====================

void AGreylineCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineCharacter, Health);
	DOREPLIFETIME(AGreylineCharacter, MaxHealth);
	DOREPLIFETIME(AGreylineCharacter, bIsBleeding);
	DOREPLIFETIME(AGreylineCharacter, GrenadeCount);
	DOREPLIFETIME(AGreylineCharacter, bIsSliding);
	DOREPLIFETIME(AGreylineCharacter, Weapons);
	DOREPLIFETIME(AGreylineCharacter, CurrentWeapon);
	DOREPLIFETIME(AGreylineCharacter, OperatorId);
	DOREPLIFETIME(AGreylineCharacter, bDead);
	DOREPLIFETIME(AGreylineCharacter, bHasVest);
	DOREPLIFETIME(AGreylineCharacter, bHasHelmet);
	DOREPLIFETIME(AGreylineCharacter, VestDur);
	DOREPLIFETIME(AGreylineCharacter, HelmetDur);
	// 背包只复制给拥有者本人，其他玩家看不到你的物资
	DOREPLIFETIME_CONDITION(AGreylineCharacter, MainBag, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(AGreylineCharacter, RigBag, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(AGreylineCharacter, SafeBag, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(AGreylineCharacter, bUsingMed, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(AGreylineCharacter, MedUseElapsed, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(AGreylineCharacter, MedUseDuration, COND_OwnerOnly);
}

void AGreylineCharacter::OnRep_CurrentWeapon()
{
	for (AGreylineWeapon* W : Weapons)
	{
		if (!W) continue;
		const bool bActive = (W == CurrentWeapon);
		W->SetActorHiddenInGame(!bActive || bInLobbyPreRaid);
		W->SetActorTickEnabled(bActive && IsLocallyControlled());
	}
}

void AGreylineCharacter::ServerFireShot_Implementation(FVector Origin, FVector Direction, float AdsAlpha)
{
	if (bDead || !CurrentWeapon) return;
	CurrentWeapon->ServerExecuteShot(this, Origin, Direction, AdsAlpha);
}

void AGreylineCharacter::ServerStartReload_Implementation()
{
	if (bDead || !CurrentWeapon) return;
	CurrentWeapon->StartReload();
}

void AGreylineCharacter::ServerToggleFireMode_Implementation()
{
	if (CurrentWeapon) CurrentWeapon->ToggleFireMode();
}

void AGreylineCharacter::ServerEquipWeaponSlot_Implementation(int32 SlotIndex)
{
	if (bDead) return;
	EquipWeaponSlot(SlotIndex);
}

void AGreylineCharacter::ServerTakeLootItem_Implementation(AGreylineLootContainer* Container, int32 Index)
{
	if (bDead || !Container) return;
	const int32 Taken = Container->TakeItemToPlayer(this, Index);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] take loot player=%s container=%s index=%d taken=%d bagItems=%d"),
		*GetName(), *Container->GetName(), Index, Taken, MainBag.Items.Num() + RigBag.Items.Num());
}

void AGreylineCharacter::ServerTakeAllLoot_Implementation(AGreylineLootContainer* Container)
{
	if (bDead || !Container) return;
	const int32 Taken = Container->TakeAllToPlayer(this);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] take all loot player=%s container=%s taken=%d bagItems=%d"),
		*GetName(), *Container->GetName(), Taken, MainBag.Items.Num() + RigBag.Items.Num());
}

void AGreylineCharacter::ServerDropBagItem_Implementation(const FString& UidStr)
{
	if (bDead) return;
	SelectedBagItemUidStr = UidStr;
	DropSelectedBagItem();
}

void AGreylineCharacter::ServerUseMedItem_Implementation(const FString& UidStr)
{
	FGuid G;
	if (!GreylineModeRules::CanMutateBagItem(bDead, FGuid::Parse(UidStr, G))) return;
	const bool bStarted = StartUseMedItemByUid(UidStr);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] use med player=%s started=%d health=%.1f"), *GetName(), bStarted ? 1 : 0, Health);
}

void AGreylineCharacter::ServerMoveBagItemToSafe_Implementation(const FString& UidStr)
{
	FGuid G;
	if (!GreylineModeRules::CanMutateBagItem(bDead, FGuid::Parse(UidStr, G))) return;
	SelectedBagItemUidStr = UidStr;
	const bool bMoved = MoveSelectedBagItemToSafe();
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] move to safe player=%s moved=%d safeItems=%d mainItems=%d rigItems=%d"),
		*GetName(), bMoved ? 1 : 0, SafeBag.Items.Num(), MainBag.Items.Num(), RigBag.Items.Num());
}

void AGreylineCharacter::ServerMoveBagItemToMain_Implementation(const FString& UidStr)
{
	FGuid G;
	if (!GreylineModeRules::CanMutateBagItem(bDead, FGuid::Parse(UidStr, G))) return;
	SelectedBagItemUidStr = UidStr;
	const bool bMoved = MoveSelectedBagItemToMain();
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] move to main player=%s moved=%d safeItems=%d mainItems=%d rigItems=%d"),
		*GetName(), bMoved ? 1 : 0, SafeBag.Items.Num(), MainBag.Items.Num(), RigBag.Items.Num());
}

void AGreylineCharacter::ServerActivateSwitch_Implementation(AGreylineSwitch* Switch)
{
	if (bDead || !Switch) return;
	if (FVector::Dist(GetActorLocation(), Switch->GetActorLocation()) > 450.f) return;
	Switch->ActivateSwitch(this);
}

void AGreylineCharacter::ClientShotResult_Implementation(bool bHit, bool bKilled)
{
	if (!bHit) return;
	HitMarkerTimer = 0.22f;
	bHitMarkerKill = bKilled;
	USoundBase* HitSnd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_HitMarker.S_HitMarker"));
	if (HitSnd) UGameplayStatics::PlaySound2D(this, HitSnd, 0.55f, 1.f);
	if (bKilled)
	{
		USoundBase* KillSnd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_KillConfirm.S_KillConfirm"));
		if (KillSnd) UGameplayStatics::PlaySound2D(this, KillSnd, 0.85f, 1.f);
	}
}

void AGreylineCharacter::ClientRaidEnded_Implementation(const FString& Reason, const FString& Title)
{
	UiMode = 6;
	QuickHintText = Title;
	QuickHintTimer = 8.f;
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] client raid ended reason=%s title=%s"), *Reason, *Title);
}

void AGreylineCharacter::ServerNetTestTeleport_Implementation(FVector Location)
{
	// 自动化验证钩子：服务端未带自测参数时一律拒绝，正常对局不可用
	if (!FParse::Param(FCommandLine::Get(), TEXT("GreylineNetSelfTest"))) return;
	SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest teleport player=%s to=%s"), *GetName(), *Location.ToString());
}

void AGreylineCharacter::ServerNetTestGrantMed_Implementation()
{
	if (!FParse::Param(FCommandLine::Get(), TEXT("GreylineNetSelfTest"))) return;
	FInventoryItem It;
	if (GreylineData::MakeItemById(TEXT("I_MED_FIRSTAID"), It, 1))
	{
		const int32 Added = AddItemToBags(It, true);
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest grant med player=%s added=%d"), *GetName(), Added);
	}
}

// 联机自动化验证序列：客户端以 -GreylineNetClientTest 启动时自动执行
// 移动 -> 开火打另一名玩家 -> 拾取最近物资箱 -> 传送撤离点读条撤离，全程走正式 RPC 路径。
// 服务端须以 -GreylineNetSelfTest 启动（放行传送钩子并缩短撤离读条）。
void AGreylineCharacter::TickNetSelfTest(float DeltaTime)
{
	if (HasAuthority() || !IsLocallyControlled()) return;
	if (!FParse::Param(FCommandLine::Get(), TEXT("GreylineNetClientTest"))) return;
	if (NetSelfTestElapsed < 0.f)
	{
		NetSelfTestElapsed = 0.f;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] client selftest start pawn=%s"), *GetName());
	}
	NetSelfTestElapsed += DeltaTime;
	const float T = NetSelfTestElapsed;
	auto FindOtherPlayer = [this]() -> AGreylineCharacter*
	{
		for (TActorIterator<AGreylineCharacter> It(GetWorld()); It; ++It)
		{
			if (*It != this) return *It;
		}
		return nullptr;
	};
	if (NetSelfTestStep == 0 && T > 3.f)
	{
		NetSelfTestStep = 1;
		bInLobbyPreRaid = false;
		UiMode = 0;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=move loc=%s health=%.1f weapon=%s"),
			*GetActorLocation().ToString(), Health, CurrentWeapon ? *CurrentWeapon->WeaponId : TEXT("none"));
	}
	if (NetSelfTestStep == 1)
	{
		AddMovementInput(GetActorForwardVector(), 1.f);
		if (T > 5.f) NetSelfTestStep = 2;
	}
	if (NetSelfTestStep == 2 && T > 5.f)
	{
		NetSelfTestStep = 3;
		if (AGreylineCharacter* Other = FindOtherPlayer())
		{
			FVector Front = Other->GetActorLocation() + Other->GetActorForwardVector() * 600.f + FVector(0, 0, 30.f);
			ServerNetTestTeleport(Front);
			UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=fire other=%s otherHP=%.1f"), *Other->GetName(), Other->GetHealth());
		}
		else UE_LOG(LogTemp, Warning, TEXT("[GreylineNet] selftest no other player found"));
	}
	if (NetSelfTestStep == 3 && T > 6.5f)
	{
		NetSelfTestStep = 4;
		if (AGreylineCharacter* Other = FindOtherPlayer())
		{
			FVector Origin = GetActorLocation() + FVector(0, 0, 64.f);
			FVector Target = Other->GetActorLocation() + FVector(0, 0, 10.f);
			ServerFireShot(Origin, (Target - Origin).GetSafeNormal(), 0.f);
		}
	}
	if (NetSelfTestStep == 4 && T > 8.f)
	{
		NetSelfTestStep = 5;
		AGreylineCharacter* Other = FindOtherPlayer();
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest after fire otherHP=%.1f myAmmo=%d"),
			Other ? Other->GetHealth() : -1.f, CurrentWeapon ? CurrentWeapon->AmmoInMag : -1);
		AGreylineLootContainer* Best = nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AGreylineLootContainer> It(GetWorld()); It; ++It)
		{
			if (It->Items.Num() == 0) continue;
			float D = FVector::Dist(GetActorLocation(), It->GetActorLocation());
			if (D < BestD) { BestD = D; Best = *It; }
		}
		if (Best)
		{
			ServerNetTestTeleport(Best->GetActorLocation() + FVector(150.f, 0, 60.f));
			OpenedContainer = Best;
			UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=loot container=%s items=%d"), *Best->GetName(), Best->Items.Num());
		}
	}
	if (NetSelfTestStep == 5 && T > 9.5f)
	{
		NetSelfTestStep = 6;
		if (OpenedContainer) ServerTakeAllLoot(OpenedContainer);
	}
	if (NetSelfTestStep == 6 && T > 11.f)
	{
		NetSelfTestStep = 7;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest after loot bagItems=%d carriedValue=%lld"),
			MainBag.Items.Num() + RigBag.Items.Num(), GetCarriedLootValue());
		// 背包权威验证：移一件最小的非药品进安全箱（走正式 Server RPC），并请服务端发一包急救包供用药验证
		const FInventoryItem* Smallest = nullptr;
		for (FBagGrid* B : TArray<FBagGrid*>{ &MainBag, &RigBag })
		{
			for (const FInventoryItem& It : B->Items)
			{
				if (It.Kind == TEXT("Med") || It.Kind == TEXT("Ammo")) continue;
				if (!Smallest || It.GridW * It.GridH < Smallest->GridW * Smallest->GridH) Smallest = &It;
			}
		}
		if (Smallest)
		{
			SelectedBagItemUidStr = Smallest->Uid.ToString();
			UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=move-safe ref=%s safeBefore=%d"), *Smallest->RefId, SafeBag.Items.Num());
			MoveSelectedBagItemToSafe();
		}
		ServerNetTestGrantMed();
	}
	if (NetSelfTestStep == 7 && T > 13.f)
	{
		NetSelfTestStep = 8;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest after move-safe health=%.1f safeItems=%d mainItems=%d rigItems=%d"),
			Health, SafeBag.Items.Num(), MainBag.Items.Num(), RigBag.Items.Num());
		// ADS 散布验证：以 AdsAlpha=1 上报开火，服务端日志应显示 ads=1.00 且散布为开镜值
		if (AGreylineCharacter* Other = FindOtherPlayer())
		{
			FVector Origin = GetActorLocation() + FVector(0, 0, 64.f);
			FVector Target = Other->GetActorLocation() + FVector(0, 0, 10.f);
			UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=ads-fire otherHP=%.1f"), Other->GetHealth());
			ServerFireShot(Origin, (Target - Origin).GetSafeNormal(), 1.f);
		}
	}
	if (NetSelfTestStep == 8 && T > 15.5f)
	{
		NetSelfTestStep = 9;
		AGreylineCharacter* Other = FindOtherPlayer();
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest after ads fire otherHP=%.1f myHP=%.1f myAmmo=%d"),
			Other ? Other->GetHealth() : -1.f, Health, CurrentWeapon ? CurrentWeapon->AmmoInMag : -1);
		// 用药权威验证：被 ADS 射击打掉血后选中急救包用药，服务端推进并结算
		for (FBagGrid* B : TArray<FBagGrid*>{ &RigBag, &MainBag })
		{
			bool bDone = false;
			for (const FInventoryItem& It : B->Items)
			{
				if (It.Kind != TEXT("Med") || It.RefId == TEXT("ARMOR_PLATE")) continue;
				SelectedBagItemUidStr = It.Uid.ToString();
				UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=use-med ref=%s healthBefore=%.1f"), *It.RefId, Health);
				UseSelectedBagItem();
				bDone = true;
				break;
			}
			if (bDone) break;
		}
	}
	if (NetSelfTestStep == 9 && T > 21.f)
	{
		NetSelfTestStep = 10;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest after med health=%.1f safeItems=%d usingMed=%d"),
			Health, SafeBag.Items.Num(), bUsingMed ? 1 : 0);
		for (TActorIterator<AGreylineExtractionPoint> It(GetWorld()); It; ++It)
		{
			if (It->Kind == TEXT("Regular") || It->Kind.IsEmpty())
			{
				ServerNetTestTeleport(It->GetActorLocation() + FVector(0, 0, 60.f));
				UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest step=extract point=%s kind=%s"), *It->GetName(), *It->Kind);
				break;
			}
		}
	}
	if (NetSelfTestStep == 10 && T > 30.f)
	{
		NetSelfTestStep = 11;
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] selftest done uiMode=%d health=%.1f loc=%s"),
			UiMode, Health, *GetActorLocation().ToString());
	}
}