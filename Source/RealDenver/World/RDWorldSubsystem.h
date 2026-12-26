// Owns the real Denver geography at runtime: roads, buildings, lidar terrain.
// Data files live in <ProjectDir>/Import/Geo (plain JSON; the editor importer
// decompresses the shipped .json.gz files next to them). World Partition-ready:
// nothing here spawns level actors, it only provides data + conversions that
// the editor importer (to bake WP actors) and the traffic AI (at runtime) use.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RDGeoData.h"
#include "RDWorldSubsystem.generated.h"

UCLASS()
class REALDENVER_API URDWorldSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	// Geo (meters, E/N/Elev ASL) -> UE world (cm). X=east, Y=north, Z=up.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	FVector GeoToWorld(float EastM, float NorthM, float ElevM) const;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	FVector2D WorldToGeo(const FVector& WorldLocation) const;

	// Load roads.json + buildings.json (+terrain_2m) from a project-relative
	// directory such as "Import/Geo". Returns true if roads loaded.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	bool LoadGeoDirectory(const FString& ProjectRelativeDir);

	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	bool LoadTerrain(const FString& ProjectRelativeRawPath, const FString& ProjectRelativeMetaPath);

	// Lidar ground elevation (m ASL) at geo (E,N); false if terrain not loaded / outside.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	bool SampleElevationM(float EastM, float NorthM, float& OutElevM) const;

	UFUNCTION(BlueprintPure, Category = "RealDenver|World")
	bool IsGeoLoaded() const { return bRoadsLoaded; }

	// C++ accessors (arrays of structs are returned by value too expensively for BP here).
	const TArray<FRDRoadRecord>& GetRoads() const { return Roads; }
	const TArray<FRDBuildingRecord>& GetBuildings() const { return Buildings; }

	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	void GetRoadCount(int32& OutCount) const { OutCount = Roads.Num(); }

	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	void GetBuildingCount(int32& OutCount) const { OutCount = Buildings.Num(); }

	// Random drivable point on a road centerline near a geo center (for traffic spawns).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|World")
	bool GetRandomRoadPoint(const FVector2D& CenterGeoM, float RadiusM, FVector& OutWorldLocation, float& OutSpeedMph) const;

	// Nearest road centerline point (world cm) to a world location; used for destinations.
	bool GetNearestRoadPoint(const FVector& WorldLocation, FVector& OutWorldLocation, float& OutDistanceCm) const;

private:
	bool ReadTextFile(const FString& AbsolutePath, FString& OutText) const;
	bool ParseBuildings(const FString& JsonText);
	bool ParseRoads(const FString& JsonText);
	float SampleRawBilinear(float EastM, float NorthM) const;

	TArray<FRDRoadRecord> Roads;
	TArray<FRDBuildingRecord> Buildings;

	FRDTerrainMeta TerrainMeta;
	TArray<uint16> TerrainRaw; // row-major, iy north from NMin, ix east from EMin
	bool bRoadsLoaded = false;
	bool bTerrainLoaded = false;
};
