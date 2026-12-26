// A drivable vehicle pawn backed by a data-driven FRDVehicleSpec (Chaos Vehicles physics).
#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "RDVehicleSpec.h"
#include "RDDrivableVehicle.generated.h"

UCLASS()
class REALDENVER_API ARDDrivableVehicle : public AWheeledVehiclePawn
{
	GENERATED_BODY()

public:
	ARDDrivableVehicle();

	// Library that holds the spec referenced by VehicleSpecId.
	UPROPERTY(EditDefaultsOnly, Category = "Vehicle")
	TSoftObjectPtr<class URDVehicleLibrary> Library;

	// Which spec in the library this vehicle uses.
	UPROPERTY(EditDefaultsOnly, Category = "Vehicle")
	FName VehicleSpecId;

	// Apply a spec at runtime (after spawning / on possession).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	void ApplySpec(const FRDVehicleSpec& Spec);

	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;

	// Resolve the spec from Library/VehicleSpecId and apply it (also called at spawn time).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	void ApplySpecFromLibrary();

protected:
	UChaosWheeledVehicleMovementComponent* GetWheeledMovement() const;
};
