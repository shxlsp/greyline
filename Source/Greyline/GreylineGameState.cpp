#include "GreylineGameState.h"
#include "Net/UnrealNetwork.h"

AGreylineGameState::AGreylineGameState()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AGreylineGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGreylineGameState, bRaidStarted);
	DOREPLIFETIME(AGreylineGameState, bRaidEnded);
	DOREPLIFETIME(AGreylineGameState, RaidTimeRemaining);
	DOREPLIFETIME(AGreylineGameState, EndReason);
	DOREPLIFETIME(AGreylineGameState, EndTitleText);
	DOREPLIFETIME(AGreylineGameState, ExtractedPlayerCount);
	DOREPLIFETIME(AGreylineGameState, DeadPlayerCount);
}