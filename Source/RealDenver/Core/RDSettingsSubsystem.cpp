#include "RDSettingsSubsystem.h"
#include "HAL/IConsoleManager.h"

void URDSettingsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
}

void URDSettingsSubsystem::SetScalability(const TCHAR* Name, int32 Value)
{
	if (IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		CVar->Set(Value, ECVF_SetByGameSetting);
	}
}

void URDSettingsSubsystem::ApplyQualityPreset(ERDQualityPreset Preset)
{
	Current = Preset;

	// sg.* scalability groups: 0=Low,1=Medium,2=High,3=Epic,4=Cinematic.
	int32 View, Shadow, AO, Post, Texture, Effect, Foliage, Shading, LOD;
	switch (Preset)
	{
	case ERDQualityPreset::Low:
		View=0; Shadow=0; AO=0; Post=0; Texture=1; Effect=0; Foliage=0; Shading=0; LOD=0; break;
	case ERDQualityPreset::Medium:
		View=1; Shadow=1; AO=1; Post=1; Texture=2; Effect=1; Foliage=1; Shading=1; LOD=1; break;
	case ERDQualityPreset::High:
		View=2; Shadow=2; AO=2; Post=2; Texture=2; Effect=2; Foliage=2; Shading=2; LOD=2; break;
	case ERDQualityPreset::Ultra:
		View=3; Shadow=3; AO=3; Post=3; Texture=3; Effect=3; Foliage=3; Shading=3; LOD=3; break;
	case ERDQualityPreset::Cinematic:
		View=4; Shadow=4; AO=4; Post=4; Texture=4; Effect=4; Foliage=4; Shading=4; LOD=4; break;
	default:
		View=2; Shadow=2; AO=2; Post=2; Texture=2; Effect=2; Foliage=2; Shading=2; LOD=2; break;
	}

	SetScalability(TEXT("sg.ViewDistanceQuality"), View);
	SetScalability(TEXT("sg.ShadowQuality"), Shadow);
	SetScalability(TEXT("sg.AmbientOcclusionQuality"), AO);
	SetScalability(TEXT("sg.PostProcessQuality"), Post);
	SetScalability(TEXT("sg.TextureQuality"), Texture);
	SetScalability(TEXT("sg.EffectsQuality"), Effect);
	SetScalability(TEXT("sg.FoliageQuality"), Foliage);
	SetScalability(TEXT("sg.ShadingQuality"), Shading);
	SetScalability(TEXT("sg.LODQuality"), LOD);

	// Nanite virtualized geometry stays on for all tiers; only Lumen reflection quality scales.
	SetScalability(TEXT("r.Lumen.Reflections.Allow"), Preset >= ERDQualityPreset::Medium ? 1 : 0);
	SetScalability(TEXT("r.Lumen.HardwareRayTracing"), Preset >= ERDQualityPreset::Ultra ? 1 : 0);
}

bool URDSettingsSubsystem::ShouldSuggestLow() const
{
	// Very small VRAM / no discrete GPU => stay on Low.
	return FPlatformMemory::GetPhysicalGBRam() <= 4;
}
