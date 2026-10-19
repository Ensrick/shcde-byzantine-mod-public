using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class CorpusHost
{
    private const BindingFlags Members=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
    private static object Get(object value,string name)=>value.GetType().GetProperty(name,Members)?.GetValue(value)??value.GetType().GetField(name,Members)?.GetValue(value);
    private static string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> types)
    { foreach(TypeDefinition type in types){yield return type;foreach(TypeDefinition nested in Types(type.NestedTypes))yield return nested;} }
    internal static int Run(string input,string output,string stack,string artRoot,bool owningSource=false,string sourceRole=null)
    {
        input=Path.GetFullPath(input);output=Path.GetFullPath(output);stack=Path.GetFullPath(stack);artRoot=Path.GetFullPath(artRoot);
        if(sourceRole!=null&&sourceRole!="owning-source-current-dds"&&sourceRole!="owning-source-candidate-dds")
            throw new ArgumentException("Unknown explicit corpus DDS role.");
        Directory.CreateDirectory(output);
        CorpusTrace.AssertObservation(output);
        var seams=new List<object>();var boundaries=new List<string>();
        var instrumentedMethods=new HashSet<MethodDefinition>();
        string provider,fixture=Path.Combine(output,"NONDEPLOYABLE-CORPUS.dll");
        object trustedOwnerRootBoundary=null;
        using(var module=ModuleDefinition.ReadModule(input))
        {
            provider=module.Assembly.Name.Name;
            if(provider!="ByzantinePreview"&&provider!="ByzantineUnits")throw new ArgumentException("Corpus only accepts actual Preview/Units providers.");
            AssemblyNameReference host=module.ImportReference(typeof(CorpusHost)).Scope as AssemblyNameReference??throw new InvalidOperationException("Host assembly reference missing.");
            foreach(TypeReference reference in module.GetTypeReferences())
                if(FixtureHost.BoundaryTypes.Contains(reference.FullName)&&(reference.Scope.Name.StartsWith("UnityEngine",StringComparison.Ordinal)||reference.Scope.Name=="ByzantineTeamHeraldry"||reference.Scope.Name=="SHCDESE"))
                {boundaries.Add(reference.FullName);reference.Scope=host;}
            foreach(MethodDefinition method in Types(module.Types).SelectMany(type=>type.Methods).Where(method=>method.HasBody))
            foreach(Instruction instruction in method.Body.Instructions.ToArray())
            {
                if(instruction.Operand is not MethodReference called)continue;
                string adapter=null;bool instance=false;
                if(called.DeclaringType.FullName=="System.IO.File"&&new[]{"ReadAllBytes","ReadAllText","ReadAllLines","OpenRead"}.Contains(called.Name))adapter=called.Name;
                else if(called.DeclaringType.FullName=="System.IO.FileStream"&&called.Name==".ctor"&&called.Parameters.Count is >=2 and <=4)adapter="NewFileStream";
                else if(called.DeclaringType.FullName=="System.Security.Cryptography.HashAlgorithm"&&called.Name=="ComputeHash"&&called.Parameters.Count==1){adapter="ComputeHash";instance=true;}
                if(adapter==null)continue;
                string[] signature=(instance?new[]{"System.Security.Cryptography.HashAlgorithm"}:Array.Empty<string>()).Concat(called.Parameters.Select(parameter=>parameter.ParameterType.FullName)).Concat(new[]{"System.String"}).ToArray();
                MethodInfo seam=typeof(CorpusTrace).GetMethods(BindingFlags.Public|BindingFlags.Static).SingleOrDefault(candidate=>candidate.Name==adapter&&candidate.GetParameters().Select(parameter=>parameter.ParameterType.FullName).SequenceEqual(signature))
                    ??throw new InvalidOperationException("Undeclared trace seam: "+called.FullName);
                string entry=method.FullName;int offset=instruction.Offset;
                // Keep the original instruction as the branch target. It now
                // pushes the trace label immediately before the delegate call.
                instruction.OpCode=OpCodes.Ldstr;instruction.Operand=entry;
                method.Body.GetILProcessor().InsertAfter(instruction,Instruction.Create(OpCodes.Call,module.ImportReference(seam)));
                seams.Add(new{method=entry,offset,original=called.FullName,adapter=seam.ToString()});
                instrumentedMethods.Add(method);
            }
            // Trace labels lengthen IL. Reuse the maintained transform's complete
            // short-branch encoding map; targets, conditions and EH objects stay intact.
            foreach(var method in instrumentedMethods)
            {
                foreach(var i in method.Body.Instructions)i.OpCode=i.OpCode.Code switch {Code.Br_S=>OpCodes.Br,Code.Brfalse_S=>OpCodes.Brfalse,Code.Brtrue_S=>OpCodes.Brtrue,Code.Beq_S=>OpCodes.Beq,Code.Bge_S=>OpCodes.Bge,Code.Bge_Un_S=>OpCodes.Bge_Un,Code.Bgt_S=>OpCodes.Bgt,Code.Bgt_Un_S=>OpCodes.Bgt_Un,Code.Ble_S=>OpCodes.Ble,Code.Ble_Un_S=>OpCodes.Ble_Un,Code.Blt_S=>OpCodes.Blt,Code.Blt_Un_S=>OpCodes.Blt_Un,Code.Bne_Un_S=>OpCodes.Bne_Un,Code.Leave_S=>OpCodes.Leave,_=>i.OpCode};
                if(method.Body.Instructions.Any(i=>i.OpCode.OperandType==OperandType.ShortInlineBrTarget))
                    throw new InvalidProgramException("Trace branch encoding remained short: "+method.FullName);
            }
            trustedOwnerRootBoundary=BindCorpusOwnerRoot(module,provider,sourceRole,artRoot);
            module.Write(fixture);
        }
        var context=new FixtureHost.FixtureContext(stack);
        var coverage=new List<object>();var skipped=new List<object>();
        bool passed=false;string failure=null;long elapsed=0;
        var process=Process.GetCurrentProcess();process.Refresh();long initialPrivate=process.PrivateMemorySize64;
        try
        {
            Assembly assembly=context.LoadFromAssemblyPath(fixture);
            UnityEngine.FixtureUnity.Reset();UnityEngine.SystemInfo.maxTextureSize=32768;
            CorpusTrace.Begin(artRoot);var timer=Stopwatch.StartNew();
            if(provider=="ByzantineUnits")Units(assembly,artRoot,coverage);
            else Preview(assembly,artRoot,coverage,skipped);
            timer.Stop();elapsed=timer.ElapsedTicks*1000000/Stopwatch.Frequency;
            if(UnityEngine.FixtureUnity.Snapshot().Live!=0||UnityEngine.FixtureUnity.Decodes!=0)throw new InvalidOperationException("Metadata corpus allocated art or invoked upload/decode.");
            if(context.CapturedPlatformAssembliesLoaded)throw new InvalidOperationException("Captured Mono BCL entered host boundary.");
            passed=true;
        }
        catch(Exception error){while(error is TargetInvocationException&&error.InnerException!=null)error=error.InnerException;failure=error.ToString();}
        process.Refresh();
        var report=new{schema="troop_dds_metadata_corpus_run/1",passed,provider,input_sha256=Hash(input),fixture_sha256=Hash(fixture),host_sha256=Hash(typeof(CorpusHost).Assembly.Location),
            failure,trace_observation_controls_passed=true,elapsed_us=elapsed,coverage,skipped_catalog_entries=skipped,trace_totals=CorpusTrace.Totals(),file_hash_visits=CorpusTrace.Snapshot(),
            native_boundary_snapshot=UnityEngine.FixtureUnity.Snapshot(),boundaries=boundaries.OrderBy(value=>value).ToArray(),trace_seams=seams,
            trusted_owner_root_boundary=trustedOwnerRootBoundary,
            host_platform=new{core_library=typeof(object).Assembly.Location,captured_platform_assemblies_loaded=context.CapturedPlatformAssembliesLoaded,substitutions=context.PlatformSubstitutions},
            memory=new{initial_private_bytes=initialPrivate,end_private_bytes=process.PrivateMemorySize64,peak_working_set_bytes=process.PeakWorkingSet64,peak_virtual_bytes=process.PeakVirtualMemorySize64},
            release_policy="Keep all 112 Hoplite appearance metadata banks until real package Dispose; release each subsequently explicit Preview bank with real DemandLoader.Release; release each explicit Units bank through existing DeferredArt.ReleaseFrames. Units has no production release owner. This bounded fixture disposal policy is not a live plugin lifetime simulation.",
            limits="Actual metadata/parser/preflight/load bodies with explicit file/hash observation operands and declared managed Unity/SE/Heraldry boundaries. Actual merged Windows BCrypt HashAlgorithm computes all hashes in the .NET host. Returned file bytes measure host API reads, not OS physical disk IO. No art getters, PNG decode, Pfim/GPU upload, game/native hooks, Start or live Unity/Mono execution. Worker memory includes the fixture CLR, metadata and instrumentation; it is not GPU residency or live startup memory. Explicit installed catalog coverage is not an observed default startup subset."};
        File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true})+"\n");
        Console.WriteLine(JsonSerializer.Serialize(new{passed,provider,elapsed_us=elapsed,coverage_calls=coverage.Count,failure}));
        if(owningSource)
        {
            string path=Path.Combine(output,"report.json");var doc=System.Text.Json.Nodes.JsonNode.Parse(File.ReadAllText(path)).AsObject();
            doc["schema"]="troop_dds_owning_source_metadata_corpus_run/1";doc["inputKind"]="actual-owning-source";doc["providerTokenPreservationClaimed"]=false;
            if(sourceRole!=null)doc["moduleRole"]=sourceRole=="owning-source-current-dds"?"currentDds":"candidateDds";
            File.WriteAllText(path,doc.ToJsonString(new JsonSerializerOptions{WriteIndented=true})+"\n");
        }
        context.Unload();return passed?0:1;
    }
    private static object BindCorpusOwnerRoot(ModuleDefinition module,string provider,string sourceRole,string artRoot)
    {
        const string typeName="ByzantineTroopDds.TrustedPageIndexData";
        TypeDefinition data=module.Types.SingleOrDefault(type=>type.FullName==typeName);
        bool required=provider=="ByzantinePreview"&&sourceRole=="owning-source-candidate-dds";
        if(!required)
        {
            if(provider=="ByzantinePreview"&&sourceRole=="owning-source-current-dds"&&data!=null)
                throw new InvalidDataException("Current DDS role unexpectedly contains the candidate trusted index.");
            return null; // Existing legacy/default transport is unchanged.
        }
        if(data==null)throw new InvalidDataException("Candidate Preview corpus requires generated trusted-page data.");
        MethodDefinition owner=data.Methods.Single(method=>method.Name=="OwnerRoot");
        string[] expected={"System.Reflection.Assembly System.Reflection.Assembly::GetExecutingAssembly()",
            "System.String System.Reflection.Assembly::get_Location()","System.String System.IO.Path::GetDirectoryName(System.String)"};
        if(!data.IsAbstract||!data.IsSealed||!owner.IsStatic||owner.HasGenericParameters||owner.Parameters.Count!=0||owner.ReturnType.FullName!="System.String"||
            !owner.HasBody||owner.Body.Variables.Count!=0||owner.Body.ExceptionHandlers.Count!=0||owner.Body.Instructions.Count!=4||
            owner.Body.Instructions[0].OpCode!=OpCodes.Call||owner.Body.Instructions[1].OpCode!=OpCodes.Callvirt||
            owner.Body.Instructions[2].OpCode!=OpCodes.Call||owner.Body.Instructions[3].OpCode!=OpCodes.Ret||
            !owner.Body.Instructions.Take(3).Select(i=>(i.Operand as MethodReference)?.FullName).SequenceEqual(expected))
            throw new InvalidDataException("Generated Preview OwnerRoot differs from the qualified four-instruction data method.");
        string package=Path.GetFullPath(Path.Combine(artRoot,"BepInEx","plugins",provider));
        if(!Directory.Exists(package))throw new DirectoryNotFoundException("Actual accepted Preview package root is absent: "+package);
        // This data-root boundary changes only the generated location method.
        // Rows/.cctor and Lookup/Dimensions stay intact; existing trace seams remain declared.
        owner.Body.Instructions.Clear();
        owner.Body.Instructions.Add(Instruction.Create(OpCodes.Ldstr,package));
        owner.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        return new{kind="relocated-corpus-generated-owner-root-only",method=owner.FullName,
            original="dirname(executing assembly.Location)",replacement=package,
            productionRowsLookupDimensionsAndCctorUnchanged=true,productionArtCopiedOrModified=false};
    }
    private static void Bank(object art,string provider,string method,string path,object unit,object file,bool[] flags,List<object> coverage,int? appearance=null)
    {
        Array normal=(Array)Get(art,"Normal"),alternate=(Array)Get(art,"Alternate");
        object[] wrappers=normal.Cast<object>().Concat(alternate.Cast<object>()).Where(value=>value!=null).ToArray();
        int unique=wrappers.Distinct(ReferenceEqualityComparer.Instance).Count();
        coverage.Add(new{order=coverage.Count,provider,entrypoint=method,folder=path.Replace('\\','/'),appearance,
            variant=Get(unit,"Loadout")??Get(unit,"Name")??Get(unit,"Unit"),key=Get(unit,"Key"),carrier_file=Get(file,"Name"),
            carrier_id=Get(file,"Gm"),carrier_name=Get(file,"GmName"),max_slot=Get(file,"MaxSlot"),max_art_slot=Get(unit,"MaxArtSlot"),
            flags,normal_count=Get(art,"NormalCount"),alternate_count=Get(art,"AlternateCount"),normal_length=normal.Length,alternate_length=alternate.Length,
            wrapper_references=wrappers.Length,unique_wrappers=unique,alias_references=wrappers.Length-unique});
    }
    private static void Release(Assembly assembly,object art,string provider)
    {
        if(provider=="ByzantinePreview")
        {
            Type artType=art.GetType(),listType=typeof(List<>).MakeGenericType(artType);
            object list=Activator.CreateInstance(listType);listType.GetMethod("Add").Invoke(list,new[]{art});
            assembly.GetType("ByzantineStartupArt.DemandLoader",true).GetMethod("Release",Members).Invoke(null,new[]{list});
        }
        else
        {
            Array normal=(Array)Get(art,"Normal"),alternate=(Array)Get(art,"Alternate");
            Type frame=normal.GetType().GetElementType();Array all=Array.CreateInstance(frame,normal.Length+alternate.Length);
            Array.Copy(normal,0,all,0,normal.Length);Array.Copy(alternate,0,all,normal.Length,alternate.Length);
            assembly.GetType("ByzantineStartupArt.DeferredArt",true).GetMethod("ReleaseFrames",Members).Invoke(null,new object[]{all});
        }
    }
    private static void Units(Assembly assembly,string root,List<object> coverage)
    {
        var variants=(Array)assembly.GetType("ByzantineUnits.UnitCatalog",true).GetField("Variants",Members).GetValue(null);
        MethodInfo load=assembly.GetType("ByzantineUnits.UnitArtLoader",true).GetMethod("Load",Members);
        foreach(object variant in variants)
        {
            object file=Get(variant,"File");string relative="BepInEx/plugins/ByzantineUnits/units/"+Get(variant,"Folder")+"/"+Get(file,"Name");
            string path=Path.Combine(root,relative);
            if(!Directory.Exists(path))throw new DirectoryNotFoundException("Missing declared actual Units bank: "+relative);
            object art=load.Invoke(null,new object[]{path,variant,UnityEngine.Shader.Find("Unlit/TeamColour")});
            Bank(art,"ByzantineUnits",load.ToString(),relative,variant,file,Array.Empty<bool>(),coverage);
            Release(assembly,art,"ByzantineUnits");
        }
        foreach(string name in new[]{"Cataphract","Vanguard"})
        {
            object variant=variants.Cast<object>().Single(value=>(string)Get(value,"Unit")==name);
            object file=Get(variant,"File");string baseRelative="BepInEx/plugins/ByzantineUnits/units/"+name;
            string defaultFolder=Path.GetFullPath(Path.Combine(root,baseRelative,(string)Get(file,"Name")));
            foreach(string manifest in Directory.EnumerateFiles(Path.Combine(root,baseRelative),"manifest.json",SearchOption.AllDirectories).OrderBy(value=>value,StringComparer.Ordinal))
            {
                string folder=Path.GetDirectoryName(manifest);
                if(string.Equals(Path.GetFullPath(folder),defaultFolder,StringComparison.OrdinalIgnoreCase))continue;
                string relative=Path.GetRelativePath(root,folder).Replace('\\','/');
                object art=load.Invoke(null,new object[]{folder,variant,UnityEngine.Shader.Find("Unlit/TeamColour")});
                Bank(art,"ByzantineUnits","Explicit complete "+name+" bank: "+load,relative,variant,file,Array.Empty<bool>(),coverage);
                Release(assembly,art,"ByzantineUnits");
            }
        }
    }
    private static void Preview(Assembly assembly,string root,List<object> coverage,List<object> skipped)
    {
        Type catalog=assembly.GetType("ByzantinePreview.PreviewCatalog",true),loader=assembly.GetType("ByzantinePreview.PreviewArtLoader",true);
        Array units=(Array)catalog.GetField("Units",Members).GetValue(null);object hoplite=units.GetValue(0);
        Type appearance=assembly.GetType("ByzantinePreview.HopliteAppearanceArt",true);
        string hopRoot="BepInEx/plugins/ByzantinePreview/units/Hoplite";
        object package=appearance.GetMethod("Load",Members,null,new[]{typeof(string),hoplite.GetType(),typeof(UnityEngine.Shader)},null)
            .Invoke(null,new object[]{Path.Combine(root,hopRoot),hoplite,UnityEngine.Shader.Find("Unlit/TeamColour")});
        if(package==null)throw new InvalidDataException("Complete real Hoplite appearance package was absent.");
        Array tracks=(Array)appearance.GetField("tracks",Members).GetValue(package);
        object[] files=((Array)appearance.GetField("Files",Members).GetValue(null)).Cast<object>().Concat(new[]{appearance.GetField("AttackFile",Members).GetValue(null),appearance.GetField("CombatFile",Members).GetValue(null)}).ToArray();
        string[] names={"Main","Alert","Rest","Dig","Run","Ladder","Attack","Combat"};
        Type selector=assembly.GetType("ByzantinePreview.HopliteAppearance",true);
        for(int index=0;index<tracks.Length;index++)
        {
            string directory=(string)selector.GetMethod("DirectoryName",Members).Invoke(null,new object[]{index});
            for(int item=0;item<names.Length;item++)
            {
                object art=Get(tracks.GetValue(index),names[item]);
                if(art==null)throw new InvalidDataException("Expected complete real optional Hoplite attack/combat track: "+directory+"/"+names[item]);
                Bank(art,"ByzantinePreview","HopliteAppearanceArt.Load: outer VerifyHashes -> all 14 preflights -> all 14 internal loads",hopRoot+"/variants/"+directory+"/"+Get(files[item],"Name"),hoplite,files[item],new bool[7],coverage,index);
            }
        }
        appearance.GetMethod("Dispose",Members).Invoke(package,null);
        MethodInfo load=loader.GetMethod("Load",Members);
        // The installed package also has complete root copies of all private
        // tracks. Exercise them explicitly rather than infer they are selected
        // by a particular live startup path.
        foreach(object file in files.Skip(1))
        {
            string relative=hopRoot+"/"+Get(file,"Name"),path=Path.Combine(root,relative);
            appearance.GetMethod("Preflight",Members).Invoke(null,new object[]{path,file});
            object art=load.Invoke(null,new object[]{path,hoplite,file,UnityEngine.Shader.Find("Unlit/TeamColour")}.Concat(new bool[7].Cast<object>()).ToArray());
            Bank(art,"ByzantinePreview","Explicit root private track: HopliteAppearanceArt.Preflight -> PreviewArtLoader.Load",relative,hoplite,file,new bool[7],coverage);
            Release(assembly,art,"ByzantinePreview");
        }
        foreach(object unit in units)
        foreach(object file in (Array)Get(unit,"Files"))
        {
            string name=(string)Get(unit,"Name"),fileName=(string)Get(file,"Name"),relative="BepInEx/plugins/ByzantinePreview/units/"+name+"/"+fileName,path=Path.Combine(root,relative);
            if(!Directory.Exists(path)){skipped.Add(new{unit=name,carrier_file=fileName,carrier_id=Get(file,"Gm"),max_slot=Get(file,"MaxSlot"),folder=relative,reason="Catalog entry has no bank in the complete captured provider art"});continue;}
            var flags=new bool[7];flags[4]=name=="Lord";flags[5]=name=="BorderRider"&&fileName=="body_horse_archer";flags[6]=name=="BorderRider"&&fileName=="body_horse_archer_top";
            if(flags[4])loader.GetMethod("PreflightCompleteLord",Members).Invoke(null,new object[]{path,Get(file,"MaxSlot")});
            if(name=="BorderRider")loader.GetMethod("PreflightCompleteBorderRider",Members).Invoke(null,new object[]{path,Get(file,"MaxSlot"),flags[5]});
            object art=load.Invoke(null,new object[]{path,unit,file,UnityEngine.Shader.Find("Unlit/TeamColour")}.Concat(flags.Cast<object>()).ToArray());
            Bank(art,"ByzantinePreview",load.ToString(),relative,unit,file,flags,coverage);Release(assembly,art,"ByzantinePreview");
        }
    }
}
