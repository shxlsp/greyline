#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineTypes.h"
#include "GreylineWeapon.generated.h"

class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UPointLightComponent;
class AGreylineCharacter;

UCLASS()
class AGreylineWeapon : public AActor
{
	GENERATED_BODY()

public:
	AGreylineWeapon();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// 枪械配置与状态
	UPROPERTY(ReplicatedUsing = OnRep_WeaponId)
	FString WeaponId;
	UPROPERTY(ReplicatedUsing = OnRep_AmmoId)
	FString ReplicatedAmmoId;
	FGreylineWeaponRow Row;
	FGreylineAmmoRow Ammo;
	UPROPERTY(Replicated)
	int32 AmmoInMag = 30;
	UPROPERTY(Replicated)
	int32 ReserveAmmo = 150;
	bool bHasChamberedRound = true;
	UPROPERTY(Replicated)
	EGreylineFireMode FireMode = EGreylineFireMode::Auto;

	bool bADS = false;
	float ADSAlpha = 0.f;
	bool bForceAdsTestMode = false;
	float ADSDurationSec = 0.24f;
	bool bSprinting = false;
	float SprintAlpha = 0.f;
	bool bHoldingBreath = false;
	float BreathAlpha = 0.f;
	bool bMovingFast = false;
	bool bCrouched = false;

	bool bReloading = false;
	float ReloadElapsed = 0.f;
	float ReloadDuration = 1.f;

	// 配件与改枪状态（二期）
	UPROPERTY(ReplicatedUsing = OnRep_AttachedIds)
	TArray<FString> AttachedIds;
	bool bSilenced = false;
	FString BaseCategory = TEXT("AR");

	// 由角色每帧读取并消费的后坐力视角偏移（度）
	float ConsumePendingKickPitch();
	float ConsumePendingKickYaw();
	float GetCurrentFOV(float HipFOV) const;
	float GetEffectiveSpreadDeg() const;
	float GetReloadProgress01() const { return bReloading ? FMath::Clamp(ReloadElapsed / FMath::Max(0.05f, ReloadDuration), 0.f, 1.f) : 0.f; }
	FGunfeelPreset GetActivePreset() const { return bUsePresetB ? GetGreylinePresetB() : GetGreylinePresetA(); }
	bool IsUsingPresetB() const { return bUsePresetB; }

	// 控制接口
	void InitWeapon(const FString& InWeaponId, const FString& InAmmoId, USceneComponent* AttachTo, bool bIsPistol);
	void SetAmmoType(const FString& InAmmoId);
	FString GetCurrentAmmoId() const { return Ammo.ammo_id; }
	// 非叠加地应用配件：先回退基础行再重算倍率/弹匣/消音标记，并重建配件外观
	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ApplyAttachments(const TArray<FString>& InAttachIds);
	UFUNCTION(BlueprintCallable) FString GetWeaponIdBP() const { return WeaponId; }
	UFUNCTION(BlueprintCallable) int32 GetRowMagSize() const { return Row.mag_size; }
	UFUNCTION(BlueprintCallable) float GetRowAdsZoom() const { return Row.ads_zoom; }
	UFUNCTION(BlueprintCallable) float GetRowRecoilPitch() const { return Row.recoil_pitch; }
	UFUNCTION(BlueprintCallable) bool IsSilencedNow() const { return bSilenced; }
	UFUNCTION(BlueprintCallable) FString GetCurrentAmmoIdBP() const { return Ammo.ammo_id; }
	// 测试专用：瞬间到位设置开镜状态（绕过非前台 PIE 帧率钳制与过渡残影，不影响真实玩家输入逻辑）
	UFUNCTION(BlueprintCallable)
	void DebugSetAdsInstantForTest(bool bOn);
	UFUNCTION(BlueprintCallable) int32 GetAttachmentPartCountBP() const { return AttachmentParts.Num(); }
	bool IsSilenced() const { return bSilenced; }
	int32 GetDisplayReserveAmmo() const;
	void SetADS(bool bNewADS);
	void SetSprint(bool bNewSprint);
	void SetBreath(bool bNewBreath);
	void SetMoveState(bool bFast, bool bCrouch);
	void PullTrigger();
	// 本地入口：权威端直接结算；拥有者客户端只做预表现并经角色 Server RPC 请求服务端结算。
	void ExecuteSingleShot(AGreylineCharacter* OwnerChar);
	// 服务端射击结算：校验射速/弹匣后做弹道射线与伤害（PvP/PvE/靶子统一走这里）。
	// AdsAlpha 为客户端上报的开镜进度（服务端钳制 0-1）；移动/蹲伏/冲刺散布由服务端按角色状态推导
	bool ServerExecuteShot(AGreylineCharacter* OwnerChar, const FVector& Origin, const FVector& Direction, float InAdsAlpha = -1.f);
	// 本地预表现：后坐力/枪口火光/枪声/命中音（不改任何权威状态）
	void PlayShotPresentation(AGreylineCharacter* OwnerChar, bool bHitTarget, bool bKilledTarget);
	void ReleaseTrigger();
	void ToggleFireMode();
	void StartReload();
	void TogglePreset() { bUsePresetB = !bUsePresetB; }

	// 命中统计（靶场盲测指标）
	int32 ShotsFired = 0;
	int32 ShotsHit = 0;
	int32 Headshots = 0;
	int32 Kills = 0;
	float LastKillTTK = -1.f;
	void RecordShotResult(bool bHit, bool bHead, bool bKilled, float KillTTKSeconds);

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void OnRep_WeaponId();
	UFUNCTION() void OnRep_AmmoId();
	UFUNCTION() void OnRep_AttachedIds();

private:
	UPROPERTY() USceneComponent* PosePivot;
	UPROPERTY() USceneComponent* MagPivot;
	UPROPERTY() USceneComponent* BoltPivot;
	UPROPERTY() USceneComponent* MuzzlePoint;
	UPROPERTY() USceneComponent* SightPoint;
	UPROPERTY() UPointLightComponent* FlashLight;

	UPROPERTY() UStaticMesh* CubeMesh;
	UPROPERTY() UStaticMesh* CylinderMesh;
	UPROPERTY() UStaticMesh* SphereMesh;
	UPROPERTY() UMaterialInterface* MatGunMetal;
	UPROPERTY() UMaterialInterface* MatPolymer;
	UPROPERTY() UMaterialInterface* MatAccent;
	UPROPERTY() UMaterialInterface* MatRedDot;
	UPROPERTY() UMaterialInterface* MatGlass;

	UPROPERTY() TArray<UStaticMeshComponent*> GunParts;
	UPROPERTY() TArray<UStaticMeshComponent*> AttachmentParts;

	bool bIsPistol = false;
	bool bTriggerHeld = false;
	bool bSemiShotDoneThisPress = false;
	bool bUsePresetB = false;
	float Cooldown = 0.f;
	float CurrentBloomDeg = 0.f;
	float PendingKickPitch = 0.f;
	float PendingKickYaw = 0.f;
	int32 ShotCounter = 0;
	float MuzzleFlashTimer = 0.f;
	float BoltOffset = 0.f;
	float GunKickBack = 0.f;
	float GunKickPitch = 0.f;
	float GunSwayYaw = 0.f;
	float GunSwayPitch = 0.f;
	float RecoilSeed = 0.f;
	double LastServerShotTimeSec = 0.0;

	void BuildWeaponGeometry();
	void ClearAttachmentParts();
	void BuildAttachmentVisuals();
private:
	UStaticMeshComponent* AddPart(const FString& PartName, bool bCylinder, const FVector& LocalPos, const FVector& LocalScale, const FRotator& LocalRot, UMaterialInterface* Mat, USceneComponent* ParentComp = nullptr);
	void ApplyPose(float DeltaTime);
	void PerformReloadFinish();
	FString FindCompatibleAmmo(const FString& Caliber, const FString& PreferredAmmoId) const;
};