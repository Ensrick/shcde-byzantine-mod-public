if(args.Length!=4)throw new ArgumentException("Usage: TroopDdsCorpus <provider.dll> <isolated-output> <frozen-stack> <art-root>");
return CorpusHost.Run(args[0],args[1],args[2],args[3]);
