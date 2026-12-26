// Shared enums and lightweight data types for Real Denver.
#pragma once

#include "CoreMinimal.h"
#include "RDTypes.generated.h"

// Scalable quality tiers. The Low tier targets integrated/weak GPUs.
UENUM(BlueprintType)
enum class ERDQualityPreset : uint8
{
	Low        UMETA(DisplayName = "Low"),
	Medium     UMETA(DisplayName = "Medium"),
	High       UMETA(DisplayName = "High"),
	Ultra      UMETA(DisplayName = "Ultra"),
	Cinematic  UMETA(DisplayName = "Cinematic")
};

// Vehicle families. New families are added here without touching driving code.
UENUM(BlueprintType)
enum class ERDVehicleClass : uint8
{
	Sedan      UMETA(DisplayName = "Sedan"),
	Sports     UMETA(DisplayName = "Sports"),
	Muscle     UMETA(DisplayName = "Muscle"),
	Luxury     UMETA(DisplayName = "Luxury"),
	SUV        UMETA(DisplayName = "SUV"),
	Pickup     UMETA(DisplayName = "Pickup"),
	Van        UMETA(DisplayName = "Van"),
	Delivery   UMETA(DisplayName = "Delivery"),
	Semi       UMETA(DisplayName = "Semi Truck"),
	Bus        UMETA(DisplayName = "Bus"),
	Motorcycle UMETA(DisplayName = "Motorcycle"),
	Emergency  UMETA(DisplayName = "Emergency")
};

// Weather states drive sky, fog, precipitation and audio.
UENUM(BlueprintType)
enum class ERDWeatherState : uint8
{
	Clear       UMETA(DisplayName = "Clear"),
	PartlyCloudy UMETA(DisplayName = "Partly Cloudy"),
	Overcast    UMETA(DisplayName = "Overcast"),
	Rain        UMETA(DisplayName = "Rain"),
	Thunderstorm UMETA(DisplayName = "Thunderstorm"),
	Snow        UMETA(DisplayName = "Snow"),
	Fog         UMETA(DisplayName = "Fog")
};

// Footprint archetypes used to pick facade materials and massing per neighborhood.
UENUM(BlueprintType)
enum class ERDBuildingType : uint8
{
	Commercial,
	Residential,
	Historic,
	Industrial,
	Warehouse,
	Civic,
	Parking
};
