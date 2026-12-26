// Player state: persists per-player progression and preferences.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "RDPlayerState.generated.h"

UCLASS()
class REALDENVER_API ARDPlayerState : public APlayerState
{
	GENERATED_BODY()

public:
	ARDPlayerState();

	UPROPERTY(Replicated, BlueprintReadWrite, Category = "RealDenver")
	FString ActiveVehicleId;

	UPROPERTY(Replicated, BlueprintReadWrite, Category = "RealDenver")
	bool bPrefersFirstPerson = false;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};
