// Tracks and spawns drivable vehicles for the active level (player + traffic pool).
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RDVehicleManagerSubsystem.generated.h"

class ARDDrivableVehicle;
class URDVehicleLibrary;

UCLASS()
class REALDENVER_API URDVehicleManagerSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	ARDDrivableVehicle* SpawnVehicle(TSoftObjectPtr<URDVehicleLibrary> Library, FName SpecId, const FTransform& Transform);

	void RegisterVehicle(ARDDrivableVehicle* Vehicle);
	void UnregisterVehicle(ARDDrivableVehicle* Vehicle);

	// C++ accessor (TObjectPtr set is not reflected); use GetActiveVehicleActors() in BP.
	const TSet<TObjectPtr<ARDDrivableVehicle>>& GetActiveVehicles() const { return ActiveVehicles; }

	UFUNCTION(BlueprintPure, Category = "RealDenver|Vehicles")
	void GetActiveVehicleActors(TArray<AActor*>& OutActors) const;

private:
	UPROPERTY()
	TSet<TObjectPtr<ARDDrivableVehicle>> ActiveVehicles;
};
