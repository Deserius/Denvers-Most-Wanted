using UnrealBuildTool;

public class RealDenver : ModuleRules
{
	public RealDenver(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
			"PhysicsCore", "Chaos", "ChaosVehicles", "ChaosVehiclesCore",
			"AIModule", "NavigationSystem", "GameplayTasks", "Json",
			"AnimGraphRuntime", "UMG", "Slate", "SlateCore", "DeveloperSettings", "RHI"
		});
	}
}
