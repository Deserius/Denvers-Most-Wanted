#include "RDPlayerController.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Engine/LocalPlayer.h"

ARDPlayerController::ARDPlayerController()
{
	bAutoManageActiveCameraTarget = true;
}

void ARDPlayerController::BeginPlay()
{
	Super::BeginPlay();

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		if (UInputMappingContext* IMC = DefaultMappingContext.LoadSynchronous())
		{
			Subsystem->AddMappingContext(IMC, 0);
		}
	}
}

void ARDPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(InputComponent))
	{
		if (UInputAction* Action = EnterVehicleAction.LoadSynchronous())
		{
			EIC->BindAction(Action, ETriggerEvent::Started, this, &ARDPlayerController::SetInVehicle, true);
		}
	}
}

void ARDPlayerController::SetInVehicle(bool bInVehicle)
{
	bDriving = bInVehicle;
}
