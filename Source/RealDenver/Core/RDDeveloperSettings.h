// Project-wide developer settings (data import paths, asset library root).
#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "RDDeveloperSettings.generated.h"

UCLASS(config = Game, defaultconfig, meta = (DisplayName = "Real Denver"))
class REALDENVER_API URDDeveloperSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	URDDeveloperSettings();

	// Folder under Content that holds the imported Denver geometry (e.g. /RealDenver/Import/Geo).
	UPROPERTY(Config, EditAnywhere, Category = "Import")
	FString GeoDataMountPoint = TEXT("/RealDenver/Import/Geo");

	// Central asset library root (Fab / Megascans / Poly Haven / Sketchfab curated set).
	UPROPERTY(Config, EditAnywhere, Category = "Assets")
	FString AssetLibraryRoot = TEXT("/RealDenver/Assets");

	// When true, importer scripts build from real survey data at editor startup.
	UPROPERTY(Config, EditAnywhere, Category = "Import")
	bool bBuildWorldFromDataOnCook = true;
};
