// Top-level game mode: wires the Denver framework together.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "RDGameMode.generated.h"

UCLASS()
class REALDENVER_API ARDGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ARDGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void BeginPlay() override;
};
