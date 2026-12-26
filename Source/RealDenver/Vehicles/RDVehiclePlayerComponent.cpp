#include "RDVehiclePlayerComponent.h"
#include "RDDrivableVehicle.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

void URDVehiclePlayerComponent::EnterVehicle(ARDDrivableVehicle* Vehicle)
{
	if (!Vehicle || CurrentVehicle) return;

	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn) return;

	APlayerController* PC = Cast<APlayerController>(OwnerPawn->GetController());
	if (!PC) return;

	PreviousPawn = OwnerPawn;
	CurrentVehicle = Vehicle;
	PC->Possess(Vehicle);
}

void URDVehiclePlayerComponent::ExitVehicle()
{
	if (!CurrentVehicle || !PreviousPawn) return;

	if (APlayerController* PC = Cast<APlayerController>(CurrentVehicle->GetController()))
	{
		PC->Possess(PreviousPawn);
	}
	CurrentVehicle = nullptr;
	PreviousPawn = nullptr;
}
