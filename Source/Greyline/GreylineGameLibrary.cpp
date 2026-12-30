#include "GreylineGameLibrary.h"

#include "Engine/DataTable.h"
#include "Engine/Font.h"
#include "Engine/FontFace.h"
#include "Fonts/CompositeFont.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace GreylineData
{
	// RFC-4180 简易 CSV 行解析（支持双引号包裹与 "" 转义、字段内逗号）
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
		OutRows.Reset(); OutHeaders.Reset();
		FString Csv;
		const FString FullPath = FPaths::ProjectDir() / RelativePath;
		if (!FFileHelper::LoadFileToString(Csv, *FullPath))
		{
			UE_LOG(LogTemp, Error, TEXT("Greyline CSV load failed: %s"), *FullPath);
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

	template<typename T>
	static void LoadCsvStructs(const TCHAR* RelativePath, TArray<T>& Out, UScriptStruct* RowStruct)
	{
		Out.Reset();
		TArray<TArray<FString>> Rows; TArray<FString> Headers;
		if (!LoadCsvCells(RelativePath, Rows, Headers)) return;

		TArray<FProperty*> ColProps;
		for (const FString& H : Headers)
		{
			FProperty* P = RowStruct->FindPropertyByName(FName(*H));
			if (!P)
			{
				// 大小写不敏感回退
				for (TFieldIterator<FProperty> It(RowStruct); It; ++It)
					if (It->GetName().Equals(H, ESearchCase::IgnoreCase)) { P = *It; break; }
			}
			if (!P) UE_LOG(LogTemp, Warning, TEXT("CSV %s: unknown column '%s' ignored"), RelativePath, *H);
			ColProps.Add(P);
		}

		for (const TArray<FString>& Cells : Rows)
		{
			T Row;
			const int32 N = FMath::Min(Cells.Num(), ColProps.Num());
			for (int32 c = 0; c < N; ++c)
			{
				if (ColProps[c] && !Cells[c].IsEmpty())
					ColProps[c]->ImportText_Direct(*Cells[c], ColProps[c]->ContainerPtrToValuePtr<void>(&Row), nullptr, PPF_None);
			}
			Out.Add(Row);
		}
	}

	const TArray<FGreylineWeaponRow>& GetWeapons()
	{
		static TArray<FGreylineWeaponRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/weapons.csv"), Rows, FGreylineWeaponRow::StaticStruct());
		return Rows;
	}
	const TArray<FGreylineAmmoRow>& GetAmmos()
	{
		static TArray<FGreylineAmmoRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/ammo.csv"), Rows, FGreylineAmmoRow::StaticStruct());
		return Rows;
	}
	const TArray<FGreylineItemRow>& GetItems()
	{
		static TArray<FGreylineItemRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/items.csv"), Rows, FGreylineItemRow::StaticStruct());
		return Rows;
	}
	const TArray<FGreylineArmorRow>& GetArmors()
	{
		static TArray<FGreylineArmorRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/armor.csv"), Rows, FGreylineArmorRow::StaticStruct());
		return Rows;
	}
	const TArray<FGreylineLootTableRow>& GetLootTables()
	{
		static TArray<FGreylineLootTableRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/loot_tables.csv"), Rows, FGreylineLootTableRow::StaticStruct());
		return Rows;
	}
	const TArray<FGreylineExtractRow>& GetExtracts()
	{
		static TArray<FGreylineExtractRow> Rows;
		if (Rows.Num() == 0) LoadCsvStructs(TEXT("data/extraction_points.csv"), Rows, FGreylineExtractRow::StaticStruct());
		return Rows;
	}

	const TArray<FGreylineOperatorSpec>& GetOperators()
	{
		static TArray<FGreylineOperatorSpec> Rows;
		if (Rows.Num() > 0) return Rows;
		TArray<TArray<FString>> R; TArray<FString> H;
		if (LoadCsvCells(TEXT("data/operators.csv"), R, H))
		{
			auto Col = [&](const TCHAR* Name) -> int32 { for (int32 i = 0; i < H.Num(); ++i) if (H[i] == Name) return i; return INDEX_NONE; };
			const int32 CId = Col(TEXT("operator_id")), CDisp = Col(TEXT("display_name")), CS1 = Col(TEXT("skill1_name")), CS2 = Col(TEXT("skill2_name"));
			const int32 C1 = Col(TEXT("skill1_cd")), C2 = Col(TEXT("skill2_cd")), CSpd = Col(TEXT("speed_mult")), CDesc = Col(TEXT("desc"));
			auto At = [](const TArray<FString>& R, int32 Idx) -> FString { return (Idx != INDEX_NONE && R.IsValidIndex(Idx)) ? R[Idx] : FString(); };
			for (const TArray<FString>& Row : R)
			{
				if (At(Row, CId).IsEmpty()) continue;
				FGreylineOperatorSpec S;
				S.operator_id = At(Row, CId); S.display_name = At(Row, CDisp); S.skill1_name = At(Row, CS1); S.skill2_name = At(Row, CS2);
				S.skill1_cd = FCString::Atof(*At(Row, C1)); S.skill2_cd = FCString::Atof(*At(Row, C2));
				S.speed_mult = FCString::Atof(*At(Row, CSpd)); S.desc = At(Row, CDesc);
				Rows.Add(S);
			}
		}
		if (Rows.Num() == 0)
		{
			Rows.Add({ TEXT("OP_ASSAULT"), TEXT("突击 · 烈锋"), TEXT("动力突进"), TEXT("烟雾弹"), 18.f, 20.f, 1.06f, TEXT("短时移速与换弹加速，烟幕掩护突脸") });
			Rows.Add({ TEXT("OP_MEDIC"), TEXT("医疗 · 青囊"), TEXT("急救激素"), TEXT("烟幕墙"), 16.f, 22.f, 1.0f, TEXT("快速恢复生命并止血，大范围烟幕") });
			Rows.Add({ TEXT("OP_RECON"), TEXT("侦察 · 鹰眼"), TEXT("侦察脉冲"), TEXT("震撼闪弹"), 20.f, 20.f, 1.02f, TEXT("标记周围敌人位置，闪白震撼敌方AI") });
		}
		return Rows;
	}

	const TArray<FGreylineDifficultySpec>& GetDifficulties()
	{
		static TArray<FGreylineDifficultySpec> Rows;
		if (Rows.Num() == 0) ReloadDifficulties();
		return Rows;
	}

	void ReloadDifficulties()
	{
		static bool bReloading = false;
		if (bReloading) return;
		bReloading = true;
		TArray<FGreylineDifficultySpec> Rows;
		TArray<TArray<FString>> R; TArray<FString> H;
		if (LoadCsvCells(TEXT("data/difficulties.csv"), R, H))
		{
			auto Col = [&](const TCHAR* Name) -> int32 { for (int32 i = 0; i < H.Num(); ++i) if (H[i] == Name) return i; return INDEX_NONE; };
			const int32 CId = Col(TEXT("diff_id")), CDisp = Col(TEXT("display_name")), CFee = Col(TEXT("entry_fee"));
			const int32 CHp = Col(TEXT("ai_hp_mult")), CDmg = Col(TEXT("ai_dmg_mult")), CAcc = Col(TEXT("ai_acc_mult")), CLuck = Col(TEXT("loot_luck_mult"));
			const int32 CSquad = Col(TEXT("extra_squad_count")), CDesc = Col(TEXT("desc"));
			auto At = [](const TArray<FString>& Row, int32 Idx) -> FString { return (Idx != INDEX_NONE && Row.IsValidIndex(Idx)) ? Row[Idx] : FString(); };
			for (const TArray<FString>& Row : R)
			{
				if (At(Row, CId).IsEmpty()) continue;
				FGreylineDifficultySpec S;
				S.diff_id = At(Row, CId);
				S.display_name = At(Row, CDisp);
				S.desc = At(Row, CDesc);
				S.entry_fee = (int64)FCString::Atoi64(*At(Row, CFee));
				S.ai_hp_mult = FCString::Atof(*At(Row, CHp));
				S.ai_dmg_mult = FCString::Atof(*At(Row, CDmg));
				S.ai_acc_mult = FCString::Atof(*At(Row, CAcc));
				S.loot_luck_mult = FCString::Atof(*At(Row, CLuck));
				S.extra_squad_count = FCString::Atoi(*At(Row, CSquad));
				Rows.Add(S);
			}
		}
		if (Rows.Num() == 0)
		{
			Rows.Add({ TEXT("D_NORMAL"), TEXT("普通行动"), TEXT("常规灰港守备，适合稳扎稳打积累家底"), 0, 1.f, 1.f, 1.f, 1.f, 0 });
		}
		const_cast<TArray<FGreylineDifficultySpec>&>(GetDifficulties()) = Rows;
		bReloading = false;
	}

	void ReloadAll()
	{
		// 触发一次新加载以替换静态缓存（简化为重读进临时再覆盖）
		TArray<FGreylineWeaponRow> W; LoadCsvStructs(TEXT("data/weapons.csv"), W, FGreylineWeaponRow::StaticStruct()); const_cast<TArray<FGreylineWeaponRow>&>(GetWeapons()) = W;
		TArray<FGreylineAmmoRow> A; LoadCsvStructs(TEXT("data/ammo.csv"), A, FGreylineAmmoRow::StaticStruct()); const_cast<TArray<FGreylineAmmoRow>&>(GetAmmos()) = A;
		TArray<FGreylineItemRow> I; LoadCsvStructs(TEXT("data/items.csv"), I, FGreylineItemRow::StaticStruct()); const_cast<TArray<FGreylineItemRow>&>(GetItems()) = I;
		TArray<FGreylineArmorRow> AR; LoadCsvStructs(TEXT("data/armor.csv"), AR, FGreylineArmorRow::StaticStruct()); const_cast<TArray<FGreylineArmorRow>&>(GetArmors()) = AR;
		TArray<FGreylineLootTableRow> LT; LoadCsvStructs(TEXT("data/loot_tables.csv"), LT, FGreylineLootTableRow::StaticStruct()); const_cast<TArray<FGreylineLootTableRow>&>(GetLootTables()) = LT;
		TArray<FGreylineExtractRow> EX; LoadCsvStructs(TEXT("data/extraction_points.csv"), EX, FGreylineExtractRow::StaticStruct()); const_cast<TArray<FGreylineExtractRow>&>(GetExtracts()) = EX;
		const_cast<TArray<FGreylineOperatorSpec>&>(GetOperators()).Reset();
		GetOperators();
		ReloadDifficulties();
	}

	bool FindWeapon(const FString& WeaponId, FGreylineWeaponRow& Out)
	{
		for (const auto& R : GetWeapons()) if (R.weapon_id == WeaponId) { Out = R; return true; }
		return false;
	}
	bool FindAmmo(const FString& AmmoId, FGreylineAmmoRow& Out)
	{
		for (const auto& R : GetAmmos()) if (R.ammo_id == AmmoId) { Out = R; return true; }
		return false;
	}
	bool FindItem(const FString& ItemId, FGreylineItemRow& Out)
	{
		for (const auto& R : GetItems()) if (R.item_id == ItemId) { Out = R; return true; }
		return false;
	}
	bool FindItemByRef(const FString& Kind, const FString& RefId, FGreylineItemRow& Out)
	{
		for (const auto& R : GetItems()) if (R.kind.Equals(Kind, ESearchCase::IgnoreCase) && R.ref_id == RefId) { Out = R; return true; }
		return false;
	}
	bool FindArmor(const FString& ArmorId, FGreylineArmorRow& Out)
	{
		for (const auto& R : GetArmors()) if (R.armor_id == ArmorId) { Out = R; return true; }
		return false;
	}
	bool FindLootTable(const FString& TableId, FGreylineLootTableRow& Out)
	{
		for (const auto& R : GetLootTables()) if (R.table_id == TableId) { Out = R; return true; }
		return false;
	}
	bool FindExtract(const FString& ExtractId, FGreylineExtractRow& Out)
	{
		for (const auto& R : GetExtracts()) if (R.extract_id == ExtractId) { Out = R; return true; }
		return false;
	}
	bool FindOperator(const FString& OperatorId, FGreylineOperatorSpec& Out)
	{
		for (const auto& R : GetOperators()) if (R.operator_id == OperatorId) { Out = R; return true; }
		return false;
	}
	bool FindDifficulty(const FString& DiffId, FGreylineDifficultySpec& Out)
	{
		for (const auto& R : GetDifficulties()) if (R.diff_id == DiffId) { Out = R; return true; }
		return false;
	}

	FInventoryItem MakeItem(const FGreylineItemRow& Row, int32 Count, float DurabilityRatio)
	{
		FInventoryItem It;
		It.Uid = FGuid::NewGuid();
		It.ItemId = Row.item_id;
		It.Name = Row.display_name;
		It.Kind = Row.kind;
		It.RefId = Row.ref_id;
		It.Rarity = Row.rarity;
		It.GridW = Row.grid_w;
		It.GridH = Row.grid_h;
		It.MaxStack = FMath::Max(1, Row.max_stack);
		It.Stack = FMath::Clamp(Count, 1, It.MaxStack);
		It.WeightKg = Row.weight_kg;
		It.SellValue = Row.sell_value;
		It.HealAmount = Row.heal_amount;
		if (Row.kind.Equals(TEXT("Armor"), ESearchCase::IgnoreCase))
		{
			FGreylineArmorRow AR;
			if (FindArmor(Row.ref_id, AR))
			{
				It.MaxDurability = (float)AR.durability;
				It.Durability = FMath::Clamp((float)AR.durability * DurabilityRatio, 0.f, It.MaxDurability);
			}
		}
		else if (Row.max_uses > 0)
		{
			// 门禁卡等有使用次数的物品：Durability 表示剩余次数，MaxDurability=总次数
			It.MaxDurability = (float)Row.max_uses;
			It.Durability = FMath::Clamp((float)Row.max_uses * DurabilityRatio, 0.f, It.MaxDurability);
		}
		return It;
	}

	bool MakeItemById(const FString& ItemId, FInventoryItem& Out, int32 Count, float DurabilityRatio)
	{
		FGreylineItemRow R;
		if (!FindItem(ItemId, R)) return false;
		Out = MakeItem(R, Count, DurabilityRatio);
		return true;
	}

	FInventoryItem MakeWeaponItem(const FString& WeaponId, int32& OutSellValue)
	{
		FGreylineItemRow R; FInventoryItem It; int32 V = 0;
		if (FindItemByRef(TEXT("Weapon"), WeaponId, R)) { It = MakeItem(R, 1); V = It.SellValue; }
		OutSellValue = V;
		return It;
	}

	bool BuildWeaponItem(const FString& WeaponId, FInventoryItem& Out)
	{
		FGreylineItemRow R;
		if (!FindItemByRef(TEXT("Weapon"), WeaponId, R)) return false;
		Out = MakeItem(R, 1);
		return true;
	}

	bool BuildArmorItem(const FString& ArmorId, FInventoryItem& Out, float DurRatio)
	{
		FGreylineItemRow R;
		if (!FindItemByRef(TEXT("Armor"), ArmorId, R)) return false;
		Out = MakeItem(R, 1, DurRatio);
		return true;
	}

	float ComputeFalloffMult(float DistCm, float OptimalRangeCm)
	{
		const float SpanCm = 15000.f; // 150m 衰减跨度
		if (DistCm <= OptimalRangeCm) return 1.f;
		const float t = FMath::Clamp((DistCm - OptimalRangeCm) / SpanCm, 0.f, 1.f);
		return 1.f - (1.f - 0.65f) * t;
	}

	float ComputeBulletDamage(const FGreylineAmmoRow& Ammo, const FGreylineArmorRow* ArmorRow, float DurBefore,
		const FName& Zone, float DistCm, float OptRangeCm, bool& bOutPen, float& OutDurLoss)
	{
		float ZoneMult = 1.f;
		if (Zone == TEXT("Head")) ZoneMult = 2.2f;
		else if (Zone == TEXT("Limb")) ZoneMult = 0.65f;

		bool bCovered = false;
		if (ArmorRow && DurBefore > 0.f)
		{
			if (ArmorRow->cover_zones.IsEmpty())
			{
				bCovered = (ArmorRow->slot == TEXT("Helmet")) ? (Zone == TEXT("Head")) : (Zone == TEXT("Torso"));
			}
			else
			{
				TArray<FString> Zones;
				ArmorRow->cover_zones.ParseIntoArray(Zones, TEXT("|"), false);
				for (const FString& Z : Zones) { const FString Zt = Z.TrimStartAndEnd(); if (Zone.ToString() == Zt) bCovered = true; }
			}
		}

		bOutPen = true;
		float PenFrac = 0.f;
		if (bCovered)
		{
			if (Ammo.pen_tier > ArmorRow->armor_tier) PenFrac = 1.f;
			else if (Ammo.pen_tier == ArmorRow->armor_tier) PenFrac = 0.6f;
			else PenFrac = 0.f;
			bOutPen = FMath::FRand() < PenFrac;
		}

		float Raw = Ammo.base_damage * ZoneMult * ComputeFalloffMult(DistCm, OptRangeCm);
		if (bOutPen)
		{
			OutDurLoss = Ammo.base_damage * Ammo.armor_damage_mult * 0.3f;
			return Raw;
		}
		else
		{
			OutDurLoss = Ammo.base_damage * Ammo.armor_damage_mult * 0.04f;
			return Raw * 0.08f;
		}
	}

	TArray<FInventoryItem> RollLootTable(const FString& TableId)
	{
		TArray<FInventoryItem> Out;
		FGreylineLootTableRow T;
		if (!FindLootTable(TableId, T)) return Out;

		struct FEntry { FString Id; float W; };
		TArray<FEntry> Pool;
		TArray<FString> Parts;
		T.item_pool.ParseIntoArray(Parts, TEXT(";"), false);
		float TotalW = 0.f;
		for (FString P : Parts)
		{
			FString Id, WS;
			if (P.Split(TEXT(":"), &Id, &WS))
			{
				float W = FCString::Atof(*WS);
				if (W > 0.f) { Pool.Add({ Id.TrimStartAndEnd(), W }); TotalW += W; }
			}
		}
		if (Pool.Num() == 0 || TotalW <= 0.f) return Out;

		int32 Rolls = FMath::RandRange(T.min_rolls, FMath::Max(T.min_rolls, T.max_rolls));
		for (int32 r = 0; r < Rolls; ++r)
		{
			float Pick = FMath::FRandRange(0.f, TotalW);
			FString Chosen = Pool[0].Id;
			for (const FEntry& E : Pool) { Pick -= E.W; if (Pick <= 0.f) { Chosen = E.Id; break; } }
			FGreylineItemRow IR;
			if (!FindItem(Chosen, IR)) continue;
			int32 Count = 1;
			if (IR.kind.Equals(TEXT("Ammo"), ESearchCase::IgnoreCase)) Count = FMath::RandRange(25, IR.max_stack);
			FInventoryItem It = MakeItem(IR, Count, FMath::FRandRange(0.7f, 1.0f));
			// 非护甲物品不含护甲耐久含义；相同物品合并交给容器摆放
			Out.Add(It);
		}
		return Out;
	}

	FLinearColor RarityColor(const FString& Rarity)
	{
		// 严格对齐 02_ART_BIBLE_APEX_STYLE.md §2.2 的 5 档物品稀有度（Common/Uncommon/Rare/Epic/Red）
		if (Rarity == TEXT("Red")) return FLinearColor(1.00f, 0.21f, 0.28f);       // #FF3647 猩红大红
		if (Rarity == TEXT("Gold")) return FLinearColor(1.00f, 0.72f, 0.18f);      // 兼容旧 Gold
		if (Rarity == TEXT("Epic")) return FLinearColor(0.71f, 0.42f, 1.00f);      // #B56BFF 霓虹紫
		if (Rarity == TEXT("Rare")) return FLinearColor(0.21f, 0.65f, 1.00f);      // #35A7FF 科技蓝
		if (Rarity == TEXT("Uncommon")) return FLinearColor(0.18f, 0.90f, 0.55f);  // #2EE58B 战术绿
		return FLinearColor(0.80f, 0.82f, 0.85f);                                  // #CBD2D9 灰白
	}

	FLinearColor TierColor(int32 Tier)
	{
		switch (FMath::Clamp(Tier, 1, 6))
		{
		case 1: return FLinearColor(0.72f, 0.75f, 0.78f);
		case 2: return FLinearColor(0.32f, 0.85f, 0.42f);
		case 3: return FLinearColor(0.32f, 0.66f, 1.f);
		case 4: return FLinearColor(0.78f, 0.40f, 1.f);
		case 5: return FLinearColor(1.f, 0.76f, 0.16f);
		default: return FLinearColor(1.f, 0.22f, 0.20f);
		}
	}

	FString FormatMoney(int64 Value)
	{
		FString S = FString::Printf(TEXT("%lld"), Value);
		int32 Start = (S.StartsWith(TEXT("-"))) ? 1 : 0;
		int32 DigitCount = S.Len() - Start;
		for (int32 i = DigitCount - 3; i > 0; i -= 3)
		{
			S.InsertAt(Start + i, TEXT(','));
		}
		return S;
	}

	FString TierDisplayName(int32 Tier)
	{
		return FString::Printf(TEXT("T%d"), FMath::Clamp(Tier, 1, 6));
	}

	UFont* GetCJKFont()
	{
		static TStrongObjectPtr<UFont> CachedFont(nullptr);
		if (CachedFont.Get() != nullptr) return CachedFont.Get();

		UFontFace* Face = LoadObject<UFontFace>(nullptr, TEXT("/Game/Fonts/DroidSansFallback.DroidSansFallback"));
		if (!Face)
		{
			Face = LoadObject<UFontFace>(nullptr, TEXT("/Engine/EngineFonts/DroidSansFallback.DroidSansFallback"));
		}
		if (Face)
		{
			UFont* Font = NewObject<UFont>(GetTransientPackage(), TEXT("GreylineCJKFont"), RF_Transient);
			Font->FontCacheType = EFontCacheType::Runtime;
			FCompositeFont& CF = Font->GetMutableInternalCompositeFont();
			FTypefaceEntry Entry(TEXT("Default")); Entry.Font = FFontData(Face); CF.DefaultTypeface.Fonts.Add(Entry);
			CachedFont.Reset(Font);
			UE_LOG(LogTemp, Display, TEXT("Greyline CJK font ready (Runtime CompositeFont)."));
			return Font;
		}
		UE_LOG(LogTemp, Warning, TEXT("Greyline CJK FontFace not found, fallback to MediumFont."));
		return GEngine ? GEngine->GetMediumFont() : nullptr;
	}
}

// ---------------- FBagGrid 实现 ----------------

void FBagGrid::Resize(int32 InW, int32 InH)
{
	GridW = FMath::Max(1, InW);
	GridH = FMath::Max(1, InH);
	// 重新排布已有物品，放不下的移除保护（调用方负责先处理价值或调用方保证容量足够）
	TArray<FInventoryItem> Old = Items;
	Items.Reset();
	for (FInventoryItem It : Old)
	{
		It.PosX = -1; It.PosY = -1;
		int32 PX = 0, PY = 0;
		if (TryAutoPlace(It, PX, PY, FGuid())) { It.PosX = PX; It.PosY = PY; Items.Add(It); }
	}
}

bool FBagGrid::CanPlace(const FInventoryItem& It, int32 X, int32 Y, const FGuid& IgnoreUid) const
{
	if (X < 0 || Y < 0 || X + It.GridW > GridW || Y + It.GridH > GridH) return false;
	for (const FInventoryItem& Other : Items)
	{
		if (Other.Uid == IgnoreUid) continue;
		bool bOverlap = !(X + It.GridW <= Other.PosX || X >= Other.PosX + Other.GridW ||
			Y + It.GridH <= Other.PosY || Y >= Other.PosY + Other.GridH);
		if (bOverlap) return false;
	}
	return true;
}

bool FBagGrid::TryAutoPlace(const FInventoryItem& It, int32& OutX, int32& OutY, const FGuid& IgnoreUid) const
{
	for (int32 y = 0; y <= GridH - It.GridH; ++y)
	{
		for (int32 x = 0; x <= GridW - It.GridW; ++x)
		{
			if (CanPlace(It, x, y, IgnoreUid)) { OutX = x; OutY = y; return true; }
		}
	}
	return false;
}

int32 FBagGrid::AddItemAuto(const FInventoryItem& NewIt)
{
	if (NewIt.Stack <= 0) return 0;
	FInventoryItem It = NewIt;
	int32 Remaining = It.Stack;
	int32 TotalAdded = 0;

	// 1. 先合并同类可堆叠物品
	if (It.MaxStack > 1)
	{
		for (FInventoryItem& Ex : Items)
		{
			if (Ex.ItemId == It.ItemId && Ex.Stack < Ex.MaxStack)
			{
				int32 Space = Ex.MaxStack - Ex.Stack;
				int32 Take = FMath::Min(Space, Remaining);
				Ex.Stack += Take;
				Remaining -= Take;
				TotalAdded += Take;
				if (Remaining <= 0) return TotalAdded;
			}
		}
	}

	// 2. 再逐个找空格放置
	while (Remaining > 0)
	{
		FInventoryItem Chunk = It;
		Chunk.Stack = (It.MaxStack > 1) ? FMath::Min(It.MaxStack, Remaining) : 1;
		if (It.MaxStack <= 1) Chunk.Stack = 1;
		Chunk.Uid = FGuid::NewGuid();
		Chunk.PosX = -1; Chunk.PosY = -1;
		int32 PX = 0, PY = 0;
		if (!TryAutoPlace(Chunk, PX, PY, FGuid())) break;
		Chunk.PosX = PX; Chunk.PosY = PY;
		Items.Add(Chunk);
		Remaining -= Chunk.Stack;
		TotalAdded += Chunk.Stack;
		if (It.MaxStack <= 1) break; // 非堆叠物品一次只放一件
	}
	return TotalAdded;
}

bool FBagGrid::RemoveByUid(const FGuid& Uid)
{
	int32 Idx = IndexOfUid(Uid);
	if (Idx == INDEX_NONE) return false;
	Items.RemoveAtSwap(Idx, 1, EAllowShrinking::No);
	return true;
}

FInventoryItem* FBagGrid::FindByUid(const FGuid& Uid)
{
	for (FInventoryItem& It : Items) if (It.Uid == Uid) return &It;
	return nullptr;
}

const FInventoryItem* FBagGrid::FindByUid(const FGuid& Uid) const
{
	for (const FInventoryItem& It : Items) if (It.Uid == Uid) return &It;
	return nullptr;
}

int32 FBagGrid::IndexOfUid(const FGuid& Uid) const
{
	for (int32 i = 0; i < Items.Num(); ++i) if (Items[i].Uid == Uid) return i;
	return INDEX_NONE;
}

float FBagGrid::GetTotalWeight() const
{
	float W = 0.f;
	for (const FInventoryItem& It : Items) W += It.TotalWeight();
	return W;
}

int64 FBagGrid::GetTotalSellValue() const
{
	int64 V = 0;
	for (const FInventoryItem& It : Items) V += It.TotalSellValue();
	return V;
}

int32 FBagGrid::GetAmmoCount(const FString& AmmoId, const FString& Caliber) const
{
	int32 Total = 0;
	for (const FInventoryItem& It : Items)
	{
		if (!It.Kind.Equals(TEXT("Ammo"), ESearchCase::IgnoreCase)) continue;
		// 修复 WO-1000：Ammo 物品 ItemId 为 "I_A556_T3"，RefId 才是 ammo_id "A556_T3"
		if (It.RefId == AmmoId || It.ItemId == AmmoId) { Total += It.Stack; }
	}
	if (Total == 0)
	{
		// 回退：任意同口径弹药（例如混用低级弹）
		for (const FInventoryItem& It : Items)
		{
			if (!It.Kind.Equals(TEXT("Ammo"), ESearchCase::IgnoreCase)) continue;
			FGreylineAmmoRow AR;
			if (GreylineData::FindAmmo(It.RefId, AR) && AR.caliber == Caliber) Total += It.Stack;
		}
	}
	return Total;
}

int32 FBagGrid::ConsumeAmmo(const FString& AmmoId, const FString& Caliber, int32 Want)
{
	if (Want <= 0) return 0;
	int32 Remaining = Want;
	// 优先精确弹药 RefId（兼容旧传 ItemId 的调用方）
	for (int32 i = Items.Num() - 1; i >= 0 && Remaining > 0; --i)
	{
		FInventoryItem& It = Items[i];
		if (!It.Kind.Equals(TEXT("Ammo"), ESearchCase::IgnoreCase)) continue;
		if (It.RefId != AmmoId && It.ItemId != AmmoId) continue;
		int32 Take = FMath::Min(It.Stack, Remaining);
		It.Stack -= Take;
		Remaining -= Take;
		if (It.Stack <= 0) Items.RemoveAt(i);
	}
	if (Remaining > 0)
	{
		for (int32 i = Items.Num() - 1; i >= 0 && Remaining > 0; --i)
		{
			FInventoryItem& It = Items[i];
			if (!It.Kind.Equals(TEXT("Ammo"), ESearchCase::IgnoreCase)) continue;
			FGreylineAmmoRow AR;
			if (!GreylineData::FindAmmo(It.RefId, AR) || AR.caliber != Caliber) continue;
			int32 Take = FMath::Min(It.Stack, Remaining);
			It.Stack -= Take;
			Remaining -= Take;
			if (It.Stack <= 0) Items.RemoveAt(i);
		}
	}
	return Want - Remaining;
}
