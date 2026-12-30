import io
p = r"C:\project\engine\greyline\Source\Greyline\GreylineGameLibrary.cpp"
s = io.open(p, encoding="utf-8-sig").read()

old_start = s.index("\ttemplate<typename T>\n\tstatic void LoadCsvStructs")
old_end = s.index("\tconst TArray<FGreylineWeaponRow>& GetWeapons()")

new_block = r'''	// RFC-4180 简易 CSV 行解析（支持双引号包裹与 "" 转义、字段内逗号）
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

'''
s = s[:old_start] + new_block + s[old_end:]

# Replace GetOperators manual split with LoadCsvCells so quoted commas/BOM safe
g_start = s.index("\tconst TArray<FGreylineOperatorSpec>& GetOperators()")
g_end = s.index("\tvoid ReloadAll()")
g_new = r'''	const TArray<FGreylineOperatorSpec>& GetOperators()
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

'''
s = s[:g_start] + g_new + s[g_end:]
io.open(p, "w", encoding="utf-8").write(s)
print("CSV reflection parser written OK")
