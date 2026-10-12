if(args.Length!=3&&args.Length!=4)throw new ArgumentException("Usage: TroopDdsFixtures <input-provider.dll> <isolated-output> <frozen-stack> [material-red]");
return FixtureHost.Run(args[0],args[1],args[2],args.Length==4&&args[3]=="material-red");
