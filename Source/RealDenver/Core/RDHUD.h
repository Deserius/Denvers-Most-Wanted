// HUD: hosts the Denver UI (minimap, speedometer, weather). Widgets are Blueprints.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "RDHUD.generated.h"

UCLASS()
class REALDENVER_API ARDHUD : public AHUD
{
	GENERATED_BODY()

public:
	ARDHUD();

	UPROPERTY(EditDefaultsOnly, Category = "UI")
	TSoftClassPtr<class UUserWidget> RootWidgetClass;

	virtual void BeginPlay() override;
};
