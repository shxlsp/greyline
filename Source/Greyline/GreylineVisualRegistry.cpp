#include "GreylineVisualRegistry.h"

#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static TArray<FString> SplitCsvSimple(const FString& Line)
{
	TArray<FString> Out;
	FString Cur;
	bool bQ = false;
	for (int32 i = 0; i < Line.Len(); ++i)
	{
		TCHAR Ch = Line[i];
		if (bQ)
		{
			if (Ch == TEXT('"'))
			{
				if (i + 1 < Line.Len() && Line[i + 1] == TEXT('"')) { Cur.AppendChar(TEXT('"')); ++i; }
				else bQ = false;
			}
			else Cur.AppendChar(Ch);
		}
		else
		{
			if (Ch == TEXT('"')) bQ = true;
			else if (Ch == TEXT(',')) { Cur.TrimStartAndEndInline(); Out.Add(Cur); Cur.Reset(); }
			else Cur.AppendChar(Ch);
		}
	}
	Cur.TrimStartAndEndInline();
	Out.Add(Cur);
	return Out;
}

FVector UGreylineVisualRegistrySubsystem::ParseVec3Pipe(const FString& Str, const FVector& DefaultVal)
{
	if (Str.IsEmpty()) return DefaultVal;
	TArray<FString> Parts;
	Str.ParseIntoArray(Parts, TEXT("|"), false);
	if (Parts.Num() != 3) return DefaultVal;
	return FVector(FCString::Atof(*Parts[0]), FCString::Atof(*Parts[1]), FCString::Atof(*Parts[2]));
}

TArray<FString> UGreylineVisualRegistrySubsystem::GetRequiredSocketsForProfile(const FString& Profile)
{
	if (Profile.StartsWith(TEXT("PROF_WEAPON_")))
	{
		return {
			TEXT("SOCKET_Muzzle"), TEXT("SOCKET_Optic"), TEXT("SOCKET_Grip"),
			TEXT("SOCKET_Mag"), TEXT("SOCKET_Stock"), TEXT("SOCKET_ShellEject"), TEXT("SOCKET_LeftHandIK")
		};
	}
	if (Profile == TEXT("PROF_HUMANOID"))
	{
		return { TEXT("head"), TEXT("spine_03"), TEXT("hand_r"), TEXT("hand_l") };
	}
	return {};
}

bool UGreylineVisualRegistrySubsystem::ParseCsvRow(const TArray<FString>& Headers, const TArray<FString>& Cells, FGreylineVisualEntry& OutEntry)
{
	auto Col = [&](const TCHAR* Name) -> int32 {
		for (int32 i = 0; i < Headers.Num(); ++i)
			if (Headers[i].Equals(Name, ESearchCase::IgnoreCase)) return i;
		return INDEX_NONE;
	};
	auto At = [&](const TCHAR* Name) -> FString {
		int32 Idx = Col(Name);
		return (Idx != INDEX_NONE && Cells.IsValidIndex(Idx)) ? Cells[Idx] : FString();
	};

	OutEntry.AssetKey = At(TEXT("asset_key"));
	if (OutEntry.AssetKey.IsEmpty()) return false;
	OutEntry.Category = At(TEXT("category"));
	OutEntry.MeshPath = At(TEXT("mesh_path"));
	OutEntry.AnimBpPath = At(TEXT("anim_bp_path"));
	OutEntry.IKRetargeterPath = At(TEXT("ik_retargeter_path"));
	OutEntry.MaterialOverride0 = At(TEXT("material_override_0"));
	OutEntry.MaterialOverride1 = At(TEXT("material_override_1"));
	OutEntry.Scale = ParseVec3Pipe(At(TEXT("scale_xyz")), FVector::OneVector);
	OutEntry.Offset = ParseVec3Pipe(At(TEXT("offset_xyz")), FVector::ZeroVector);
	OutEntry.SocketProfile = At(TEXT("socket_profile"));
	return true;
}

void UGreylineVisualRegistrySubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	EnsureLoaded();
}

void UGreylineVisualRegistrySubsystem::EnsureLoaded()
{
	if (!bLoaded) ReloadRegistry();
}

void UGreylineVisualRegistrySubsystem::ReloadRegistry()
{
	Entries.Reset();
	SkelCache.Reset();
	StaticCache.Reset();
	MatCache.Reset();
	bLoaded = true;

	FString Csv;
	const FString FullPath = FPaths::ProjectDir() / TEXT("data/visual_registry.csv");
	if (!FFileHelper::LoadFileToString(Csv, *FullPath))
	{
		UE_LOG(LogTemp, Warning, TEXT("VisualRegistry CSV not found: %s"), *FullPath);
		return;
	}
	if (!Csv.IsEmpty() && Csv[0] == 0xFEFF) Csv.RightChopInline(1);

	TArray<FString> Lines;
	Csv.ParseIntoArrayLines(Lines);
	TArray<FString> Headers;
	for (FString& L : Lines)
	{
		if (L.TrimStartAndEnd().IsEmpty()) continue;
		TArray<FString> Cells = SplitCsvSimple(L);
		if (Headers.Num() == 0) { Headers = Cells; continue; }
		FGreylineVisualEntry Entry;
		if (ParseCsvRow(Headers, Cells, Entry)) Entries.Add(Entry.AssetKey, Entry);
	}
	UE_LOG(LogTemp, Display, TEXT("VisualRegistry loaded %d entries."), Entries.Num());
}

bool UGreylineVisualRegistrySubsystem::FindEntry(const FString& AssetKey, FGreylineVisualEntry& OutEntry) const
{
	if (const FGreylineVisualEntry* Found = Entries.Find(AssetKey))
	{
		OutEntry = *Found;
		return true;
	}
	return false;
}

USkeletalMesh* UGreylineVisualRegistrySubsystem::LoadSkeletalMeshForKey(const FString& AssetKey)
{
	EnsureLoaded();
	if (TObjectPtr<USkeletalMesh>* Cached = SkelCache.Find(AssetKey)) return Cached->Get();
	FGreylineVisualEntry Entry;
	if (!FindEntry(AssetKey, Entry) || Entry.MeshPath.IsEmpty()) return nullptr;
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Entry.MeshPath);
	if (Mesh) SkelCache.Add(AssetKey, Mesh);
	else UE_LOG(LogTemp, Verbose, TEXT("VisualRegistry SkeletalMesh pending asset: %s -> %s"), *AssetKey, *Entry.MeshPath);
	return Mesh;
}

UStaticMesh* UGreylineVisualRegistrySubsystem::LoadStaticMeshForKey(const FString& AssetKey)
{
	EnsureLoaded();
	if (TObjectPtr<UStaticMesh>* Cached = StaticCache.Find(AssetKey)) return Cached->Get();
	FGreylineVisualEntry Entry;
	if (!FindEntry(AssetKey, Entry) || Entry.MeshPath.IsEmpty()) return nullptr;
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Entry.MeshPath);
	if (Mesh) StaticCache.Add(AssetKey, Mesh);
	else UE_LOG(LogTemp, Verbose, TEXT("VisualRegistry StaticMesh pending asset: %s -> %s"), *AssetKey, *Entry.MeshPath);
	return Mesh;
}

UMaterialInterface* UGreylineVisualRegistrySubsystem::LoadMaterialOverrideForKey(const FString& AssetKey, int32 SlotIdx)
{
	EnsureLoaded();
	const FString CacheKey = FString::Printf(TEXT("%s#%d"), *AssetKey, SlotIdx);
	if (TObjectPtr<UMaterialInterface>* Cached = MatCache.Find(CacheKey)) return Cached->Get();
	FGreylineVisualEntry Entry;
	if (!FindEntry(AssetKey, Entry)) return nullptr;
	const FString& Path = (SlotIdx == 0) ? Entry.MaterialOverride0 : Entry.MaterialOverride1;
	if (Path.IsEmpty()) return nullptr;
	UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *Path);
	if (Mat) MatCache.Add(CacheKey, Mat);
	return Mat;
}
