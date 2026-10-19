// Metadata only: no captured SE or compiled helper method is invoked.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

internal static class ArtTimeCapabilityApiChecks
{
    private static int checks;
    private static void Check(bool value,string name) { checks++;if(!value)throw new InvalidDataException(name); }
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots)
    { foreach(var t in roots){yield return t;foreach(var n in Types(t.NestedTypes))yield return n;} }
    private static string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static void Contract(JsonElement expected,string path)
    {
        Check(Hash(path)==expected.GetProperty("sha256").GetString(),"captured dependency fullhash");
        using var module=ModuleDefinition.ReadModule(path,new ReaderParameters{InMemory=true});
        Check(module.Mvid.ToString("D")==expected.GetProperty("mvid").GetString(),"captured MVID");
        Check(module.Assembly.Name.FullName==expected.GetProperty("assembly").GetString(),"captured assembly signature");
        var types=Types(module.Types).ToArray();
        if(expected.TryGetProperty("type",out var type))
        {
            var actual=types.Single(t=>t.FullName==type.GetProperty("name").GetString());
            Check((int)actual.Attributes==type.GetProperty("attributeBits").GetInt32(),"captured type flags");
            foreach(var f in expected.GetProperty("fields").EnumerateArray())
            {
                var field=actual.Fields.Single(x=>x.FullName==f.GetProperty("name").GetString());
                Check((int)field.Attributes==f.GetProperty("attributeBits").GetInt32()&&field.MetadataToken.ToInt32()==f.GetProperty("token").GetInt32(),"captured named private field signature/flags/token");
            }
        }
        foreach(var m in expected.GetProperty("methods").EnumerateArray())
        {
            var method=types.SelectMany(t=>t.Methods).Single(x=>x.FullName==m.GetProperty("method").GetString());
            Check(method.MetadataToken.ToInt32()==m.GetProperty("token").GetInt32()&&(int)method.Attributes==m.GetProperty("attributeBits").GetInt32(),"captured method signature/flags/token");
            Check(method.RVA==m.GetProperty("rva").GetInt32()&&method.Body.CodeSize==m.GetProperty("codeSize").GetInt32(),"captured body RVA/length");
        }
    }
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
    public static void Main(string[] args)
    {
        bool timeSuccessor=args.Length==6&&args[3]=="--il-module-time-successor";
        bool il=args.Length==6&&(args[3]=="--il-module"||timeSuccessor);
        bool owning=args.Length==5&&args[3]=="--owner-module";
        bool candidate=args.Length==5&&args[3]=="--se-candidate";
        if(args.Length!=3&&!owning&&!il&&!candidate)throw new ArgumentException("Expected helper, time contract, frozen stack, optionally --se-candidate currentSE, --owner-module owningQAmanifest, --il-module historicalReceipt receiptSHA256 or --il-module-time-successor successorReceipt receiptSHA256.");
        if(owning)
        {
            using var inputs=JsonDocument.Parse(File.ReadAllText(args[4]));
            Check(inputs.RootElement.GetProperty("schema").GetString()=="current5_owning_source_qa_inputs/1","owning QA manifest schema");
            var timeRef=inputs.RootElement.GetProperty("timeContract");
            Check(Path.GetFullPath(args[1])==Path.GetFullPath(timeRef.GetProperty("path").GetString())&&new FileInfo(args[1]).Length==timeRef.GetProperty("bytes").GetInt64()&&Hash(args[1])==timeRef.GetProperty("sha256").GetString(),"exact current time contract raw/path pin");
            Check(inputs.RootElement.GetProperty("providers").EnumerateArray().Count(r=>r.GetProperty("candidate").GetProperty("sha256").GetString()==Hash(args[0]))==1,"exact owning candidate image pin");
        }
        using var contract=JsonDocument.Parse(File.ReadAllText(args[1]));
        var data=contract.RootElement;
        Check(data.GetProperty("schema").GetString()=="troop_dds_existing_time_contract/1"&&!data.GetProperty("subscriberCompletionVerified").GetBoolean(),"narrow explicit capability contract");
        Contract(data.GetProperty("SE"),candidate?args[4]:Path.Combine(args[2],"BepInEx/plugins/000shcdese/SHCDESE.dll"));
        Contract(data.GetProperty("corelib"),Path.Combine(args[2],"Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll"));
        using var helper=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
        if(il)IlModule(args[0],args[2],args[1],args[4],args[5],helper,timeSuccessor);
        var own=Types(helper.Types).Where(t=>t.Namespace=="ByzantineTroopDds"||t.FullName.StartsWith("ByzantineTroopDds.",StringComparison.Ordinal)).ToArray();
        if(owning||il)own=own.Where(t=>t.FullName=="ByzantineTroopDds.IArtTimeMetadata"||t.FullName=="ByzantineTroopDds.ArtTimeCapability"||t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata"||t.FullName.StartsWith("ByzantineTroopDds.ArtTimeCapability/",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.RuntimeArtTimeMetadata/",StringComparison.Ordinal)).ToArray();
        if(il)Check(own.Length==4,"exact four classic production time types");
        Check(own.Length>=4,"actual production time adapter types compiled");
        Check(!own.SelectMany(t=>t.Methods).Any(m=>m.HasPInvokeInfo),"no native imports in time adapter");
        Check(!own.SelectMany(t=>t.Fields).Any(f=>f.FieldType.FullName.Contains("Unity")||f.FieldType.FullName=="System.Byte[]"),"no art/native buffer retention");
        var calls=own.SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().ToArray();
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&(m.Name=="get_Instance"||m.Name=="InitializeSubscribers"||m.Name=="GetFrameProvider"||m.Name=="GetElapsedMapTicks"||m.Name.StartsWith("add_",StringComparison.Ordinal))),"no creating/native/init/event fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&m.Name==".ctor"),"no game manager/frame constructor invocation");
        Check(!calls.Any(m=>m.Name=="Invoke"&&m.DeclaringType.Namespace=="System.Reflection"||m.DeclaringType.FullName=="System.Activator"||m.DeclaringType.Namespace.StartsWith("System.Threading.Tasks",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Threading.Thread"),"no reflection invocation/worker/constructor fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("Unity",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Console"),"no Unity/Console side effects");
        var kernel=own.SelectMany(t=>t.Methods).Single(m=>m.Name=="TryBindCore");
        int created=kernel.Body.Instructions.ToList().FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_IsValueCreated");
        int value=kernel.Body.Instructions.ToList().FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_Value");
        Check(created>=0&&value>created,"compiled IsValueCreated occurs before Value");
        Check(kernel.Body.Instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.FlowControl==FlowControl.Cond_Branch)&&kernel.Body.Instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.Code==Code.Leave||i.OpCode.Code==Code.Leave_S),"compiled uncreated branch exits before Value");
        var runtime=own.Single(t=>t.Name=="RuntimeArtTimeMetadata");
        var strings=runtime.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Where(i=>i.OpCode.Code==Code.Ldstr).Select(i=>(string)i.Operand).ToArray();
        Check(strings.Contains("_lazy")&&strings.Contains("_initialized"),"two exact named private field contracts present");
        Check(strings.Contains(data.GetProperty("SE").GetProperty("sha256").GetString())&&strings.Contains(data.GetProperty("corelib").GetProperty("sha256").GetString()),"actual production source dependency hash pins compiled");
        foreach(var group in new[]{"SE","corelib"})foreach(var method in data.GetProperty(group).GetProperty("methods").EnumerateArray())
            Check(strings.Contains(method.GetProperty("rawILSHA256").GetString()),"all exact raw IL guards compiled");
        Console.WriteLine(JsonSerializer.Serialize(new{schema=il?"troop_dds_il_module_time_api_checks/1":owning?"troop_dds_owning_source_time_api_checks/1":"troop_dds_time_api_checks/1",passed=true,checks,metadataOnly=true,actualGameApiExecution=false}));
    }
}
