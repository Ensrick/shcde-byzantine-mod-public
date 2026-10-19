if(args.Length!=3&&args.Length!=4)throw new ArgumentException("Usage: TroopDdsFixtures <input-provider.dll> <isolated-output> <frozen-stack> [material-red]");
string role=args.Length==4&&args[3].StartsWith("owning-source-",StringComparison.Ordinal)?args[3]:null;
if(role!=null&&role!="owning-source-original"&&role!="owning-source-candidate"&&role!="owning-source-material-red"&&role!="owning-source-historical-png"&&role!="owning-source-current-dds"&&role!="owning-source-candidate-dds"&&role!="owning-source-historical-material-red")throw new ArgumentException("Unknown owning-source fixture role.");
return FixtureHost.Run(args[0],args[1],args[2],args.Length==4&&(args[3]=="material-red"||args[3]=="owning-source-material-red"||args[3]=="owning-source-historical-material-red"),sourceRole:role);
