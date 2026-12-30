#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GreylineVisualRegistry.generated.h"

class USkeletalMesh;
class UStaticMesh;
class UMaterialInterface;
class UAnimInstance;

/** 对应 data/visual_registry.csv 的一行外观映射 */
USTRUCT(BlueprintType)
struct FGreylineVisualEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString AssetKey;
	UPROPERTY(BlueprintReadOnly) FString Category;
	UPROPERTY(BlueprintReadOnly) FString MeshPath;
	UPROPERTY(BlueprintReadOnly) FString AnimBpPath;
	UPROPERTY(BlueprintReadOnly) FString IKRetargeterPath;
	UPROPERTY(BlueprintReadOnly) FString MaterialOverride0;
	UPROPERTY(BlueprintReadOnly) FString MaterialOverride1;
	UPROPERTY(BlueprintReadOnly) FVector Scale = FVector::OneVector;
	UPROPERTY(BlueprintReadOnly) FVector Offset = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly) FString SocketProfile;
};

/**
 * 统一视觉资产热替换注册表（WO-1002）：
 * 所有枪械/干员/敌人/道具/大红模型路径均从 data/visual_registry.csv 读取，
 * 支持 Track A（离线 Blender 5.2 + UE5 模板）与 Track B（Fab 商业精模包）零代码热替换！
 */
UCLASS()
class UGreylineVisualRegistrySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	void ReloadRegistry();

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	bool FindEntry(const FString& AssetKey, FGreylineVisualEntry& OutEntry) const;

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	USkeletalMesh* LoadSkeletalMeshForKey(const FString& AssetKey);

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	UStaticMesh* LoadStaticMeshForKey(const FString& AssetKey);

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	UMaterialInterface* LoadMaterialOverrideForKey(const FString& AssetKey, int32 SlotIdx = 0);

	UFUNCTION(BlueprintCallable, Category="Greyline|Visual")
	int32 GetEntryCount() const { return Entries.Num(); }

	// 静态纯解析 helper，便于无世界单测直接验证
	static bool ParseCsvRow(const TArray<FString>& Headers, const TArray<FString>& Cells, FGreylineVisualEntry& OutEntry);
	static FVector ParseVec3Pipe(const FString& Str, const FVector& DefaultVal);
	static TArray<FString> GetRequiredSocketsForProfile(const FString& Profile);

private:
	UPROPERTY() TMap<FString, FGreylineVisualEntry> Entries;
	UPROPERTY() TMap<FString, TObjectPtr<USkeletalMesh>> SkelCache;
	UPROPERTY() TMap<FString, TObjectPtr<UStaticMesh>> StaticCache;
	UPROPERTY() TMap<FString, TObjectPtr<UMaterialInterface>> MatCache;
	bool bLoaded = false;

	void EnsureLoaded();
};
