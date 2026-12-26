#include "RDAmbienceSubsystem.h"
#include "Sound/SoundBase.h"
#include "Kismet/GameplayStatics.h"

USoundBase* URDAmbienceSubsystem::LoadSound(TSoftObjectPtr<USoundBase>& Slot) const
{
	return Slot.IsValid() ? Slot.LoadSynchronous() : nullptr;
}

void URDAmbienceSubsystem::PlayWeatherSound(ERDWeatherState State, const FVector& Location, float VolumeMultiplier)
{
	TSoftObjectPtr<USoundBase>* Slot = nullptr;
	switch (State)
	{
	case ERDWeatherState::Rain: Slot = &RainSound; break;
	case ERDWeatherState::Thunderstorm: Slot = &ThunderSound; break;
	case ERDWeatherState::Snow: Slot = &SnowWindSound; break;
	case ERDWeatherState::Fog: Slot = &WindSound; break;
	default: break;
	}
	if (!Slot) return;
	if (USoundBase* Sound = LoadSound(*Slot))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Location, FRotator::ZeroRotator, VolumeMultiplier);
	}
}

void URDAmbienceSubsystem::PlayThunderClap(const FVector& Location)
{
	if (USoundBase* Sound = LoadSound(ThunderSound))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Location, FRotator::ZeroRotator, 1.5f);
	}
}
