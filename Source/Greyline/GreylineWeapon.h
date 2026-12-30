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

	// 枪械配置与状态
	FString WeaponId;
	FGreylineWeaponRow Row;
	FGreylineAmmoRow Ammo;
	int32 AmmoInMag = 30;
	int32 ReserveAmmo = 150;
	bool bHasChamberedRound = true;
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
	void ExecuteSingleShot(AGreylineCharacter* OwnerChar);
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

	void BuildWeaponGeometry();
	void ClearAttachmentParts();
	void BuildAttachmentVisuals();
private:
	UStaticMeshComponent* AddPart(const FString& PartName, bool bCylinder, const FVector& LocalPos, const FVector& LocalScale, const FRotator& LocalRot, UMaterialInterface* Mat, USceneComponent* ParentComp = nullptr);
	void ApplyPose(float DeltaTime);
	void PerformReloadFinish();
	FString FindCompatibleAmmo(const FString& Caliber, const FString& PreferredAmmoId) const;
};
