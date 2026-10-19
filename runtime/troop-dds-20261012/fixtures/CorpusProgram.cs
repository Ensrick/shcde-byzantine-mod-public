if(args.Length!=4&&args.Length!=5)throw new ArgumentException("Usage: TroopDdsCorpus <provider.dll> <isolated-output> <frozen-stack> <art-root> [owning-source|owning-source-current-dds|owning-source-candidate-dds]");
string role=args.Length==5?args[4]:null;
if(role!=null&&role!="owning-source"&&role!="owning-source-current-dds"&&role!="owning-source-candidate-dds")throw new ArgumentException("Unknown corpus source role.");
return CorpusHost.Run(args[0],args[1],args[2],args[3],role!=null,role=="owning-source"?null:role);
