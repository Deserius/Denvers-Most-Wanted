// Traffic AI controller for AI-driven vehicles (possesses a drivable vehicle pawn).
// Blackboard keys: TargetLocation (vector), SpeedLimitKmh (float), bHasDestination (bool).
#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "RDTrafficAIController.generated.h"

class UBehaviorTree;

UCLASS()
class REALDENVER_API ARDTrafficAIController : public AAIController
{
	GENERATED_BODY()

public:
	ARDTrafficAIController();

	// Behavior tree asset to run on possess (design in editor; code fallback = direct MoveTo).
	UPROPERTY(EditDefaultsOnly, Category = "AI|Traffic")
	TSoftObjectPtr<UBehaviorTree> BehaviorTree;

	virtual void OnPossess(APawn* InPawn) override;

	// Drive to a road point; returns true if a move request was issued.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|AI")
	bool DriveToLocation(const FVector& Destination, float SpeedLimitMph = 30.f);

	UFUNCTION(BlueprintCallable, Category = "RealDenver|AI")
	void StopDriving();

	UFUNCTION(BlueprintPure, Category = "RealDenver|AI")
	bool HasDestination() const { return bHasDestination; }

protected:
	bool bHasDestination = false;
};
