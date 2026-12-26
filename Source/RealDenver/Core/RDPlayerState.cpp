#include "RDPlayerState.h"
#include "Net/UnrealNetwork.h"

ARDPlayerState::ARDPlayerState()
{
	SetReplicates(true);
}

void ARDPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ARDPlayerState, ActiveVehicleId);
	DOREPLIFETIME(ARDPlayerState, bPrefersFirstPerson);
}
