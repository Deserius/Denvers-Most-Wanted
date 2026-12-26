#include "RDTrafficSubsystem.h"
#include "RDTrafficAIController.h"
#include "Vehicles/RDDrivableVehicle.h"
#include "Vehicles/RDVehicleLibrary.h"
#include "Vehicles/RDVehicleManagerSubsystem.h"
#include "World/RDWorldSubsystem.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

void URDTrafficSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (AutoSpawnCount > 0 && DefaultVehicleLibrary.IsValid())
	{
		// World data loads from the editor-built level / GameMode; auto-spawn only if roads exist.
		if (URDWorldSubsystem* WS = GetWorld()->GetSubsystem<URDWorldSubsystem>(); WS && WS->IsGeoLoaded())
		{
			SpawnTraffic(DefaultVehicleLibrary, AutoSpawnCount);
		}
	}
}

FName URDTrafficSubsystem::PickSpecId() const
{
	if (TrafficSpecIds.Num() == 0) return NAME_None;
	return TrafficSpecIds[FMath::RandHelper(TrafficSpecIds.Num())];
}

bool URDTrafficSubsystem::AssignDestination(ARDDrivableVehicle* Vehicle, ARDTrafficAIController* AIC)
{
	URDWorldSubsystem* WS = GetWorld()->GetSubsystem<URDWorldSubsystem>();
	if (!WS || !Vehicle || !AIC) return false;

	const FVector2D FromGeo = WS->WorldToGeo(Vehicle->GetActorLocation());
	FVector Dest;
	float SpeedMph = 25.f;
	if (!WS->GetRandomRoadPoint(FromGeo, 1800.f, Dest, SpeedMph)) return false;
	return AIC->DriveToLocation(Dest, SpeedMph);
}

int32 URDTrafficSubsystem::SpawnTraffic(TSoftObjectPtr<URDVehicleLibrary> Library, int32 Count, float RadiusM)
{
	UWorld* World = GetWorld();
	if (!World || Count <= 0) return 0;
	URDWorldSubsystem* WS = World->GetSubsystem<URDWorldSubsystem>();
	URDVehicleManagerSubsystem* VM = World->GetSubsystem<URDVehicleManagerSubsystem>();
	if (!WS || !VM) return 0;

	const FName SpecId = PickSpecId();
	int32 Spawned = 0;
	for (int32 i = 0; i < Count; ++i)
	{
		FVector SpawnLoc;
		float SpeedMph = 25.f;
		if (!WS->GetRandomRoadPoint(FVector2D::ZeroVector, RadiusM, SpawnLoc, SpeedMph)) continue;

		const FTransform SpawnTransform(FRotator::ZeroRotator, SpawnLoc);
		ARDDrivableVehicle* Vehicle = VM->SpawnVehicle(Library, SpecId.IsNone() ? FName(TEXT("Sedan")) : SpecId, SpawnTransform);
		if (!Vehicle) continue;

		ARDTrafficAIController* AIC = World->SpawnActor<ARDTrafficAIController>(SpawnLoc, FRotator::ZeroRotator);
		if (AIC)
		{
			AIC->Possess(Vehicle);
			AssignDestination(Vehicle, AIC);
			TrafficControllers.Add(AIC);
		}
		TrafficVehicles.Add(Vehicle);
		++Spawned;
	}
	UE_LOG(LogTemp, Log, TEXT("[RealDenver] Traffic spawned: %d"), Spawned);
	return Spawned;
}

ARDDrivableVehicle* URDTrafficSubsystem::SpawnParkedVehicle(TSoftObjectPtr<URDVehicleLibrary> Library, FName SpecId, const FTransform& Transform)
{
	URDVehicleManagerSubsystem* VM = GetWorld() ? GetWorld()->GetSubsystem<URDVehicleManagerSubsystem>() : nullptr;
	if (!VM) return nullptr;
	return VM->SpawnVehicle(Library, SpecId, Transform);
}

void URDTrafficSubsystem::DespawnAllTraffic()
{
	for (ARDTrafficAIController* AIC : TrafficControllers)
	{
		if (AIC) AIC->UnPossess();
	}
	for (ARDDrivableVehicle* V : TrafficVehicles)
	{
		if (V) V->Destroy();
	}
	TrafficVehicles.Reset();
	TrafficControllers.Reset();
}
