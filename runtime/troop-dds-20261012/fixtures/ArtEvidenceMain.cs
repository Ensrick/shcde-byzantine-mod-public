// This executable mode is explicitly private and nondeployable. It executes
// actual transformed art bodies with the declared managed diagnostic doubles.
if(args.Length!=3&&(args.Length!=4||args[3]!="guard-unaccounted-red"))throw new ArgumentException("Usage: TroopDdsFixtures <input-provider.dll> <fresh-isolated-output> <frozen-stack> [guard-unaccounted-red]");
return FixtureHost.Run(args[0],args[1],args[2],artEvidenceMode:true,guardUnaccountedRed:args.Length==4);
