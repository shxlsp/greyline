#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "GreylineTypes.h"
#include "GreylineHUD.generated.h"

class AGreylineCharacter;
class AGreylineGameMode;
class UGreylineProfileSubsystem;
class AGreylineEnemyAI;
class AGreylineLootContainer;
class UFont;

struct FGreylineHudButton
{
	FBox2D Rect;
	FString Tag;
	FString Param;
};

// 右键快捷操作命中的格子记录（格子矩形 + 物品 Uid + 所属背包）
struct FGreylineHudItemHit
{
	FBox2D Rect;
	FString Uid;
	FString BagKey; // Rig / Main / Safe / Stash / Loot
};

UCLASS()
class AGreylineHUD : public AHUD
{
	GENERATED_BODY()

public:
	AGreylineHUD();

	virtual void DrawHUD() override;

	bool HandleMouseClick();
	void ExecuteHudAction(const FString& Tag, const FString& Param);

	// 供自动化测试直接触发按钮动作（不依赖屏幕鼠标坐标；WO-1005 经由 ViewModel 转发）
	UFUNCTION(BlueprintCallable, Category="Greyline|Test")
	void TestClickButton(const FString& Tag, const FString& Param);

	// 右键快捷操作（PlayerController 在模态/大厅按下右键时调用）
	void HandleRightMouseClick();

private:
	struct FVirtualTransform
	{
		float S = 1.f;
		float Ox = 0.f;
		float Oy = 0.f;
	};

	UFont* Font = nullptr;
	FVirtualTransform VT;
	float VMouseX = -1.f, VMouseY = -1.f;
	TArray<FGreylineHudButton> Buttons;
	TArray<FGreylineHudItemHit> GridItemHits;

	FString LobbyTab = TEXT("loadout"); // loadout / gunsmith / stash / shop / upgrade / archive
	FString ShopFilter = TEXT("All");
	int32 ShopPage = 0;
	FString SelectedStashUid;
	float ToastTimer = 0.f;
	FString ToastText;
	float LastTickDrawTime = -1.f;
	float CachedAliveAI = 0.f;
	float AICountRefreshTimer = 0.f;
	float PrevLastKillTTK = -1.f;
	float KillBannerTimer = 0.f;
	FString BannerKillText;

	// 二期：改枪台 / 图鉴 / 设置菜单状态
	int32 GS_Slot = 1;
	FString GS_CatSlot = TEXT("Optic");
	int32 GS_Page = 0;
	int32 ArchivePage = 0;
	bool LobbySettingsOpen = false;

	void ToVirtualMouse();
	FVector2D ToScreen(float VX, float VY) const { return FVector2D(VT.Ox + VX * VT.S, VT.Oy + VY * VT.S); }

	// 基础绘制原语（全部接受虚拟坐标）
	void Rect(float X, float Y, float W, float H, const FLinearColor& C);
	void SlantPanel(float X, float Y, float W, float H, float Slant, const FLinearColor& C);
	void Diamond(float CX, float CY, float R, const FLinearColor& Fill, const FLinearColor& Outline);
	void Border(float X, float Y, float W, float H, const FLinearColor& C, float Th = 1.5f);
	void Line(float X1, float Y1, float X2, float Y2, const FLinearColor& C, float Th = 1.5f);
	void Text(const FString& S, float X, float Y, int32 Size, const FLinearColor& C, bool bCenterX = false);
	float TextWidthApprox(const FString& S, int32 Size) const;
	void Button(const FString& Tag, const FString& Param, float X, float Y, float W, float H, const FString& Label, bool bPrimary = false, bool bEnabled = true, int32 FontSize = 18);

	void RegisterGridHit(float X, float Y, float W, float H, const FString& Uid, const FString& BagKey);
	void HandleRightClickOnUid(const FString& Uid);

	void DrawCompass(AGreylineCharacter* P);
	void DrawInGameHud(AGreylineCharacter* P, AGreylineGameMode* GM);
	void DrawBagGrid(const FBagGrid& Bag, float X, float Y, float Cell, const FString& SelUidStr, const FString& SelectTag, const FString& BagKey, bool bSafeStyle = false);
	void DrawLobby(AGreylineCharacter* P, AGreylineGameMode* GM);
	void DrawLobbyLoadout(AGreylineCharacter* P);
	void DrawLobbyGunsmith(AGreylineCharacter* P);
	void DrawLobbyStash(AGreylineCharacter* P);
	void DrawLobbyShop(AGreylineCharacter* P);
	void DrawLobbyUpgrade(AGreylineCharacter* P);
	void DrawLobbyArchive(AGreylineCharacter* P);
	void DrawLootOrBagModal(AGreylineCharacter* P);
	void DrawTacticalMap(AGreylineCharacter* P);
	void DrawSettingsMenu(AGreylineCharacter* P, bool bInLobby);
	void DrawResultScreen(AGreylineCharacter* P, AGreylineGameMode* GM);

	UGreylineProfileSubsystem* GetProfile() const;
	AGreylineGameMode* GetGM() const;
	void ShowToast(const FString& Msg);
	FString GetWeaponDisplayName(const FString& Wid) const;
	FString GetItemNameByRef(const FString& Kind, const FString& RefId, const FString& Fallback) const;
};
