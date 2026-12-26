#include "RDVehicleManagerSubsystem.h"
#include "RDDrivableVehicle.h"
#include "RDVehicleLibrary.h"
#include "Engine/World.h"

ARDDrivableVehicle* URDVehicleManagerSubsystem::SpawnVehicle(TSoftObjectPtr<URDVehicleLibrary> Library, FName SpecId, const FTransform& Transform)
{
	UWorld* World = GetWorld();
	if (!World) return nullptr;

	ARDDrivableVehicle* Vehicle = World->SpawnActor<ARDDrivableVehicle>(ARDDrivableVehicle::StaticClass(), Transform);
	if (Vehicle)
	{
		Vehicle->Library = Library;
		Vehicle->VehicleSpecId = SpecId;
		Vehicle->ApplySpecFromLibrary();
		RegisterVehicle(Vehicle);
	}
	return Vehicle;
}

void URDVehicleManagerSubsystem::RegisterVehicle(ARDDrivableVehicle* Vehicle)
{
	if (Vehicle) ActiveVehicles.Add(Vehicle);
}

void URDVehicleManagerSubsystem::UnregisterVehicle(ARDDrivableVehicle* Vehicle)
{
	if (Vehicle) ActiveVehicles.Remove(Vehicle);
}

void URDVehicleManagerSubsystem::GetActiveVehicleActors(TArray<AActor*>& OutActors) const
{
	OutActors.Reset();
	for (const TObjectPtr<ARDDrivableVehicle>& V : ActiveVehicles)
	{
		OutActors.Add((AActor*)V.Get());
	}
}
