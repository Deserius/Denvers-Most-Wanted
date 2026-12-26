#include "RDAssetLibrarySubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Engine/StaticMesh.h"

UMaterialInterface* URDAssetLibrarySubsystem::GetBuildingMaterial(ERDBuildingType Type) const
{
	if (const TSoftObjectPtr<UMaterialInterface>* Found = BuildingMaterials.Find(Type))
	{
		if (Found->IsValid()) return Found->LoadSynchronous();
	}
	return nullptr;
}

UStaticMesh* URDAssetLibrarySubsystem::GetTreeMesh() const
{
	return TreeMesh.IsValid() ? TreeMesh.LoadSynchronous() : nullptr;
}

UStaticMesh* URDAssetLibrarySubsystem::GetRandomTreeMesh() const
{
	if (TreeMeshes.Num() > 0)
	{
		const TSoftObjectPtr<UStaticMesh>& Pick = TreeMeshes[FMath::RandHelper(TreeMeshes.Num())];
		if (Pick.IsValid()) return Pick.LoadSynchronous();
	}
	return GetTreeMesh();
}

UStaticMesh* URDAssetLibrarySubsystem::GetSignPoleMesh() const
{
	return SignPoleMesh.IsValid() ? SignPoleMesh.LoadSynchronous() : nullptr;
}

UStaticMesh* URDAssetLibrarySubsystem::GetSignalMesh() const
{
	return SignalMesh.IsValid() ? SignalMesh.LoadSynchronous() : nullptr;
}

UMaterialInterface* URDAssetLibrarySubsystem::GetTerrainMaterial() const
{
	return TerrainMaterial.IsValid() ? TerrainMaterial.LoadSynchronous() : nullptr;
}
