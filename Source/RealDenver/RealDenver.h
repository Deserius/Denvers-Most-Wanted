// Real Denver - runtime module entry point and shared precompiled header.
#pragma once

#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"

class FRealDenverModule : public IModuleInterface
{
public:
	virtual void StartupModule() override {}
	virtual void ShutdownModule() override {}
};

// Macro used by every gameplay header in this module.
// REALDENVER_API is provided automatically by UnrealHeaderTool for this module.
