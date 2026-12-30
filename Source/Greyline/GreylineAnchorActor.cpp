#include "GreylineAnchorActor.h"

#include "Components/SceneComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"

AGreylineAnchorActor::AGreylineAnchorActor()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("AnchorRoot"));
}

AGreylineAnchorActor* AGreylineAnchorActor::FindAnchor(UWorld* World, EGreylineAnchorType Type, const FString& InAnchorId)
{
	if (!World) return nullptr;
	for (TActorIterator<AGreylineAnchorActor> It(World); It; ++It)
	{
		AGreylineAnchorActor* A = *It;
		if (!A || A->AnchorType != Type) continue;
		if (InAnchorId.IsEmpty() || A->AnchorId.Equals(InAnchorId, ESearchCase::IgnoreCase))
		{
			return A;
		}
	}
	return nullptr;
}

TArray<AGreylineAnchorActor*> AGreylineAnchorActor::FindAllAnchorsOfType(UWorld* World, EGreylineAnchorType Type)
{
	TArray<AGreylineAnchorActor*> Out;
	if (!World) return Out;
	for (TActorIterator<AGreylineAnchorActor> It(World); It; ++It)
	{
		if (AGreylineAnchorActor* A = *It)
		{
			if (A->AnchorType == Type) Out.Add(A);
		}
	}
	return Out;
}
