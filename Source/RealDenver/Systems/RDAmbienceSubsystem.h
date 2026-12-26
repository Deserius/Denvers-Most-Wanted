// Weather/ambience audio: plays rain/thunder/wind sounds at a world location.
// All sounds are optional soft assets - unset slots are silent no-ops.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/RDTypes.h"
#include "RDAmbienceSubsystem.generated.h"

class USoundBase;

UCLASS()
class REALDENVER_API URDAmbienceSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, Category = "Audio|Ambience")
	TSoftObjectPtr<USoundBase> RainSound;

	UPROPERTY(EditDefaultsOnly, Category = "Audio|Ambience")
	TSoftObjectPtr<USoundBase> ThunderSound;

	UPROPERTY(EditDefaultsOnly, Category = "Audio|Ambience")
	TSoftObjectPtr<USoundBase> WindSound;

	UPROPERTY(EditDefaultsOnly, Category = "Audio|Ambience")
	TSoftObjectPtr<USoundBase> SnowWindSound;

	// Play the sound associated with a weather state at a location (one-shot).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Audio")
	void PlayWeatherSound(ERDWeatherState State, const FVector& Location, float VolumeMultiplier = 1.f);

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Audio")
	void PlayThunderClap(const FVector& Location);

private:
	USoundBase* LoadSound(TSoftObjectPtr<USoundBase>& Slot) const;
};
