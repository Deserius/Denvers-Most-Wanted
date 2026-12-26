#include "RDTrafficAIController.h"
#include "BehaviorTree/BehaviorTree.h"
#include "BehaviorTree/BlackboardComponent.h"
#include "GameFramework/Pawn.h"
#include "Navigation/PathFollowingComponent.h"

ARDTrafficAIController::ARDTrafficAIController()
{
	PrimaryActorTick.bCanEverTick = false;
}

void ARDTrafficAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	if (UBehaviorTree* BT = BehaviorTree.LoadSynchronous())
	{
		RunBehaviorTree(BT);
	}
}

bool ARDTrafficAIController::DriveToLocation(const FVector& Destination, float SpeedLimitMph)
{
	bHasDestination = true;

	if (UBlackboardComponent* BB = GetBlackboardComponent())
	{
		BB->SetValueAsVector(TEXT("TargetLocation"), Destination);
		// Blackboard speeds are kept in km/h; road data is mph.
		BB->SetValueAsFloat(TEXT("SpeedLimitKmh"), SpeedLimitMph * 1.60934f);
		BB->SetValueAsBool(TEXT("bHasDestination"), true);
	}

	const EPathFollowingRequestResult::Type Result = MoveToLocation(Destination, 800.f);
	return Result == EPathFollowingRequestResult::RequestSuccessful || Result == EPathFollowingRequestResult::AlreadyAtGoal;
}

void ARDTrafficAIController::StopDriving()
{
	bHasDestination = false;
	if (UBlackboardComponent* BB = GetBlackboardComponent())
	{
		BB->SetValueAsBool(TEXT("bHasDestination"), false);
	}
	StopMovement();
}
