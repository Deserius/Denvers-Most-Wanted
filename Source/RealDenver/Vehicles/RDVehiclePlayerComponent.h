// Lets the on-foot player enter/exit any drivable vehicle and switch possession.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "RDVehiclePlayerComponent.generated.h"

class ARDDrivableVehicle;

UCLASS(ClassGroup = (RealDenver), meta = (BlueprintSpawnableComponent))
class REALDENVER_API URDVehiclePlayerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	void EnterVehicle(ARDDrivableVehicle* Vehicle);

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	void ExitVehicle();

	UFUNCTION(BlueprintPure, Category = "RealDenver|Vehicles")
	ARDDrivableVehicle* GetCurrentVehicle() const { return CurrentVehicle; }

	UFUNCTION(BlueprintPure, Category = "RealDenver|Vehicles")
	bool IsDriving() const { return CurrentVehicle != nullptr; }

protected:
	UPROPERTY()
	TObjectPtr<ARDDrivableVehicle> CurrentVehicle;

	UPROPERTY()
	TObjectPtr<class APawn> PreviousPawn;
};
