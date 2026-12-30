#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GreylineAnchorActor.generated.h"

UENUM(BlueprintType)
enum class EGreylineAnchorType : uint8
{
	KeyRoom = 0,
	Cipher = 1,
	PaidExtract = 2,
	DropExtract = 3,
	SquadSpawn = 4,
	PlayerStart = 5,
	MobilityTestPad = 6,
	SafePhotoSpot = 7,
	LobbyStage = 8
};

/**
 * 灰港 2.0 统一关卡坐标锚点 Actor（WO-1002）：
 * 彻底消灭 C++ (GreylineActivities / GameMode / TickMobilityTest) 与 test_bridge.py 中的旧硬编码坐标。
 */
UCLASS()
class AGreylineAnchorActor : public AActor
{
	GENERATED_BODY()

public:
	AGreylineAnchorActor();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline|Anchor")
	EGreylineAnchorType AnchorType = EGreylineAnchorType::SafePhotoSpot;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline|Anchor")
	FString AnchorId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Greyline|Anchor")
	FString Param;

	UFUNCTION(BlueprintCallable, Category="Greyline|Anchor")
	static AGreylineAnchorActor* FindAnchor(UWorld* World, EGreylineAnchorType Type, const FString& InAnchorId = TEXT(""));

	UFUNCTION(BlueprintCallable, Category="Greyline|Anchor")
	static TArray<AGreylineAnchorActor*> FindAllAnchorsOfType(UWorld* World, EGreylineAnchorType Type);
};
