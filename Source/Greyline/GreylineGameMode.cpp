#include "GreylineGameMode.h"
#include "GreylineCharacter.h"
#include "GreylineWeapon.h"
#include "GreylineHUD.h"
#include "GreylineWorldActors.h"
#include "GreylineProfileSubsystem.h"
#include "GreylineGameLibrary.h"
#include "GreylinePlayerController.h"
#include "GreylineEnemyAI.h"
#include "GreylineActivities.h"
#include "GreylineGameState.h"

#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/GameUserSettings.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Sound/SoundBase.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

AGreylineGameMode::AGreylineGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = AGreylineCharacter::StaticClass();
	HUDClass = AGreylineHUD::StaticClass();
	PlayerControllerClass = AGreylinePlayerController::StaticClass();
	GameStateClass = AGreylineGameState::StaticClass();
}

bool AGreylineGameMode::IsMultiplayer() const { return GetNetMode() != NM_Standalone; }

int32 AGreylineGameMode::CountAlivePlayers() const
{
	int32 Alive = 0;
	for (TActorIterator<AGreylineCharacter> It(GetWorld()); It; ++It) if (!It->IsDead()) Alive++;
	return Alive;
}

void AGreylineGameMode::SyncGameState()
{
	if (AGreylineGameState* GS = GetGameState<AGreylineGameState>())
	{
		GS->bRaidStarted = bRaidStarted;
		GS->bRaidEnded = bRaidEnded;
		GS->RaidTimeRemaining = RaidTimeRemaining;
		GS->EndReason = EndReason;
		GS->EndTitleText = EndTitleText;
		GS->ExtractedPlayerCount = ExtractedCount;
		GS->DeadPlayerCount = DeadCount;
	}
}

void AGreylineGameMode::PostLogin(APlayerController* NewPlayer)
{
	Super::PostLogin(NewPlayer);
	UE_LOG(LogTemp, Display, TEXT("[GreylineNet] PostLogin player=%s netMode=%d players=%d"),
		NewPlayer ? *NewPlayer->GetName() : TEXT("null"), (int32)GetNetMode(), GetNumPlayers());
	SyncGameState();
}

void AGreylineGameMode::RefreshPlayerCursorMode(AGreylineCharacter* P, bool bShowCursor)
{
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : Cast<APlayerController>(UGameplayStatics::GetPlayerController(GetWorld(), 0));
	if (!PC) return;
	if (bShowCursor)
	{
		FInputModeGameAndUI M;
		PC->SetInputMode(M);
	}
	else
	{
		FInputModeGameOnly M;
		PC->SetInputMode(M);
	}
	PC->bShowMouseCursor = bShowCursor;
}

void AGreylineGameMode::BeginPlay()
{
	Super::BeginPlay();
	LoadGameSettings();

	FString MapName = UGameplayStatics::GetCurrentLevelName(this, true);
	bSandboxMode = MapName.Contains(TEXT("Range"));
	bRaidStarted = bSandboxMode;

	bool bFoundState = false;
	for (TActorIterator<AGreylineRaidState> It(GetWorld()); It; ++It) { bFoundState = true; break; }
	if (!bFoundState)
	{
		FActorSpawnParameters SP;
		AGreylineRaidState* RS = GetWorld()->SpawnActor<AGreylineRaidState>(AGreylineRaidState::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
		if (RS) RS->PushKillFeed(TEXT("欢迎进入灰区撤离 · 行动准则：活着带出去才算你的"));
	}

	if (bSandboxMode)
	{
		if (AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0)))
		{
			P->SetupForSandboxRange();
			P->bInLobbyPreRaid = false;
			P->UiMode = 0;
		}
		RefreshPlayerCursorMode(nullptr, false);
		return;
	}

	// 联机（独立服务器/Listen）：跳过大厅单机流程，玩家在 PlayerStart 出生即开局，服务端发默认配装
	if (IsMultiplayer())
	{
		bRaidStarted = true;
		RaidTimeRemaining = RaidDurationSec;
		RaidElapsedSec = 0.f;
		SyncGameState();
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] multiplayer raid started map=%s"), *MapName);
		return;
	}
	UGreylineProfileSubsystem* Prof = GetGameInstance() ? GetGameInstance()->GetSubsystem<UGreylineProfileSubsystem>() : nullptr;
	if (Prof && Prof->bAutoDeployNextLevel)
	{
		Prof->bAutoDeployNextLevel = false;
		AutoDeployDelay = 0.35f;
		return;
	}

	AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
	if (P)
	{
		P->ApplyLoadoutFromProfile();
		P->DebugTeleport(0.f, -16500.f, 3450.f);
		P->DebugSetYawPitch(90.f, -17.f);
		P->bInLobbyPreRaid = true;
		P->UiMode = 1;
		RefreshPlayerCursorMode(P, true);
	}
}

void AGreylineGameMode::DeployFromLobby()
{
	if (bRaidEnded || bSandboxMode) return;
	AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
	if (!P) return;

	// 空仓保护：阵亡丢光枪且未手动点免费补给就出发时，自动发新兵套避免赤手空拳进图
	UGreylineProfileSubsystem* Prof = GetGameInstance() ? GetGameInstance()->GetSubsystem<UGreylineProfileSubsystem>() : nullptr;
	if (Prof)
	{
		const bool bHasGun = !Prof->Primary1WeaponId.IsEmpty() || !Prof->Primary2WeaponId.IsEmpty() || !Prof->PistolWeaponId.IsEmpty();
		if (!bHasGun) Prof->ClaimFreeRookieKit();
	}

	// 难度门票校验：按档案所选难度查 CSV，余额不足写大厅提示并拦截
	FGreylineDifficultySpec Spec;
	FString DiffId = Prof ? Prof->DifficultyId : TEXT("D_NORMAL");
	if (!GreylineData::FindDifficulty(DiffId, Spec)) DiffId = TEXT("D_NORMAL");
	GreylineData::FindDifficulty(DiffId, Spec);
	// 自动重潜入余额不足：自动降回普通行动，正常出发不卡死
	if (Prof && Prof->bAutoDeployNextLevel && Prof->Credits < Spec.entry_fee)
	{
		Prof->DifficultyId = TEXT("D_NORMAL");
		GreylineData::FindDifficulty(TEXT("D_NORMAL"), Spec);
	}
	DifficultyDisplayText = Spec.display_name;
	if (Prof && Spec.entry_fee > 0)
	{
		if (Prof->Credits < Spec.entry_fee)
		{
			LobbyNotice = FString::Printf(TEXT("入场费 %lld 哈夫币，当前余额 %lld 哈夫币，无法进入 %s"), Spec.entry_fee, Prof->Credits, *Spec.display_name);
			return;
		}
		Prof->Credits -= Spec.entry_fee;
		LobbyNotice.Empty();
		Prof->SaveProfile();
	}

	P->ApplyLoadoutFromProfile();
	P->bInLobbyPreRaid = false;
	P->UiMode = 0;

	TArray<FVector> Spawns = {
		FVector(-14800.f, -12200.f, 150.f),
		FVector( 14800.f, -12200.f, 150.f),
		FVector(-14800.f,  12200.f, 150.f),
		FVector( 14800.f,  12200.f, 150.f)
	};
	TArray<FVector> GroundStarts;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		FVector L = It->GetActorLocation();
		if (L.Z < 1000.f) GroundStarts.Add(L + FVector(0.f, 0.f, 30.f));
	}
	FVector SpawnLoc = (GroundStarts.Num() >= 4)
		? GroundStarts[FMath::RandRange(0, GroundStarts.Num() - 1)]
		: Spawns[FMath::RandRange(0, Spawns.Num() - 1)];

	P->DebugTeleport(SpawnLoc.X, SpawnLoc.Y, SpawnLoc.Z);
	FRotator FaceCenter = (-SpawnLoc).Rotation();
	P->DebugSetYawPitch(FaceCenter.Yaw, 0.f);

	bRaidStarted = true;
	RaidTimeRemaining = RaidDurationSec;
	RaidElapsedSec = 0.f;
	RefreshPlayerCursorMode(P, false);

	// 按难度缩放场上 AI（AI 内部防重）
	for (TActorIterator<AGreylineEnemyAI> It(GetWorld()); It; ++It)
	{
		It->ApplyDifficultyScale(Spec.ai_hp_mult, Spec.ai_dmg_mult, Spec.ai_acc_mult);
	}

	// 生成或获取 DirectorActor 并初始化本局刷怪 / 掉落 / 小队参数
	AGreylineDirectorActor* Director = nullptr;
	for (TActorIterator<AGreylineDirectorActor> It(GetWorld()); It; ++It) { Director = *It; break; }
	if (!Director)
	{
		Director = GetWorld()->SpawnActor<AGreylineDirectorActor>(AGreylineDirectorActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	}
	if (Director)
	{
		Director->InitForRaid(Spec.loot_luck_mult, Spec.extra_squad_count, Spec.ai_hp_mult, Spec.ai_dmg_mult, Spec.ai_acc_mult);
	}

	for (TActorIterator<AGreylineRaidState> It(GetWorld()); It; ++It)
	{
		It->PushKillFeed(TEXT("已潜入灰港：搜物资、控风险、按时撤离！"));
		It->PushKillFeed(TEXT("提示：安全箱内的物品阵亡也不会丢失（F 搜刮 / M 地图）"));
	}
	USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_ExtractBeep.S_ExtractBeep"));
	if (Snd) UGameplayStatics::PlaySound2D(this, Snd, 0.8f, 1.f);
}

void AGreylineGameMode::OpenRangeMap()
{
	UGameplayStatics::OpenLevel(this, FName(TEXT("L_Range")));
}

void AGreylineGameMode::OpenMainMapLobby()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>()) Prof->bAutoDeployNextLevel = false;
	}
	UGameplayStatics::OpenLevel(this, FName(TEXT("L_GreylinePort")));
}

void AGreylineGameMode::RestartRaidImmediate()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())
		{
			// 阵亡后主副枪与手枪皆空时回特勤处整备，避免赤手空拳带一把不存在的幻影枪空投
			bool bHasAnyGun = !Prof->Primary1WeaponId.IsEmpty() || !Prof->PistolWeaponId.IsEmpty();
			Prof->bAutoDeployNextLevel = bHasAnyGun;
		}
	}
	UGameplayStatics::OpenLevel(this, FName(TEXT("L_GreylinePort")));
}

void AGreylineGameMode::HandlePlayerExtracted(AGreylineCharacter* P, AGreylineExtractionPoint* Point)
{
	if (!HasAuthority() || bSandboxMode || !P || P->IsDead()) return;
	if (IsMultiplayer())
	{
		ExtractedCount++;
		LastHaulValue = 0;
		LastOverflowSold = 0;
		LastSafeValue = P->SafeBag.GetTotalSellValue();
		if (UGameInstance* GI = GetGameInstance())
		{
			if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())
			{
				Prof->SettleRaidSuccess(P, LastHaulValue, LastOverflowSold);
			}
		}
		P->ClientRaidEnded(TEXT("EXTRACT_SUCCESS"),
			FString::Printf(TEXT("撤离成功 · 经 %s 脱离灰港"), Point ? *Point->DisplayName : TEXT("撤离点")));
		UE_LOG(LogTemp, Display, TEXT("[GreylineNet] player extracted player=%s extracted=%d alive=%d haul=%lld"),
			*P->GetName(), ExtractedCount, CountAlivePlayers(), LastHaulValue);
		if (CountAlivePlayers() <= ExtractedCount) { bRaidEnded = true; EndReason = TEXT("EXTRACT_SUCCESS"); }
		SyncGameState();
		return;
	}
	if (bRaidEnded) return;
	bRaidEnded = true;
	EndReason = TEXT("EXTRACT_SUCCESS");
	EndTitleText = FString::Printf(TEXT("撤离成功 · 经 %s 脱离灰港"), Point ? *Point->DisplayName : TEXT("撤离点"));
	P->UiMode = 6;
	if (P->CurrentWeapon) P->CurrentWeapon->ReleaseTrigger();
	RefreshPlayerCursorMode(P, true);

	LastExtractKills = P->TotalKills;
	LastExtractDuration = RaidElapsedSec;
	LastSafeValue = P->SafeBag.GetTotalSellValue();

	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())
		{
			Prof->SettleRaidSuccess(P, LastHaulValue, LastOverflowSold);
			Prof->TotalKills += LastExtractKills;
			Prof->RecordRaidResult(TEXT("EXTRACT_SUCCESS"), LastHaulValue, LastSafeValue, LastExtractKills, LastExtractDuration, EndTitleText);
		}
	}

	USoundBase* Snd = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/S_ExtractDone.S_ExtractDone"));
	if (Snd) UGameplayStatics::PlaySound2D(this, Snd, 1.f, 1.f);
}

void AGreylineGameMode::HandlePlayerKilled(AGreylineCharacter* P, AActor* Killer)
{
	if (bSandboxMode)
	{
		if (P) P->Health = P->MaxHealth;
		return;
	}
	if (!P) return;
	if (!IsMultiplayer() && bRaidEnded) return;

	if (UWorld* W = GetWorld())
	{
		TArray<FInventoryItem> Dropped = P->MainBag.Items;
		Dropped.Append(P->RigBag.Items);
		if (Dropped.Num() > 0)
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AGreylineLootContainer* Box = W->SpawnActor<AGreylineLootContainer>(AGreylineLootContainer::StaticClass(), P->GetActorLocation() + FVector(0, 0, 30.f), FRotator::ZeroRotator, SP);
			if (Box)
			{
				Box->bIsCorpseBox = true;
				Box->ConfigureLoot(TEXT("干员阵亡遗留箱"), TEXT(""), 1);
				Box->Items.Reset();
				Box->bItemsPopulated = true;
				Box->AddDeathLootItems(Dropped, false);
			}
		}
	}

	DeadCount++;
	if (!IsMultiplayer() || CountAlivePlayers() <= 0) bRaidEnded = true;
	EndReason = TEXT("KIA");
	EndTitleText = TEXT("行动失败 · 干员阵亡");
	P->UiMode = 6;
	LastExtractKills = P->TotalKills;
	LastExtractDuration = RaidElapsedSec;
	LastHaulValue = 0;
	LastSafeValue = P->SafeBag.GetTotalSellValue();
	LastDamageRecap = P->DamageLog; // 拍下最近 16 条伤害溯源快照供 KIA 界面展示

	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())
		{
			Prof->SettleRaidFailure(P, LastLostValue);
			Prof->TotalKills += LastExtractKills;
			Prof->RecordRaidResult(TEXT("KIA"), 0, LastSafeValue, LastExtractKills, LastExtractDuration, EndTitleText);
		}
	}
	if (IsMultiplayer()) P->ClientRaidEnded(TEXT("KIA"), EndTitleText);
	SyncGameState();
	RefreshPlayerCursorMode(P, true);
}

void AGreylineGameMode::HandlePlayerMia()
{
	if (bRaidEnded || bSandboxMode) return;
	AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
	bRaidEnded = true;
	EndReason = TEXT("MIA");
	EndTitleText = TEXT("超时迷失 · 未能按时撤离");
	if (P)
	{
		P->UiMode = 6;
		P->Health = 0.f;
		LastExtractKills = P->TotalKills;
		LastExtractDuration = RaidDurationSec;
		LastSafeValue = P->SafeBag.GetTotalSellValue();
		if (UGameInstance* GI = GetGameInstance())
		{
			if (UGreylineProfileSubsystem* Prof = GI->GetSubsystem<UGreylineProfileSubsystem>())
			{
				Prof->SettleRaidFailure(P, LastLostValue);
				Prof->TotalKills += LastExtractKills;
				Prof->RecordRaidResult(TEXT("MIA"), 0, LastSafeValue, LastExtractKills, LastExtractDuration, EndTitleText);
			}
		}
		RefreshPlayerCursorMode(P, true);
	}
}

void AGreylineGameMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (AutoDeployDelay > 0.f)
	{
		AutoDeployDelay -= DeltaTime;
		if (AutoDeployDelay <= 0.f) DeployFromLobby();
	}

	if (bSandboxMode || !bRaidStarted || bRaidEnded) return;
	RaidTimeRemaining = FMath::Max(0.f, RaidTimeRemaining - DeltaTime);
	SyncGameState();
	RaidElapsedSec += DeltaTime;
	if (RaidTimeRemaining <= 0.f) HandlePlayerMia();
}

static FString SettingsFilePath()
{
	return FPaths::ProjectSavedDir() / TEXT("GreylineSettings.json");
}

void AGreylineGameMode::SetGameSetting(const FString& Key, const FString& Value)
{
	if (Key == TEXT("sensitivity") || Key == TEXT("mouse_sensitivity") || Key == TEXT("sens"))
	{
		MouseSensitivityMult = FMath::Clamp(FCString::Atof(*Value), 0.4f, 2.5f);
	}
	else if (Key == TEXT("fov") || Key == TEXT("fov_setting"))
	{
		FovSetting = FMath::Clamp(FCString::Atof(*Value), 85.f, 105.f);
	}
	else if (Key == TEXT("volume") || Key == TEXT("master_volume") || Key == TEXT("vol"))
	{
		MasterVolumeMult = FMath::Clamp(FCString::Atof(*Value), 0.f, 1.f);
	}
	else if (Key == TEXT("quality") || Key == TEXT("quality_preset"))
	{
		QualityPreset = Value;
		if (UGameUserSettings* GUS = GEngine ? GEngine->GetGameUserSettings() : nullptr)
		{
			int32 Level = 2;
			if (Value.Equals(TEXT("Low"), ESearchCase::IgnoreCase)) Level = 0;
			else if (Value.Equals(TEXT("Medium"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("Med"), ESearchCase::IgnoreCase)) Level = 1;
			else if (Value.Equals(TEXT("High"), ESearchCase::IgnoreCase)) Level = 2;
			else if (Value.Equals(TEXT("Epic"), ESearchCase::IgnoreCase)) Level = 3;
			GUS->SetOverallScalabilityLevel(Level);
			GUS->ApplySettings(false);
		}
	}
	SaveGameSettings();
}

void AGreylineGameMode::SaveGameSettings()
{
	TSharedPtr<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("sensitivity"), MouseSensitivityMult);
	Root->SetNumberField(TEXT("fov"), FovSetting);
	Root->SetNumberField(TEXT("volume"), MasterVolumeMult);
	Root->SetStringField(TEXT("quality"), QualityPreset);
	FString Json;
	TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Json);
	FJsonSerializer::Serialize(Root.ToSharedRef(), Writer);
	FFileHelper::SaveStringToFile(Json, *SettingsFilePath(), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

void AGreylineGameMode::LoadGameSettings()
{
	FString Json;
	if (!FFileHelper::LoadFileToString(Json, *SettingsFilePath())) return;
	TSharedPtr<FJsonObject> Root;
	TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Json);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) return;
	Root->TryGetNumberField(TEXT("sensitivity"), MouseSensitivityMult);
	Root->TryGetNumberField(TEXT("fov"), FovSetting);
	Root->TryGetNumberField(TEXT("volume"), MasterVolumeMult);
	Root->TryGetStringField(TEXT("quality"), QualityPreset);
	MouseSensitivityMult = FMath::Clamp(MouseSensitivityMult, 0.4f, 2.5f);
	FovSetting = FMath::Clamp(FovSetting, 85.f, 105.f);
	MasterVolumeMult = FMath::Clamp(MasterVolumeMult, 0.f, 1.f);
}