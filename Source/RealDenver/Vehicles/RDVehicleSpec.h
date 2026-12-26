// Vehicle specification data. Vehicles are data, not code: add a new entry to be drivable.
#pragma once

#include "CoreMinimal.h"
#include "ChaosVehicleWheel.h"
#include "Core/RDTypes.h"
#include "RDVehicleSpec.generated.h"

USTRUCT(BlueprintType)
struct REALDENVER_API FRDWheelSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Wheel")
	FName BoneName;

	UPROPERTY(EditAnywhere, Category = "Wheel")
	FVector AdditionalOffset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Wheel")
	TSoftClassPtr<UChaosVehicleWheel> WheelClass;
};

USTRUCT(BlueprintType)
struct REALDENVER_API FRDVehicleSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Vehicle")
	FName Id;

	UPROPERTY(EditAnywhere, Category = "Vehicle")
	FText DisplayName;

	UPROPERTY(EditAnywhere, Category = "Vehicle")
	ERDVehicleClass Class = ERDVehicleClass::Sedan;

	UPROPERTY(EditAnywhere, Category = "Vehicle")
	TSoftObjectPtr<class USkeletalMesh> Mesh;

	UPROPERTY(EditAnywhere, Category = "Vehicle", meta = (TitleProperty = "BoneName"))
	TArray<FRDWheelSpec> Wheels;

	UPROPERTY(EditAnywhere, Category = "Vehicle", meta = (ClampMin = "200", ClampMax = "40000"))
	float MassKg = 1500.f;

	UPROPERTY(EditAnywhere, Category = "Engine", meta = (ClampMin = "50", ClampMax = "5000"))
	float EngineMaxTorque = 500.f;

	UPROPERTY(EditAnywhere, Category = "Engine", meta = (ClampMin = "1000", ClampMax = "12000"))
	float EngineMaxRPM = 6000.f;

	UPROPERTY(EditAnywhere, Category = "Drivetrain", meta = (ClampMin = "1", ClampMax = "8"))
	float FinalDriveRatio = 3.5f;

	UPROPERTY(EditAnywhere, Category = "Steering", meta = (ClampMin = "10", ClampMax = "50"))
	float SteerAngleDeg = 35.f;

	UPROPERTY(EditAnywhere, Category = "Performance", meta = (ClampMin = "20", ClampMax = "400"))
	float MaxSpeedKmh = 180.f;
};
