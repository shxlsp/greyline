#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "GreylinePlayerController.generated.h"

UCLASS()
class AGreylinePlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AGreylinePlayerController();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;

private:
	bool bAppliedCursorState = false;
	bool bLastCursorShown = false;

	UFUNCTION(BlueprintCallable, Category="Greyline")
	void ForceRefreshMouseCursor();
};
