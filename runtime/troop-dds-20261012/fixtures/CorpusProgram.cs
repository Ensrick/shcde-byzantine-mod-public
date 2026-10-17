if(args.Length!=4&&args.Length!=5)throw new ArgumentException("Usage: TroopDdsCorpus <provider.dll> <isolated-output> <frozen-stack> <art-root>");
if(args.Length==5&&args[4]!="owning-source")throw new ArgumentException("Unknown corpus source role.");
return CorpusHost.Run(args[0],args[1],args[2],args[3],args.Length==5&&args[4]=="owning-source");
