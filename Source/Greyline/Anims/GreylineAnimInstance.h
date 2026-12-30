#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GreylineAnimInstance.generated.h"

/**
 * WO-1051: Pure C++ FP AnimInstance decoupled from BP_ShooterCharacter.
 * Reuses official UE 5.9 Manny / Variant_Shooter AnimSequences and ControlRig.
 */
UCLASS(Transient, Blueprintable)
class UGreylineFPAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float GroundSpeed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float ADSAlpha = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsSprinting = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsCrouching = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsReloading = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsAirborne = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	FTransform LeftHandIKTransform = FTransform::Identity;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float LeftHandIKAlpha = 1.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float WeaponSwayYaw = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float WeaponSwayPitch = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	FString ActiveArchetype = TEXT("AR_Western");

	/** Calibrated optic axis offset (cm) so ADSAlpha==1 aligns red-dot reticle with camera optical axis (<0.15 deg). */
	UPROPERTY(BlueprintReadWrite, EditDefaultsOnly, Category="Greyline|Optics")
	FVector CalibratedOpticOffset = FVector::ZeroVector;
};

/**
 * WO-1052: Pure C++ TP AnimInstance for operators and faction AI on SK_Mannequin.
 */
UCLASS(Transient, Blueprintable)
class UGreylineTPAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float GroundSpeed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float DirectionDeg = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	float AimPitchDeg = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsCrouching = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsAiming = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsFiring = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsReloading = false;

	UPROPERTY(BlueprintReadOnly, Category="Greyline|Anim")
	bool bIsDead = false;
};
