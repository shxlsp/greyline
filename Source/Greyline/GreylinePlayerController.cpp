#include "GreylinePlayerController.h"
#include "GreylineCharacter.h"
#include "GreylineHUD.h"
#include "GreylineGameMode.h"
#include "UI/GreylineUiSubsystem.h"

AGreylinePlayerController::AGreylinePlayerController()
{
	PrimaryActorTick.bCanEverTick = true;
	bShowMouseCursor = false;
	bEnableClickEvents = true;
	bEnableMouseOverEvents = true;
}

void AGreylinePlayerController::BeginPlay()
{
	Super::BeginPlay();
	ForceRefreshMouseCursor();
}

void AGreylinePlayerController::ForceRefreshMouseCursor()
{
	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetPawn());
	bool bShow = P ? (P->IsUiModalOpen() || P->bInLobbyPreRaid || P->IsDead()) : false;
	bShowMouseCursor = bShow;
	if (bShow)
	{
		FInputModeGameAndUI M;
		M.SetHideCursorDuringCapture(false);
		SetInputMode(M);
	}
	else
	{
		FInputModeGameOnly M;
		SetInputMode(M);
	}
	bAppliedCursorState = true;
	bLastCursorShown = bShow;
}

void AGreylinePlayerController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetPawn());
	bool bShow = P ? (P->IsUiModalOpen() || P->bInLobbyPreRaid || P->IsDead()) : false;
	if (!bAppliedCursorState || bShow != bLastCursorShown)
	{
		ForceRefreshMouseCursor();
	}
}

bool AGreylinePlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	AGreylineCharacter* P = Cast<AGreylineCharacter>(GetPawn());
	bool bUmgHandlesMode = false;
	if (P)
	{
		if (UGameInstance* GI = GetGameInstance())
		{
			if (const UGreylineUiSubsystem* UiSys = GI->GetSubsystem<UGreylineUiSubsystem>())
			{
				const int32 ActiveMode = P->bInLobbyPreRaid ? 1 : P->UiMode;
				bUmgHandlesMode = UiSys->IsUmgActiveForMode(ActiveMode);
			}
		}
	}

	// WO-1005：UMG 接管该模式后直接放行给 Slate/UMG（支持真实拖拽与 3D 旋看），未接管时仍走旧 Canvas HUD
	if (bUmgHandlesMode)
	{
		return Super::InputKey(Params);
	}

	if (Params.Event == IE_Pressed && Params.Key == EKeys::LeftMouseButton)
	{
		if (P && (P->IsUiModalOpen() || P->bInLobbyPreRaid))
		{
			if (AGreylineHUD* H = Cast<AGreylineHUD>(GetHUD()))
			{
				H->HandleMouseClick();
			}
			return true; // 模态面板内左键只点 UI，绝不开枪
		}
	}

	if (Params.Event == IE_Pressed && Params.Key == EKeys::RightMouseButton)
	{
		if (P && (P->IsUiModalOpen() || P->bInLobbyPreRaid))
		{
			if (AGreylineHUD* H = Cast<AGreylineHUD>(GetHUD()))
			{
				H->HandleRightMouseClick();
			}
			return true; // 模态/大厅内右键交给 HUD，不开镜
		}
	}

	if (P && P->bInLobbyPreRaid)
	{
		// 大厅观察位期间拦截鼠标射击/开镜键
		if (Params.Key == EKeys::LeftMouseButton || Params.Key == EKeys::RightMouseButton)
		{
			return true;
		}
	}

	return Super::InputKey(Params);
}
