// Real Denver - editor-only module (world import, asset pipeline, editor utilities).
using UnrealBuildTool;

public class RealDenverEditor : ModuleRules
{
	public RealDenverEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "UnrealEd", "RealDenver",
			"Slate", "SlateCore", "EditorStyle", "EditorSubsystem", "Projects",
			"PythonScriptPlugin", "EditorScriptingUtilities", "AssetTools", "ContentBrowser",
			"LevelEditor", "Json", "JsonUtilities"
		});
	}
}
