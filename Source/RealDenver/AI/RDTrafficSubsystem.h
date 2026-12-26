// Spawns and maintains AI traffic + parked vehicles on the real road network.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RDTrafficSubsystem.generated.h"

class ARDDrivableVehicle;
class ARDTrafficAIController;
class URDVehicleLibrary;

UCLASS()
class REALDENVER_API URDTrafficSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	// Spawn N traffic vehicles on roads within RadiusM of a geo center (default: origin/downtown).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|AI")
	int32 SpawnTraffic(TSoftObjectPtr<URDVehicleLibrary> Library, int32 Count, float RadiusM = 1200.f);

	// Spawn one parked vehicle at a world location/heading (no AI, physics asleep by default spec).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|AI")
	ARDDrivableVehicle* SpawnParkedVehicle(TSoftObjectPtr<URDVehicleLibrary> Library, FName SpecId, const FTransform& Transform);

	UFUNCTION(BlueprintCallable, Category = "RealDenver|AI")
	void DespawnAllTraffic();

	UFUNCTION(BlueprintPure, Category = "RealDenver|AI")
	int32 GetTrafficCount() const { return TrafficVehicles.Num(); }

	// Vehicle library used for auto-spawned traffic (set in editor / by GameMode).
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI|Traffic")
	TSoftObjectPtr<URDVehicleLibrary> DefaultVehicleLibrary;

	// Spec ids eligible for traffic (sedan/SUV/pickup/van/bus...) - first valid is used round-robin.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI|Traffic")
	TArray<FName> TrafficSpecIds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI|Traffic")
	int32 AutoSpawnCount = 12;

private:
	FName PickSpecId() const;
	bool AssignDestination(ARDDrivableVehicle* Vehicle, ARDTrafficAIController* AIC);

	UPROPERTY()
	TArray<TObjectPtr<ARDDrivableVehicle>> TrafficVehicles;

	UPROPERTY()
	TArray<TObjectPtr<ARDTrafficAIController>> TrafficControllers;
};
