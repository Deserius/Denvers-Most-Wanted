// Applies quality presets (Low -> Cinematic) by driving Unreal scalability groups.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "RDTypes.h"
#include "RDSettingsSubsystem.generated.h"

UCLASS()
class REALDENVER_API URDSettingsSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintCallable, Category = "RealDenver|Quality")
	void ApplyQualityPreset(ERDQualityPreset Preset);

	UFUNCTION(BlueprintPure, Category = "RealDenver|Quality")
	ERDQualityPreset GetCurrentPreset() const { return Current; }

	// Returns true on hardware that cannot sustain higher than the Low tier.
	UFUNCTION(BlueprintCallable, Category = "RealDenver|Quality")
	bool ShouldSuggestLow() const;

private:
	void SetScalability(const TCHAR* Name, int32 Value);
	ERDQualityPreset Current = ERDQualityPreset::High;
};
