// Central registry for imported/curated content (building facade materials,
// vegetation, street furniture). Lives on the GameInstance so it survives level
// travel; the editor importer populates these slots in the editor.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Core/RDTypes.h"
#include "RDAssetLibrarySubsystem.generated.h"

class UMaterialInterface;
class UStaticMesh;

UCLASS()
class REALDENVER_API URDAssetLibrarySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	// Facade material per building archetype (assigned by the editor importer).
	UPROPERTY(EditDefaultsOnly, Category = "Assets|Buildings")
	TMap<ERDBuildingType, TSoftObjectPtr<UMaterialInterface>> BuildingMaterials;

	UPROPERTY(EditDefaultsOnly, Category = "Assets|Vegetation")
	TSoftObjectPtr<UStaticMesh> TreeMesh;

	UPROPERTY(EditDefaultsOnly, Category = "Assets|Vegetation")
	TArray<TSoftObjectPtr<UStaticMesh>> TreeMeshes;

	UPROPERTY(EditDefaultsOnly, Category = "Assets|Street")
	TSoftObjectPtr<UStaticMesh> SignPoleMesh;

	UPROPERTY(EditDefaultsOnly, Category = "Assets|Street")
	TSoftObjectPtr<UStaticMesh> SignalMesh;

	UPROPERTY(EditDefaultsOnly, Category = "Assets|Terrain")
	TSoftObjectPtr<UMaterialInterface> TerrainMaterial;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UMaterialInterface* GetBuildingMaterial(ERDBuildingType Type) const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UStaticMesh* GetTreeMesh() const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UStaticMesh* GetRandomTreeMesh() const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UStaticMesh* GetSignPoleMesh() const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UStaticMesh* GetSignalMesh() const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Assets")
	UMaterialInterface* GetTerrainMaterial() const;
};
