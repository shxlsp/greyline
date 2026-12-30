#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GreylineTypes.h"
#include "GreylineCharacter.generated.h"

class AGreylineWeapon;
class AGreylineLootContainer;
class AGreylineSwitch;
class AGreylineEnemyAI;
class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class UGreylineProfileSubsystem;
struct FInputActionValue;

UCLASS()
class AGreylineCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AGreylineCharacter();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// ---- 联机 RPC（客户端请求 -> 服务端判定；结果经复制属性/Client RPC 回报）----
	// 射击高频且客户端已做预表现：Unreliable 避免可靠队列队头阻塞，丢包即该发未打出（弹匣由服务端复制校正）
	UFUNCTION(Server, Unreliable) void ServerFireShot(FVector Origin, FVector Direction, float AdsAlpha);
	UFUNCTION(Server, Reliable) void ServerStartReload();
	UFUNCTION(Server, Reliable) void ServerToggleFireMode();
	UFUNCTION(Server, Reliable) void ServerEquipWeaponSlot(int32 SlotIndex);
	UFUNCTION(Server, Reliable) void ServerTakeLootItem(AGreylineLootContainer* Container, int32 Index);
	UFUNCTION(Server, Reliable) void ServerTakeAllLoot(AGreylineLootContainer* Container);
	UFUNCTION(Server, Reliable) void ServerDropBagItem(const FString& UidStr);
	UFUNCTION(Server, Reliable) void ServerUseMedItem(const FString& UidStr);
	UFUNCTION(Server, Reliable) void ServerMoveBagItemToSafe(const FString& UidStr);
	UFUNCTION(Server, Reliable) void ServerMoveBagItemToMain(const FString& UidStr);
	UFUNCTION(Server, Reliable) void ServerActivateSwitch(AGreylineSwitch* Switch);
	UFUNCTION(Client, Unreliable) void ClientShotResult(bool bHit, bool bKilled);
	UFUNCTION(Client, Reliable) void ClientRaidEnded(const FString& Reason, const FString& Title);
	// 仅当服务端以 -GreylineNetSelfTest 启动时生效的自动化验证钩子，正常对局拒绝
	UFUNCTION(Server, Reliable) void ServerNetTestTeleport(FVector Location);
	UFUNCTION(Server, Reliable) void ServerNetTestGrantMed();
	UFUNCTION() void OnRep_CurrentWeapon();

	UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera; }
	void GetAimViewPoint(FVector& OutLoc, FVector& OutDir) const;

	AGreylineWeapon* GetCurrentWeapon() const { return CurrentWeapon; }
	AGreylineWeapon* GetWeaponByIndex(int32 Idx) const { return Weapons.IsValidIndex(Idx) ? Weapons[Idx] : nullptr; }
	float GetHitMarkerTimer() const { return HitMarkerTimer; }
	bool IsHitMarkerKill() const { return bHitMarkerKill; }
	float GetBreathStamina01() const { return BreathStamina; }

	// ---------------- 生命与护甲 ----------------
	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool IsDead() const { return bDead; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetHealth() const { return Health; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetArmorDur() const { return VestDur; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetArmorMaxDur() const { return bHasVest ? VestRow.durability : 0.f; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetVestTier() const { return bHasVest ? VestRow.armor_tier : 0; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetHelmetTier() const { return bHasHelmet ? HelmetRow.armor_tier : 0; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetHelmetDur() const { return HelmetDur; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool IsBleeding() const { return bIsBleeding; }

	void ApplyIncomingBullet(const FGreylineAmmoRow& Ammo, const FName& Zone, float DistCm, float OptRangeCm, AActor* Attacker);
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ReceiveDirectExplosionDamage(float Dmg, AActor* Attacker);
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyRawDamageForTest(float Dmg);
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void DebugSetAdsForTest(bool bNewHold);
	UFUNCTION(BlueprintCallable, Category="Greyline")
	float DebugGetAdsAlpha() const;
	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 DebugGetAmmoInMag() const;
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void DebugInvokeAction(const FString& ActionName);
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void DebugStartMobilityTest();
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void DebugAdvanceMobilityTest();
	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	FString MobilityTestResultJson;

	// ---------------- 背包、负重与物资 ----------------
	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetCarriedWeightKg() const;

	int32 AddItemToBags(const FInventoryItem& It, bool bPreferRigForConsumables);
	int32 GetReserveAmmoCountForWeapon(AGreylineWeapon* W) const;
	int32 ConsumeBagAmmoForReload(AGreylineWeapon* W, int32 Want);
	float GetReloadSpeedMult() const;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool UseQuickHeal();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool StartUseMedItemByUid(const FString& UidStr);

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool UseSelectedBagItem();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool MoveSelectedBagItemToSafe();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool MoveSelectedBagItemToMain();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool DropSelectedBagItem();

	int64 GetCarriedLootValue() const;

	// 状态与检视（HUD / 测试直接读取）
	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetStatusSummaryText() const;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	int32 GetMaxHealthValue() const { return (int32)MaxHealth; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	FString GetNearbyInteractHint() const;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void CycleAmmoType();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void StartInspectBestLoot();

	// 夜枭潜行：脚步是否无声（纯 C++，供 EnemyAI 调用，不加 UFUNCTION）
	bool IsFootstepSilent() const { return ShadowStealthTimer > 0.f; }

	// ---------------- 干员技能与投掷物 ----------------
	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool CastSkill1();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool CastSkill2();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool ThrowFragGrenade();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetSkill1CdRemaining() const { return Skill1Cd; }

	UFUNCTION(BlueprintCallable, Category="Greyline")
	float GetSkill2CdRemaining() const { return Skill2Cd; }

	float GetSkill1CdMax() const;
	float GetSkill2CdMax() const;

	// ---------------- 交互与 UI 模式 ----------------
	// UiMode: 0=游戏内, 1=大厅(起装/仓库/商店), 2=背包面板, 3=物资箱搜刮面板, 4=战术地图, 5=暂停, 6=结算
	UPROPERTY(BlueprintReadOnly, Category="Greyline")
	int32 UiMode = 0;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool IsUiModalOpen() const { return UiMode != 0; }

	float GetSearchProgress01() const;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void CloseAllUI();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ToggleInventoryUI();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ToggleMapUI();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void TogglePauseUI();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	bool InteractSearch();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void OpenLootUIFor(AGreylineLootContainer* C);

	void RecordTargetDamage(float Damage, bool bHead, bool bKilled, float KillTtk);
	void NotifyPlayerKill(const FString& VictimName);

	UFUNCTION(BlueprintCallable, Category="Greyline") void EquipWeaponSlot(int32 SlotIndex);
	UFUNCTION(BlueprintCallable, Category="Greyline") void SwitchFeelPreset();
	UFUNCTION(BlueprintCallable, Category="Greyline") void ToggleMovingTargets();
	UFUNCTION(BlueprintCallable, Category="Greyline") void ResetRangeTargets();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyLoadoutFromProfile();

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void SetupForSandboxRange();

	// ---------------- 自动化测试/自测工具接口 ----------------
	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void DebugTeleport(float X, float Y, float Z);

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void DebugAimAt(float X, float Y, float Z);

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void DebugSetYawPitch(float Yaw, float Pitch);

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void DebugGiveItem(const FString& ItemId, int32 Count);

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	bool DebugFireSingleShot();

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	bool DebugActivateNearestSwitch();

	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void DebugOpenLootModalFirst();

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") float Health = 100.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") float MaxHealth = 100.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") bool bIsBleeding = false;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") bool bSandboxInfiniteAmmo = false;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") bool bInLobbyPreRaid = false;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") int32 GrenadeCount = 2;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float FlashScreenTimer = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float ExplosionScreenShake = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float DamageFlashTimer = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float LastDamageDirYaw = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float BoostTimer = 0.f;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float ReconPulseTimer = 0.f;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") bool bIsSliding = false;

	// 快捷提示（换弹种 / 缺钥匙等，HUD 倒计时绘制）
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FString QuickHintText;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float QuickHintTimer = 0.f;

	// 检视最贵战利品
	UPROPERTY(BlueprintReadOnly, Category="Greyline") FInventoryItem InspectedItem;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") float InspectItemTimer = 0.f;
	float ManualAmmoHoldTimer = 0.f;

	// 已搜刮容器计数（新手任务目标用）
	UPROPERTY(BlueprintReadOnly, Category="Greyline") int32 LootContainersSearchedCount = 0;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") FBagGrid MainBag;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") FBagGrid RigBag;
	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") FBagGrid SafeBag;

	// 16 条阵亡伤害溯源环形缓冲（WO-1000，供 Apex 风格 KIA 伤害明细卡）
	UPROPERTY(BlueprintReadOnly, Category="Greyline") TArray<FGreylineDamageLogEntry> DamageLog;
	void PushDamageLogEntry(const FGreylineDamageLogEntry& Entry);

	UPROPERTY(BlueprintReadOnly, Category="Greyline") AGreylineLootContainer* OpenedContainer = nullptr;
	UPROPERTY(BlueprintReadOnly, Category="Greyline") AGreylineLootContainer* SearchingContainer = nullptr;
	UPROPERTY(BlueprintReadOnly) FString SelectedBagItemUidStr;
	FString SelectedBagBagKey;

	// 用药进度由服务端推进，只复制给拥有者供 HUD 显示
	UPROPERTY(Replicated) bool bUsingMed = false;
	UPROPERTY(Replicated) float MedUseElapsed = 0.f;
	UPROPERTY(Replicated) float MedUseDuration = 1.f;
	FGuid UsingMedUid;

	int32 TotalShots = 0;
	int32 TotalHits = 0;
	int32 TotalHeads = 0;
	int32 TotalKills = 0;
	float LastKillTTK = -1.f;
	float LastDamageDealt = 0.f;

	UPROPERTY(Replicated, BlueprintReadOnly, Category="Greyline") TArray<AGreylineWeapon*> Weapons;
	UPROPERTY(ReplicatedUsing = OnRep_CurrentWeapon, BlueprintReadOnly, Category="Greyline") AGreylineWeapon* CurrentWeapon = nullptr;
	UPROPERTY(Replicated) FString OperatorId = TEXT("OP_ASSAULT");
	FString VestArmorId;
	FString HelmetArmorId;

private:
	UPROPERTY() UCameraComponent* FirstPersonCamera;
	UPROPERTY() UInputMappingContext* IMC;
	UPROPERTY() TArray<UInputAction*> InputActions;

	int32 ActiveWeaponIdx = 0;
	FVector2D ViewKickOffset = FVector2D::ZeroVector;
	float CurrentLeanAlpha = 0.f;
	bool bInputLeanLeft = false;
	bool bInputLeanRight = false;
	bool bInputSprint = false;
	bool bInputADSHold = false;
	bool bCrouchToggled = false;
	float BreathStamina = 1.f;
	float HitMarkerTimer = 0.f;
	bool bHitMarkerKill = false;
	bool bMovingTargetsEnabled = true;
	UPROPERTY(Replicated) bool bDead = false;
	UPROPERTY(Replicated) bool bHasVest = false;
	UPROPERTY(Replicated) bool bHasHelmet = false;
	FGreylineArmorRow VestRow;
	FGreylineArmorRow HelmetRow;
	UPROPERTY(Replicated) float VestDur = 0.f;
	UPROPERTY(Replicated) float HelmetDur = 0.f;

	float Skill1Cd = 0.f;
	float Skill2Cd = 0.f;
	float RegenTimer = 0.f;
	float RegenPerSec = 0.f;
	float SlideTimer = 0.f;
	FVector SlideDir = FVector::ForwardVector;
	int32 MobilityTestStep = -1;
	float MobilityTestSpeedBefore = 0.f;
	float MobilityTestSpeedDuring = 0.f;
	bool MobilityTestWasSlidingAtJump = false;
	bool MobilityTestAfterJumpSliding = false;
	float MobilityTestJumpStartZ = 0.f;
	void TickMobilityTest(float DeltaTime);
	void TickNetSelfTest(float DeltaTime);
	float NetSelfTestElapsed = -1.f;
	int32 NetSelfTestStep = 0;
	float BleedTickAccum = 0.f;
	float SearchTimer = 0.f;

	// 疼痛 / 针剂 / 潜行 / 减伤状态
	bool bPainEffect = false;
	float PainImmuneTimer = 0.f;
	float StimSpeedTimer = 0.f;
	float StimReloadTimer = 0.f;
	float DamageResistTimer = 0.f;
	float ShadowStealthTimer = 0.f;

	// 工程干员部署物与延时爆炸
	struct FDelayedBlast { FVector Loc; float Timer; };
	TArray<FDelayedBlast> DelayedBlasts;
	UPROPERTY() TArray<AActor*> DeployedBarriers;
	UPROPERTY() TArray<float> BarrierTimers;
	UPROPERTY() AActor* InspectActor = nullptr;

	void EndInspect();
	void TickInspect(float DeltaTime);
	void TickDelayedBlasts(float DeltaTime);
	void TickBarriers(float DeltaTime);
	TArray<FString> GetSandboxGunPool() const;
	float GetBaseFOV() const;

	void CreateInputAssets();
	void EnsureInputContextMapped();
	void SpawnWeaponForSlot(int32 SlotIdx, const FString& WeaponId, const FString& AmmoId);
	void SetArmorLoadout(const FString& InVestId, const FString& InHelmetId);
	void FinishSearchContainer();
	void FinishMedUse();
	FInventoryItem* FindBagItemMutable(const FString& UidStr, FBagGrid*& OutBag);
	UGreylineProfileSubsystem* GetProfile() const;

	void OnMoveForward(const FInputActionValue& Value);
	void OnMoveRight(const FInputActionValue& Value);
	void OnLookYaw(const FInputActionValue& Value);
	void OnLookPitch(const FInputActionValue& Value);
	void OnJumpStarted();
	void OnJumpStopped();
	void OnFireStarted();
	void OnFireStopped();
	void OnADSStarted();
	void OnADSStopped();
	void OnSprintStarted();
	void OnSprintStopped();
	void OnReload();
	void OnFireMode();
	void OnCrouchOrSlide();
	void OnLeanLeftStart();
	void OnLeanLeftStop();
	void OnLeanRightStart();
	void OnLeanRightStop();
	void OnSlot1();
	void OnSlot2();
	void OnSlot3();
	void OnPresetKey();
	void OnMoveTargetsKey();
	void OnResetTargetsKey();
	void OnCycleSandboxGun();
	void OnSkill1Key();
	void OnSkill2Key();
	void OnFragKey();
	void OnInteractKey();
	void OnQuickHealKey();
	void OnBagKey();
	void OnMapKey();
	void OnPauseKey();
	void OnCycleAmmoTypeKey();
	void OnInspectKey();
};