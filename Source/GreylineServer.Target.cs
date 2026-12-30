using UnrealBuildTool;
using System.Collections.Generic;

// 独立服务器目标：公网 30-60 人与初期 2-5 人朋友局共用同一套服务端程序。
// 构建：tools/build_ue.ps1 -Target GreylineServer
public class GreylineServerTarget : TargetRules
{
	public GreylineServerTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Server;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("Greyline");
	}
}