#include "Player/RDPedestrianCharacter.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Engine/LocalPlayer.h"
#include "Components/CapsuleComponent.h"

ARDPedestrianCharacter::ARDPedestrianCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
	SpringArm->SetupAttachment(GetCapsuleComponent());
	SpringArm->TargetArmLength = 220.f;
	SpringArm->bUsePawnControlRotation = true;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(SpringArm);
}

void ARDPedestrianCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (UInputMappingContext* IMC = MappingContext.LoadSynchronous())
			{
				Sub->AddMappingContext(IMC, 0);
			}
		}
	}

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		if (UInputAction* A = MoveAction.LoadSynchronous())  EIC->BindAction(A, ETriggerEvent::Triggered, this, &ARDPedestrianCharacter::OnMove);
		if (UInputAction* A = LookAction.LoadSynchronous())  EIC->BindAction(A, ETriggerEvent::Triggered, this, &ARDPedestrianCharacter::OnLook);
		if (UInputAction* A = JumpAction.LoadSynchronous())  EIC->BindAction(A, ETriggerEvent::Started, this, &ARDPedestrianCharacter::OnJump);
	}
}

void ARDPedestrianCharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (Controller)
	{
		const FRotator Rot = Controller->GetControlRotation();
		const FVector Fwd = FRotationMatrix(FRotator(0.f, Rot.Yaw, 0.f)).GetUnitAxis(EAxis::X);
		const FVector Right = FRotationMatrix(FRotator(0.f, Rot.Yaw, 0.f)).GetUnitAxis(EAxis::Y);
		AddMovementInput(Fwd, Axis.Y);
		AddMovementInput(Right, Axis.X);
	}
}

void ARDPedestrianCharacter::OnLook(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void ARDPedestrianCharacter::OnJump(const FInputActionValue& Value)
{
	Jump();
}

void ARDPedestrianCharacter::SetFirstPerson(bool bFP)
{
	bFirstPerson = bFP;
	SpringArm->TargetArmLength = bFP ? 0.f : 220.f;
	Camera->SetRelativeLocation(bFP ? FVector(0.f, 0.f, 60.f) : FVector::ZeroVector);
}
