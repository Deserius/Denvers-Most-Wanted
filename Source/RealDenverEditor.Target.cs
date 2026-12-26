// Real Denver - editor target.
using UnrealBuildTool;

public class RealDenverEditorTarget : TargetRules
{
	public RealDenverEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new string[] { "RealDenver", "RealDenverEditor" });
	}
}
