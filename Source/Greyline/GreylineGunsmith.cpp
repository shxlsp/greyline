#include "GreylineGunsmith.h"
#include "GreylineGameLibrary.h"

#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace GreylineGunsmith
{
	// ---------------- 本地简易 CSV 解析（RFC4180 引号兼容） ----------------
	static TArray<FString> ParseCsvLine(const FString& Line)
	{
		TArray<FString> Out;
		FString Cur;
		bool bInQuotes = false;
		for (int32 i = 0; i < Line.Len(); ++i)
		{
			const TCHAR Ch = Line[i];
			if (bInQuotes)
			{
				if (Ch == TEXT('"'))
				{
					if (i + 1 < Line.Len() && Line[i + 1] == TEXT('"')) { Cur.AppendChar(TEXT('"')); ++i; }
					else bInQuotes = false;
				}
				else Cur.AppendChar(Ch);
			}
			else
			{
				if (Ch == TEXT('"')) bInQuotes = true;
				else if (Ch == TEXT(',')) { Cur.TrimStartAndEndInline(); Out.Add(Cur); Cur.Reset(); }
				else Cur.AppendChar(Ch);
			}
		}
		Cur.TrimStartAndEndInline();
		Out.Add(Cur);
		return Out;
	}

	static bool LoadCsvCells(const TCHAR* RelativePath, TArray<TArray<FString>>& OutRows, TArray<FString>& OutHeaders)
	{
		OutRows.Reset();
		OutHeaders.Reset();
		FString Csv;
		const FString FullPath = FPaths::ProjectDir() / RelativePath;
		if (!FFileHelper::LoadFileToString(Csv, *FullPath))
		{
			UE_LOG(LogTemp, Warning, TEXT("GreylineGunsmith: CSV not found: %s"), *FullPath);
			return false;
		}
		if (!Csv.IsEmpty() && Csv[0] == 0xFEFF) Csv.RightChopInline(1);
		TArray<FString> Lines;
		Csv.ParseIntoArrayLines(Lines);
		for (FString& L : Lines)
		{
			while (L.StartsWith(TEXT("\r"))) L.RightChopInline(1);
			if (L.TrimStartAndEnd().IsEmpty()) continue;
			TArray<FString> Cells = ParseCsvLine(L);
			if (OutHeaders.Num() == 0) OutHeaders = Cells;
			else OutRows.Add(Cells);
		}
		return OutHeaders.Num() > 0;
	}

	static int32 HeaderIndex(const TArray<FString>& Headers, const TCHAR* Name)
	{
		for (int32 i = 0; i < Headers.Num(); ++i)
		{
			if (Headers[i].Equals(Name, ESearchCase::IgnoreCase)) return i;
		}
		return INDEX_NONE;
	}

	static FString CellAt(const TArray<FString>& Row, int32 Idx)
	{
		return (Idx != INDEX_NONE && Row.IsValidIndex(Idx)) ? Row[Idx].TrimStartAndEnd() : FString();
	}

	// ---------------- 配件表缓存 ----------------
	static TArray<FGreylineAttachmentRow> CachedAttachments;

	const TArray<FGreylineAttachmentRow>& GetAttachments()
	{
		if (CachedAttachments.Num() == 0) ReloadAttachments();
		return CachedAttachments;
	}

	void ReloadAttachments()
	{
		CachedAttachments.Reset();
		TArray<TArray<FString>> Rows; TArray<FString> Headers;
		if (!LoadCsvCells(TEXT("data/attachments.csv"), Rows, Headers)) return;

		const int32 CId = HeaderIndex(Headers, TEXT("attach_id"));
		const int32 CName = HeaderIndex(Headers, TEXT("display_name"));
		const int32 CSlot = HeaderIndex(Headers, TEXT("slot"));
		const int32 CCal = HeaderIndex(Headers, TEXT("compatible_calibers"));
		const int32 CPrice = HeaderIndex(Headers, TEXT("price"));
		const int32 CSell = HeaderIndex(Headers, TEXT("sell_value"));
		const int32 CMag = HeaderIndex(Headers, TEXT("mag_size_add"));
		const int32 CRel = HeaderIndex(Headers, TEXT("reload_mult"));
		const int32 CPitch = HeaderIndex(Headers, TEXT("recoil_pitch_mult"));
		const int32 CYaw = HeaderIndex(Headers, TEXT("recoil_yaw_mult"));
		const int32 CAdsTime = HeaderIndex(Headers, TEXT("ads_time_mult"));
		const int32 CAdsSpread = HeaderIndex(Headers, TEXT("ads_spread_mult"));
		const int32 CHipSpread = HeaderIndex(Headers, TEXT("hip_spread_mult"));
		const int32 CZoom = HeaderIndex(Headers, TEXT("zoom_mult"));
		const int32 CSil = HeaderIndex(Headers, TEXT("silenced"));
		const int32 CWeight = HeaderIndex(Headers, TEXT("weight_kg"));
		const int32 CDesc = HeaderIndex(Headers, TEXT("desc"));

		for (const TArray<FString>& Row : Rows)
		{
			FGreylineAttachmentRow A;
			A.attach_id = CellAt(Row, CId);
			if (A.attach_id.IsEmpty()) continue;
			A.display_name = CellAt(Row, CName);
			A.slot = CellAt(Row, CSlot);
			A.compatible_calibers = CellAt(Row, CCal);
			A.price = FCString::Atoi(*CellAt(Row, CPrice));
			A.sell_value = FCString::Atoi(*CellAt(Row, CSell));
			A.mag_size_add = FCString::Atoi(*CellAt(Row, CMag));
			A.reload_mult = FCString::Atof(*CellAt(Row, CRel));
			A.recoil_pitch_mult = FCString::Atof(*CellAt(Row, CPitch));
			A.recoil_yaw_mult = FCString::Atof(*CellAt(Row, CYaw));
			A.ads_time_mult = FCString::Atof(*CellAt(Row, CAdsTime));
			A.ads_spread_mult = FCString::Atof(*CellAt(Row, CAdsSpread));
			A.hip_spread_mult = FCString::Atof(*CellAt(Row, CHipSpread));
			A.zoom_mult = FCString::Atof(*CellAt(Row, CZoom));
			A.silenced = FCString::Atoi(*CellAt(Row, CSil));
			A.weight_kg = FCString::Atof(*CellAt(Row, CWeight));
			A.desc = CellAt(Row, CDesc);
			if (A.compatible_calibers.IsEmpty()) A.compatible_calibers = TEXT("All");
			CachedAttachments.Add(MoveTemp(A));
		}
	}

	bool FindAttachment(const FString& AttachId, FGreylineAttachmentRow& Out)
	{
		for (const FGreylineAttachmentRow& A : GetAttachments())
		{
			if (A.attach_id == AttachId) { Out = A; return true; }
		}
		return false;
	}

	TArray<FString> GetSlotNames()
	{
		return { TEXT("Optic"), TEXT("Muzzle"), TEXT("Grip"), TEXT("Mag"), TEXT("Stock") };
	}

	FString SlotDisplayName(const FString& Slot)
	{
		if (Slot == TEXT("Optic")) return TEXT("瞄具");
		if (Slot == TEXT("Muzzle")) return TEXT("枪口");
		if (Slot == TEXT("Grip")) return TEXT("前握把");
		if (Slot == TEXT("Mag")) return TEXT("弹匣");
		if (Slot == TEXT("Stock")) return TEXT("枪托");
		return Slot;
	}

	// ---------------- 武器分类 / 允许槽位（本地读 weapons.csv，兼容缺列） ----------------
	struct FWeaponGearInfo
	{
		FString Category;
		FString AllowedSlots;
	};

	static TMap<FString, FWeaponGearInfo> WeaponGearCache;
	static bool WeaponGearLoaded = false;

	static void LoadWeaponGearInfo()
	{
		WeaponGearCache.Reset();
		WeaponGearLoaded = true;

		TArray<TArray<FString>> Rows; TArray<FString> Headers;
		if (!LoadCsvCells(TEXT("data/weapons.csv"), Rows, Headers)) return;

		const int32 CId = HeaderIndex(Headers, TEXT("weapon_id"));
		const int32 CCaliber = HeaderIndex(Headers, TEXT("caliber"));
		const int32 CCategory = HeaderIndex(Headers, TEXT("category"));
		const int32 CSlots = HeaderIndex(Headers, TEXT("attachment_slots"));

		for (const TArray<FString>& Row : Rows)
		{
			const FString WId = CellAt(Row, CId);
			if (WId.IsEmpty()) continue;
			FWeaponGearInfo Info;
			Info.Category = CellAt(Row, CCategory);
			Info.AllowedSlots = CellAt(Row, CSlots);
			if (Info.Category.IsEmpty())
			{
				const FString Caliber = CellAt(Row, CCaliber);
				// 回退推断：口径 12g 霰弹、.338/.50 狙击、9x19/.45 且短管 PDW 之外先按口径
				if (Caliber == TEXT("12g")) Info.Category = TEXT("SG");
				else if (Caliber == TEXT(".338") || Caliber == TEXT(".50")) Info.Category = TEXT("SR");
				else Info.Category = TEXT("AR");
			}
			if (Info.AllowedSlots.IsEmpty()) Info.AllowedSlots = TEXT("Optic|Muzzle|Grip|Mag|Stock");
			WeaponGearCache.Add(WId, MoveTemp(Info));
		}
	}

	static const FWeaponGearInfo* FindWeaponGear(const FString& WeaponId)
	{
		if (!WeaponGearLoaded) LoadWeaponGearInfo();
		const FWeaponGearInfo* Found = WeaponGearCache.Find(WeaponId);
		if (Found) return Found;
		// 回退：从 GreylineData 目录再兜底一次（weapons.csv 可能在缓存刷新后被补全）
		FGreylineWeaponRow Row;
		if (GreylineData::FindWeapon(WeaponId, Row))
		{
			FWeaponGearInfo Info;
			Info.Category = (Row.caliber == TEXT("12g")) ? TEXT("SG") : TEXT("AR");
			Info.AllowedSlots = TEXT("Optic|Muzzle|Grip|Mag|Stock");
			WeaponGearCache.Add(WeaponId, Info);
			return WeaponGearCache.Find(WeaponId);
		}
		return nullptr;
	}

	FString GetWeaponCategory(const FString& WeaponId)
	{
		const FWeaponGearInfo* Info = FindWeaponGear(WeaponId);
		if (Info && !Info->Category.IsEmpty()) return Info->Category;
		return TEXT("AR");
	}

	bool IsSlotAllowedForWeapon(const FString& Slot, const FString& WeaponId)
	{
		bool bSlotLegal = false;
		for (const FString& S : GetSlotNames())
		{
			if (S == Slot) { bSlotLegal = true; break; }
		}
		if (!bSlotLegal) return false;

		const FWeaponGearInfo* Info = FindWeaponGear(WeaponId);
		const FString Allowed = (Info && !Info->AllowedSlots.IsEmpty()) ? Info->AllowedSlots : TEXT("Optic|Muzzle|Grip|Mag|Stock");
		TArray<FString> Slots;
		Allowed.ParseIntoArray(Slots, TEXT("|"), false);
		for (FString& S : Slots)
		{
			if (S.TrimStartAndEnd() == Slot) return true;
		}
		return false;
	}

	bool IsAttachmentCompatible(const FString& AttachId, const FString& WeaponId)
	{
		FGreylineAttachmentRow A;
		if (!FindAttachment(AttachId, A)) return false;

		FGreylineWeaponRow WeaponRow;
		if (!GreylineData::FindWeapon(WeaponId, WeaponRow)) return false;

		if (!IsSlotAllowedForWeapon(A.slot, WeaponId)) return false;

		if (A.compatible_calibers == TEXT("All")) return true;
		TArray<FString> Calibers;
		A.compatible_calibers.ParseIntoArray(Calibers, TEXT("|"), false);
		for (FString& C : Calibers)
		{
			if (C.TrimStartAndEnd() == WeaponRow.caliber) return true;
		}
		return false;
	}

	static FString MultPercentText(float Mult, const TCHAR* Label)
	{
		const int32 Pct = FMath::RoundToInt(FMath::Abs(Mult - 1.f) * 100.f);
		if (Pct <= 0) return FString();
		const FString Sign = (Mult < 1.f) ? TEXT("-") : TEXT("+");
		return FString::Printf(TEXT("%s %s%d%%"), Label, *Sign, Pct);
	}

	FString BuildSummaryText(const TArray<FString>& AttachIds, const FString& WeaponId)
	{
		TArray<FString> Parts;
		float PitchMult = 1.f, YawMult = 1.f, ReloadMult = 1.f, ZoomMult = 1.f;
		bool bSilenced = false;
		bool bHasOptic = false;

		for (const FString& Id : AttachIds)
		{
			FGreylineAttachmentRow A;
			if (!FindAttachment(Id, A)) continue;
			if (!WeaponId.IsEmpty() && !IsAttachmentCompatible(Id, WeaponId)) continue;

			PitchMult *= A.recoil_pitch_mult;
			YawMult *= A.recoil_yaw_mult;
			ReloadMult *= A.reload_mult;
			ZoomMult *= A.zoom_mult;
			if (A.silenced != 0) bSilenced = true;
			if (A.slot == TEXT("Optic") && A.zoom_mult > 1.01f) bHasOptic = true;
		}

		const FString PitchText = MultPercentText(PitchMult, TEXT("后坐"));
		if (!PitchText.IsEmpty()) Parts.Add(PitchText);
		const FString YawText = MultPercentText(YawMult, TEXT("横向后坐"));
		if (!YawText.IsEmpty()) Parts.Add(YawText);
		const FString ReloadText = MultPercentText(ReloadMult, TEXT("换弹"));
		if (!ReloadText.IsEmpty()) Parts.Add(ReloadText);
		if (bHasOptic) Parts.Add(FString::Printf(TEXT("倍镜 ×%.2f"), ZoomMult));
		if (bSilenced) Parts.Add(TEXT("消音"));

		return FString::Join(Parts, TEXT(" | "));
	}

	// ---------------- 纯数值重算 ----------------
	bool ComputeModifiedRow(const FGreylineWeaponRow& BaseRow, const TArray<FString>& AttachIds,
		FGreylineWeaponRow& OutRow, bool& OutSilenced, float& OutWeightKg)
	{
		OutRow = BaseRow;
		OutSilenced = false;
		OutWeightKg = 0.f;

		float ReloadMult = 1.f;
		float RecoilPitchMult = 1.f;
		float RecoilYawMult = 1.f;
		float AdsTimeMult = 1.f;
		float AdsSpreadMult = 1.f;
		float HipSpreadMult = 1.f;
		float ZoomMult = 1.f;
		int32 MagAdd = 0;
		bool bAny = false;

		for (const FString& Id : AttachIds)
		{
			FGreylineAttachmentRow A;
			if (!FindAttachment(Id, A)) continue;

			ReloadMult *= A.reload_mult;
			RecoilPitchMult *= A.recoil_pitch_mult;
			RecoilYawMult *= A.recoil_yaw_mult;
			AdsTimeMult *= A.ads_time_mult;
			AdsSpreadMult *= A.ads_spread_mult;
			HipSpreadMult *= A.hip_spread_mult;
			ZoomMult *= A.zoom_mult;
			MagAdd += A.mag_size_add;
			OutWeightKg += A.weight_kg;
			if (A.silenced != 0) OutSilenced = true;
			bAny = true;
		}

		OutRow.mag_size = FMath::Max(1, OutRow.mag_size + MagAdd);
		OutRow.reload_tactical_s *= ReloadMult;
		OutRow.reload_empty_s *= ReloadMult;
		OutRow.recoil_pitch *= RecoilPitchMult;
		OutRow.recoil_yaw *= RecoilYawMult;
		OutRow.ads_time_ms *= AdsTimeMult;
		OutRow.ads_spread_deg *= AdsSpreadMult;
		OutRow.hip_spread_deg *= HipSpreadMult;
		OutRow.ads_zoom = FMath::Clamp(OutRow.ads_zoom * ZoomMult, 1.05f, 5.5f);
		if (OutSilenced) OutRow.muzzle_velocity_mps *= 0.92f;

		return bAny;
	}
}
