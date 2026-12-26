// Weather + time-of-day: drives the level's directional light and height fog.
// Works with or without placed sky actors (no-ops gracefully when absent).
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/RDTypes.h"
#include "RDWeatherSubsystem.generated.h"

USTRUCT(BlueprintType)
struct REALDENVER_API FRDWeatherParams
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weather")
	float SunIntensity = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weather")
	FLinearColor SunColor = FLinearColor::White;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weather")
	float FogDensity = 0.002f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weather")
	FLinearColor FogColor = FLinearColor(0.6f, 0.7f, 0.85f);
};

UCLASS()
class REALDENVER_API URDWeatherSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Weather")
	void SetWeather(ERDWeatherState State);

	UFUNCTION(BlueprintPure, Category = "RealDenver|Weather")
	ERDWeatherState GetWeather() const { return CurrentState; }

	// Hour 0-24 local solar time; rotates the sun (sunrise ~6, sunset ~19 in Denver).
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Weather")
	void SetTimeOfDay(float Hour);

	UFUNCTION(BlueprintPure, Category = "RealDenver|Weather")
	float GetTimeOfDay() const { return TimeOfDayHour; }

	UFUNCTION(BlueprintPure, Category = "RealDenver|Weather")
	FRDWeatherParams GetParamsForState(ERDWeatherState State) const;

	// Re-apply current state + time to freshly streamed-in level actors.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Weather")
	void ApplyToWorld();

private:
	ERDWeatherState CurrentState = ERDWeatherState::Clear;
	float TimeOfDayHour = 13.f;
	void ApplySunAndFog(const FRDWeatherParams& Params);
};
