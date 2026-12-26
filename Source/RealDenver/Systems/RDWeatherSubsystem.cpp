#include "RDWeatherSubsystem.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

FRDWeatherParams URDWeatherSubsystem::GetParamsForState(ERDWeatherState State) const
{
	FRDWeatherParams P;
	switch (State)
	{
	case ERDWeatherState::Clear:
		P.SunIntensity = 3.2f; P.SunColor = FLinearColor(1.f, 0.95f, 0.85f);
		P.FogDensity = 0.0015f; P.FogColor = FLinearColor(0.62f, 0.72f, 0.86f);
		break;
	case ERDWeatherState::PartlyCloudy:
		P.SunIntensity = 2.4f; P.SunColor = FLinearColor(0.95f, 0.93f, 0.88f);
		P.FogDensity = 0.0025f; P.FogColor = FLinearColor(0.66f, 0.72f, 0.82f);
		break;
	case ERDWeatherState::Overcast:
		P.SunIntensity = 1.1f; P.SunColor = FLinearColor(0.8f, 0.83f, 0.88f);
		P.FogDensity = 0.006f; P.FogColor = FLinearColor(0.62f, 0.66f, 0.72f);
		break;
	case ERDWeatherState::Rain:
		P.SunIntensity = 0.7f; P.SunColor = FLinearColor(0.65f, 0.7f, 0.8f);
		P.FogDensity = 0.012f; P.FogColor = FLinearColor(0.5f, 0.56f, 0.64f);
		break;
	case ERDWeatherState::Thunderstorm:
		P.SunIntensity = 0.45f; P.SunColor = FLinearColor(0.55f, 0.6f, 0.72f);
		P.FogDensity = 0.018f; P.FogColor = FLinearColor(0.42f, 0.46f, 0.55f);
		break;
	case ERDWeatherState::Snow:
		P.SunIntensity = 1.4f; P.SunColor = FLinearColor(0.85f, 0.88f, 0.95f);
		P.FogDensity = 0.01f; P.FogColor = FLinearColor(0.82f, 0.85f, 0.9f);
		break;
	case ERDWeatherState::Fog:
		P.SunIntensity = 0.9f; P.SunColor = FLinearColor(0.75f, 0.78f, 0.82f);
		P.FogDensity = 0.035f; P.FogColor = FLinearColor(0.7f, 0.72f, 0.74f);
		break;
	}
	return P;
}

void URDWeatherSubsystem::SetWeather(ERDWeatherState State)
{
	CurrentState = State;
	ApplyToWorld();
}

void URDWeatherSubsystem::SetTimeOfDay(float Hour)
{
	TimeOfDayHour = FMath::Clamp(Hour, 0.f, 24.f);
	ApplyToWorld();
}

void URDWeatherSubsystem::ApplyToWorld()
{
	ApplySunAndFog(GetParamsForState(CurrentState));
}

void URDWeatherSubsystem::ApplySunAndFog(const FRDWeatherParams& Params)
{
	UWorld* World = GetWorld();
	if (!World) return;

	// Sun elevation from time of day: peak ~52 deg at 13:00 (Denver summer), below horizon at night.
	const float DayT = (TimeOfDayHour - 6.f) / 13.f; // 0 at sunrise, 1 at sunset
	const float SunElev = FMath::Sin(FMath::Clamp(DayT, 0.f, 1.f) * PI) * 52.f;
	const float SunAzim = FMath::Lerp(-120.f, 120.f, FMath::Clamp(DayT, 0.f, 1.f));
	const float NightDim = (DayT < 0.f || DayT > 1.f) ? 0.05f : 1.f;

	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		ADirectionalLight* Sun = *It;
		if (UDirectionalLightComponent* LC = Sun->GetComponent())
		{
			LC->SetIntensity(Params.SunIntensity * NightDim);
			LC->SetLightColor(Params.SunColor);
			LC->SetAtmosphereSunLight(true);
		}
		Sun->SetActorRotation(FRotator(-SunElev, SunAzim, 0.f));
	}

	for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
	{
		if (UExponentialHeightFogComponent* Fog = It->GetComponent())
		{
			Fog->SetFogDensity(Params.FogDensity);
			Fog->SetFogInscatteringColor(Params.FogColor);
		}
	}
}
