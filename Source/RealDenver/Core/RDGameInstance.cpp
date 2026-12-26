#include "RDGameInstance.h"
#include "RDSaveSettings.h"
#include "RDSettingsSubsystem.h"
#include "RDTypes.h"
#include "Systems/RDAssetLibrarySubsystem.h"
#include "Kismet/GameplayStatics.h"

void URDGameInstance::Init()
{
	Super::Init();
}

void URDGameInstance::OnStart()
{
	Super::OnStart();

	URDSaveSettings* Settings = LoadOrCreateSettings();
	if (URDSettingsSubsystem* SS = GetSubsystem<URDSettingsSubsystem>())
	{
		SS->ApplyQualityPreset(Settings->QualityPreset);
	}
}

URDSaveSettings* URDGameInstance::LoadOrCreateSettings()
{
	if (CachedSettings) return CachedSettings;

	if (UGameplayStatics::DoesSaveGameExist(URDSaveSettings::SlotName, URDSaveSettings::SlotIndex))
	{
		CachedSettings = Cast<URDSaveSettings>(UGameplayStatics::LoadGameFromSlot(URDSaveSettings::SlotName, URDSaveSettings::SlotIndex));
	}
	if (!CachedSettings)
	{
		CachedSettings = Cast<URDSaveSettings>(UGameplayStatics::CreateSaveGameObject(URDSaveSettings::StaticClass()));
	}
	return CachedSettings;
}

URDAssetLibrarySubsystem* URDGameInstance::GetAssetLibrary()
{
	return GetSubsystem<URDAssetLibrarySubsystem>();
}

URDSettingsSubsystem* URDGameInstance::GetSettingsSubsystem()
{
	return GetSubsystem<URDSettingsSubsystem>();
}
