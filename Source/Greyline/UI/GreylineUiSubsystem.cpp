#include "UI/GreylineUiSubsystem.h"
#include "UI/GreylineUiViewModel.h"

#include "Engine/Texture2D.h"

void UGreylineUiSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	ActiveTheme = LoadObject<UGreylineUiTheme>(nullptr, TEXT("/Game/UI/DA_GreylineUiTheme.DA_GreylineUiTheme"));
	if (!ActiveTheme)
	{
		ActiveTheme = UGreylineUiTheme::CreateDefaultFallback(this);
	}

	ViewModel = NewObject<UGreylineUiViewModel>(this);
	for (int32 i = 0; i < 8; ++i) bUseUmgForMode[i] = false;
}

UTexture2D* UGreylineUiSubsystem::GetItemIcon(const FString& AssetId)
{
	if (AssetId.IsEmpty()) return nullptr;
	if (TObjectPtr<UTexture2D>* Cached = IconCache.Find(AssetId))
	{
		return Cached->Get();
	}
	const FString Path = FString::Printf(TEXT("/Game/UI/Icons/Items/T_Icon_%s.T_Icon_%s"), *AssetId, *AssetId);
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *Path);
	if (Tex) IconCache.Add(AssetId, Tex);
	return Tex;
}

bool UGreylineUiSubsystem::IsUmgActiveForMode(int32 UiMode) const
{
	return (UiMode >= 0 && UiMode < 8) ? bUseUmgForMode[UiMode] : false;
}

void UGreylineUiSubsystem::SetUmgActiveForMode(int32 UiMode, bool bEnabled)
{
	if (UiMode >= 0 && UiMode < 8) bUseUmgForMode[UiMode] = bEnabled;
}

bool UGreylineUiSubsystem::IsAnyUmgActive() const
{
	for (int32 i = 0; i < 8; ++i) if (bUseUmgForMode[i]) return true;
	return false;
}
