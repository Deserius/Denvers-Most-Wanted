// Registry of vehicle specs (a content DataAsset). New vehicles = new entries here.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "RDVehicleSpec.h"
#include "RDVehicleLibrary.generated.h"

UCLASS(BlueprintType)
class REALDENVER_API URDVehicleLibrary : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vehicles")
	TArray<FRDVehicleSpec> Vehicles;

	// C++ accessor (pointer not exposed to reflection).
	const FRDVehicleSpec* FindSpec(FName Id) const
	{
		return Vehicles.FindByPredicate([&](const FRDVehicleSpec& S) { return S.Id == Id; });
	}

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Vehicles")
	bool GetSpec(FName Id, FRDVehicleSpec& OutSpec) const
	{
		if (const FRDVehicleSpec* Spec = FindSpec(Id))
		{
			OutSpec = *Spec;
			return true;
		}
		return false;
	}
};
