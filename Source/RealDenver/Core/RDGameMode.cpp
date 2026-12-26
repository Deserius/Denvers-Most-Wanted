#include "RDGameMode.h"
#include "RDPlayerController.h"
#include "RDHUD.h"
#include "RDPlayerState.h"
#include "Player/RDPedestrianCharacter.h"

ARDGameMode::ARDGameMode()
{
	PlayerControllerClass = ARDPlayerController::StaticClass();
	HUDClass = ARDHUD::StaticClass();
	PlayerStateClass = ARDPlayerState::StaticClass();
	DefaultPawnClass = ARDPedestrianCharacter::StaticClass();
	bUseSeamlessTravel = false;
}

void ARDGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
}

void ARDGameMode::BeginPlay()
{
	Super::BeginPlay();
}
