// Game instance: boots persistent subsystems (settings, asset library) and restores saves.
#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "RDGameInstance.generated.h"

UCLASS()
class REALDENVER_API URDGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;
	virtual void OnStart() override;

	UFUNCTION(BlueprintCallable, Category = "RealDenver")
	class URDSaveSettings* LoadOrCreateSettings();

	// Persistent (cross-level) subsystems owned by the GameInstance.
	UFUNCTION(BlueprintCallable, Category = "RealDenver")
	class URDAssetLibrarySubsystem* GetAssetLibrary();

	UFUNCTION(BlueprintCallable, Category = "RealDenver")
	class URDSettingsSubsystem* GetSettingsSubsystem();

private:
	UPROPERTY()
	TObjectPtr<URDSaveSettings> CachedSettings;
};
