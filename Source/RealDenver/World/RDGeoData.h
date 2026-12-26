// Typed records mirroring Import/Geo/*.json.gz (Denver Open Data + lidar).
// Coordinates in these structs are GEO meters: E = east, N = north, relative to
// the origin in Import/Geo/meta.json (lon -104.99980, lat 39.74725).
// Elevation (BaseM etc.) is meters above sea level (NAVD88 via lidar DEM).
#pragma once

#include "CoreMinimal.h"
#include "RDGeoData.generated.h"

USTRUCT(BlueprintType)
struct REALDENVER_API FRDBuildingRecord
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	int32 Id = 0;

	// Footprint ring, geo meters (E,N). Closed ring (first == last).
	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	TArray<FVector2D> Ring;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	float HeightM = 0.f;

	// Ground elevation at the footprint centroid, meters ASL (snapped to lidar DEM).
	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	float BaseM = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	FString Type;
};

USTRUCT(BlueprintType)
struct REALDENVER_API FRDRoadRecord
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	int64 Id = 0;

	// Centerline polyline, geo meters (E,N).
	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	TArray<FVector2D> Points;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	FString Name;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	bool bOneWay = false;

	// Posted speed, mph as published (convert when needed).
	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	float SpeedMph = 25.f;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	FString FunctionalClass;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	bool bMedian = false;

	UPROPERTY(BlueprintReadOnly, Category = "Geo")
	float WidthM = 9.f;
};

USTRUCT(BlueprintType)
struct REALDENVER_API FRDTerrainMeta
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	int32 Nx = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	int32 Ny = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float CellM = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float ZMinM = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float EMin = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float EMax = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float NMin = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Terrain")
	float NMax = 0.f;

	// World elevation (m ASL) = ZMinM + raw/100. Raw is row-major uint16:
	// index = iy*Nx + ix, iy grows north from NMin, ix grows east from EMin.
};
