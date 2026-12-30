#pragma once

// APEX 科幻竞技风视觉工具（纯 C++ 程序化部件装配，无需外部美术资产）
// 约定：引擎基础 Cube/Cylinder/Sphere 边长或直径均为 1m = 100cm（Cylinder 轴向为 Z）
// 因此 LocalScale 传 0.25 代表 25cm，LocalPos 单位是 cm。

#include "CoreMinimal.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace GreylineApex
{
	inline UStaticMesh* MeshCube() { return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")); }
	inline UStaticMesh* MeshCyl()  { return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); }
	inline UStaticMesh* MeshSph()  { return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")); }
	inline UStaticMesh* MeshCone() { return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")); }

	// 导入的倒角/曲面精模（/Game/Meshes/Proc），缺失时回退到指定或默认基础网格
	inline UStaticMesh* MeshProc(const TCHAR* ShortName, UStaticMesh* Fallback = nullptr)
	{
		FString Path = FString::Printf(TEXT("/Game/Meshes/Proc/%s.%s"), ShortName, ShortName);
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Path);
		if (!M) M = Fallback ? Fallback : MeshCube();
		return M;
	}

	inline UMaterialInterface* InvisibleMat()
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_InvisibleVisual.M_InvisibleVisual"));
		return M;
	}

	inline UMaterialInterface* Mat(const TCHAR* ShortName)
	{
		FString Path = FString::Printf(TEXT("/Game/Materials/%s.%s"), ShortName, ShortName);
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *Path);
		if (!M) M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PropColor.M_PropColor"));
		if (!M) M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		return M;
	}

	// 基于 M_ApexTintMetal 的金属/复合装甲材质实例（保留 Color 参数可动态改色）
	inline UMaterialInterface* TintMetal(UObject* Outer, FLinearColor C, float Metallic = 0.55f, float Roughness = 0.34f)
	{
		UMaterialInterface* Base = Mat(TEXT("M_ApexTintMetal"));
		if (!Base || !Outer) return Base;
		UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Base, Outer);
		if (D)
		{
			D->SetVectorParameterValue(TEXT("Color"), FLinearColor(C.R, C.G, C.B, 1.f));
			D->SetScalarParameterValue(TEXT("Metallic"), Metallic);
			D->SetScalarParameterValue(TEXT("Roughness"), Roughness);
		}
		return D ? (UMaterialInterface*)D : Base;
	}

	// 基于指定带 Color 参数母材质（如 M_FabricMat）的材质实例
	inline UMaterialInterface* TintBase(UObject* Outer, const TCHAR* MatAssetName, FLinearColor C, float Metallic = 0.02f)
	{
		UMaterialInterface* Base = Mat(MatAssetName);
		if (!Base || !Outer) return Base;
		UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Base, Outer);
		if (D)
		{
			D->SetVectorParameterValue(TEXT("Color"), FLinearColor(C.R, C.G, C.B, 1.f));
			D->SetScalarParameterValue(TEXT("Metallic"), Metallic);
		}
		return D ? (UMaterialInterface*)D : Base;
	}

	// 基于 M_ApexGlow（Unlit 自发光材质）的发光条材质实例
	inline UMaterialInterface* Glow(UObject* Outer, FLinearColor C, float Intensity = 2.5f)
	{
		UMaterialInterface* Base = Mat(TEXT("M_ApexGlow"));
		if (!Base || !Outer) return Base;
		UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Base, Outer);
		if (D) D->SetVectorParameterValue(TEXT("Color"), FLinearColor(C.R * Intensity, C.G * Intensity, C.B * Intensity, 1.f));
		return D ? (UMaterialInterface*)D : Base;
	}

	// 运行时动态生成无碰撞装饰部件（挂载到 Parent，Parent 若非组件默认挂 Actor Root）
	inline UStaticMeshComponent* Part(AActor* Owner, USceneComponent* Parent, UStaticMesh* Mesh, UMaterialInterface* M,
		const FVector& Loc, const FVector& Scale, const FRotator& Rot = FRotator::ZeroRotator, bool bFirstPerson = false, bool bCastShadow = false)
	{
		if (!Owner || !Mesh) return nullptr;
		USceneComponent* P = Parent ? Parent : Owner->GetRootComponent();
		if (!P) return nullptr;
		const FName UniqueName = MakeUniqueObjectName(Owner, UStaticMeshComponent::StaticClass(), TEXT("ApexPart"));
		UStaticMeshComponent* SMC = NewObject<UStaticMeshComponent>(Owner, UniqueName);
		SMC->SetupAttachment(P);
		SMC->SetMobility(EComponentMobility::Movable);
		SMC->RegisterComponent();
		SMC->SetStaticMesh(Mesh);
		if (M) SMC->SetMaterial(0, M);
		SMC->SetRelativeLocation(Loc);
		SMC->SetRelativeRotation(Rot);
		SMC->SetRelativeScale3D(Scale);
		SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SMC->SetCastShadow(bCastShadow);
		if (bFirstPerson) SMC->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		return SMC;
	}

	// 挂到“自身带非均匀缩放”的父部件上时，抵消父级缩放使部件保持真实厘米尺寸
	inline UStaticMeshComponent* PartOnScaled(AActor* Owner, USceneComponent* ParentWithScale, UStaticMesh* Mesh, UMaterialInterface* M,
		const FVector& LocalInCmOfParentFrame, const FVector& WorldCmSizeScale, const FRotator& Rot = FRotator::ZeroRotator)
	{
		FVector PS = ParentWithScale ? ParentWithScale->GetRelativeScale3D() : FVector(1.f);
		PS.X = FMath::Abs(PS.X) > 1e-5f ? PS.X : 1.f;
		PS.Y = FMath::Abs(PS.Y) > 1e-5f ? PS.Y : 1.f;
		PS.Z = FMath::Abs(PS.Z) > 1e-5f ? PS.Z : 1.f;
		// LocalInCmOfParentFrame 为希望出现在父部件中心的厘米偏移（已换算到父部件未缩放坐标系方向）
		FVector LocalLoc(LocalInCmOfParentFrame.X / PS.X, LocalInCmOfParentFrame.Y / PS.Y, LocalInCmOfParentFrame.Z / PS.Z);
		FVector LocalScale(WorldCmSizeScale.X / PS.X, WorldCmSizeScale.Y / PS.Y, WorldCmSizeScale.Z / PS.Z);
		return Part(Owner, ParentWithScale, Mesh, M, LocalLoc, LocalScale, Rot, false, false);
	}
}
