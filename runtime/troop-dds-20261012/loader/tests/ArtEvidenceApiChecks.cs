// Metadata-only checks. Neither the helper nor captured game assemblies are invoked.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class ArtEvidenceApiChecks
{
    private static int checks;
    private static void Check(bool value,string label){checks++;if(!value)throw new InvalidDataException(label);}
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots){foreach(var type in roots){yield return type;foreach(var nested in Types(type.NestedTypes))yield return nested;}}
    // Root supplies the raw SHA of a closed classic transform receipt, not an owning-source manifest.
    private static string IlHash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static string[] IlModule(string image,string stack,string time,string receiptPath,string receiptHash,ModuleDefinition module,bool timeSuccessor)
    {
        Check(receiptHash.Length==64&&receiptHash.All(c=>"0123456789abcdef".Contains(c))&&IlHash(receiptPath)==receiptHash,"explicit closed classic receipt raw pin");
        using var receipt=JsonDocument.Parse(File.ReadAllText(receiptPath));var root=receipt.RootElement;
        string mode=root.GetProperty("mode").GetString();
        Check(root.GetProperty("schema").GetString()=="troop_dds_transform_release/1"&&(mode=="check"||mode=="build")&&root.GetProperty("deployable").GetBoolean()==(mode=="build"),"actual classic transform; prepare/source-build cannot qualify");
        Check(root.GetProperty("baselineIndexSHA256").GetString()=="43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064","original provider baseline authority");
        string expectedTimeSource=timeSuccessor?"3717750c5e2964a593212c81260b7ffd18bce58c78bdff4ffbea55e5c34c3562":"19981bb26066ce131bbcc022acc03e4ec937b5959ea2cef4dcd7c4d4161b883a";
        Check(root.GetProperty("sourceHashes").GetProperty("runtime/troop-dds-20261012/loader/ArtTimeCapability.cs").GetString()==expectedTimeSource,timeSuccessor?"exact constructor-resolution successor time source in classic source union":"exact historical time source in classic source union");
        Check(IlHash(time)=="639ad8e532de9076c8f809975d481b4a50654743e4a2d01c789312f376915eb6","exact current SE2142 time contract");
        var installation=root.GetProperty("installationStackBaseline");string installationRoot=installation.GetProperty("path").GetString();
        Check(Path.GetFullPath(stack).TrimEnd(Path.DirectorySeparatorChar)==Path.GetFullPath(Path.Combine(installationRoot,"stack")).TrimEnd(Path.DirectorySeparatorChar)&&IlHash(Path.Combine(installationRoot,"index.json"))==installation.GetProperty("indexSHA256").GetString(),"exact captured installation stack and index");
        var providers=root.GetProperty("providers").EnumerateArray().ToArray();
        Check(providers.Length==5&&providers.Select(r=>r.GetProperty("target").GetString()).Distinct().Count()==5,"five distinct actual classic provider rows");
        string after=IlHash(image);var row=providers.Single(r=>r.GetProperty("afterSHA256").GetString()==after);
        string target=row.GetProperty("target").GetString(),provider=Path.GetFileNameWithoutExtension(target),directory=Path.GetDirectoryName(Path.GetFullPath(receiptPath));
        string beforeHash=provider switch {
            "ByzantinePreview"=>"4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73",
            "ByzantineUnits"=>"178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec",
            "ByzantineBorderRiderActions"=>"ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559",
            "ByzantineIconBearerController"=>"e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2",
            "ByzantineTeamHeraldry"=>"cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",
            _=>throw new InvalidDataException("unapproved classic provider")};
        Check(target=="BepInEx/plugins/"+provider+"/"+provider+".dll"&&row.GetProperty("beforeSHA256").GetString()==beforeHash&&IlHash(Path.Combine(stack,target))==beforeHash,"exact original provider path and raw identity");
        string recipePath=Path.Combine(directory,provider+".recipe.json"),scopePath=Path.Combine(directory,provider,"scope.json");
        Check(IlHash(recipePath)==row.GetProperty("recipeSHA256").GetString()&&IlHash(scopePath)==row.GetProperty("scopeSHA256").GetString()&&IlHash(Path.Combine(directory,provider,"helper/bin/ByzantineTroopDds.Helpers.dll"))==row.GetProperty("helperSHA256").GetString(),"actual classic recipe, scope and compiled helper pins");
        using var recipeDocument=JsonDocument.Parse(File.ReadAllText(recipePath));var recipe=recipeDocument.RootElement;
        using var scopeDocument=JsonDocument.Parse(File.ReadAllText(scopePath));var scope=scopeDocument.RootElement;
        Check(recipe.GetProperty("schema").GetString()=="troop_dds_transform/1"&&recipe.GetProperty("provider").GetString()==provider&&recipe.GetProperty("target").GetString()==target&&recipe.GetProperty("artEvidenceIntegration").GetBoolean(),"classic art integration recipe identity");
        Check(scope.GetProperty("schema").GetString()=="troop_dds_transform_scope/1"&&scope.GetProperty("result").GetString()=="PASS"&&scope.GetProperty("Provider").GetString()==provider&&scope.GetProperty("currentInstallationStackOnly").GetBoolean(),"actual current classic Tool scope");
        foreach(string field in new[]{"beforeSHA256","afterSHA256","helperSHA256","recipeSHA256"})Check(scope.GetProperty(field).GetString()==row.GetProperty(field).GetString(),"scope/provider raw join: "+field);
        foreach(string field in new[]{"beforeSHA256","helperSHA256"})Check(recipe.GetProperty(field).GetString()==row.GetProperty(field).GetString(),"recipe/provider raw join: "+field);
        Check(recipe.GetProperty("dependencies").GetProperty(target).GetString()==beforeHash&&scope.GetProperty("BeforeVersion").GetString()==recipe.GetProperty("beforeVersion").GetString()&&scope.GetProperty("AfterVersion").GetString()==recipe.GetProperty("afterVersion").GetString(),"original dependency and classic version joins");
        Check(scope.GetProperty("AssetContractSHA256").GetString()==root.GetProperty("assetContractSHA256").GetString()&&recipe.GetProperty("assetContractSHA256").GetString()==root.GetProperty("assetContractSHA256").GetString()&&IlHash(Path.Combine(directory,"asset-contract.json"))==root.GetProperty("assetContractSHA256").GetString(),"same actual classic asset contract");
        foreach(string field in new[]{"originalDefinitionTokensLayoutsApiResourcesPreserved","managedReferencesPreservedExceptExplicitHeraldrySeBepInEx","originalStaticInitializersAndGameNativeHooksPreserved","originalTokensLayoutsApiMetadataResourcesReferencesPreserved","originalStaticInitializersAndNativeHooksPreserved","exactInjectedAndReusedSourceVerified"})Check(scope.GetProperty(field).GetBoolean(),"required original/injected Tool preservation: "+field);
        Check(!scope.GetProperty("diagnosticTickReadiness").GetBoolean(),"no unproven tick readiness");
        Check(Types(module.Types).Single(t=>t.FullName=="ByzantineTroopDds.ArtScopeGuard").IsNotPublic,"classic injected art scope guard is internal");
        using var original=ModuleDefinition.ReadModule(Path.Combine(stack,target),new ReaderParameters{InMemory=true});
        Check(original.Assembly.Name.Name==provider&&module.Assembly.Name.Name==original.Assembly.Name.Name,"before/after provider assembly identity");
        var union=original.AssemblyReferences.Select(r=>r.FullName).ToList();bool heraldry=provider=="ByzantineTeamHeraldry";
        var metadata=scope.GetProperty("allowedMetadataChanges");
        foreach(var addition in new[]{(Flag:"addSeReference",Scope:"heraldrySeReferenceAdded",Name:"SHCDESE",Path:"BepInEx/plugins/000shcdese/SHCDESE.dll"),(Flag:"addBepInExReference",Scope:"heraldryBepInExReferenceAdded",Name:"BepInEx",Path:"BepInEx/core/BepInEx.dll")})
        {
            Check(recipe.GetProperty(addition.Flag).GetBoolean()==heraldry&&metadata.GetProperty(addition.Scope).GetBoolean()==heraldry,"only explicit Heraldry reference addition");
            string dependency=Path.Combine(stack,addition.Path);
            Check(IlHash(dependency)==recipe.GetProperty("dependencies").GetProperty(addition.Path).GetString(),"captured reference dependency raw pin");
            if(heraldry){Check(!original.AssemblyReferences.Any(r=>r.Name==addition.Name),"Heraldry addition absent from original");using var added=ModuleDefinition.ReadModule(dependency,new ReaderParameters{InMemory=true});union.Add(added.Assembly.Name.FullName);}
        }
        Check(IlHash(Path.Combine(stack,"BepInEx/plugins/000shcdese/SHCDESE.dll"))=="577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175"&&IlHash(Path.Combine(stack,"Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll"))=="066a409f9228c9478d506d769978f0065fa42f9ccc97bfa266ee4451f4cbafad","actual current SE and corelib raw images");
        Check(module.AssemblyReferences.Select(r=>r.FullName).SequenceEqual(union),"exact original reference prefix plus declared current additions; no foreign dependency");
        return module.AssemblyReferences.Select(r=>r.Name).ToArray();
    }
    private static void CheckStandingBufferContext(ModuleDefinition module,bool includeGuard)
    {
        const string seamName="UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::LoadWithVerifiedBytes(System.String,System.String,System.Int32,System.Int32,System.String,System.Byte[]&)";
        const string loadName="UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Load(System.String,System.String,System.Int32,System.Int32,System.String)";
        const string uploadName="UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Upload(System.Byte[],System.Int32,System.Int32,System.String)";
        const string guardName="ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::BeginOriginalContext(System.String,System.String)";
        var methods=Types(module.Types).SelectMany(t=>t.Methods).ToArray();
        var seam=methods.Single(m=>m.FullName==seamName);
        var load=methods.Single(m=>m.FullName==loadName);
        Check(seam.IsAssembly&&seam.IsStatic&&seam.HasBody&&seam.Parameters.Last().IsOut,"uniquely named internal verified-buffer seam");
        Check(load.IsPublic&&load.IsStatic&&load.HasBody,"original public Load signature remains");
        var code=load.Body.Instructions.Where(i=>i.OpCode.Code!=Code.Nop).ToArray();
        var calls=code.Where(i=>i.Operand is MethodReference).ToArray();
        Check(calls.Length==1&&calls[0].OpCode.Code==Code.Call&&((MethodReference)calls[0].Operand).FullName==seamName,"public Load delegates exactly once to exact internal seam");
        Code[] expected={Code.Ldarg_0,Code.Ldarg_1,Code.Ldarg_2,Code.Ldarg_3,Code.Ldarg_S,Code.Ldloca_S,Code.Call,Code.Ret};
        Check(code.Select(i=>i.OpCode.Code).SequenceEqual(expected)&&((ParameterDefinition)code[4].Operand).Index==4,"public Load forwards all five arguments and only a call-local out buffer");
        var allowed=new HashSet<string>(StringComparer.Ordinal){seamName,uploadName};if(includeGuard)allowed.Add(guardName);
        var actual=methods.Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.Operand is MethodReference mr&&mr.DeclaringType.FullName=="ByzantineTroopDds.ArtEvidence"&&mr.Name=="ObserveOriginalArtContext")).Select(m=>m.FullName).ToArray();
        Check(actual.Length==allowed.Count&&allowed.SetEquals(actual),"only exact internal DDS transaction, Upload and admitted guard observe original context");
    }
    public static void Main(string[] args)
    {
        if(args.Length==2&&args[0]=="--standing-buffer-seam")
        {
            using var seamModule=ModuleDefinition.ReadModule(args[1],new ReaderParameters{InMemory=true});
            CheckStandingBufferContext(seamModule,true);
            Console.WriteLine("PASS "+checks+" exact standing buffer seam metadata checks; full shipping helper API gate not exercised");return;
        }
        bool timeSuccessor=args.Length==6&&args[3]=="--il-module-time-successor";
        bool il=args.Length==6&&(args[3]=="--il-module"||timeSuccessor);
        bool owning=args.Length==5&&args[3]=="--owner-module";
        if(args.Length!=3&&!owning&&!il)throw new ArgumentException("Expected helper, frozen stack, time contract, optionally --owner-module owningQAmanifest, --il-module historicalReceipt receiptSHA256 or --il-module-time-successor successorReceipt receiptSHA256.");
        JsonElement ownerRow=default;
        if(owning)
        {
            using var inputs=JsonDocument.Parse(File.ReadAllText(args[4]));
            Check(inputs.RootElement.GetProperty("schema").GetString()=="current5_owning_source_qa_inputs/1","owning QA manifest schema");
            string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(args[0]))).ToLowerInvariant();
            var timeRef=inputs.RootElement.GetProperty("timeContract");
            Check(Path.GetFullPath(args[2])==Path.GetFullPath(timeRef.GetProperty("path").GetString()),"exact current time contract path");
            byte[] contractBytes=File.ReadAllBytes(args[2]);
            Check(contractBytes.LongLength==timeRef.GetProperty("bytes").GetInt64()&&Convert.ToHexString(SHA256.HashData(contractBytes)).ToLowerInvariant()==timeRef.GetProperty("sha256").GetString(),"exact current time contract raw pin");
            ownerRow=inputs.RootElement.GetProperty("providers").EnumerateArray().Single(r=>r.GetProperty("candidate").GetProperty("sha256").GetString()==hash).Clone();
        }
        var resolver=new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/core"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/plugins/000shcdese"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"Stronghold Crusader Definitive Edition_Data/Managed"));
        using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver,InMemory=true});
        var references=module.AssemblyReferences.Select(r=>r.Name).ToArray();
        var allowed=new[]{"mscorlib","System","System.Core","UnityEngine.CoreModule","BepInEx","SHCDESE"};
        if(owning)
        {
            allowed=ownerRow.GetProperty("assemblyReferences").EnumerateArray().Select(v=>v.GetString()).ToArray();
            Check(allowed.Length==allowed.Distinct().Count()&&references.OrderBy(v=>v).SequenceEqual(allowed.OrderBy(v=>v)),"exact frozen owning assembly reference set");
        }
        if(il)allowed=IlModule(args[0],args[1],args[2],args[4],args[5],module,timeSuccessor);
        Check(references.All(allowed.Contains),"unapproved managed dependency; Unity facade must be compile-only");
        Check(references.Contains("BepInEx")&&references.Contains("SHCDESE"),"actual BepInEx and SE references linked");
        string[] timeNames={"ByzantineTroopDds.IArtTimeMetadata","ByzantineTroopDds.ArtTimeCapability","ByzantineTroopDds.ArtTimeCapability/<>c__DisplayClass4_0","ByzantineTroopDds.RuntimeArtTimeMetadata"};
        var all=Types(module.Types).ToArray();
        if(owning||il)timeNames=all.Where(t=>t.FullName=="ByzantineTroopDds.IArtTimeMetadata"||t.FullName=="ByzantineTroopDds.ArtTimeCapability"||t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata"||t.FullName.StartsWith("ByzantineTroopDds.ArtTimeCapability/",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.RuntimeArtTimeMetadata/",StringComparison.Ordinal)).Select(t=>t.FullName).ToArray();
        Check(timeNames.Length==4&&timeNames.All(name=>all.Count(t=>t.FullName==name)==1),"exact four reviewed production time types linked");
        var art=all.Where(t=>t.Namespace=="ByzantineTroopDds"&&!t.Name.StartsWith("Dds",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.ArtEvidence/",StringComparison.Ordinal)||timeNames.Contains(t.FullName)).ToArray();
        if(il)
        {
            string[] evidenceNames={"ArtEvidenceStatistics","IArtClock","RuntimeArtClock","ArtEvidence","ArtOwnerIdentity","ArtStamp","ArtEvidenceSession","ArtRecordedOperation","ArtOperation","ArtScopeGuard"};
            Check(evidenceNames.All(n=>all.Count(t=>t.FullName=="ByzantineTroopDds."+n)==1),"exact classic art evidence and scope guard types");
            art=art.Where(t=>timeNames.Contains(t.FullName)||evidenceNames.Any(n=>t.FullName=="ByzantineTroopDds."+n||t.FullName.StartsWith("ByzantineTroopDds."+n+"/",StringComparison.Ordinal))).ToArray();
        }
        Check(art.Length>5,"actual art evidence types present");
        Check(!art.SelectMany(t=>t.Methods).Any(m=>m.Name=="SetChecksSession"),"test seam cannot ship");
        foreach(var field in art.SelectMany(t=>t.Fields))
            Check(!field.FieldType.FullName.Contains("UnityEngine")&&field.FieldType.FullName!="System.Byte[]","no strong native art or atlas buffer field");
        var calls=art.SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().ToArray();
        foreach(var method in art.SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Name==".cctor"))
            Check(!method.Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)||m.DeclaringType.Namespace.StartsWith("BepInEx",StringComparison.Ordinal)),"no static native or logger bootstrap");
        Check(!calls.Any(m=>m.DeclaringType.FullName=="System.Console"),"no Console art fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&m.Name.StartsWith("add_",StringComparison.Ordinal)),"no SE event subscriptions");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("UnityEngine",StringComparison.Ordinal)),"art diagnostics do not call Unity");
        var publicCalls=calls.Where(m=>m.DeclaringType.Scope.Name=="BepInEx"||m.DeclaringType.Scope.Name=="SHCDESE").ToArray();
        foreach(var call in publicCalls)
        {
            var definition=call.Resolve();
            Check(definition!=null&&definition.IsPublic,"captured public API call resolves: "+call.FullName);
        }
        Check(publicCalls.Any(m=>m.Name=="CaptureTimeStamp")&&publicCalls.Any(m=>m.Name=="get_CapturedGameTick"),"named SE simulation tick contract linked");
        Check(publicCalls.Any(m=>m.Name=="LogInfo")&&publicCalls.Any(m=>m.Name=="LogWarning")&&publicCalls.Any(m=>m.Name=="get_Sources"),"public own log channel linked");
        Check(publicCalls.Any(m=>m.Name=="get_Info")&&publicCalls.Any(m=>m.Name=="get_Config")&&publicCalls.Any(m=>m.Name=="get_Location"),"public before-Awake owner context resolves against captured BepInEx");
        foreach(var type in art.Where(t=>t.FullName!="ByzantineTroopDds.RuntimeArtTimeMetadata"))
            Check(!type.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.Name=="GetField"||m.Name=="GetProperty"||m.Name=="GetMethod"),"private metadata reflection limited to reviewed time adapter: "+type.FullName);
        Check(!calls.Any(m=>m.Name=="Invoke"&&m.DeclaringType.Namespace=="System.Reflection"||m.DeclaringType.FullName=="System.Activator"||m.DeclaringType.Namespace.StartsWith("System.Threading.Tasks",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Threading.Thread"||m.DeclaringType.FullName=="System.Threading.Timer"),"no reflection invocation/worker/timer/fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&new[]{"get_Instance","IsLibraryLoaded","InitializeSubscribers","GetFrameProvider","GetElapsedMapTicks"}.Contains(m.Name)),"no creating or loaded-as-readiness SE calls");
        var evidence=all.Single(t=>t.FullName=="ByzantineTroopDds.ArtEvidence");
        var bind=evidence.Methods.Single(m=>m.Name=="BindTick");
        Check(bind.Body.Instructions.Any(i=>i.Operand is MethodReference m&&m.FullName.StartsWith("System.Boolean ByzantineTroopDds.ArtTimeCapability::TryBind(",StringComparison.Ordinal)),"actual consumer uses reviewed noncreating adapter");
        var begin=evidence.Methods.Single(m=>m.Name=="Begin");
        Check(!begin.Body.Instructions.Any(i=>i.Operand is MethodReference m&&(m.Name=="BindTick"||m.Name=="ObserveOriginalArtContext")),"generic Begin never grants time context");
        var contextCallers=all.SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.Operand is MethodReference mr&&mr.DeclaringType.FullName==evidence.FullName&&mr.Name=="ObserveOriginalArtContext")).Select(m=>m.FullName).ToArray();
        Check(contextCallers.Length==((owning||il)?3:2),"exact original-context caller count");
        CheckStandingBufferContext(module,(owning||il));
        var runtime=all.Single(t=>t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata");
        var strings=runtime.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Where(i=>i.OpCode.Code==Code.Ldstr).Select(i=>(string)i.Operand).ToArray();
        using var contract=JsonDocument.Parse(File.ReadAllText(args[2]));
        foreach(string group in new[]{"SE","corelib"})
        {
            Check(strings.Contains(contract.RootElement.GetProperty(group).GetProperty("sha256").GetString()),"production time image pin present: "+group);
            foreach(var body in contract.RootElement.GetProperty(group).GetProperty("methods").EnumerateArray())
                Check(strings.Contains(body.GetProperty("rawILSHA256").GetString()),"production named time raw body guard linked");
        }
        Check(strings.Contains("_lazy")&&strings.Contains("_initialized"),"two reviewed private field names only");
        var kernel=all.Single(t=>t.FullName=="ByzantineTroopDds.ArtTimeCapability").Methods.Single(m=>m.Name=="TryBindCore");
        var instructions=kernel.Body.Instructions.ToList();int created=instructions.FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_IsValueCreated"),value=instructions.FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_Value");
        Check(created>=0&&value>created&&instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.FlowControl==FlowControl.Cond_Branch),"reviewed noncreating Lazy predicate precedes Value");
        Console.WriteLine(JsonSerializer.Serialize(new{schema=il?"troop_il_module_art_api_checks/1":owning?"troop_owning_source_art_api_checks/1":"troop_art_api_checks/1",passed=true,checks,references,publicApiCalls=publicCalls.Select(m=>m.FullName).Distinct().ToArray(),metadataOnly=true,nativeExecution=false}));
    }
}
