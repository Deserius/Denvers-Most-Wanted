// On-foot player character (third / first person). Drives Enhanced Input movement.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Core/RDTypes.h"
#include "RDPedestrianCharacter.generated.h"

UCLASS()
class REALDENVER_API ARDPedestrianCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ARDPedestrianCharacter();

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Player")
	void SetFirstPerson(bool bFirstPerson);

	UFUNCTION(BlueprintPure, Category = "RealDenver|Player")
	bool IsFirstPerson() const { return bFirstPerson; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<class USpringArmComponent> SpringArm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<class UCameraComponent> Camera;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputMappingContext> MappingContext;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputAction> JumpAction;

private:
	bool bFirstPerson = false;

	void OnMove(const struct FInputActionValue& Value);
	void OnLook(const struct FInputActionValue& Value);
	void OnJump(const struct FInputActionValue& Value);
};
