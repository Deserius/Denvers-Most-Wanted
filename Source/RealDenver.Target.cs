// Real Denver - game target.
using UnrealBuildTool;

public class RealDenverTarget : TargetRules
{
	public RealDenverTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("RealDenver");
	}
}
