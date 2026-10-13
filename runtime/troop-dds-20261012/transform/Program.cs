using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = true, PropertyNameCaseInsensitive = true };
    private static readonly HashSet<string> Providers = new(StringComparer.Ordinal) { "ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions", "ByzantineIconBearerController", "ByzantineTeamHeraldry" };
    private static readonly Dictionary<string,(string Hash,string Before,string After)> Releases=new(){
        ["ByzantinePreview"]=("4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73","0.1.12","0.1.13"),
        ["ByzantineUnits"]=("178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec","0.1.71","0.1.72"),
        ["ByzantineBorderRiderActions"]=("ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559","0.1.1","0.1.2"),
        ["ByzantineIconBearerController"]=("e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2","0.1.8","0.1.9"),
        ["ByzantineTeamHeraldry"]=("cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f","0.1.0.0","0.1.1.0")};
    private static readonly HashSet<string> Methods = new(StringComparer.Ordinal) {
        "ByzantinePreview.HopliteAppearanceArt::Preflight", "ByzantinePreview.HopliteAppearanceArt::Size",
        "ByzantinePreview.PreviewArtLoader::PreflightCompletePrivateAtlas", "ByzantinePreview.PreviewArtLoader::LoadTexture", "ByzantinePreview.PreviewArtLoader::PngSize",
        "ByzantineStartupArt.DemandLoader::Load", "ByzantineStartupArt.DemandLoader::ReadPage", "ByzantineStartupArt.DeferredArt::LoadTexture", "ByzantineStartupArt.DeferredArt::ReadyNotice",
        "ByzantineUnits.AtlasManifest::Parse", "ByzantineUnits.AtlasManifest::ReadVerified", "ByzantineUnits.AtlasManifest::PngSize", "ByzantineUnits.UnitArtLoader::LoadTexture",
        "ByzantineBorderRiderActions.ArtBank::.ctor", "ByzantineBorderRiderActions.ArtBank::Get", "ByzantineBorderRiderActions.ArtBank::Texture", "ByzantineBorderRiderActions.AssetContract::Size",
        "ByzantineIconBearer.AttackArt::.ctor", "ByzantineIconBearer.AttackArt::Texture", "ByzantineIconBearer.AttackArt::Size",
        "ByzantineTeamHeraldry.SpriteArtwork::White", "ByzantineTeamHeraldry.SpriteArtwork::Load", "ByzantineTeamHeraldry.SpriteArtwork::LoadRegistry",
        "ByzantineTeamHeraldry.StandingPreview::Texture", "ByzantineTeamHeraldry.StandingPreview::Ready", "ByzantineTeamHeraldry.StandingPreview::Load"
    };
    private static ReaderParameters read;
    private static ModuleDefinition compiled;
    private static Recipe recipe;
    private static string[] arguments;
    private static bool assetConversionComplete;
    private const string BaselineIndexHash="43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064";

    internal static int Main(string[] args)
    {
        arguments = args;
        Require(args.Length >= 4, "audit <stack> <module> <out>; ref <stack> <before> <out> <recipe>; patch|verify|test <stack> <before> <candidate> <helper> <recipe> <scope>");
        var resolver = new DefaultAssemblyResolver();
        foreach (var directory in Directory.GetDirectories(args[1], "*", SearchOption.AllDirectories)) resolver.AddSearchDirectory(directory);
        resolver.AddSearchDirectory(args[1]); resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(args[2])));
        read = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
        using var before = ModuleDefinition.ReadModule(args[2], read);
        Require(Providers.Contains(before.Assembly.Name.Name), "Provider is outside the authorized troop DDS migration");
        if (args[0] == "audit") { Audit(before, args[2], args[3]); return 0; }
        Require(args.Length == (args[0] == "ref" ? 5 : 7), "Argument count differs");
        recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[args[0] == "ref" ? 4 : 5]), Json);
        ValidateBaseline(before, args[2]);
        ValidateDependencies(recipe);
        Require(Path.GetFullPath(args[2]) != Path.GetFullPath(args[3]), "Output must not overwrite the frozen baseline");
        OutsideStack(args[1], args[3]);
        if (args[0] == "ref")
        {
            foreach (var type in Types(before.Types).Where(t => t.Name != "<Module>" && !t.Namespace.StartsWith("ByzantineStartupHash",StringComparison.Ordinal) && !t.FullName.StartsWith("<ByzantineStartupHash.",StringComparison.Ordinal)))
            {
                type.Attributes = (type.Attributes & ~TypeAttributes.VisibilityMask) | (type.IsNested ? TypeAttributes.NestedPublic : TypeAttributes.Public);
                foreach (var field in type.Fields) field.Attributes = (field.Attributes & ~FieldAttributes.FieldAccessMask) | FieldAttributes.Public;
                foreach (var method in type.Methods) method.Attributes = (method.Attributes & ~MethodAttributes.MemberAccessMask) | MethodAttributes.Public;
            }
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[3]))); before.Write(args[3]);
            Console.WriteLine("NONDEPLOYABLE compile-only public reference; frozen runtime baseline unchanged"); return 0;
        }
        Require(Hash(args[4]) == recipe.HelperSHA256, "Compiled helper source/hash binding differs");
        ValidateAssetContract(recipe);
        using var helper = ModuleDefinition.ReadModule(args[4], read); compiled = helper;
        Require(compiled.Assembly.Name.Name == recipe.HelperAssemblyName, "Helper assembly identity differs");
        if (args[0] == "patch")
        {
            Apply(before); Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[3]))); WritePreservingTokens(before,args[3]);
            using var original = ModuleDefinition.ReadModule(args[2], read); using var actual = ModuleDefinition.ReadModule(args[3], read); Verify(original, actual, true); return 0;
        }
        Require(args[0] is "verify" or "test", "Unknown mode");
        using var candidate = ModuleDefinition.ReadModule(args[3], read); Verify(before, candidate, true);
        if (args[0] == "test") NegativeControls(before);
        return 0;
    }

    private static void ValidateBaseline(ModuleDefinition module, string path)
    {
        Require(recipe != null && recipe.Schema == "troop_dds_transform/1", "Unrecognized recipe schema");
        Require(Hash(path) == recipe.BeforeSHA256 && module.Assembly.Name.Name == recipe.Provider, "Exact installed provider differs");
        var release=Releases[recipe.Provider];Require(recipe.BeforeSHA256==release.Hash && recipe.BeforeVersion==release.Before && recipe.AfterVersion==release.After,"Exact approved source/release version differs");
        Require(recipe.Target.Replace('\\','/').StartsWith("BepInEx/plugins/", StringComparison.Ordinal) && Path.GetFileNameWithoutExtension(recipe.Target) == recipe.Provider, "Unexpected deployment target");
        Require(recipe.VersionKind is "plugin" or "library", "Version kind must explicitly identify plugin versus Heraldry library");
        Require((recipe.Provider == "ByzantineTeamHeraldry") == (recipe.VersionKind == "library"), "Provider/version metadata kind differs");
        Require((string)Version(module).ConstructorArguments[VersionIndex].Value == recipe.BeforeVersion && recipe.BeforeVersion != recipe.AfterVersion, "Release version scope differs");
        if (recipe.VersionKind == "library")
        {
            Require(module.Assembly.Name.Version.ToString() == "0.1.0.0" && recipe.BeforeVersion == "0.1.0.0" && recipe.AfterVersion == "0.1.1.0", "Heraldry assembly identity/file version scope differs");
            Require((string)InformationalVersion(module).ConstructorArguments[0].Value == recipe.BeforeInformationalVersion && recipe.AfterInformationalVersion == "0.1.1+troop-dds-20261012", "Heraldry informational version scope differs");
        }
        Require(recipe.Edits.Length + recipe.Bodies.Length > 0, "No DDS migration operations declared");
        Require(recipe.Edits.Select(x => (x.Method, x.Index)).Distinct().Count() == recipe.Edits.Length, "Duplicate operand edit");
        Require(recipe.Bodies.Select(x => x.Method).Distinct().Count() == recipe.Bodies.Length && !recipe.Bodies.Any(b => recipe.Edits.Any(e => e.Method == b.Method)), "Duplicate/overlapping body operation");
        foreach (var operation in recipe.Edits.Select(e => e.Method).Concat(recipe.Bodies.Select(e => e.Method))) CheckAllowed(Method(module, operation));
        Require(recipe.AddSeReference == (recipe.Provider == "ByzantineTeamHeraldry"), "Only Heraldry may add the expressly approved SE reference");
    }

    private static void WritePreservingTokens(ModuleDefinition candidate,string output)
    {
        // Cecil supplies the audited transform. dnlib performs only serialization,
        // restoring the frozen original definition RIDs after Cecil's nested-type
        // traversal. Every source/IL/metadata comparison still uses Cecil afterward.
        using var prior=ModuleDefinition.ReadModule(arguments[2],read);
        using var buffer=new MemoryStream();candidate.Write(buffer);
        using var serialized=ModuleDefinition.ReadModule(new MemoryStream(buffer.ToArray()),read);
        using var image=dnlib.DotNet.ModuleDefMD.Load(buffer.ToArray());image.LoadEverything();
        var previous=Types(prior.Types).ToDictionary(t=>t.FullName);
        var updates=new List<(dnlib.DotNet.IMDTokenProvider Definition,uint Rid)>();
        void Restore(IMetadataTokenProvider actual,IMetadataTokenProvider frozen)
        {
            if(frozen.MetadataToken.RID==0)return; // unnamed metadata-free parameters have no row
            var definition=image.ResolveToken(actual.MetadataToken.ToInt32());
            Require(definition!=null,"Could not resolve serialized original definition token");
            updates.Add((definition,(uint)frozen.MetadataToken.RID));
        }
        foreach(var type in Types(serialized.Types).Where(t=>previous.ContainsKey(t.FullName)))
        {
            var frozen=previous[type.FullName];Restore(type,frozen);
            foreach(var field in type.Fields)Restore(field,frozen.Fields.Single(f=>f.FullName==field.FullName));
            foreach(var method in type.Methods)
            {
                var old=frozen.Methods.Single(m=>m.FullName==method.FullName);Restore(method,old);
                for(int i=0;i<method.Parameters.Count;i++)Restore(method.Parameters[i],old.Parameters[i]);
                if(method.MethodReturnType.MetadataToken.RID!=0)Restore(method.MethodReturnType,old.MethodReturnType);
            }
            foreach(var property in type.Properties)Restore(property,frozen.Properties.Single(p=>p.FullName==property.FullName));
            foreach(var e in type.Events)Restore(e,frozen.Events.Single(p=>p.FullName==e.FullName));
        }
        Require(updates.Select(x=>(x.Definition.MDToken.Table,x.Rid)).Distinct().Count()==updates.Count,"Ambiguous original definition RID mapping");
        foreach(var update in updates)update.Definition.Rid=update.Rid;
        foreach(var method in image.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody))method.Body.KeepOldMaxStack=true;
        var options=new dnlib.DotNet.Writer.ModuleWriterOptions(image);options.MetadataOptions.Flags=dnlib.DotNet.Writer.MetadataFlags.PreserveAll;
        var managedReferences=image.GetAssemblyRefs().OrderBy(r=>r.Rid).ToArray();var nativeReferences=image.GetModuleRefs().OrderBy(r=>r.Rid).ToArray();
        options.WriterEvent+=(sender,e)=>
        {
            if(e.Event!=dnlib.DotNet.Writer.ModuleWriterEvent.MDAllocateTypeDefRids)return;
            // dnlib does not include AssemblyRef/ModuleRef in PreserveRids. Seed their
            // original order explicitly, including now-unused ImageConversion refs.
            foreach(var reference in managedReferences)e.Writer.Metadata.GetToken(reference);
            foreach(var reference in nativeReferences)e.Writer.Metadata.GetToken(reference);
        };
        using var originalStream=File.OpenRead(arguments[2]);using var pe=new System.Reflection.PortableExecutable.PEReader(originalStream);
        options.PEHeadersOptions.TimeDateStamp=(uint)pe.PEHeaders.CoffHeader.TimeDateStamp;
        image.Write(output,options);
    }

    private static void CheckAllowed(MethodDefinition method)
    {
        Require(Methods.Contains(method.DeclaringType.FullName + "::" + method.Name) && method.HasBody && !method.HasPInvokeInfo && method.Name != ".cctor", "Method is outside the explicit DDS metadata/texture scope: " + method.FullName);
    }

    private static void ValidateAssetContract(Recipe value)
    {
        Require(value.AssetContractSHA256.Length == 64 && value.AssetContractSchema.Length > 0, "Missing immutable asset-contract binding");
        string contract = Within(Path.GetDirectoryName(Path.GetFullPath(arguments[5])), value.AssetContractPath);
        Require(Hash(contract) == value.AssetContractSHA256, "Asset contract changed");
        using var json = JsonDocument.Parse(File.ReadAllText(contract));
        Require(json.RootElement.GetProperty("schema").GetString() == value.AssetContractSchema, "Asset contract schema changed");
        Require(value.AssetContractSchema is "troop_dds_conversion/1" or "troop_dds_prepare_contract/1", "Unreviewed asset-contract schema");
        assetConversionComplete=value.AssetContractSchema=="troop_dds_conversion/1";
        if(assetConversionComplete)Require(json.RootElement.GetProperty("complete").GetBoolean(),"Incomplete conversion mapping");
        else Require(!json.RootElement.GetProperty("deployable").GetBoolean() && json.RootElement.GetProperty("baselineIndexSHA256").GetString()==BaselineIndexHash,"Prepare contract may never claim deployable assets");
    }

    private static void ValidateDependencies(Recipe value)
    {
        string root=Path.GetDirectoryName(Path.GetFullPath(arguments[1]));
        bool explicitContext=value.OriginalArtBaselinePath.Length+value.OriginalArtBaselineIndexSHA256.Length+value.InstallationStackBaselinePath.Length+value.InstallationStackBaselineIndexSHA256.Length+value.InstallationStackBaselineSchema.Length>0;
        string original=explicitContext?value.OriginalArtBaselinePath:root;
        if(explicitContext)
        {
            Require(Path.IsPathFullyQualified(original)&&Path.IsPathFullyQualified(value.InstallationStackBaselinePath),"Explicit absolute baseline roots required");
            Require(value.OriginalArtBaselineIndexSHA256==BaselineIndexHash,"Original art baseline hard pin differs");
            Require(Path.GetFullPath(value.InstallationStackBaselinePath)==root&&Path.GetFullPath(arguments[1])==Path.Combine(root,"stack"),"Current stack/source context root differs");
        }
        ContextNoReparse(original);ContextNoReparse(root);
        string originalIndex=Path.Combine(original,"index.json");
        Require(Hash(originalIndex)==BaselineIndexHash,"Original art baseline index differs");
        using var historical=JsonDocument.Parse(File.ReadAllText(originalIndex));
        var old=historical.RootElement;
        Require(old.GetProperty("schema").GetString()=="troop_dds_baseline/1"&&old.GetProperty("complete").GetBoolean(),"Incomplete original context");
        var oldStack=ContextInventory(original,"executable-stack.json",old.GetProperty("executableStackSHA256").GetString());
        var oldProtected=ContextInventory(original,"protected-inventory.json",old.GetProperty("protectedInventorySHA256").GetString());
        string artFile=Within(original,"art-inventory.json");ContextNoReparse(artFile);Require(Hash(artFile)==old.GetProperty("artInventorySHA256").GetString(),"Original art inventory binding differs");
        using var art=JsonDocument.Parse(File.ReadAllText(artFile));
        var frozen=old.GetProperty("records").EnumerateArray().Where(r=>r.GetProperty("copy").GetString().StartsWith("stack/",StringComparison.Ordinal)).ToDictionary(r=>r.GetProperty("source").GetString(),r=>r.GetProperty("sha256").GetString(),StringComparer.Ordinal);
        Require(ContextEqual(frozen,oldStack)&&oldStack.Count==old.GetProperty("executableFiles").GetInt32(),"Original stack index/table differs");
        string index=Path.Combine(root,"index.json");ContextNoReparse(index);
        string selectedHash=explicitContext?value.InstallationStackBaselineIndexSHA256:BaselineIndexHash;
        Require(ContextHash(selectedHash)&&Hash(index)==selectedHash,"Selected stack index pin differs");
        using var document=JsonDocument.Parse(File.ReadAllText(index));var selected=document.RootElement;
        string schema=selected.GetProperty("schema").GetString();
        Require(!explicitContext||schema==value.InstallationStackBaselineSchema,"Selected stack schema differs");
        if(schema=="troop_dds_installation_stack_baseline/1")
        {
            Require(explicitContext&&selected.GetProperty("complete").GetBoolean()&&selected.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash,"Incomplete/unbound current stack context");
            Require(selected.GetProperty("game").GetString()==old.GetProperty("game").GetString()&&selected.GetProperty("artCopyFiles").GetInt32()==0,"Current game/no-art-copy contract differs");
            Require(selected.GetProperty("sourceAndInventoriesStable").GetBoolean()&&selected.GetProperty("sourceBindingsBefore").GetRawText()==selected.GetProperty("sourceBindingsAfter").GetRawText(),"Unstable current capture evidence");
            string stateFile=Within(root,"capture-state.json");ContextNoReparse(stateFile);using var state=JsonDocument.Parse(File.ReadAllText(stateFile));
            Require(state.RootElement.GetProperty("schema").GetString()=="troop_dds_stack_capture_state/1"&&state.RootElement.GetProperty("state").GetString()=="COMPLETE"&&state.RootElement.GetProperty("indexSHA256").GetString()==selectedHash,"Partial/failed current capture");
            frozen=ContextInventory(root,"executable-stack.json",selected.GetProperty("executableStackSHA256").GetString());
            var protectedFiles=ContextInventory(root,"protected-inventory.json",selected.GetProperty("protectedInventorySHA256").GetString());
            Require(frozen.Keys.ToHashSet(StringComparer.Ordinal).SetEquals(oldStack.Keys),"Current native path set differs");
            Require(frozen.Count==selected.GetProperty("executableFiles").GetInt32()&&protectedFiles.Count==selected.GetProperty("protectedFiles").GetInt32(),"Current inventory counts differ");
            foreach(var asset in art.RootElement.EnumerateObject())Require(protectedFiles.TryGetValue(asset.Name,out string digest)&&digest==asset.Value.GetProperty("sha256").GetString(),"Original troop art drift: "+asset.Name);
            const string authorizationHash="beba0b1b266bcca58dc364c3c241ce14a9ff69c5831c1dfd222e0b7d1b6fdad6";
            const string runtimeAuthorizationHash="87b693754dad54d0353ab1511d7f97af599d63aa22f4dc55bddd22477d328ba8";
            const string generatedAuthorizationHash="1136937b9e04592272b931dce16fe30d33601958771e9b712c261202bb4fd7bd";
            const string receiptHash="9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968";
            string currentAuthorizationHash=selected.GetProperty("reviewedAuthorizationSHA256").GetString();
            Require((currentAuthorizationHash==authorizationHash||currentAuthorizationHash==runtimeAuthorizationHash||currentAuthorizationHash==generatedAuthorizationHash)&&selected.GetProperty("sourceReceiptSHA256").GetString()==receiptHash,"Unreviewed current drift evidence");
            foreach(var binding in new[]{("reviewed-unowned-stack-delta.json",currentAuthorizationHash),("source-receipt.json",receiptHash),("journal.jsonl",selected.GetProperty("journalSHA256").GetString()),("drift.json",selected.GetProperty("driftSHA256").GetString()),("original-owned-identity.json",selected.GetProperty("originalOwnedIdentitySHA256").GetString())})
            {string path=Within(root,binding.Item1);ContextNoReparse(path);Require(ContextHash(binding.Item2)&&Hash(path)==binding.Item2,"Current context provenance differs: "+binding.Item1);}
            using var owned=JsonDocument.Parse(File.ReadAllText(Within(root,"original-owned-identity.json")));var identity=owned.RootElement;
            Require(identity.GetProperty("schema").GetString()=="troop_dds_original_owned_identity/1"&&identity.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&identity.GetProperty("originalArtInventorySHA256").GetString()==old.GetProperty("artInventorySHA256").GetString()&&identity.GetProperty("allOriginalOwnedInputsUnchanged").GetBoolean(),"Original-owned identity context differs");
            Require(identity.GetProperty("sourcePNGHashes").EnumerateObject().Count()==983&&identity.GetProperty("sourceMetadataHashes").EnumerateObject().Count()==168&&identity.GetProperty("targetDLLHashes").EnumerateObject().Count()==5&&identity.GetProperty("originalArtFilesUnchanged").GetInt32()==art.RootElement.EnumerateObject().Count(),"Original983/168/5 identity counts differ");
            foreach(var item in identity.GetProperty("sourcePNGHashes").EnumerateObject().Concat(identity.GetProperty("sourceMetadataHashes").EnumerateObject()))Require(art.RootElement.GetProperty(item.Name).GetProperty("sha256").GetString()==item.Value.GetString()&&protectedFiles[item.Name]==item.Value.GetString(),"Original PNG/metadata identity differs: "+item.Name);
            foreach(var item in identity.GetProperty("targetDLLHashes").EnumerateObject())Require(Releases[Path.GetFileNameWithoutExtension(item.Name)].Hash==item.Value.GetString()&&frozen[item.Name]==item.Value.GetString(),"Original target identity differs");
            var design=identity.GetProperty("designHashes");Require(design.EnumerateObject().Count()==3&&design.GetProperty("ASSET_CENSUS.json").GetString()=="ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197"&&design.GetProperty("MANIFEST_REGISTRY_AUDIT.json").GetString()=="a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9"&&design.GetProperty("PROVIDER_BASELINES.json").GetString()=="5e056926826e706e482156636aef1300c7172ce318155df89fbf1df21313a8d6","Original design source bindings differ");
            using var authorization=JsonDocument.Parse(File.ReadAllText(Within(root,"reviewed-unowned-stack-delta.json")));
            var authorizationRoot=authorization.RootElement;
            var allowed=authorization.RootElement.GetProperty("allowedChanges").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>(Before:r.GetProperty("beforeSHA256").GetString(),After:r.GetProperty("afterSHA256").GetString()),StringComparer.Ordinal);
            var logs=new Dictionary<string,(string Hash,long Bytes)>(StringComparer.Ordinal);
            Require(authorizationRoot.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&allowed.Count==19,"Reviewed original delta context/count differs");
            var generated=new Dictionary<string,(string Before,string After,long Bytes)>(StringComparer.Ordinal);
            if(currentAuthorizationHash==generatedAuthorizationHash)
                generated=ContextGeneratedAuthorization(authorizationRoot,oldStack,frozen);
            if(currentAuthorizationHash==runtimeAuthorizationHash||currentAuthorizationHash==generatedAuthorizationHash)
            {
                Require(authorizationRoot.GetProperty("schema").GetString()==(currentAuthorizationHash==generatedAuthorizationHash?"troop_dds_reviewed_unowned_stack_delta/3":"troop_dds_reviewed_unowned_stack_delta/2"),"Runtime log authorization schema differs");
                string originalAuthorization=authorizationRoot.GetProperty("originalReviewedAuthorizationUTF8").GetString();
                Require(authorizationRoot.GetProperty("originalReviewedAuthorizationSHA256").GetString()==authorizationHash&&Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(originalAuthorization))).ToLowerInvariant()==authorizationHash,"Original reviewed authorization bytes differ");
                using var originalAuthorizationDocument=JsonDocument.Parse(originalAuthorization);var originalAuthorizationRoot=originalAuthorizationDocument.RootElement;
                var originalRows=originalAuthorizationRoot.GetProperty("allowedChanges").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>(Before:r.GetProperty("beforeSHA256").GetString(),After:r.GetProperty("afterSHA256").GetString()),StringComparer.Ordinal);
                Require(originalAuthorizationRoot.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/1"&&originalAuthorizationRoot.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&originalRows.Count==allowed.Count&&allowed.All(p=>originalRows.TryGetValue(p.Key,out var originalRow)&&originalRow==p.Value)&&authorizationRoot.GetProperty("sourceReceipt").GetProperty("path").GetString()==originalAuthorizationRoot.GetProperty("sourceReceipt").GetProperty("path").GetString()&&authorizationRoot.GetProperty("sourceReceipt").GetProperty("sha256").GetString()==originalAuthorizationRoot.GetProperty("sourceReceipt").GetProperty("sha256").GetString(),"Original19 approved rows/receipt changed");
                var exactLogs=new Dictionary<string,(string Hash,long Bytes)>(StringComparer.Ordinal)
                {
                    ["BepInEx/plugins/ByzantineIconBearerController/diagnostics/session-20261013T0006342850773Z.log"]=("05e2661c6bc81bf5d29d6bf6b0b561570f8d003ea8fbb30656073585dd96a9b0",3343),
                    ["BepInEx/plugins/ByzantineIconBearerController/diagnostics/session-20261013T0143481241985Z.log"]=("b04f62493072cabada559d7ade5a4bbea2609572d3f4befa3b49aa6e4d88c93a",656037)
                };
                foreach(var row in authorizationRoot.GetProperty("allowedRuntimeLogAdditions").EnumerateArray())
                {
                    string target=row.GetProperty("target").GetString();
                    Require(exactLogs.TryGetValue(target,out var approved)&&row.GetProperty("beforeAbsent").GetBoolean()&&row.GetProperty("encoding").GetString()=="utf-8"&&row.GetProperty("afterSHA256").GetString()==approved.Hash&&row.GetProperty("bytes").GetInt64()==approved.Bytes&&logs.TryAdd(target,approved),"Only two exact reviewed runtime logs permitted");
                }
                Require(logs.Count==2,"Reviewed runtime log count differs");
                var generator=authorizationRoot.GetProperty("runtimeLogGenerator");Require(generator.GetProperty("providerTarget").GetString()=="BepInEx/plugins/ByzantineIconBearerController/ByzantineIconBearerController.dll"&&generator.GetProperty("providerSHA256").GetString()==Releases["ByzantineIconBearerController"].Hash,"Runtime log provider identity differs");
            }
            else Require(authorizationRoot.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/1"&&!authorizationRoot.TryGetProperty("allowedRuntimeLogAdditions",out _),"Historical authorization cannot grant log additions");
            Require(!logs.Keys.Any(oldProtected.ContainsKey)&&protectedFiles.Keys.ToHashSet(StringComparer.Ordinal).SetEquals(oldProtected.Keys.Concat(logs.Keys)),"Current protected path set differs");
            foreach(var log in logs)Require(protectedFiles[log.Key]==log.Value.Hash,"Runtime log protected hash differs");
            ContextRuntimeLogs(root,selected,logs);
            ContextGeneratedEvidence(root,selected,authorizationRoot,generated);
            foreach(var pair in allowed)Require(pair.Key.StartsWith("BepInEx/plugins/LandscapeAnimals/",StringComparison.Ordinal)&&oldProtected[pair.Key]==pair.Value.Before&&protectedFiles[pair.Key]==pair.Value.After,"Reviewed current before/after hash differs: "+pair.Key);
            var changed=oldProtected.Where(p=>protectedFiles[p.Key]!=p.Value).Select(p=>p.Key).ToHashSet(StringComparer.Ordinal);
            foreach(var pair in generated)Require(oldProtected.TryGetValue(pair.Key,out string previous)&&previous==pair.Value.Before&&protectedFiles[pair.Key]==pair.Value.After,"Exact generated before/current hash differs");
            Require(changed.SetEquals(allowed.Where(p=>p.Value.Before!=p.Value.After).Select(p=>p.Key).Concat(generated.Keys)),"Unlisted current protected drift");
            if(generated.Count>0)ContextGeneratedDrift(root,allowed,generated,changed.Count);

            foreach(var pair in frozen)Require(pair.Value==(allowed.TryGetValue(pair.Key,out var delta)?delta.After:oldStack[pair.Key]),"Unlisted current native dependency drift: "+pair.Key);
            var records=selected.GetProperty("records").EnumerateArray().ToArray();
            Require(records.Length==frozen.Count&&ContextEqual(records.ToDictionary(r=>r.GetProperty("source").GetString(),r=>r.GetProperty("sha256").GetString(),StringComparer.Ordinal),frozen),"Incomplete/duplicate current native records");
            foreach(var row in records)Require(row.GetProperty("copy").GetString()=="stack/"+row.GetProperty("source").GetString()&&row.GetProperty("stableDuringCopy").GetBoolean()&&row.GetProperty("copyMatchesSource").GetBoolean()&&row.GetProperty("sourceSha256Before").GetString()==row.GetProperty("sha256").GetString()&&row.GetProperty("sourceSha256After").GetString()==row.GetProperty("sha256").GetString()&&row.GetProperty("sourceStatBefore").GetRawText()==row.GetProperty("sourceStatAfter").GetRawText(),"Unstable native copy record");
        }
        else Require(schema=="troop_dds_baseline/1"&&selectedHash==BaselineIndexHash&&Path.GetFullPath(original)==root,"Unexpected legacy/current context schema");
        foreach(var release in Releases)Require(frozen.Single(p=>Path.GetFileNameWithoutExtension(p.Key)==release.Key).Value==release.Value.Hash,"Original five-provider hard pin differs");
        Require(frozen.TryGetValue("BepInEx/plugins/000shcdese/SHCDESE.dll",out string se)&&se=="b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780","Approved current SE dependency differs");
        Require(ContextEqual(frozen,value.Dependencies),"Exact selected stack dependency binding set differs");
        Require(ContextFiles(arguments[1]).SetEquals(frozen.Keys),"Selected copied executable/native path set differs");
        Require(Path.GetFullPath(arguments[2])==Path.GetFullPath(Within(arguments[1],value.Target)),"Provider input is outside the selected source context");
        foreach(var pair in value.Dependencies){string path=Within(arguments[1],pair.Key);ContextNoReparse(path);Require(Hash(path)==pair.Value,"Pinned dependency differs: "+pair.Key);}
        Require(Hash(index)==selectedHash&&Hash(originalIndex)==BaselineIndexHash,"Selected/original context index churned");
    }

    private static bool ContextHash(string value)=>value!=null&&value.Length==64&&value.All(c=>c is >= '0' and <= '9' or >= 'a' and <= 'f');
    private static void ContextRuntimeLogs(string root,JsonElement index,Dictionary<string,(string Hash,long Bytes)> logs)
    {
        if(logs.Count==0){Require(!index.TryGetProperty("runtimeLogAdditions",out var count)||count.GetInt32()==0,"Unreviewed runtime log evidence");return;}
        string evidence=Within(root,"runtime-log-evidence.json");ContextNoReparse(evidence);
        Require(index.GetProperty("runtimeLogAdditions").GetInt32()==2&&Hash(evidence)==index.GetProperty("runtimeLogEvidenceSHA256").GetString(),"Runtime log evidence count/hash differs");
        using var document=JsonDocument.Parse(File.ReadAllText(evidence));var value=document.RootElement;
        Require(value.GetProperty("schema").GetString()=="troop_dds_runtime_log_evidence/1","Runtime log evidence schema differs");
        var records=value.GetProperty("records").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>r,StringComparer.Ordinal);
        Require(records.Count==2&&records.Keys.ToHashSet(StringComparer.Ordinal).SetEquals(logs.Keys),"Runtime log evidence paths differ");
        foreach(var approved in logs)
        {
            var row=records[approved.Key];string copy=row.GetProperty("copy").GetString();
            Require(copy=="runtime-log-evidence/"+approved.Key&&row.GetProperty("sha256").GetString()==approved.Value.Hash&&row.GetProperty("bytes").GetInt64()==approved.Value.Bytes&&row.GetProperty("sourceStatBefore").GetRawText()==row.GetProperty("sourceStatAfter").GetRawText()&&row.GetProperty("sourceStatBefore").GetProperty("bytes").GetInt64()==approved.Value.Bytes&&row.GetProperty("stableDuringCopy").GetBoolean()&&row.GetProperty("copyMatchesSource").GetBoolean()&&row.GetProperty("strictUTF8").GetBoolean(),"Runtime log copy/source contract differs");
            string path=Within(root,copy);ContextNoReparse(path);var before=new FileInfo(path);
            Require(before.Exists&&(before.Attributes&FileAttributes.Directory)==0&&before.Length==approved.Value.Bytes&&Hash(path)==approved.Value.Hash,"Copied runtime log hash/regular size differs");
            long stamp=before.LastWriteTimeUtc.Ticks;_ = new System.Text.UTF8Encoding(false,true).GetString(File.ReadAllBytes(path));before.Refresh();
            Require(before.Length==approved.Value.Bytes&&before.LastWriteTimeUtc.Ticks==stamp&&Hash(path)==approved.Value.Hash,"Runtime log bytes/stat churned");
        }
        Require(ContextFiles(Path.Combine(root,"runtime-log-evidence")).SetEquals(logs.Keys),"Unlisted copied runtime log evidence");
    }
    private static bool ContextJsonEqual(JsonElement left,JsonElement right)
    {
        if(left.ValueKind!=right.ValueKind)return false;
        if(left.ValueKind==JsonValueKind.Object)
        {var a=left.EnumerateObject().ToDictionary(p=>p.Name,p=>p.Value,StringComparer.Ordinal);var b=right.EnumerateObject().ToDictionary(p=>p.Name,p=>p.Value,StringComparer.Ordinal);return a.Count==b.Count&&a.All(p=>b.TryGetValue(p.Key,out var value)&&ContextJsonEqual(p.Value,value));}
        if(left.ValueKind==JsonValueKind.Array)
        {var a=left.EnumerateArray().ToArray();var b=right.EnumerateArray().ToArray();return a.Length==b.Length&&a.Zip(b).All(p=>ContextJsonEqual(p.First,p.Second));}
        return left.ValueKind==JsonValueKind.String?left.GetString()==right.GetString():left.GetRawText()==right.GetRawText();
    }
    private static string ContextTextHash(string text)=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(new System.Text.UTF8Encoding(false,true).GetBytes(text))).ToLowerInvariant();
    private static byte[] ContextOriginalConfig(JsonElement row)
    {
        Require(row.GetProperty("target").GetString()=="BepInEx/config/LandscapeAnimals.cfg"&&row.GetProperty("beforeSHA256").GetString()=="d5d15dc8944e990d475fba9c140cf45efbe13520795bb24d195f01d18b4dc74f"&&row.GetProperty("afterSHA256").GetString()=="49457b02f08ae0b0784946214beecd8efa5a115c62e132c084c05e08a0bd816c"&&row.GetProperty("bytes").GetInt64()==452&&row.GetProperty("encoding").GetString()=="utf-8"&&row.GetProperty("byteOffset").GetInt32()==70&&row.GetProperty("beforeASCII").GetInt32()==49&&row.GetProperty("afterASCII").GetInt32()==50&&row.GetProperty("allOtherBytesIdentical").GetBoolean(),"Only exact one-byte generated config permitted");
        string original=row.GetProperty("beforeUTF8").GetString();var bytes=new System.Text.UTF8Encoding(false,true).GetBytes(original);
        Require(bytes.Length==452&&bytes[70]==49&&ContextTextHash(original)==row.GetProperty("beforeSHA256").GetString(),"Historical raw config differs");
        var after=(byte[])bytes.Clone();after[70]=50;
        Require(Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(after)).ToLowerInvariant()==row.GetProperty("afterSHA256").GetString(),"Exact generated config transformation differs");return bytes;
    }
    private static Dictionary<string,(string Before,string After,long Bytes)> ContextGeneratedAuthorization(JsonElement value,Dictionary<string,string> oldStack,Dictionary<string,string> selectedStack)
    {
        const string previousHash="87b693754dad54d0353ab1511d7f97af599d63aa22f4dc55bddd22477d328ba8";
        Require(value.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/3"&&value.GetProperty("previousReviewedAuthorizationSHA256").GetString()==previousHash&&ContextTextHash(value.GetProperty("previousReviewedAuthorizationUTF8").GetString())==previousHash,"Exact previous schema2 bytes differ");
        using var previous=JsonDocument.Parse(value.GetProperty("previousReviewedAuthorizationUTF8").GetString());
        Require(previous.RootElement.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/2","Previous authorization schema differs");
        foreach(string name in new[]{"allowedChanges","sourceReceipt","allowedRuntimeLogAdditions","runtimeLogGenerator","originalReviewedAuthorizationSHA256","originalReviewedAuthorizationUTF8"})Require(ContextJsonEqual(value.GetProperty(name),previous.RootElement.GetProperty(name)),"Previous19/two-log authorization field changed: "+name);
        var configs=value.GetProperty("allowedGeneratedConfigChanges").EnumerateArray().ToArray();var logs=value.GetProperty("allowedExistingRuntimeLogReplacements").EnumerateArray().ToArray();
        Require(configs.Length==1&&logs.Length==1,"Only one config/one existing log replacement permitted");_ = ContextOriginalConfig(configs[0]);
        const string animal="BepInEx/plugins/LandscapeAnimals/LandscapeAnimals.dll",animalHash="101069831cea3bfe6ee9fd961746d7e25e25e8930d468a7a6a366ca0fd2c8f08",framework="BepInEx/core/BepInEx.dll",frameworkHash="8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70";
        var generator=value.GetProperty("generatedConfigGenerator");
        Require(generator.GetProperty("providerTarget").GetString()==animal&&generator.GetProperty("providerSHA256").GetString()==animalHash&&generator.GetProperty("version").GetString()=="0.2.2"&&generator.GetProperty("sourceCommit").GetString()=="80cbeeb29248db099bf0731b9b4a7c78922ce7b3"&&ContextJsonEqual(generator.GetProperty("sourceReceipt"),value.GetProperty("sourceReceipt"))&&generator.GetProperty("frameworkTarget").GetString()==framework&&generator.GetProperty("frameworkSHA256").GetString()==frameworkHash&&selectedStack[animal]==animalHash&&oldStack[framework]==frameworkHash&&selectedStack[framework]==frameworkHash,"Generated config provider/framework differs");
        const string naval="BepInEx/plugins/ByzantineNaval/ByzantineNaval.dll",navalHash="a8cde536cf27a16ab5069377c603e3226cf35830236b93abebe61130e12b5673",navalReceipt="a686520bd8460378329318dd027656148df24208ac6248c9e45ebd3f13631e56";
        var log=logs[0];Require(log.GetProperty("target").GetString()=="BepInEx/plugins/ByzantineNaval/ByzantineNaval.log"&&log.GetProperty("beforeSHA256").GetString()=="6bfcb70d4ed83bdb98084e76b2d085f5c79608d64edaa5450a399567f7d3f59b"&&log.GetProperty("afterSHA256").GetString()=="010fcdb1cfa2a5fca07900f5be36743af7f5f39a7d45ecb0751f40cc781e1d37"&&log.GetProperty("bytes").GetInt64()==3920&&log.GetProperty("encoding").GetString()=="utf-8"&&!log.GetProperty("originalBytesRetained").GetBoolean()&&log.GetProperty("beforeEvidence").GetString()=="Original protected-inventory.json SHA256 fingerprint only; no old text or length reconstructed.","Only exact existing Naval log replacement permitted");
        var logGenerator=value.GetProperty("existingRuntimeLogGenerator");Require(logGenerator.GetProperty("providerTarget").GetString()==naval&&logGenerator.GetProperty("providerSHA256").GetString()==navalHash&&logGenerator.GetProperty("version").GetString()=="0.2.8"&&logGenerator.GetProperty("sourceCommit").GetString()=="1af3f118447c7ae340d234c675949f78b2c6d7a9"&&logGenerator.GetProperty("sourceReceiptSHA256").GetString()==navalReceipt&&ContextTextHash(logGenerator.GetProperty("sourceReceiptUTF8").GetString())==navalReceipt&&oldStack[naval]==navalHash&&selectedStack[naval]==navalHash,"Existing log unchanged generator/receipt differs");
        using var receipt=JsonDocument.Parse(logGenerator.GetProperty("sourceReceiptUTF8").GetString());var receiptRows=receipt.RootElement.GetProperty("newFiles").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>r,StringComparer.Ordinal);Require(receipt.RootElement.GetProperty("schema").GetString()=="byzantine_abi_migration_install/1"&&receiptRows.Count==2&&receiptRows[naval].GetProperty("sha256").GetString().ToLowerInvariant()==navalHash&&receiptRows[naval].GetProperty("version").GetString()=="0.2.8"&&receiptRows[naval].GetProperty("sourceCommit").GetString()==logGenerator.GetProperty("sourceCommit").GetString(),"Naval installed source receipt differs");
        return configs.Concat(logs).ToDictionary(r=>r.GetProperty("target").GetString(),r=>(r.GetProperty("beforeSHA256").GetString(),r.GetProperty("afterSHA256").GetString(),r.GetProperty("bytes").GetInt64()),StringComparer.Ordinal);
    }
    private static byte[] ContextEvidenceBytes(string root,string copy,string expected,long bytes)
    {
        string path=Within(root,copy);ContextNoReparse(path);var info=new FileInfo(path);Require(info.Exists&&(info.Attributes&FileAttributes.Directory)==0&&info.Length==bytes&&Hash(path)==expected,"Generated copied file hash/regular size differs");
        long stamp=info.LastWriteTimeUtc.Ticks;var data=File.ReadAllBytes(path);_ = new System.Text.UTF8Encoding(false,true).GetString(data);info.Refresh();Require(data.LongLength==bytes&&info.Length==bytes&&info.LastWriteTimeUtc.Ticks==stamp&&Hash(path)==expected,"Generated evidence bytes/stat churned");return data;
    }
    private static void ContextGeneratedEvidence(string root,JsonElement index,JsonElement authorization,Dictionary<string,(string Before,string After,long Bytes)> generated)
    {
        if(generated.Count==0){Require((!index.TryGetProperty("generatedConfigChanges",out var configCount)||configCount.GetInt32()==0)&&(!index.TryGetProperty("existingRuntimeLogReplacements",out var logCount)||logCount.GetInt32()==0)&&!File.Exists(Path.Combine(root,"generated-protected-evidence.json"))&&!Directory.Exists(Path.Combine(root,"generated-protected-evidence")),"Unreviewed generated evidence");return;}
        Require(index.GetProperty("generatedConfigChanges").GetInt32()==1&&index.GetProperty("existingRuntimeLogReplacements").GetInt32()==1&&index.GetProperty("generatedProtectedCopyBytes").GetInt64()==4824,"Generated evidence count/copy budget differs");
        string evidence=Within(root,"generated-protected-evidence.json");ContextNoReparse(evidence);Require(Hash(evidence)==index.GetProperty("generatedProtectedEvidenceSHA256").GetString(),"Generated evidence pin differs");
        using var document=JsonDocument.Parse(File.ReadAllText(evidence));var value=document.RootElement;Require(value.GetProperty("schema").GetString()=="troop_dds_generated_protected_evidence/1","Generated evidence schema differs");var paths=new HashSet<string>(StringComparer.Ordinal);
        foreach(string name in new[]{"configChanges","runtimeLogReplacements"})
        {
            var rows=value.GetProperty(name).EnumerateArray().ToArray();Require(rows.Length==1,"Generated evidence exact record count differs");var row=rows[0];string target=row.GetProperty("target").GetString();Require(generated.TryGetValue(target,out var approved)&&(name=="configChanges")==target.Equals("BepInEx/config/LandscapeAnimals.cfg",StringComparison.Ordinal),"Generated evidence exact target differs");
            string afterCopy="generated-protected-evidence/after/"+target;Require(row.GetProperty("afterCopy").GetString()==afterCopy&&row.GetProperty("beforeSHA256").GetString()==approved.Before&&row.GetProperty("afterSHA256").GetString()==approved.After&&row.GetProperty("bytes").GetInt64()==approved.Bytes&&ContextJsonEqual(row.GetProperty("sourceStatBefore"),row.GetProperty("sourceStatAfter"))&&row.GetProperty("sourceStatBefore").GetProperty("bytes").GetInt64()==approved.Bytes&&row.GetProperty("stableDuringCopy").GetBoolean()&&row.GetProperty("copyMatchesSource").GetBoolean()&&row.GetProperty("strictUTF8").GetBoolean(),"Generated source/copy record differs");
            var after=ContextEvidenceBytes(root,afterCopy,approved.After,approved.Bytes);paths.Add("after/"+target);
            if(name=="configChanges")
            {
                string beforeCopy="generated-protected-evidence/before/"+target;Require(row.GetProperty("beforeCopy").GetString()==beforeCopy&&row.GetProperty("byteOffset").GetInt32()==70&&row.GetProperty("beforeASCII").GetInt32()==49&&row.GetProperty("afterASCII").GetInt32()==50&&row.GetProperty("historicalRawSource").GetString()=="Exact root-reviewed authorization beforeUTF8; bound to original protected hash","Historical config evidence contract differs");
                var before=ContextEvidenceBytes(root,beforeCopy,approved.Before,approved.Bytes);Require(before.SequenceEqual(ContextOriginalConfig(authorization.GetProperty("allowedGeneratedConfigChanges")[0])),"Historical raw config copy differs");before[70]=50;Require(after.SequenceEqual(before),"Generated config contains another changed byte");paths.Add("before/"+target);
            }
            else Require(!row.GetProperty("originalBytesRetained").GetBoolean(),"Historical Naval raw bytes cannot be fabricated");
        }
        Require(ContextFiles(Path.Combine(root,"generated-protected-evidence")).SetEquals(paths),"Unlisted generated evidence copied path");
    }
    private static void ContextGeneratedDrift(string root,Dictionary<string,(string Before,string After)> allowed,Dictionary<string,(string Before,string After,long Bytes)> generated,int changedCount)
    {
        using var document=JsonDocument.Parse(File.ReadAllText(Within(root,"drift.json")));var drift=document.RootElement;
        Require(drift.GetProperty("allowedInstalledTargets").GetInt32()==19&&drift.GetProperty("actualChangedFiles").GetInt32()==18&&drift.GetProperty("unchangedAuthorizedTargets").GetInt32()==1&&drift.GetProperty("runtimeLogAdditions").GetInt32()==2&&drift.GetProperty("generatedConfigChanges").GetInt32()==1&&drift.GetProperty("existingRuntimeLogReplacements").GetInt32()==1&&drift.GetProperty("actualProtectedChangedFiles").GetInt32()==changedCount&&changedCount==20,"Generated/installed separate drift counts differ");
        var changes=drift.GetProperty("changes").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>(Before:r.GetProperty("beforeSHA256").GetString(),After:r.GetProperty("afterSHA256").GetString()),StringComparer.Ordinal);var expected=allowed.Where(p=>p.Value.Before!=p.Value.After).ToDictionary(p=>p.Key,p=>p.Value,StringComparer.Ordinal);Require(changes.Count==expected.Count&&expected.All(p=>changes.TryGetValue(p.Key,out var value)&&value==p.Value),"Installed drift rows differ");
        foreach(string name in new[]{"generatedConfigFiles","existingRuntimeLogFiles"})
        {var rows=drift.GetProperty(name).EnumerateArray().ToArray();Require(rows.Length==1,"Generated drift row count differs");var row=rows[0];string target=row.GetProperty("target").GetString();Require(generated.TryGetValue(target,out var approved)&&(name=="generatedConfigFiles")==target.Equals("BepInEx/config/LandscapeAnimals.cfg",StringComparison.Ordinal)&&row.GetProperty("beforeSHA256").GetString()==approved.Before&&row.GetProperty("afterSHA256").GetString()==approved.After&&row.GetProperty("bytes").GetInt64()==approved.Bytes,"Generated drift row differs");}
    }
    private static bool ContextEqual(Dictionary<string,string> left,Dictionary<string,string> right)=>left.Count==right.Count&&left.All(p=>right.TryGetValue(p.Key,out string value)&&value==p.Value);
    private static Dictionary<string,string> ContextInventory(string root,string relative,string expected)
    {
        string path=Within(root,relative);ContextNoReparse(path);Require(ContextHash(expected)&&Hash(path)==expected,"Context inventory binding differs: "+relative);
        using var document=JsonDocument.Parse(File.ReadAllText(path));var result=document.RootElement.EnumerateObject().ToDictionary(p=>p.Name,p=>p.Value.GetString(),StringComparer.Ordinal);
        Require(result.Keys.Distinct(StringComparer.OrdinalIgnoreCase).Count()==result.Count,"Case-colliding dependency paths");
        foreach(var pair in result){Within(root,pair.Key);Require(!pair.Key.Contains('\\')&&!pair.Key.Contains(':')&&ContextHash(pair.Value),"Invalid context relative path/hash");}
        return result;
    }
    private static void ContextNoReparse(string path)
    {
        for(string current=Path.GetFullPath(path);current!=null;current=Path.GetDirectoryName(current))
        {
            try{Require((File.GetAttributes(current)&FileAttributes.ReparsePoint)==0,"Reparse/symlink context ancestry refused: "+current);}
            catch(FileNotFoundException){}catch(DirectoryNotFoundException){}
        }
    }
    private static HashSet<string> ContextFiles(string root)
    {
        var result=new HashSet<string>(StringComparer.Ordinal);var pending=new Stack<string>();pending.Push(root);
        while(pending.Count>0)foreach(string path in Directory.GetFileSystemEntries(pending.Pop()))
        {ContextNoReparse(path);if(Directory.Exists(path))pending.Push(path);else Require(result.Add(Path.GetRelativePath(root,path).Replace('\\','/')),"Duplicate captured dependency path");}
        Require(result.Distinct(StringComparer.OrdinalIgnoreCase).Count()==result.Count,"Case-colliding copied dependencies");return result;
    }

    private static void Apply(ModuleDefinition module)
    {
        if(recipe.AddSeReference)
        {
            Require(!module.AssemblyReferences.Any(r=>r.Name=="SHCDESE"), "Heraldry already has unexpected SE reference");
            using var se=ModuleDefinition.ReadModule(Within(arguments[1],"BepInEx/plugins/000shcdese/SHCDESE.dll"),read);
            Require(se.Assembly.Name.Version.ToString()=="2.14.1.0" && Hash(Within(arguments[1],"BepInEx/plugins/000shcdese/SHCDESE.dll"))=="b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780", "Approved Heraldry SE reference differs");
            module.AssemblyReferences.Add(AssemblyNameReference.Parse(se.Assembly.Name.FullName));
        }
        var merge = new HelperMerge(module, compiled); merge.Copy();
        if(recipe.VersionKind=="plugin") RequireSeMinimum(module);
        foreach (var change in recipe.Edits)
        {
            var method = Method(module, change.Method); var instruction = method.Body.Instructions[change.Index];
            Require(method.MetadataToken.ToInt32() == change.Token && instruction.Offset == change.Offset && instruction.OpCode.Name == change.OpCode && Operand(instruction.Operand) == change.Before, "Exact operand contract changed: " + change.Method + " #" + change.Index);
            if (change.Kind == "string")
            {
                Require(instruction.OpCode == OpCodes.Ldstr && instruction.Operand is string, "String edit is not an exact ldstr");
                bool filename=change.Before.Contains(".png",StringComparison.Ordinal)&&change.After==change.Before.Replace(".png",".dds",StringComparison.Ordinal);
                bool diagnostic=(method.DeclaringType.FullName=="ByzantineStartupArt.DeferredArt"&&method.Name=="ReadyNotice"&&change.Before=="|decodes="&&change.After=="|upload_attempts=")||(method.DeclaringType.FullName=="ByzantineStartupArt.DemandLoader"&&method.Name=="Load"&&change.Before=="frames={0} pages={1} png_bytes={2} elapsed_ms={3} resources=deferred"&&change.After=="frames={0} pages={1} dds_bytes={2} elapsed_ms={3} resources=deferred");
                Require(filename||diagnostic,"Only exact DDS extension and approved diagnostic label edits permitted");
                instruction.Operand = change.After;
            }
            else if (change.Kind == "call")
            {
                Require(instruction.OpCode == OpCodes.Call && instruction.Operand is MethodReference, "Call operand edit contract differs");
                var old = (MethodReference)instruction.Operand; var replacement = Method(module, change.After);
                Require(replacement.DeclaringType.Namespace == "ByzantineTroopDds" && replacement.IsStatic && !old.HasThis && replacement.ReturnType.FullName == old.ReturnType.FullName && replacement.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(old.Parameters.Select(p => p.ParameterType.FullName)), "Replacement signature is not stack-equivalent");
                instruction.Operand = replacement;
            }
            else throw new InvalidDataException("Unapproved operand edit kind: " + change.Kind);
        }
        foreach (var body in recipe.Bodies)
        {
            var method = Method(module, body.Method);
            Require(method.MetadataToken.ToInt32() == body.Token && BodyHash(method) == body.BeforeBodySHA256, "Exact original body contract changed: " + body.Method);
            merge.ReplaceBody(method, body.TemplateMethod);
        }
        if(recipe.Provider=="ByzantineBorderRiderActions"){MaterialOwnership(module);CompressedBudget(module);}
        Version(module).ConstructorArguments[VersionIndex] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterVersion);
        if(recipe.VersionKind == "library") InformationalVersion(module).ConstructorArguments[0] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterInformationalVersion);
    }

    private static void Verify(ModuleDefinition original, ModuleDefinition candidate, bool report)
    {
        using var input = ModuleDefinition.ReadModule(arguments[2], read); Apply(input);
        using var stream = new MemoryStream(); input.Write(stream); stream.Position = 0; using var expected = ModuleDefinition.ReadModule(stream, read);
        Require(Metadata.ModuleSig(original, recipe.VersionKind == "library") == Metadata.ModuleSig(candidate, recipe.VersionKind == "library") && Metadata.ModuleSig(expected) == Metadata.ModuleSig(candidate), "Original module/assembly identity or approved file-version metadata changed");
        Require(expected.AssemblyReferences.Select(Metadata.AssemblySig).SequenceEqual(candidate.AssemblyReferences.Select(Metadata.AssemblySig)), "Managed reference inventory differs from original plus explicitly approved Heraldry SE reference");
        Require(expected.ModuleReferences.Select(r => r.Name).SequenceEqual(candidate.ModuleReferences.Select(r => r.Name)), "Native import inventory changed");
        Require(original.Resources.Select(Metadata.ResourceSig).SequenceEqual(candidate.Resources.Select(Metadata.ResourceSig)), "Original resources changed");
        Require(original.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier).SequenceEqual(candidate.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier)), "Exported type inventory changed");
        var et = Types(expected.Types).ToArray(); var ct = Types(candidate.Types).ToArray();
        Require(et.Select(t => t.FullName).SequenceEqual(ct.Select(t => t.FullName)), "Type inventory/order changed");
        var originals = Types(original.Types).ToDictionary(t => t.FullName); int preserved=0,changed=0,injected=0;
        foreach (var x in et)
        {
            var y = ct.Single(t => t.FullName == x.FullName);
            Require(Metadata.TypeSig(x) == Metadata.TypeSig(y), "Type/layout/API metadata changed: " + x.FullName);
            Require(x.Methods.Select(m => m.FullName).SequenceEqual(y.Methods.Select(m => m.FullName)), "Method inventory changed");
            foreach (var m in x.Methods)
            {
                var a = y.Methods.Single(q => q.FullName == m.FullName);
                Require(Metadata.MethodSig(m) == Metadata.MethodSig(a) && Metadata.Body(m) == Metadata.Body(a), "Unexpected method metadata/IL: " + m.FullName);
                if (originals.TryGetValue(x.FullName, out var prior))
                {
                    var old=prior.Methods.Single(q => q.FullName == m.FullName); Require(old.MetadataToken==a.MetadataToken && old.Parameters.Select(p=>p.MetadataToken).SequenceEqual(a.Parameters.Select(p=>p.MetadataToken)) && old.MethodReturnType.MetadataToken==a.MethodReturnType.MetadataToken, "Original method/parameter token changed");
                    if (Metadata.Body(old)==Metadata.Body(a)) preserved++; else changed++;
                }
                else injected++;
            }
            if(originals.TryGetValue(x.FullName,out var oldType)) Require(oldType.MetadataToken==y.MetadataToken && oldType.Fields.Select(f=>f.MetadataToken).SequenceEqual(y.Fields.Select(f=>f.MetadataToken)) && oldType.Properties.Select(p=>p.MetadataToken).SequenceEqual(y.Properties.Select(p=>p.MetadataToken)) && oldType.Events.Select(e=>e.MetadataToken).SequenceEqual(y.Events.Select(e=>e.MetadataToken)) && Metadata.TypeSig(oldType,true)==Metadata.TypeSig(y,true), "Original type/field/property/event token/layout/API changed");
        }
        Require(changed==recipe.Edits.Select(e=>e.Method).Concat(recipe.Bodies.Select(e=>e.Method)).Distinct().Count(), "Changed original method scope differs");
        Require(!candidate.AssemblyReferences.Any(r=>r.Name==compiled.Assembly.Name.Name), "Helper assembly dependency escaped injection");
        if(report)
        {
            Write(arguments[6],new {schema="troop_dds_transform_scope/1",result="PASS",recipe.Provider, beforeSHA256=Hash(arguments[2]),afterSHA256=Hash(arguments[3]),helperSHA256=Hash(arguments[4]),recipeSHA256=Hash(arguments[5]),recipe.AssetContractSHA256,recipe.BeforeVersion,recipe.AfterVersion,recipe.VersionKind,assetConversionComplete,changedOriginalMethods=changed,preservedMethods=preserved,injectedMethods=injected,allowedOperandEdits=recipe.Edits,allowedBodyTemplates=recipe.Bodies,approvedBorderIlChanges=recipe.Provider=="ByzantineBorderRiderActions"?new {cachePayloadExpression="PayloadBytes(colour)+PayloadBytes(mask)",originalBudgetInstructionIndices="105..114",materialOwnershipBeforeSetters=true,originalMaterialStoreIndex=128,originalRegistrationInstructionIndices="150..153",trimLruInUseBodyPreserved=true}:null,allowedMetadataChanges=new {pluginSeMinimumVersion=recipe.VersionKind=="plugin"?"2.14.1":null,heraldrySeReferenceAdded=recipe.AddSeReference,fileVersion=recipe.VersionKind=="library"?recipe.AfterVersion:null,informationalVersion=recipe.VersionKind=="library"?recipe.AfterInformationalVersion:null},allowedNativeAdditions=candidate.ModuleReferences.Where(r=>!original.ModuleReferences.Any(x=>x.Name==r.Name)).Select(r=>r.Name),originalDefinitionTokensLayoutsApiResourcesPreserved=true,managedReferencesPreservedExceptExplicitHeraldrySe=true,originalStaticInitializersAndGameNativeHooksPreserved=true,exactInjectedAndReusedSourceVerified=true,liveAcceptance="PENDING"});
            Console.WriteLine($"PASS {recipe.Provider}: {changed} approved original methods; {preserved} preserved methods; exact injected/reused helper source and original metadata/tokens/resources/native hooks protected");
        }
    }

    private static void CompressedBudget(ModuleDefinition module)
    {
        // Replace only the value expression feeding Loaded.Bytes. Preserve the surrounding
        // add/store, exception flow, material construction, cache insertion and Trim method.
        var method=Method(module,"ByzantineBorderRiderActions.ArtBank/Loaded ByzantineBorderRiderActions.ArtBank::Get(System.String)");
        var body=method.Body;var expression=body.Instructions.Skip(105).Take(10).ToArray();
        string[] contract={"ldloc.s:V6","callvirt:System.Int32 UnityEngine.Texture::get_width()","conv.i8:","ldloc.s:V6","callvirt:System.Int32 UnityEngine.Texture::get_height()","conv.i8:","mul:","ldc.i4.8:","conv.i8:","mul:"};
        Require(method.MetadataToken.ToInt32()==100663307 && expression.Select(i=>i.OpCode.Name+":"+Operand(i.Operand)).SequenceEqual(contract),"Exact Border RGBA budget expression changed");
        Require(!body.Instructions.Any(i=>i.Operand is Instruction p&&expression.Contains(p)||i.Operand is Instruction[] a&&a.Any(expression.Contains)) && !body.ExceptionHandlers.Any(e=>expression.Contains(e.TryStart)||expression.Contains(e.TryEnd)||expression.Contains(e.HandlerStart)||expression.Contains(e.HandlerEnd)||expression.Contains(e.FilterStart)),"Budget expression has unexpected control flow");
        var payload=Method(module,"System.Int64 ByzantineTroopDds.DdsTexture::PayloadBytes(UnityEngine.Texture2D)");
        Instruction[] replacement={Instruction.Create(OpCodes.Ldloc_S,body.Variables[6]),Instruction.Create(OpCodes.Call,payload),Instruction.Create(OpCodes.Ldloc_S,body.Variables[7]),Instruction.Create(OpCodes.Call,payload),Instruction.Create(OpCodes.Add)};
        var il=body.GetILProcessor();foreach(var i in replacement)il.InsertBefore(expression[0],i);foreach(var i in expression)il.Remove(i);
    }

    private static void MaterialOwnership(ModuleDefinition module)
    {
        var m=Method(module,"ByzantineBorderRiderActions.ArtBank/Loaded ByzantineBorderRiderActions.ArtBank::Get(System.String)");var b=m.Body;
        var initializer=b.Instructions.Skip(123).Take(6).ToArray();var registration=b.Instructions.Skip(150).Take(4).ToArray();
        string[] initial={"ldloc.2:","newobj:System.Void UnityEngine.Material::.ctor(UnityEngine.Shader)","dup:","ldc.i4.s:61","callvirt:System.Void UnityEngine.Object::set_hideFlags(UnityEngine.HideFlags)","stloc.s:V10"};
        string[] register={"ldloc.0:","ldfld:System.Collections.Generic.List`1<UnityEngine.Object> ByzantineBorderRiderActions.ArtBank/Loaded::Objects","ldloc.s:V10","callvirt:System.Void System.Collections.Generic.List`1<UnityEngine.Object>::Add(!0)"};
        Require(initializer.Select(i=>i.OpCode.Name+":"+Operand(i.Operand)).SequenceEqual(initial)&&registration.Select(i=>i.OpCode.Name+":"+Operand(i.Operand)).SequenceEqual(register),"Exact original Border material ownership contract changed");
        var moving=registration.Append(initializer[5]).ToArray();Require(!b.Instructions.Any(i=>i.Operand is Instruction p&&moving.Contains(p)||i.Operand is Instruction[] a&&a.Any(moving.Contains))&&!b.ExceptionHandlers.Any(e=>moving.Contains(e.TryStart)||moving.Contains(e.TryEnd)||moving.Contains(e.HandlerStart)||moving.Contains(e.HandlerEnd)||moving.Contains(e.FilterStart)),"Moved ownership instructions have unexpected control flow");
        var il=b.GetILProcessor();il.Remove(initializer[5]);il.InsertBefore(initializer[2],initializer[5]);
        foreach(var instruction in registration){il.Remove(instruction);il.InsertBefore(initializer[2],instruction);}
        initializer[2].OpCode=OpCodes.Ldloc_S;initializer[2].Operand=b.Variables[10];
    }

    private static void RequireSeMinimum(ModuleDefinition module)
    {
        var owner=Types(module.Types).Single(t=>t.CustomAttributes.Any(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin"));
        var prior=owner.CustomAttributes.Single(a=>a.AttributeType.FullName=="BepInEx.BepInDependency"&&(string)a.ConstructorArguments[0].Value=="000shcdese");
        Require(prior.Constructor.FullName=="System.Void BepInEx.BepInDependency::.ctor(System.String,BepInEx.BepInDependency/DependencyFlags)" && prior.ConstructorArguments.Count==2 && (int)prior.ConstructorArguments[1].Value==1 && !prior.HasFields && !prior.HasProperties,"Exact prior SE hard dependency attribute differs");
        var ctor=new MethodReference(".ctor",module.TypeSystem.Void,prior.AttributeType){HasThis=true};ctor.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));ctor.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));
        Require(ctor.Resolve()!=null,"Captured BepInEx lacks supported minimum-version constructor");
        var replacement=new CustomAttribute(ctor);replacement.ConstructorArguments.Add(new CustomAttributeArgument(module.TypeSystem.String,"000shcdese"));replacement.ConstructorArguments.Add(new CustomAttributeArgument(module.TypeSystem.String,"2.14.1"));
        owner.CustomAttributes[owner.CustomAttributes.IndexOf(prior)]=replacement;
    }

    private static void NegativeControls(ModuleDefinition baseline)
    {
        Reject(baseline,"silent-baseline");
        foreach(string fault in new[]{"approved-operand","unrelated-method","static-initializer","original-layout","version","injected-body","reference","resource","native-import","source-body"})
        {
            using var candidate=ModuleDefinition.ReadModule(arguments[3],read);
            if(fault=="approved-operand") { var m=Method(candidate,recipe.Edits.Length>0?recipe.Edits[0].Method:recipe.Bodies[0].Method);m.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop)); }
            if(fault=="unrelated-method") Types(candidate.Types).SelectMany(t=>t.Methods).First(m=>m.HasBody&&!recipe.Edits.Any(e=>e.Method==m.FullName)&&!recipe.Bodies.Any(e=>e.Method==m.FullName)&&m.DeclaringType.Namespace!="ByzantineTroopDds").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
            if(fault=="static-initializer") Types(candidate.Types).SelectMany(t=>t.Methods).First(m=>m.HasBody&&m.Name==".cctor").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
            if(fault=="original-layout") Types(candidate.Types).SelectMany(t=>t.Fields).First(f=>!f.IsLiteral).Attributes^=FieldAttributes.InitOnly;
            if(fault=="version") Version(candidate).ConstructorArguments[VersionIndex]=new CustomAttributeArgument(candidate.TypeSystem.String,"99.0.0");
            if(fault=="injected-body") Types(candidate.Types).Where(t=>t.Namespace=="ByzantineTroopDds").SelectMany(t=>t.Methods).First(m=>m.HasBody).Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
            if(fault=="reference") candidate.AssemblyReferences[0].Version=new Version(99,0);
            if(fault=="resource") candidate.Resources.Add(new EmbeddedResource("Unexpected.fixture",ManifestResourceAttributes.Private,new byte[]{1}));
            if(fault=="native-import") candidate.ModuleReferences.Add(new ModuleReference("UnexpectedNative.dll"));
            if(fault=="source-body")
            {
                var m=Types(compiled.Types).Where(t=>t.Namespace=="ByzantineTroopDds").SelectMany(t=>t.Methods).First(m=>m.HasBody);var nop=Instruction.Create(OpCodes.Nop);m.Body.Instructions.Insert(0,nop);
                try{Reject(candidate,fault);}finally{m.Body.Instructions.Remove(nop);}continue;
            }
            Reject(candidate,fault);
        }
        string prior=recipe.AssetContractSHA256;recipe.AssetContractSHA256=new string('0',64);bool refused=false;try{ValidateAssetContract(recipe);}catch{refused=true;}finally{recipe.AssetContractSHA256=prior;}Require(refused,"Accepted altered asset contract");Console.WriteLine("PASS rejects asset-contract");
        var dependency=recipe.Dependencies.Keys.First();string originalDependency=recipe.Dependencies[dependency];recipe.Dependencies[dependency]=new string('0',64);refused=false;try{ValidateDependencies(recipe);}catch{refused=true;}finally{recipe.Dependencies[dependency]=originalDependency;}Require(refused,"Accepted unexpected pinned dependency");Console.WriteLine("PASS rejects pinned-dependency");
        var contextMutations=new(string Name,Func<string> Get,Action<string> Set,string Bad)[]{
            ("original-context-pin",()=>recipe.OriginalArtBaselineIndexSHA256,v=>recipe.OriginalArtBaselineIndexSHA256=v,new string('0',64)),
            ("installation-context-pin",()=>recipe.InstallationStackBaselineIndexSHA256,v=>recipe.InstallationStackBaselineIndexSHA256=v,new string('0',64)),
            ("installation-context-schema",()=>recipe.InstallationStackBaselineSchema,v=>recipe.InstallationStackBaselineSchema=v,"unexpected/1"),
            ("installation-context-root",()=>recipe.InstallationStackBaselinePath,v=>recipe.InstallationStackBaselinePath=v,Path.GetTempPath())};
        foreach(var mutation in contextMutations){string saved=mutation.Get();refused=false;try{mutation.Set(mutation.Bad);ValidateDependencies(recipe);}catch{refused=true;}finally{mutation.Set(saved);}Require(refused,"Accepted "+mutation.Name);Console.WriteLine("PASS rejects "+mutation.Name);}
        var missing=recipe.Dependencies.Keys.First();string savedDependency=recipe.Dependencies[missing];recipe.Dependencies.Remove(missing);refused=false;try{ValidateDependencies(recipe);}catch{refused=true;}finally{recipe.Dependencies.Add(missing,savedDependency);}Require(refused,"Accepted missing dependency path");Console.WriteLine("PASS rejects dependency-path-set");
        string schema=recipe.AssetContractSchema;recipe.AssetContractSchema="unexpected/1";refused=false;try{ValidateAssetContract(recipe);}catch{refused=true;}finally{recipe.AssetContractSchema=schema;}Require(refused,"Accepted asset schema mutation");Console.WriteLine("PASS rejects asset-schema");
        if(recipe.Provider=="ByzantineBorderRiderActions")
        {
            using var candidate=ModuleDefinition.ReadModule(arguments[3],read);var m=Method(candidate,"ByzantineBorderRiderActions.ArtBank/Loaded ByzantineBorderRiderActions.ArtBank::Get(System.String)");
            var bytes=m.Body.Instructions.First(i=>i.Operand is MethodReference r&&r.FullName=="System.Int64 ByzantineTroopDds.DdsTexture::PayloadBytes(UnityEngine.Texture2D)");
            bytes.OpCode=OpCodes.Pop;bytes.Operand=null;m.Body.Instructions.Insert(m.Body.Instructions.IndexOf(bytes)+1,Instruction.Create(OpCodes.Ldc_I8,134217728L));
            Reject(candidate,"incorrect-RGBA-cache-accounting");
            using var unowned=ModuleDefinition.ReadModule(arguments[3],read);var get=Method(unowned,m.FullName);var constructor=get.Body.Instructions.First(i=>i.Operand is MethodReference r&&r.FullName=="System.Void UnityEngine.Material::.ctor(UnityEngine.Shader)");var registration=get.Body.Instructions.Skip(get.Body.Instructions.IndexOf(constructor)).First(i=>i.Operand is MethodReference r&&r.FullName=="System.Void System.Collections.Generic.List`1<UnityEngine.Object>::Add(!0)");registration.OpCode=OpCodes.Nop;registration.Operand=null;Reject(unowned,"material-ownership-registration");
        }
    }
    private static void Reject(ModuleDefinition module,string fault){bool refused=false;try{using var before=ModuleDefinition.ReadModule(arguments[2],read);Verify(before,module,false);}catch{refused=true;}Require(refused,"Accepted mutation: "+fault);Console.WriteLine("PASS rejects "+fault);}
    private static void Audit(ModuleDefinition module,string path,string output)
    {
        var plugin = Types(module.Types).SelectMany(t=>t.CustomAttributes).SingleOrDefault(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
        Write(output,new {schema="troop_dds_il_audit/1",provider=module.Assembly.Name.Name,sha256=Hash(path),pluginVersion=plugin == null ? null : (string)plugin.ConstructorArguments[2].Value,dependencies=Types(module.Types).SelectMany(t=>t.CustomAttributes).Where(a=>a.AttributeType.FullName=="BepInEx.BepInDependency").Select(a=>new {constructor=a.Constructor.FullName,arguments=a.ConstructorArguments.Select(v=>new {type=v.Type.FullName,value=v.Value})}),assemblyVersion=module.Assembly.Name.Version.ToString(),assemblyVersionAttributes=module.Assembly.CustomAttributes.Where(a=>a.AttributeType.FullName.Contains("Version",StringComparison.Ordinal)).Select(a=>new {type=a.AttributeType.FullName,arguments=a.ConstructorArguments.Select(v=>v.Value)}),assemblyReferences=module.AssemblyReferences.Select(Metadata.AssemblySig),methods=Types(module.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&Methods.Contains(m.DeclaringType.FullName+"::"+m.Name)).Select(m=>new {method=m.FullName,token=m.MetadataToken.ToInt32(),bodySHA256=BodyHash(m),instructions=m.Body.Instructions.Select((i,index)=>new {index,offset=i.Offset,opCode=i.OpCode.Name,operand=Operand(i.Operand)}),body=Metadata.Body(m)})});
        Console.WriteLine("AUDIT only: no assembly execution or changes");
    }
    internal static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> types){foreach(var t in types){yield return t;foreach(var n in Types(t.NestedTypes))yield return n;}}
    internal static void Require(bool value,string reason){if(!value)throw new InvalidDataException(reason);}
    internal static MethodDefinition Method(ModuleDefinition module,string full)=>Types(module.Types).SelectMany(t=>t.Methods).Single(m=>m.FullName==full);
    private static int VersionIndex => recipe.VersionKind == "library" ? 0 : 2;
    private static CustomAttribute Version(ModuleDefinition module)=>recipe.VersionKind == "library" ? module.Assembly.CustomAttributes.Single(a=>a.AttributeType.FullName=="System.Reflection.AssemblyFileVersionAttribute") : Types(module.Types).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
    private static CustomAttribute InformationalVersion(ModuleDefinition module)=>module.Assembly.CustomAttributes.Single(a=>a.AttributeType.FullName=="System.Reflection.AssemblyInformationalVersionAttribute");
    internal static string Hash(string path){using var stream=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();}
    private static string BodyHash(MethodDefinition method)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Metadata.Body(method)))).ToLowerInvariant();
    private static string Operand(object value)=>value switch{null=>"",MemberReference m=>m.FullName,Instruction i=>"IL_"+i.Offset.ToString("x4"),VariableDefinition v=>"V"+v.Index,ParameterDefinition p=>"P"+p.Index,_=>Convert.ToString(value,System.Globalization.CultureInfo.InvariantCulture)};
    private static string Within(string root,string relative){Require(!Path.IsPathRooted(relative),"Rooted input path forbidden");string full=Path.GetFullPath(Path.Combine(root,relative));Require(full.StartsWith(Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Input path escapes declared root");return full;}
    private static void OutsideStack(string stack,string output)=>Require(!Path.GetFullPath(output).StartsWith(Path.GetFullPath(stack).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Output must remain outside frozen executable stack");
    private static void Write(string path,object value){Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));File.WriteAllText(path,JsonSerializer.Serialize(value,Json)+"\n");}
    private sealed class Recipe
    {
        public string OriginalArtBaselinePath{get;set;}="";public string OriginalArtBaselineIndexSHA256{get;set;}="";public string InstallationStackBaselinePath{get;set;}="";public string InstallationStackBaselineIndexSHA256{get;set;}="";public string InstallationStackBaselineSchema{get;set;}="";
        public string Schema{get;set;}="";public bool AddSeReference{get;set;} public string VersionKind{get;set;}="plugin";public string BeforeInformationalVersion{get;set;}="";public string AfterInformationalVersion{get;set;}="";public string Provider{get;set;}="";public string BeforeSHA256{get;set;}="";public string BeforeVersion{get;set;}="";public string AfterVersion{get;set;}="";public string Target{get;set;}="";public string HelperSHA256{get;set;}="";public string HelperAssemblyName{get;set;}="";public Dictionary<string,string> Dependencies{get;set;}=new();public string AssetContractPath{get;set;}="";public string AssetContractSHA256{get;set;}="";public string AssetContractSchema{get;set;}="";public Edit[] Edits{get;set;}=Array.Empty<Edit>();public BodyChange[] Bodies{get;set;}=Array.Empty<BodyChange>();
    }
    private sealed record Edit(string Method,int Token,int Index,int Offset,string OpCode,string Before,string Kind,string After);
    private sealed record BodyChange(string Method,int Token,string BeforeBodySHA256,string TemplateMethod);
}

