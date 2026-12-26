// Persisted player settings (quality tier, view preference, audio volume).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "RDTypes.h"
#include "RDSaveSettings.generated.h"

UCLASS()
class REALDENVER_API URDSaveSettings : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RealDenver")
	ERDQualityPreset QualityPreset = ERDQualityPreset::High;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RealDenver")
	bool bFirstPerson = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RealDenver")
	float MasterVolume = 0.8f;

	static const FString SlotName;
	static const int32 SlotIndex;
};
