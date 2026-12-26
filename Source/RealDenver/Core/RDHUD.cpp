#include "RDHUD.h"
#include "Blueprint/UserWidget.h"

ARDHUD::ARDHUD()
{
}

void ARDHUD::BeginPlay()
{
	Super::BeginPlay();

	if (APlayerController* PC = GetOwningPlayerController())
	{
		if (UClass* W = RootWidgetClass.LoadSynchronous())
		{
			if (UUserWidget* Widget = CreateWidget<UUserWidget>(PC, W))
			{
				Widget->AddToViewport();
			}
		}
	}
}
