#include "UI/Widgets/GreylineBeautyHudWidget.h"
#include "UI/GreylineUiSubsystem.h"
#include "UI/GreylineUiTheme.h"
#include "GreylineCharacter.h"
#include "GreylineWeapon.h"
#include "GreylineGameMode.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/VerticalBoxSlot.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"

TSharedRef<SWidget> UGreylineBeautyHudWidget::RebuildWidget()
{
	if (!bBuilt && WidgetTree)
	{
		bBuilt = true;
		if (UGameInstance* GI = GetGameInstance())
		{
			if (UGreylineUiSubsystem* Sys = GI->GetSubsystem<UGreylineUiSubsystem>())
			{
				Theme = Sys->GetTheme();
			}
		}
		if (!Theme) Theme = UGreylineUiTheme::CreateDefaultFallback(this);

		UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("RootCanvas"));
		WidgetTree->RootWidget = Root;

		// ========== 左下角：Apex 生命与分段护甲面板 ==========
		UBorder* VitalsBox = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("VitalsBox"));
		VitalsBox->SetBrushColor(Theme->BgDeep);
		VitalsBox->SetPadding(FMargin(18.f, 12.f, 22.f, 12.f));
		if (UCanvasPanelSlot* S = Root->AddChildToCanvas(VitalsBox))
		{
			S->SetAnchors(FAnchors(0.f, 1.f));
			S->SetAlignment(FVector2D(0.f, 1.f));
			S->SetPosition(FVector2D(42.f, -38.f));
			S->SetSize(FVector2D(360.f, 96.f));
		}

		UVerticalBox* VCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("VCol"));
		VitalsBox->SetContent(VCol);

		UHorizontalBox* TopRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), TEXT("TopRow"));
		VCol->AddChildToVerticalBox(TopRow);

		HpNumberText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("HpNum"));
		HpNumberText->SetText(FText::FromString(TEXT("100")));
		HpNumberText->SetColorAndOpacity(FSlateColor(Theme->HealthWhite));
		{
			FSlateFontInfo FI = HpNumberText->GetFont();
			FI.Size = 36;
			HpNumberText->SetFont(FI);
		}
		TopRow->AddChildToHorizontalBox(HpNumberText);

		ArmorLabelText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("ArmorLabel"));
		ArmorLabelText->SetText(FText::FromString(TEXT("   T3  SHIELD")));
		ArmorLabelText->SetColorAndOpacity(FSlateColor(Theme->GetGearTierColor(3)));
		{
			FSlateFontInfo FI = ArmorLabelText->GetFont();
			FI.Size = 14;
			ArmorLabelText->SetFont(FI);
		}
		if (UHorizontalBoxSlot* HS = TopRow->AddChildToHorizontalBox(ArmorLabelText))
		{
			HS->SetVerticalAlignment(VAlign_Bottom);
			HS->SetPadding(FMargin(8.f, 0.f, 0.f, 6.f));
		}

		ArmorBarImg = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("ArmorBarImg"));
		if (Theme->MatArmorSegmentBar)
		{
			ArmorBarMid = UMaterialInstanceDynamic::Create(Theme->MatArmorSegmentBar, this);
			ArmorBarMid->SetScalarParameterValue(TEXT("Segments"), 4.f);
			ArmorBarMid->SetScalarParameterValue(TEXT("FillRatio"), 1.f);
			ArmorBarMid->SetScalarParameterValue(TEXT("LagRatio"), 1.f);
			ArmorBarMid->SetVectorParameterValue(TEXT("FillColor"), Theme->GetGearTierColor(3));
			ArmorBarMid->SetVectorParameterValue(TEXT("LagColor"), Theme->DamageLag);
			ArmorBarImg->SetBrushFromMaterial(ArmorBarMid);
		}
		else
		{
			ArmorBarImg->SetColorAndOpacity(Theme->GetGearTierColor(3));
		}
		ArmorBarImg->SetDesiredSizeOverride(FVector2D(320.f, 10.f));
		if (UVerticalBoxSlot* VS = VCol->AddChildToVerticalBox(ArmorBarImg))
		{
			VS->SetPadding(FMargin(0.f, 4.f, 0.f, 4.f));
		}

		HpBarFill = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("HpBarFill"));
		HpBarFill->SetColorAndOpacity(Theme->HealthWhite);
		HpBarFill->SetDesiredSizeOverride(FVector2D(320.f, 6.f));
		VCol->AddChildToVerticalBox(HpBarFill);

		// ========== 右下角：Apex 武器与大号弹药面板 ==========
		UBorder* WeaponBox = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("WeaponBox"));
		WeaponBox->SetBrushColor(Theme->BgDeep);
		WeaponBox->SetPadding(FMargin(22.f, 12.f, 20.f, 12.f));
		if (UCanvasPanelSlot* S = Root->AddChildToCanvas(WeaponBox))
		{
			S->SetAnchors(FAnchors(1.f, 1.f));
			S->SetAlignment(FVector2D(1.f, 1.f));
			S->SetPosition(FVector2D(-42.f, -38.f));
			S->SetSize(FVector2D(310.f, 96.f));
		}

		UVerticalBox* WCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("WCol"));
		WeaponBox->SetContent(WCol);

		UHorizontalBox* WTop = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), TEXT("WTop"));
		WCol->AddChildToVerticalBox(WTop);

		AmmoMagText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("AmmoMag"));
		AmmoMagText->SetText(FText::FromString(TEXT("30")));
		AmmoMagText->SetColorAndOpacity(FSlateColor(Theme->TextPrimary));
		{
			FSlateFontInfo FI = AmmoMagText->GetFont();
			FI.Size = 36;
			AmmoMagText->SetFont(FI);
		}
		WTop->AddChildToHorizontalBox(AmmoMagText);

		AmmoResText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("AmmoRes"));
		AmmoResText->SetText(FText::FromString(TEXT(" / 90")));
		AmmoResText->SetColorAndOpacity(FSlateColor(Theme->TextSecondary));
		{
			FSlateFontInfo FI = AmmoResText->GetFont();
			FI.Size = 18;
			AmmoResText->SetFont(FI);
		}
		if (UHorizontalBoxSlot* HS = WTop->AddChildToHorizontalBox(AmmoResText))
		{
			HS->SetVerticalAlignment(VAlign_Bottom);
			HS->SetPadding(FMargin(6.f, 0.f, 0.f, 6.f));
		}

		UHorizontalBox* WBot = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), TEXT("WBot"));
		WCol->AddChildToVerticalBox(WBot);

		WeaponNameText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("WeaponName"));
		WeaponNameText->SetText(FText::FromString(TEXT("M4A1 TACTICAL")));
		WeaponNameText->SetColorAndOpacity(FSlateColor(Theme->TextPrimary));
		{
			FSlateFontInfo FI = WeaponNameText->GetFont();
			FI.Size = 13;
			WeaponNameText->SetFont(FI);
		}
		WBot->AddChildToHorizontalBox(WeaponNameText);

		CaliberBadgeText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("CalBadge"));
		CaliberBadgeText->SetText(FText::FromString(TEXT("   5.56 · T3")));
		CaliberBadgeText->SetColorAndOpacity(FSlateColor(Theme->GetGearTierColor(3)));
		{
			FSlateFontInfo FI = CaliberBadgeText->GetFont();
			FI.Size = 13;
			CaliberBadgeText->SetFont(FI);
		}
		WBot->AddChildToHorizontalBox(CaliberBadgeText);

		// ========== 顶部紧凑灰潮倒计时 ==========
		UBorder* TopBadge = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("TopBadge"));
		TopBadge->SetBrushColor(Theme->BgDeep);
		TopBadge->SetPadding(FMargin(18.f, 6.f, 18.f, 6.f));
		if (UCanvasPanelSlot* S = Root->AddChildToCanvas(TopBadge))
		{
			S->SetAnchors(FAnchors(0.5f, 0.f));
			S->SetAlignment(FVector2D(0.5f, 0.f));
			S->SetPosition(FVector2D(0.f, 20.f));
			S->SetAutoSize(true);
		}
		TimerText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("TimerText"));
		TimerText->SetText(FText::FromString(TEXT("SECTOR-09  |  15:00")));
		TimerText->SetColorAndOpacity(FSlateColor(Theme->TextPrimary));
		{
			FSlateFontInfo FI = TimerText->GetFont();
			FI.Size = 15;
			TimerText->SetFont(FI);
		}
		TopBadge->SetContent(TimerText);

		// ========== 中心动态准星与护甲色跳字 ==========
		UImage* Dot = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("CrosshairDot"));
		Dot->SetColorAndOpacity(FLinearColor(1.f, 1.f, 1.f, 0.92f));
		if (UCanvasPanelSlot* S = Root->AddChildToCanvas(Dot))
		{
			S->SetAnchors(FAnchors(0.5f, 0.5f));
			S->SetAlignment(FVector2D(0.5f, 0.5f));
			S->SetSize(FVector2D(4.f, 4.f));
		}

		DamagePopupText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("DmgPopup"));
		DamagePopupText->SetVisibility(ESlateVisibility::Hidden);
		{
			FSlateFontInfo FI = DamagePopupText->GetFont();
			FI.Size = 22;
			DamagePopupText->SetFont(FI);
		}
		if (UCanvasPanelSlot* S = Root->AddChildToCanvas(DamagePopupText))
		{
			S->SetAnchors(FAnchors(0.5f, 0.5f));
			S->SetAlignment(FVector2D(0.f, 1.f));
			S->SetPosition(FVector2D(28.f, -12.f));
			S->SetAutoSize(true);
		}
	}
	return Super::RebuildWidget();
}

void UGreylineBeautyHudWidget::NativeConstruct()
{
	Super::NativeConstruct();
}

UGreylineBeautyHudWidget* UGreylineBeautyHudWidget::SpawnForPlayer(APlayerController* PC)
{
	if (!PC) return nullptr;
	UGreylineBeautyHudWidget* W = CreateWidget<UGreylineBeautyHudWidget>(PC, UGreylineBeautyHudWidget::StaticClass());
	if (W) W->AddToViewport(50);
	return W;
}

void UGreylineBeautyHudWidget::PushDamageNumber(float Amount, int32 ArmorTier, bool bCracked, bool bHeadshot)
{
	if (!DamagePopupText || !Theme) return;
	FString Label = FString::Printf(TEXT("%.0f%s"), Amount, bCracked ? TEXT("  SHIELD CRACK!") : (bHeadshot ? TEXT(" !") : TEXT("")));
	DamagePopupText->SetText(FText::FromString(Label));
	const FLinearColor Col = bHeadshot ? Theme->DangerRed : (ArmorTier > 0 ? Theme->GetGearTierColor(ArmorTier) : Theme->HealthWhite);
	DamagePopupText->SetColorAndOpacity(FSlateColor(Col));
	DamagePopupText->SetVisibility(ESlateVisibility::HitTestInvisible);
	PopupTimer = bCracked ? 1.25f : 0.72f;
}

void UGreylineBeautyHudWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!Theme) return;

	if (PopupTimer > 0.f && DamagePopupText)
	{
		PopupTimer -= InDeltaTime;
		if (PopupTimer <= 0.f) DamagePopupText->SetVisibility(ESlateVisibility::Hidden);
	}

	AGreylineCharacter* P = Cast<AGreylineCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
	if (!P) return;

	const float Hp = P->GetHealth();
	const float MaxHp = FMath::Max(1.f, (float)P->GetMaxHealthValue());
	if (HpNumberText)
	{
		HpNumberText->SetText(FText::FromString(FString::Printf(TEXT("%.0f"), Hp)));
		HpNumberText->SetColorAndOpacity(FSlateColor(Hp < MaxHp * 0.3f ? Theme->DangerRed : Theme->HealthWhite));
	}
	if (HpBarFill)
	{
		const float Ratio = FMath::Clamp(Hp / MaxHp, 0.f, 1.f);
		HpBarFill->SetRenderScale(FVector2D(Ratio, 1.f));
		HpBarFill->SetColorAndOpacity(Hp < MaxHp * 0.3f ? Theme->DangerRed : Theme->HealthWhite);
	}

	const int32 VTier = P->GetVestTier();
	const float AMax = FMath::Max(1.f, P->GetArmorMaxDur());
	const float ARatio = P->GetVestTier() > 0 ? FMath::Clamp(P->GetArmorDur() / AMax, 0.f, 1.f) : 0.f;
	ArmorLagRatio = (ArmorLagRatio > ARatio) ? FMath::FInterpTo(ArmorLagRatio, ARatio, InDeltaTime, 3.2f) : ARatio;
	if (ArmorLabelText)
	{
		ArmorLabelText->SetText(FText::FromString(VTier > 0 ? FString::Printf(TEXT("   T%d  ARMOR  %.0f"), VTier, P->GetArmorDur()) : TEXT("   NO ARMOR")));
		ArmorLabelText->SetColorAndOpacity(FSlateColor(Theme->GetGearTierColor(FMath::Max(1, VTier))));
	}
	if (ArmorBarMid)
	{
		ArmorBarMid->SetScalarParameterValue(TEXT("Segments"), (float)FMath::Clamp(VTier + 1, 2, 6));
		ArmorBarMid->SetScalarParameterValue(TEXT("FillRatio"), ARatio);
		ArmorBarMid->SetScalarParameterValue(TEXT("LagRatio"), ArmorLagRatio);
		ArmorBarMid->SetVectorParameterValue(TEXT("FillColor"), Theme->GetGearTierColor(FMath::Max(1, VTier)));
	}

	if (AGreylineWeapon* W = P->GetCurrentWeapon())
	{
		if (AmmoMagText) AmmoMagText->SetText(FText::FromString(FString::Printf(TEXT("%d"), W->AmmoInMag)));
		if (AmmoResText) AmmoResText->SetText(FText::FromString(FString::Printf(TEXT(" / %d"), W->GetDisplayReserveAmmo())));
		if (WeaponNameText) WeaponNameText->SetText(FText::FromString(W->WeaponId));
		if (CaliberBadgeText)
		{
			CaliberBadgeText->SetText(FText::FromString(FString::Printf(TEXT("   %s · T%d"), *W->Row.caliber, W->Ammo.pen_tier)));
			CaliberBadgeText->SetColorAndOpacity(FSlateColor(Theme->GetGearTierColor(W->Ammo.pen_tier)));
		}
	}

	if (AGreylineGameMode* GM = Cast<AGreylineGameMode>(UGameplayStatics::GetGameMode(GetWorld())))
	{
		if (TimerText)
		{
			const int32 Secs = FMath::Max(0, (int32)GM->RaidTimeRemaining);
			TimerText->SetText(FText::FromString(FString::Printf(TEXT("SECTOR-09  |  %02d:%02d"), Secs / 60, Secs % 60)));
			TimerText->SetColorAndOpacity(FSlateColor(Secs <= 180 ? Theme->DangerRed : Theme->TextPrimary));
		}
	}
}
