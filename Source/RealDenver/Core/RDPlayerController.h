// Player controller: owns input mapping and switches between on-foot and driving views.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "RDPlayerController.generated.h"

UCLASS()
class REALDENVER_API ARDPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ARDPlayerController();

	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

	// Called by the vehicle player component when the player enters/exits a vehicle.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Player")
	void SetInVehicle(bool bInVehicle);

	UFUNCTION(BlueprintPure, Category = "RealDenver|Player")
	bool IsInVehicle() const { return bDriving; }

protected:
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, Category = "Input")
	TSoftObjectPtr<class UInputAction> EnterVehicleAction;

private:
	bool bDriving = false;
};
