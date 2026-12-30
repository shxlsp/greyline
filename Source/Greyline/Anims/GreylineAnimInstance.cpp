#include "Anims/GreylineAnimInstance.h"

#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GreylineCharacter.h"
#include "GreylineEnemyAI.h"
#include "GreylineWeapon.h"
#include "Kismet/KismetMathLibrary.h"

void UGreylineFPAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const APawn* OwnerPawn = TryGetPawnOwner();
	if (!OwnerPawn)
	{
		return;
	}

	const FVector Vel = OwnerPawn->GetVelocity();
	GroundSpeed = FVector(Vel.X, Vel.Y, 0.f).Size();

	if (const ACharacter* Char = Cast<ACharacter>(OwnerPawn))
	{
		bIsCrouching = Char->bIsCrouched;
		if (const UCharacterMovementComponent* CMC = Char->GetCharacterMovement())
		{
			bIsAirborne = CMC->IsFalling();
		}
	}

	if (const AGreylineCharacter* GC = Cast<AGreylineCharacter>(OwnerPawn))
	{
		if (const AGreylineWeapon* Wep = GC->GetCurrentWeapon())
		{
			bIsSprinting = Wep->bSprinting;
			ADSAlpha = Wep->ADSAlpha;
			bIsReloading = Wep->bReloading;
			LeftHandIKAlpha = (bIsReloading || bIsSprinting) ? 0.f : 1.f;
		}
		else
		{
			bIsSprinting = false;
			ADSAlpha = 0.f;
			bIsReloading = false;
			LeftHandIKAlpha = 0.f;
		}
	}
}

void UGreylineTPAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	const APawn* OwnerPawn = TryGetPawnOwner();
	if (!OwnerPawn)
	{
		return;
	}

	const FVector Vel = OwnerPawn->GetVelocity();
	GroundSpeed = FVector(Vel.X, Vel.Y, 0.f).Size();

	const FRotator ActorRot = OwnerPawn->GetActorRotation();
	const FRotator AimRot = OwnerPawn->GetBaseAimRotation();
	AimPitchDeg = FMath::ClampAngle(FRotator::NormalizeAxis(AimRot.Pitch - ActorRot.Pitch), -75.f, 75.f);

	if (GroundSpeed > 5.f)
	{
		const FRotator VelRot = Vel.ToOrientationRotator();
		DirectionDeg = FRotator::NormalizeAxis(VelRot.Yaw - ActorRot.Yaw);
	}
	else
	{
		DirectionDeg = 0.f;
	}

	if (const ACharacter* Char = Cast<ACharacter>(OwnerPawn))
	{
		bIsCrouching = Char->bIsCrouched;
	}

	if (const AGreylineEnemyAI* AI = Cast<AGreylineEnemyAI>(OwnerPawn))
	{
		bIsDead = AI->IsDeadFlag();
	}
}
