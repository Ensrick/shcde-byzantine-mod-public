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
        ["ByzantinePreview"]=("4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73","0.1.12","0.1.14"),
        ["ByzantineUnits"]=("178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec","0.1.71","0.1.72"),
        ["ByzantineBorderRiderActions"]=("ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559","0.1.1","0.1.3"),
        ["ByzantineIconBearerController"]=("e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2","0.1.8","0.1.10"),
        ["ByzantineTeamHeraldry"]=("cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f","0.1.0.0","0.1.3.0")};
    private static readonly HashSet<string> Methods = new(StringComparer.Ordinal) {
        "ByzantinePreview.HopliteAppearanceArt::Preflight", "ByzantinePreview.HopliteAppearanceArt::Size",
        "ByzantinePreview.PreviewArtLoader::PreflightCompletePrivateAtlas", "ByzantinePreview.PreviewArtLoader::LoadTexture", "ByzantinePreview.PreviewArtLoader::PngSize",
        "ByzantineStartupArt.DemandLoader::Load", "ByzantineStartupArt.DemandLoader::ReadPage", "ByzantineStartupArt.DeferredArt::LoadTexture", "ByzantineStartupArt.DeferredArt::ReadyNotice",
        "ByzantineUnits.AtlasManifest::Parse", "ByzantineUnits.AtlasManifest::ReadVerified", "ByzantineUnits.AtlasManifest::PngSize", "ByzantineUnits.UnitArtLoader::LoadTexture",
        "ByzantineBorderRiderActions.ArtBank::.ctor", "ByzantineBorderRiderActions.ArtBank::Get", "ByzantineBorderRiderActions.ArtBank::Texture", "ByzantineBorderRiderActions.AssetContract::Size",
        "ByzantineIconBearer.AttackArt::.ctor", "ByzantineIconBearer.AttackArt::Texture", "ByzantineIconBearer.AttackArt::Size",
        "ByzantineTeamHeraldry.SpriteArtwork::White", "ByzantineTeamHeraldry.SpriteArtwork::Load", "ByzantineTeamHeraldry.SpriteArtwork::LoadRegistry",
        "ByzantineTeamHeraldry.StandingPreview::Texture", "ByzantineTeamHeraldry.StandingPreview::Ready", "ByzantineTeamHeraldry.StandingPreview::Load", "ByzantineTeamHeraldry.StandingPreview::Hash"
    };
    // Explicit exceptions approved by ART_EVIDENCE_INTEGRATION_PLAN.md. No
    // gameplay callbacks, native forwarding methods or static initializers.
    private static readonly HashSet<string> ArtMethods = new(StringComparer.Ordinal) {
        "ByzantineStartupArt.DeferredArt::EnsureFrame", "ByzantineStartupArt.DeferredArt::MakeSprite", "ByzantineStartupArt.DeferredArt::FailureNotice",
        "ByzantineBorderRiderActions.ArtBank::Make", "ByzantineBorderRiderActions.AssetContract::VerifyHashes",
        "ByzantineIconBearer.AttackArt::Verified", "ByzantineTeamHeraldry.SpriteArtwork::Hash", "ByzantineTeamHeraldry.SpriteArtwork::CaptureFile",
        "ByzantineTeamHeraldry.SpriteArtwork::CaptureBytes", "ByzantineTeamHeraldry.SpriteArtwork::Resolve", "ByzantineTeamHeraldry.StandingPreview::Normal", "ByzantineTeamHeraldry.StandingPreview::Apply"
    };
    private static readonly Dictionary<string,string> OwnerAwake = new(StringComparer.Ordinal) {
        ["ByzantinePreview"]="System.Void ByzantinePreview.PreviewPlugin::Awake()", ["ByzantineUnits"]="System.Void ByzantineUnits.UnitsPlugin::Awake()",
        ["ByzantineBorderRiderActions"]="System.Void ByzantineBorderRiderActions.Plugin::Awake()", ["ByzantineIconBearerController"]="System.Void ByzantineIconBearer.Plugin::Awake()"
    };
    private static ReaderParameters read;
    private static ModuleDefinition compiled;
    private static Recipe recipe;
    private static string[] arguments;
    private static bool assetConversionComplete;
    private static bool currentPreservationContext;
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
            Require(module.Assembly.Name.Version.ToString() == "0.1.0.0" && recipe.BeforeVersion == "0.1.0.0" && recipe.AfterVersion == "0.1.3.0", "Heraldry assembly identity/file version scope differs");
            Require((string)InformationalVersion(module).ConstructorArguments[0].Value == recipe.BeforeInformationalVersion && recipe.AfterInformationalVersion == "0.1.3+troop-dds-20261012", "Heraldry informational version scope differs");
        }
        Require(recipe.Edits.Length + recipe.Bodies.Length > 0, "No DDS migration operations declared");
        Require(recipe.Edits.Select(x => (x.Method, x.Index)).Distinct().Count() == recipe.Edits.Length, "Duplicate operand edit");
        Require(recipe.Bodies.Select(x => x.Method).Distinct().Count() == recipe.Bodies.Length && !recipe.Bodies.Any(b => recipe.Edits.Any(e => e.Method == b.Method)), "Duplicate/overlapping body operation");
        foreach (var operation in recipe.Edits.Select(e => e.Method).Concat(recipe.Bodies.Select(e => e.Method))) CheckAllowed(Method(module, operation));
        Require(recipe.AddSeReference == (recipe.Provider == "ByzantineTeamHeraldry"), "Only Heraldry may add the expressly approved SE reference");
        if(recipe.Provider=="ByzantineTeamHeraldry")
        {
            var factories=recipe.Edits.Where(e=>e.After=="System.Security.Cryptography.SHA256 ByzantineStartupHash.FastHash::Create()").ToArray();
            Require(factories.Length==2&&factories.Select(e=>e.Method).Distinct(StringComparer.Ordinal).Count()==2&&factories.All(e=>IsHeraldryHashFactoryEdit(e,Method(module,e.Method))),"Exact two Heraldry fingerprint factory edits required");
            Require(!recipe.Bodies.Any(b=>b.Method is "System.String ByzantineTeamHeraldry.SpriteArtwork::Hash(System.Byte[])" or "System.String ByzantineTeamHeraldry.StandingPreview::Hash(System.Byte[])"),"Fingerprint bodies cannot be replaced");
        }
        ValidateArtDeclaration(module);
    }

    private static ArtDiagnostic[] DiagnosticPlans(ModuleDefinition module)
    {
        var result=new List<ArtDiagnostic>();
        void Add(string key,string kind,int first,int last,string stage,string asset="method",string bytes="none")
        {
            var m=Types(module.Types).SelectMany(t=>t.Methods).SingleOrDefault(m=>m.DeclaringType.FullName+"::"+m.Name==key);
            if(m!=null)result.Add(new ArtDiagnostic(m.FullName,m.MetadataToken.ToInt32(),BodyHash(m),kind,first,last,stage,asset,bytes));
        }
        Add("ByzantineStartupArt.DeferredArt::EnsureFrame","region",59,80,"realization","frame-name");
        Add("ByzantineStartupArt.DeferredArt::EnsureFrame","region",91,265,"realization","frame-name");
        Add("ByzantineStartupArt.DeferredArt::EnsureFrame","call",146,146,"material-create","frame-name");
        Add("ByzantineStartupArt.DeferredArt::EnsureFrame","call",185,185,"keep","frame-name");
        Add("ByzantineStartupArt.DeferredArt::MakeSprite","call",25,25,"sprite-create","frame-name");
        Add("ByzantineStartupArt.DeferredArt::MakeSprite","call",49,49,"keep","frame-name");
        if(module.Assembly.Name.Name=="ByzantinePreview")Add("ByzantineStartupArt.DemandLoader::Load","metadata",0,338,"metadata","argument-0");
        if(module.Assembly.Name.Name=="ByzantineUnits")Add("ByzantineStartupArt.DemandLoader::Load","metadata",0,462,"metadata","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","region",12,226,"bank-realization","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","call",124,124,"material-create","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","call",82,82,"keep","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","call",97,97,"keep","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","call",153,153,"keep","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Get","call",206,206,"keep","argument-0");
        Add("ByzantineBorderRiderActions.ArtBank::Make","call",37,37,"sprite-create");
        Add("ByzantineBorderRiderActions.AssetContract::VerifyHashes","call",64,64,"hash","argument-0","stream-argument");
        Add("ByzantineIconBearer.AttackArt::.ctor","region",5,437,"bank-realization","argument-0");
        Add("ByzantineIconBearer.AttackArt::.ctor","call",126,126,"material-create","argument-0");
        Add("ByzantineIconBearer.AttackArt::.ctor","call",127,127,"keep","argument-0");
        Add("ByzantineIconBearer.AttackArt::.ctor","call",383,383,"sprite-create","argument-0");
        Add("ByzantineIconBearer.AttackArt::.ctor","call",384,384,"keep","argument-0");
        Add("ByzantineIconBearer.AttackArt::Verified","call",14,14,"read","argument-1","array-result");
        Add("ByzantineIconBearer.AttackArt::Verified","call",20,20,"hash","argument-1","array-argument");
        Add("ByzantineTeamHeraldry.SpriteArtwork::Hash","call",4,4,"hash","method","array-argument");
        Add("ByzantineTeamHeraldry.SpriteArtwork::CaptureFile","call",5,5,"read","argument-1","array-result");
        Add("ByzantineTeamHeraldry.SpriteArtwork::CaptureFile","call",6,6,"capture","argument-1");
        // CaptureBytes may legitimately have no registered companion pair; its
        // returned texture still completes registration/capture, never realization.
        Add("ByzantineTeamHeraldry.SpriteArtwork::CaptureBytes","region",7,35,"capture");
        Add("ByzantineTeamHeraldry.SpriteArtwork::Resolve","region",43,96,"companion-sprite");
        Add("ByzantineTeamHeraldry.SpriteArtwork::Resolve","call",70,70,"sprite-create");
        Add("ByzantineTeamHeraldry.StandingPreview::Ready","region",6,108,"texture-pair");
        Add("ByzantineTeamHeraldry.StandingPreview::Ready","call",100,100,"read","method","array-result");
        Add("ByzantineTeamHeraldry.StandingPreview::Ready","call",101,101,"capture");
        Add("ByzantineTeamHeraldry.StandingPreview::Apply","region",127,250,"standing-realization");
        Add("ByzantineTeamHeraldry.StandingPreview::Apply","call",153,153,"sprite-create");
        Add("ByzantineTeamHeraldry.StandingPreview::Apply","region",210,238,"standing-material");
        Add("ByzantineTeamHeraldry.StandingPreview::Apply","call",211,211,"material-create");
        return result.ToArray();
    }
    // Complete fixed original provider/module/method/token/body/index/kind/asset/byte
    // tuples approved by TIME_CONTEXT_ALLOCATION_286ef. Stage text alone never binds.
    private const string OriginalContextAllocationSHA256="82923dcddf794fb477099913815e992d3253ee22aaf4bebf1719b86681f2b1b9";
    private static readonly OriginalArtContext[] OriginalContexts={
        new("ByzantineBorderRiderActions","ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559",new("ByzantineBorderRiderActions.ArtBank/Loaded ByzantineBorderRiderActions.ArtBank::Get(System.String)",100663307,"8c665078cddc0787a68c8cf56b61be250249fdf9cc9ad198f995e727107044d8","region",12,226,"bank-realization","argument-0","none")),
        new("ByzantineBorderRiderActions","ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559",new("ByzantineBorderRiderActions.ArtBank/Loaded ByzantineBorderRiderActions.ArtBank::Get(System.String)",100663307,"8c665078cddc0787a68c8cf56b61be250249fdf9cc9ad198f995e727107044d8","call",124,124,"material-create","argument-0","none")),
        new("ByzantineBorderRiderActions","ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559",new("UnityEngine.Sprite ByzantineBorderRiderActions.ArtBank::Make(UnityEngine.Texture2D,ByzantineBorderRiderActions.Row,UnityEngine.Vector2)",100663309,"03265b2216118a328aa8fd53867a1fb253d1e934276f0a24b42069d9bf2d3c3b","call",37,37,"sprite-create","method","none")),
        new("ByzantineIconBearerController","e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2",new("System.Void ByzantineIconBearer.AttackArt::.ctor(System.String,System.String,System.Int32)",100663314,"9db0254c0ac2e028be31822a3bbb581baf8f4c7ace58df0c4121372fe5f7e17e","region",5,437,"bank-realization","argument-0","none")),
        new("ByzantineIconBearerController","e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2",new("System.Void ByzantineIconBearer.AttackArt::.ctor(System.String,System.String,System.Int32)",100663314,"9db0254c0ac2e028be31822a3bbb581baf8f4c7ace58df0c4121372fe5f7e17e","call",126,126,"material-create","argument-0","none")),
        new("ByzantineIconBearerController","e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2",new("System.Void ByzantineIconBearer.AttackArt::.ctor(System.String,System.String,System.Int32)",100663314,"9db0254c0ac2e028be31822a3bbb581baf8f4c7ace58df0c4121372fe5f7e17e","call",383,383,"sprite-create","argument-0","none")),
        new("ByzantinePreview","4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100663870,"02d721695b91bc77a5ae293d0207ad28229cbbc61e82d3a58e9230bb5ba4cc4d","region",59,80,"realization","frame-name","none")),
        new("ByzantinePreview","4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100663870,"02d721695b91bc77a5ae293d0207ad28229cbbc61e82d3a58e9230bb5ba4cc4d","region",91,265,"realization","frame-name","none")),
        new("ByzantinePreview","4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100663870,"02d721695b91bc77a5ae293d0207ad28229cbbc61e82d3a58e9230bb5ba4cc4d","call",146,146,"material-create","frame-name","none")),
        new("ByzantinePreview","4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73",new("UnityEngine.Sprite ByzantineStartupArt.DeferredArt::MakeSprite(ByzantineStartupArt.DeferredArt/Frame,UnityEngine.Texture2D)",100663872,"f0098304a403cec46cb50f3fa500829d297ea79c081ad99472761a4a61c58105","call",25,25,"sprite-create","frame-name","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("UnityEngine.Sprite ByzantineTeamHeraldry.SpriteArtwork::Resolve(UnityEngine.Color,UnityEngine.Sprite)",100663308,"6534113af18d05339a32515b3786ab09bd32315d4a7392ec83dc9236ec81b1e3","region",43,96,"companion-sprite","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("UnityEngine.Sprite ByzantineTeamHeraldry.SpriteArtwork::Resolve(UnityEngine.Color,UnityEngine.Sprite)",100663308,"6534113af18d05339a32515b3786ab09bd32315d4a7392ec83dc9236ec81b1e3","call",70,70,"sprite-create","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("System.Void ByzantineTeamHeraldry.StandingPreview::Ready(ByzantineTeamHeraldry.StandingPreview/Page)",100663321,"e2d122337af84f5c78897cdf0939d433d660497b2e7978eca4ed8ccb9cef5eff","region",6,108,"texture-pair","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("System.Void ByzantineTeamHeraldry.StandingPreview::Apply(UnityEngine.SpriteRenderer)",100663323,"12115371f849edec22cfda7715205121e78f9ef8d294771910ecea5689e8070e","region",127,250,"standing-realization","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("System.Void ByzantineTeamHeraldry.StandingPreview::Apply(UnityEngine.SpriteRenderer)",100663323,"12115371f849edec22cfda7715205121e78f9ef8d294771910ecea5689e8070e","call",153,153,"sprite-create","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("System.Void ByzantineTeamHeraldry.StandingPreview::Apply(UnityEngine.SpriteRenderer)",100663323,"12115371f849edec22cfda7715205121e78f9ef8d294771910ecea5689e8070e","region",210,238,"standing-material","method","none")),
        new("ByzantineTeamHeraldry","cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f",new("System.Void ByzantineTeamHeraldry.StandingPreview::Apply(UnityEngine.SpriteRenderer)",100663323,"12115371f849edec22cfda7715205121e78f9ef8d294771910ecea5689e8070e","call",211,211,"material-create","method","none")),
        new("ByzantineUnits","178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100664202,"50af2e579cead664ebf8ca3d5b7fc419b273e5c1f809b628674f71c4cc28ad9d","region",59,80,"realization","frame-name","none")),
        new("ByzantineUnits","178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100664202,"50af2e579cead664ebf8ca3d5b7fc419b273e5c1f809b628674f71c4cc28ad9d","region",91,265,"realization","frame-name","none")),
        new("ByzantineUnits","178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec",new("System.Void ByzantineStartupArt.DeferredArt::EnsureFrame(ByzantineStartupArt.DeferredArt/Frame)",100664202,"50af2e579cead664ebf8ca3d5b7fc419b273e5c1f809b628674f71c4cc28ad9d","call",146,146,"material-create","frame-name","none")),
        new("ByzantineUnits","178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec",new("UnityEngine.Sprite ByzantineStartupArt.DeferredArt::MakeSprite(ByzantineStartupArt.DeferredArt/Frame,UnityEngine.Texture2D)",100664204,"feaf788f64d94d7ef31409de98e057ff9c0020cfec49b5980ece4cdfd6409024","call",25,25,"sprite-create","frame-name","none")),
    };
    private static bool IsOriginalContext(string provider,string moduleSHA256,ArtDiagnostic declaration)=>OriginalContexts.Any(x=>x.Provider==provider&&x.ModuleSHA256==moduleSHA256&&x.Diagnostic==declaration);
    private static bool IsOriginalContext(ArtDiagnostic declaration)=>IsOriginalContext(recipe.Provider,recipe.BeforeSHA256,declaration);
    private static void ValidateOriginalContexts(ModuleDefinition module)
    {
        Require(OriginalContexts.Length==21&&OriginalContexts.Distinct().Count()==21,"Exact original art time-context allocation differs");
        var allocated=OriginalContexts.Where(x=>x.Provider==module.Assembly.Name.Name).ToArray();
        Require(allocated.Length>0&&allocated.All(x=>x.ModuleSHA256==recipe.BeforeSHA256&&recipe.ArtDiagnostics.Contains(x.Diagnostic)),"Original art context requires the full frozen module/diagnostic tuple");
        Require(recipe.ArtDiagnostics.Count(IsOriginalContext)==allocated.Length,"Original art context count differs");
    }
    private static ArtBootstrap[] BootstrapPlans(ModuleDefinition module)
    {
        if(!OwnerAwake.TryGetValue(module.Assembly.Name.Name,out var full))return Array.Empty<ArtBootstrap>();
        var m=Method(module,full);
        return new[]{new ArtBootstrap(full,m.MetadataToken.ToInt32(),BodyHash(m),module.Assembly.Name.Name=="ByzantineBorderRiderActions"?2:3,false)};
    }
    private static readonly Dictionary<string,string> ArtInformation = new(StringComparer.Ordinal) {
        ["ByzantinePreview"]="0.1.10",["ByzantineUnits"]="0.1.69",["ByzantineBorderRiderActions"]="0.1.1+3f796398512596b4a1e601870a7e5715cfc0dade",["ByzantineIconBearerController"]="0.1.8",["ByzantineTeamHeraldry"]="0.1.0+b2764241ce0b2effe2da3f0dbdac77876c5b056f"
    };
    private static void ValidateArtDeclaration(ModuleDefinition module)
    {
        if(!recipe.ArtEvidenceIntegration)
        {
            Require(recipe.ArtDiagnostics.Length==0&&recipe.ArtBootstraps.Length==0&&!recipe.AddBepInExReference,"Art evidence declarations require the explicit integration gate");return;
        }
        Require(recipe.ArtDiagnostics.SequenceEqual(DiagnosticPlans(module))&&recipe.ArtBootstraps.SequenceEqual(BootstrapPlans(module)),"Exact reviewed art diagnostics/bootstrap declaration differs");
        ValidateOriginalContexts(module);
        Require(recipe.AddBepInExReference==(recipe.Provider=="ByzantineTeamHeraldry"),"Only Heraldry may add the reviewed BepInEx reference");
        Require((string)InformationalVersion(module).ConstructorArguments[0].Value==ArtInformation[recipe.Provider]&&recipe.BeforeInformationalVersion==ArtInformation[recipe.Provider],"Exact original informational version differs");
        string after=recipe.VersionKind=="library"?"0.1.3+troop-dds-20261012":recipe.AfterVersion+"+troop-dds-20261012";
        Require(recipe.AfterInformationalVersion==after,"Exact five-provider art informational version differs");
        Require(recipe.ArtDiagnostics.All(d=>!recipe.Bodies.Any(b=>b.Method==d.Method)),"Diagnostic insertion may not target a replacement body");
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

    // This exception grants two exact SHA provider selections, not a namespace-wide call permission.
    private static bool IsHeraldryHashFactoryEdit(Edit change,MethodDefinition method)
    {
        return recipe.Provider=="ByzantineTeamHeraldry"&&recipe.BeforeSHA256=="cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f"&&
            change.Kind=="call"&&change.OpCode=="call"&&change.Index==0&&change.Offset==0&&change.Before=="System.Security.Cryptography.SHA256 System.Security.Cryptography.SHA256::Create()"&&change.After=="System.Security.Cryptography.SHA256 ByzantineStartupHash.FastHash::Create()"&&
            method.FullName==change.Method&&method.MetadataToken.ToInt32()==change.Token&&method.IsPrivate&&method.IsStatic&&
            ((change.Method=="System.String ByzantineTeamHeraldry.SpriteArtwork::Hash(System.Byte[])"&&change.Token==100663301)||
             (change.Method=="System.String ByzantineTeamHeraldry.StandingPreview::Hash(System.Byte[])"&&change.Token==100663312))&&
            BodyHash(method)=="5a7911f08593ca69046a21371a46d156958757b96edaa7a49cf61085697e2109";
    }
    private static void CheckAllowed(MethodDefinition method)
    {
        Require((Methods.Contains(method.DeclaringType.FullName + "::" + method.Name) || ArtMethods.Contains(method.DeclaringType.FullName + "::" + method.Name)) && method.HasBody && !method.HasPInvokeInfo && method.Name != ".cctor", "Method is outside the explicit DDS metadata/texture/art-evidence scope: " + method.FullName);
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
        currentPreservationContext=false;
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
        if(schema=="troop_dds_installation_stack_baseline/1"&&selected.TryGetProperty("reviewedAuthorizationSHA256",out var preservationAuthorization)&&preservationAuthorization.GetString()=="5cf6b52a49f078838b4ddc568c63a3d0d6fda93a927c9d103ecac328bef5225e")
        {
            Require(explicitContext,"Schema5 requires the explicit original/current context");
            frozen=ContextPreservation(root,original,selected,old,art.RootElement,oldStack,oldProtected,selectedHash);
            currentPreservationContext=true;
        }
        else if(schema=="troop_dds_installation_stack_baseline/1")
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
            const string lateAuthorizationHash="acbb9f1a3b03424eec07eb46342a74e56cd1ad7e0ed0aaac00181a45641ba7df";
            const string receiptHash="9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968";
            string currentAuthorizationHash=selected.GetProperty("reviewedAuthorizationSHA256").GetString();
            Require((currentAuthorizationHash==authorizationHash||currentAuthorizationHash==runtimeAuthorizationHash||currentAuthorizationHash==generatedAuthorizationHash||currentAuthorizationHash==lateAuthorizationHash)&&selected.GetProperty("sourceReceiptSHA256").GetString()==receiptHash,"Unreviewed current drift evidence");
            foreach(var binding in new[]{("reviewed-unowned-stack-delta.json",currentAuthorizationHash),("source-receipt.json",receiptHash),("journal.jsonl",selected.GetProperty("journalSHA256").GetString()),("drift.json",selected.GetProperty("driftSHA256").GetString()),("original-owned-identity.json",selected.GetProperty("originalOwnedIdentitySHA256").GetString())})
            {string path=Within(root,binding.Item1);ContextNoReparse(path);Require(ContextHash(binding.Item2)&&Hash(path)==binding.Item2,"Current context provenance differs: "+binding.Item1);}
            using var owned=JsonDocument.Parse(File.ReadAllText(Within(root,"original-owned-identity.json")));var identity=owned.RootElement;
            Require(identity.GetProperty("schema").GetString()=="troop_dds_original_owned_identity/1"&&identity.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&identity.GetProperty("originalArtInventorySHA256").GetString()==old.GetProperty("artInventorySHA256").GetString()&&identity.GetProperty("allOriginalOwnedInputsUnchanged").GetBoolean(),"Original-owned identity context differs");
            Require(identity.GetProperty("sourcePNGHashes").EnumerateObject().Count()==983&&identity.GetProperty("sourceMetadataHashes").EnumerateObject().Count()==168&&identity.GetProperty("targetDLLHashes").EnumerateObject().Count()==5&&identity.GetProperty("originalArtFilesUnchanged").GetInt32()==art.RootElement.EnumerateObject().Count(),"Original983/168/5 identity counts differ");
            foreach(var item in identity.GetProperty("sourcePNGHashes").EnumerateObject().Concat(identity.GetProperty("sourceMetadataHashes").EnumerateObject()))Require(art.RootElement.GetProperty(item.Name).GetProperty("sha256").GetString()==item.Value.GetString()&&protectedFiles[item.Name]==item.Value.GetString(),"Original PNG/metadata identity differs: "+item.Name);
            foreach(var item in identity.GetProperty("targetDLLHashes").EnumerateObject())Require(Releases[Path.GetFileNameWithoutExtension(item.Name)].Hash==item.Value.GetString()&&frozen[item.Name]==item.Value.GetString(),"Original target identity differs");
            var design=identity.GetProperty("designHashes");Require(design.EnumerateObject().Count()==3&&design.GetProperty("ASSET_CENSUS.json").GetString()=="ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197"&&design.GetProperty("MANIFEST_REGISTRY_AUDIT.json").GetString()=="a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9"&&design.GetProperty("PROVIDER_BASELINES.json").GetString()=="5e056926826e706e482156636aef1300c7172ce318155df89fbf1df21313a8d6","Original design source bindings differ");
            using var currentAuthorization=JsonDocument.Parse(File.ReadAllText(Within(root,"reviewed-unowned-stack-delta.json")));
            bool lateContext=currentAuthorizationHash==lateAuthorizationHash;
            var late=lateContext?ContextLateAuthorization(currentAuthorization.RootElement,oldProtected):new Dictionary<string,(string Before,string After)>(StringComparer.Ordinal);
            var predecessorProtected=new Dictionary<string,string>(protectedFiles,StringComparer.Ordinal);
            var predecessorStack=new Dictionary<string,string>(frozen,StringComparer.Ordinal);
            foreach(var pair in late)
            {
                Require(protectedFiles.TryGetValue(pair.Key,out string installed)&&installed==pair.Value.After,"Late installed protected hash differs: "+pair.Key);
                predecessorProtected[pair.Key]=pair.Value.Before;
                if(frozen.TryGetValue(pair.Key,out string native)){Require(native==pair.Value.After,"Late native/protected disagreement");predecessorStack[pair.Key]=pair.Value.Before;}
            }
            // Only the historical validation view is projected. Actual copied native hashes
            // and dependency/output records remain the exact selected current stack.
            if(lateContext)currentAuthorizationHash=generatedAuthorizationHash;
            using var authorization=JsonDocument.Parse(lateContext?currentAuthorization.RootElement.GetProperty("previousReviewedAuthorizationUTF8").GetString():currentAuthorization.RootElement.GetRawText());
            var authorizationRoot=authorization.RootElement;
            var allowed=authorization.RootElement.GetProperty("allowedChanges").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>(Before:r.GetProperty("beforeSHA256").GetString(),After:r.GetProperty("afterSHA256").GetString()),StringComparer.Ordinal);
            var logs=new Dictionary<string,(string Hash,long Bytes)>(StringComparer.Ordinal);
            Require(authorizationRoot.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&allowed.Count==19,"Reviewed original delta context/count differs");
            var generated=new Dictionary<string,(string Before,string After,long Bytes)>(StringComparer.Ordinal);
            if(currentAuthorizationHash==generatedAuthorizationHash)
                generated=ContextGeneratedAuthorization(authorizationRoot,oldStack,predecessorStack);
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
            foreach(var pair in allowed)Require(pair.Key.StartsWith("BepInEx/plugins/LandscapeAnimals/",StringComparison.Ordinal)&&oldProtected[pair.Key]==pair.Value.Before&&predecessorProtected[pair.Key]==pair.Value.After,"Reviewed current before/after hash differs: "+pair.Key);
            var changed=oldProtected.Where(p=>predecessorProtected[p.Key]!=p.Value).Select(p=>p.Key).ToHashSet(StringComparer.Ordinal);
            foreach(var pair in generated)Require(oldProtected.TryGetValue(pair.Key,out string previous)&&previous==pair.Value.Before&&predecessorProtected[pair.Key]==pair.Value.After,"Exact generated before/current hash differs");
            Require(changed.SetEquals(allowed.Where(p=>p.Value.Before!=p.Value.After).Select(p=>p.Key).Concat(generated.Keys)),"Unlisted current protected drift");
            if(generated.Count>0)ContextGeneratedDrift(root,allowed,generated,changed.Count);

            foreach(var pair in predecessorStack)Require(pair.Value==(allowed.TryGetValue(pair.Key,out var delta)?delta.After:oldStack[pair.Key]),"Unlisted current native dependency drift: "+pair.Key);
            if(lateContext)ContextLateDrift(root,currentAuthorization.RootElement,oldProtected,protectedFiles,allowed,generated,late);
            var records=selected.GetProperty("records").EnumerateArray().ToArray();
            Require(records.Length==frozen.Count&&ContextEqual(records.ToDictionary(r=>r.GetProperty("source").GetString(),r=>r.GetProperty("sha256").GetString(),StringComparer.Ordinal),frozen),"Incomplete/duplicate current native records");
            foreach(var row in records)Require(row.GetProperty("copy").GetString()=="stack/"+row.GetProperty("source").GetString()&&row.GetProperty("stableDuringCopy").GetBoolean()&&row.GetProperty("copyMatchesSource").GetBoolean()&&row.GetProperty("sourceSha256Before").GetString()==row.GetProperty("sha256").GetString()&&row.GetProperty("sourceSha256After").GetString()==row.GetProperty("sha256").GetString()&&row.GetProperty("sourceStatBefore").GetRawText()==row.GetProperty("sourceStatAfter").GetRawText(),"Unstable native copy record");
        }
        else Require(schema=="troop_dds_baseline/1"&&selectedHash==BaselineIndexHash&&Path.GetFullPath(original)==root,"Unexpected legacy/current context schema");
        Require(currentPreservationContext,"This current-only IL bundle requires the exact reviewed schema5 SE2.14.2 context; historical contexts require their historical bundle");
        foreach(var release in Releases)Require(frozen.Single(p=>Path.GetFileNameWithoutExtension(p.Key)==release.Key).Value==release.Value.Hash,"Original five-provider hard pin differs");
        Require(frozen.TryGetValue("BepInEx/plugins/000shcdese/SHCDESE.dll",out string se)&&se==(currentPreservationContext?"577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175":"b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780"),"Approved current SE dependency differs");
        Require(ContextEqual(frozen,value.Dependencies),"Exact selected stack dependency binding set differs");
        Require(ContextFiles(arguments[1]).SetEquals(frozen.Keys),"Selected copied executable/native path set differs");
        Require(Path.GetFullPath(arguments[2])==Path.GetFullPath(Within(arguments[1],value.Target)),"Provider input is outside the selected source context");
        foreach(var pair in value.Dependencies){string path=Within(arguments[1],pair.Key);ContextNoReparse(path);Require(Hash(path)==pair.Value,"Pinned dependency differs: "+pair.Key);}
        Require(Hash(index)==selectedHash&&Hash(originalIndex)==BaselineIndexHash,"Selected/original context index churned");
    }

    // Exact schema5 preservation of the already captured current stack. This is
    // not permission for future churn, unowned installation or live acceptance.
    private static Dictionary<string,string> ContextPreservation(string root,string original,JsonElement selected,JsonElement old,JsonElement art,Dictionary<string,string> oldStack,Dictionary<string,string> oldProtected,string selectedHash)
    {
        const string authorizationHash="5cf6b52a49f078838b4ddc568c63a3d0d6fda93a927c9d103ecac328bef5225e";
        const string receiptHash="9350a6e5198aebd5815230d2904827db5721fc1890cc7aad33c048bc05c11968";
        const string officialHash="a577d18dfc4eef470c12ce778d3d8012f654b03b289b3e3d4e00f519b10e835b";
        const string membershipHash="9f143898156c2fa2a41d0f7c49b182c9c3fc6f6b9d75bede7a77477b754e265f";
        Require(selectedHash=="1d3b738b40d816cf0f13cd65ee2a26850498bd061e80f0bafe0db0dec9b632fc"&&selected.GetProperty("complete").GetBoolean()&&selected.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash,"Exact schema5 current capture differs");
        string game=selected.GetProperty("game").GetString();
        Require(game==old.GetProperty("game").GetString()&&Path.GetFullPath(selected.GetProperty("originalArtBaseline").GetString())==Path.GetFullPath(original)&&selected.GetProperty("artCopyFiles").GetInt32()==0&&!selected.GetProperty("gameWrites").GetBoolean()&&!selected.GetProperty("gameStartedOrControlled").GetBoolean(),"Schema5 original/game/no-art-copy boundary differs");
        var provenance=selected.GetProperty("sourceBindingsBefore");
        Require(selected.GetProperty("sourceAndInventoriesStable").GetBoolean()&&ContextJsonEqual(provenance,selected.GetProperty("sourceBindingsAfter"))&&provenance.EnumerateObject().Count()==273&&provenance.EnumerateObject().Select(p=>p.Name).Distinct(StringComparer.OrdinalIgnoreCase).Count()==273,"Schema5 provenance before/end differs");
        foreach(var item in provenance.EnumerateObject())
            Require(Path.IsPathFullyQualified(item.Name)&&ContextHash(item.Value.GetProperty("sha256").GetString())&&item.Value.GetProperty("bytes").GetInt64()>=0&&item.Value.GetProperty("mtimeNs").GetInt64()>=0,"Malformed schema5 source fingerprint");
        void Provenance(string path,string digest,long? bytes=null)
        {
            Require(Path.IsPathFullyQualified(path)&&provenance.TryGetProperty(path,out var item)&&item.GetProperty("sha256").GetString()==digest&&(!bytes.HasValue||item.GetProperty("bytes").GetInt64()==bytes.Value),"Schema5 closed source provenance differs: "+path);
        }
        string statePath=Within(root,"capture-state.json");ContextNoReparse(statePath);
        using var state=JsonDocument.Parse(File.ReadAllText(statePath));var stateRoot=state.RootElement;
        Require(stateRoot.GetProperty("schema").GetString()=="troop_dds_stack_capture_state/1"&&stateRoot.GetProperty("state").GetString()=="COMPLETE"&&stateRoot.GetProperty("indexSHA256").GetString()==selectedHash&&!stateRoot.GetProperty("gameWrites").GetBoolean(),"Schema5 capture is not closed COMPLETE");
        Require(selected.GetProperty("reviewedAuthorizationSHA256").GetString()==authorizationHash&&selected.GetProperty("sourceReceiptSHA256").GetString()==receiptHash,"Schema5 authorization/source receipt differs");
        foreach(var binding in new[]{("reviewed-unowned-stack-delta.json",authorizationHash),("source-receipt.json",receiptHash),("journal.jsonl",selected.GetProperty("journalSHA256").GetString()),("drift.json",selected.GetProperty("driftSHA256").GetString()),("original-owned-identity.json",selected.GetProperty("originalOwnedIdentitySHA256").GetString())})
        {string path=Within(root,binding.Item1);ContextNoReparse(path);Require(ContextHash(binding.Item2)&&Hash(path)==binding.Item2,"Schema5 bound metadata differs: "+binding.Item1);}
        var stack=ContextInventory(root,"executable-stack.json",selected.GetProperty("executableStackSHA256").GetString());
        var protectedFiles=ContextInventory(root,"protected-inventory.json",selected.GetProperty("protectedInventorySHA256").GetString());
        Require(stack.Count==361&&protectedFiles.Count==5007&&selected.GetProperty("executableFiles").GetInt32()==361&&selected.GetProperty("protectedFiles").GetInt32()==5007,"Schema5 inventory counts differ");
        using var authorization=JsonDocument.Parse(File.ReadAllText(Within(root,"reviewed-unowned-stack-delta.json")));var value=authorization.RootElement;
        Require(value.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/5"&&value.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&value.GetProperty("historicalSchema4AuthorizationSHA256").GetString()=="acbb9f1a3b03424eec07eb46342a74e56cd1ad7e0ed0aaac00181a45641ba7df"&&value.GetProperty("sourceReceipt").GetProperty("sha256").GetString()==receiptHash,"Schema5 historical authority differs");
        var policy=value.GetProperty("currentPreservation");
        Require(policy.GetProperty("game").GetString()==game&&policy.GetProperty("protectedFiles").GetInt32()==5007&&policy.GetProperty("nativeFiles").GetInt32()==361&&policy.GetProperty("originalArtFilesUnchanged").GetInt32()==1481&&policy.GetProperty("targetDLLsUnchanged").GetInt32()==5&&!policy.GetProperty("futureChurnAllowed").GetBoolean()&&!policy.GetProperty("wildcardsAllowed").GetBoolean()&&!policy.GetProperty("liveFeatureAcceptance").GetBoolean(),"Schema5 preservation scope differs");
        Require(ContextEqual(protectedFiles,ContextPreservedInventory(root,oldProtected,policy.GetProperty("protectedDelta"),77))&&ContextEqual(stack,ContextPreservedInventory(root,oldStack,policy.GetProperty("nativeDelta"),23)),"Unlisted schema5 protected/native drift");
        Require(art.EnumerateObject().Count()==1481,"Schema5 original art count differs");
        foreach(var asset in art.EnumerateObject())Require(protectedFiles.TryGetValue(asset.Name,out string digest)&&digest==asset.Value.GetProperty("sha256").GetString(),"Schema5 original art drift: "+asset.Name);
        foreach(var release in Releases)
        {
            string target="BepInEx/plugins/"+release.Key+"/"+release.Key+".dll";
            Require(stack.TryGetValue(target,out string native)&&native==release.Value.Hash&&protectedFiles.TryGetValue(target,out string owned)&&owned==native,"Schema5 original provider drift: "+target);
        }
        foreach(var item in stack)if(protectedFiles.TryGetValue(item.Key,out string digest))Require(item.Value==digest,"Schema5 native/protected disagreement");
        using var ownedDocument=JsonDocument.Parse(File.ReadAllText(Within(root,"original-owned-identity.json")));var identity=ownedDocument.RootElement;
        Require(identity.GetProperty("schema").GetString()=="troop_dds_original_owned_identity/1"&&identity.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&identity.GetProperty("originalArtInventorySHA256").GetString()==old.GetProperty("artInventorySHA256").GetString()&&identity.GetProperty("allOriginalOwnedInputsUnchanged").GetBoolean(),"Schema5 original-owned identity differs");
        Require(identity.GetProperty("sourcePNGHashes").EnumerateObject().Count()==983&&identity.GetProperty("sourceMetadataHashes").EnumerateObject().Count()==168&&identity.GetProperty("targetDLLHashes").EnumerateObject().Count()==5&&identity.GetProperty("originalArtFilesUnchanged").GetInt32()==1481,"Schema5 original983/168/5/1481 counts differ");
        foreach(var item in identity.GetProperty("sourcePNGHashes").EnumerateObject().Concat(identity.GetProperty("sourceMetadataHashes").EnumerateObject()))Require(art.GetProperty(item.Name).GetProperty("sha256").GetString()==item.Value.GetString()&&protectedFiles[item.Name]==item.Value.GetString(),"Schema5 original PNG/metadata identity differs");
        foreach(var item in identity.GetProperty("targetDLLHashes").EnumerateObject())Require(Releases[Path.GetFileNameWithoutExtension(item.Name)].Hash==item.Value.GetString()&&stack[item.Name]==item.Value.GetString()&&protectedFiles[item.Name]==item.Value.GetString(),"Schema5 original target identity differs");
        var design=identity.GetProperty("designHashes");
        Require(design.EnumerateObject().Count()==3&&design.GetProperty("ASSET_CENSUS.json").GetString()=="ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197"&&design.GetProperty("MANIFEST_REGISTRY_AUDIT.json").GetString()=="a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9"&&design.GetProperty("PROVIDER_BASELINES.json").GetString()=="5e056926826e706e482156636aef1300c7172ce318155df89fbf1df21313a8d6","Schema5 original design identity differs");
        Provenance(Path.Combine(original,"index.json"),BaselineIndexHash);
        foreach(var evidence in value.GetProperty("evidence").EnumerateArray())Provenance(evidence.GetProperty("path").GetString(),evidence.GetProperty("sha256").GetString(),evidence.GetProperty("bytes").GetInt64());
        var membership=value.GetProperty("evidence").EnumerateArray().Single(r=>r.GetProperty("sha256").GetString()==membershipHash);
        string membershipPath=membership.GetProperty("path").GetString();ContextNoReparse(membershipPath);
        Require(membership.GetProperty("bytes").GetInt64()==2416777&&new FileInfo(membershipPath).Length==2416777&&Hash(membershipPath)==membershipHash,"Closed schema5 membership audit differs");
        using var audit=JsonDocument.Parse(File.ReadAllText(membershipPath));var auditRoot=audit.RootElement;
        Require(auditRoot.GetProperty("schema").GetString()=="troop_dds_readonly_current_stack_inventory_audit/1"&&auditRoot.GetProperty("game").GetString()==game&&!auditRoot.GetProperty("gameWrites").GetBoolean()&&!auditRoot.GetProperty("processOrNativeOrCodecExecuted").GetBoolean()&&auditRoot.GetProperty("oldProtectedCount").GetInt32()==oldProtected.Count&&auditRoot.GetProperty("oldStackCount").GetInt32()==oldStack.Count&&auditRoot.GetProperty("currentProtectedCount").GetInt32()==5007&&auditRoot.GetProperty("currentStackCount").GetInt32()==361,"Closed schema5 membership audit scope differs");
        var auditedProtected=auditRoot.GetProperty("protected").EnumerateObject().ToDictionary(p=>p.Name,p=>p.Value.GetString(),StringComparer.Ordinal);
        var auditedStack=auditRoot.GetProperty("stack").EnumerateObject().ToDictionary(p=>p.Name,p=>p.Value.GetString(),StringComparer.Ordinal);
        Require(ContextEqual(protectedFiles,auditedProtected)&&ContextEqual(stack,auditedStack)&&auditRoot.GetProperty("protectedChanges").GetArrayLength()==77&&auditRoot.GetProperty("stackChanges").GetArrayLength()==23,"Captured membership differs from closed schema5 audit");
        var official=value.GetProperty("officialUpdate");var officialRef=official.GetProperty("sourceReceipt");string officialText=official.GetProperty("sourceReceiptUTF8").GetString();
        Require(officialRef.GetProperty("sha256").GetString()==officialHash&&ContextTextHash(officialText)==officialHash&&Encoding.UTF8.GetByteCount(officialText)==officialRef.GetProperty("bytes").GetInt64(),"Official schema5 update raw receipt differs");
        Provenance(officialRef.GetProperty("path").GetString(),officialHash,officialRef.GetProperty("bytes").GetInt64());
        using var officialDocument=JsonDocument.Parse(officialText);var receipt=officialDocument.RootElement;
        Require(receipt.GetProperty("schema").GetString()=="official_se_dependency_update/1"&&receipt.GetProperty("version").GetString()=="2.14.2"&&receipt.GetProperty("installedSha256").GetString().ToLowerInvariant()=="577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175"&&receipt.GetProperty("oldSha256").GetString().ToLowerInvariant()=="b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780"&&receipt.GetProperty("completeBundle").GetBoolean()&&receipt.GetProperty("existingConfigPreserved").GetBoolean()&&receipt.GetProperty("otherPluginsPreserved").GetBoolean()&&!receipt.GetProperty("gameStarted").GetBoolean(),"Official schema5 dependency/preservation contract differs");
        var configurations=official.GetProperty("preservedConfigurations").EnumerateArray().ToArray();
        Require(configurations.Length==1&&configurations[0].GetProperty("target").GetString()=="BepInEx/config/000shcdese.cfg"&&configurations[0].GetProperty("sha256").GetString()=="22f100a795c2192dea36b4fc37f07fd74b62b2b44887ba753c1ea006c72b63ad"&&configurations[0].GetProperty("bytes").GetInt64()==5701,"Official existing configuration differs");
        var bundle=receipt.GetProperty("bundleFiles").EnumerateArray().ToArray();
        Require(bundle.Length==258&&bundle.Select(r=>r.GetProperty("path").GetString()).Distinct(StringComparer.OrdinalIgnoreCase).Count()==258,"Complete official bundle membership differs");
        foreach(var row in bundle)
        {
            string target=row.GetProperty("path").GetString();Within(root,target);Require(!target.Contains('\\')&&!target.Contains(':'),"Invalid official bundle path");
            var chosen=target=="BepInEx/config/000shcdese.cfg"?configurations[0]:row;
            string digest=chosen.GetProperty("sha256").GetString().ToLowerInvariant();long bytes=chosen.GetProperty("bytes").GetInt64();
            Require(ContextHash(digest)&&bytes>=0,"Malformed official bundle tuple");
            Provenance(Path.Combine(game,target.Replace('/',Path.DirectorySeparatorChar)),digest,bytes);
            if(stack.TryGetValue(target,out string native))Require(native==digest,"Official native bundle hash differs");
            if(protectedFiles.TryGetValue(target,out string owned))Require(owned==digest,"Official protected bundle hash differs");
        }
        Require(stack.TryGetValue("BepInEx/core/BepInEx.dll",out string framework)&&framework=="8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70","Schema5 existing BepInEx differs");
        using var driftDocument=JsonDocument.Parse(File.ReadAllText(Within(root,"drift.json")));var drift=driftDocument.RootElement;
        Require(drift.GetProperty("schema").GetString()=="troop_dds_exact_current_preservation_drift/1"&&drift.GetProperty("actualChangedFiles").GetInt32()==77&&drift.GetProperty("nativeChangedFiles").GetInt32()==23&&drift.GetProperty("originalArtFilesUnchanged").GetInt32()==1481&&drift.GetProperty("targetDLLsUnchanged").GetInt32()==5&&drift.GetProperty("existingUnownedStatePreservedOnly").GetBoolean()&&!drift.GetProperty("liveFeatureAcceptance").GetBoolean()&&ContextJsonEqual(drift.GetProperty("changes"),policy.GetProperty("protectedDelta"))&&ContextJsonEqual(drift.GetProperty("nativeChanges"),policy.GetProperty("nativeDelta")),"Exact schema5 drift record differs");
        var records=selected.GetProperty("records").EnumerateArray().ToArray();
        Require(records.Length==361&&ContextEqual(records.ToDictionary(r=>r.GetProperty("source").GetString(),r=>r.GetProperty("sha256").GetString(),StringComparer.Ordinal),stack),"Complete schema5 native record set differs");
        foreach(var row in records)
        {
            string source=row.GetProperty("source").GetString();var evidence=auditRoot.GetProperty("rows").GetProperty(source);
            Require(row.GetProperty("copy").GetString()=="stack/"+source&&row.GetProperty("stableDuringCopy").GetBoolean()&&row.GetProperty("copyMatchesSource").GetBoolean()&&row.GetProperty("sourceSha256Before").GetString()==row.GetProperty("sha256").GetString()&&row.GetProperty("sourceSha256After").GetString()==row.GetProperty("sha256").GetString()&&ContextJsonEqual(row.GetProperty("sourceStatBefore"),row.GetProperty("sourceStatAfter"))&&row.GetProperty("sourceStatBefore").GetProperty("bytes").GetInt64()==row.GetProperty("bytes").GetInt64()&&row.GetProperty("bytes").GetInt64()==evidence.GetProperty("bytes").GetInt64()&&row.GetProperty("sha256").GetString()==evidence.GetProperty("sha256").GetString(),"Schema5 native copy/hash/size/stability record differs");
        }
        Require(Hash(membershipPath)==membershipHash,"Closed schema5 membership audit churned");
        return stack;
    }
    private static Dictionary<string,string> ContextPreservedInventory(string root,Dictionary<string,string> before,JsonElement rows,int count)
    {
        Require(rows.GetArrayLength()==count,"Exact schema5 delta count differs");
        var result=new Dictionary<string,string>(before,StringComparer.Ordinal);var paths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var categories=new HashSet<string>(StringComparer.Ordinal){"official_se2142","exact_existing_framework_backup","exact_existing_generated_configuration","exact_existing_runtime_log","exact_existing_unowned_install"};
        foreach(var row in rows.EnumerateArray())
        {
            string target=row.GetProperty("target").GetString();Within(root,target);
            Require(!target.Contains('\\')&&!target.Contains(':')&&paths.Add(target)&&categories.Contains(row.GetProperty("category").GetString()),"Schema5 relative path/category/alias differs");
            string prior=row.GetProperty("beforeSHA256").GetString(),after=row.GetProperty("afterSHA256").GetString();before.TryGetValue(target,out string actual);
            Require(actual==prior&&prior!=after,"Schema5 delta before identity differs: "+target);
            if(after==null)Require(actual!=null&&row.GetProperty("bytes").ValueKind==JsonValueKind.Null&&result.Remove(target),"Invalid schema5 removal");
            else
            {Require(ContextHash(after)&&row.GetProperty("bytes").TryGetInt64(out long bytes)&&bytes>=0,"Invalid schema5 after hash/size");result[target]=after;}
        }
        Require(result.Keys.Distinct(StringComparer.OrdinalIgnoreCase).Count()==result.Count,"Schema5 resulting path alias");return result;
    }

    private static Dictionary<string,(string Before,string After)> ContextLateAuthorization(JsonElement value,Dictionary<string,string> oldProtected)
    {
        const string priorHash="1136937b9e04592272b931dce16fe30d33601958771e9b712c261202bb4fd7bd";
        Require(value.GetProperty("schema").GetString()=="troop_dds_reviewed_unowned_stack_delta/4"&&value.GetProperty("originalArtBaselineIndexSHA256").GetString()==BaselineIndexHash&&value.GetProperty("previousReviewedAuthorizationSHA256").GetString()==priorHash&&ContextTextHash(value.GetProperty("previousReviewedAuthorizationUTF8").GetString())==priorHash,"Exact previous schema3 authorization differs");
        using var previous=JsonDocument.Parse(value.GetProperty("previousReviewedAuthorizationUTF8").GetString());var prior=previous.RootElement;
        Require(value.EnumerateObject().Select(p=>p.Name).ToHashSet(StringComparer.Ordinal).SetEquals(prior.EnumerateObject().Select(p=>p.Name).Append("lateCommittedInstalls")),"Late authorization fields differ");
        foreach(var property in prior.EnumerateObject())if(property.Name!="schema"&&property.Name!="previousReviewedAuthorizationSHA256"&&property.Name!="previousReviewedAuthorizationUTF8")Require(ContextJsonEqual(value.GetProperty(property.Name),property.Value),"Previous19/log/generated field changed: "+property.Name);
        var before=prior.GetProperty("allowedChanges").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>r.GetProperty("afterSHA256").GetString(),StringComparer.Ordinal);
        var declarations=new[]{("runtime/abi/receipts/20261013-155247.json","2acf0eec08a47f54ddeeac0f96e2bf662863136205e93b840ab2300733ff5ad5","0.2.3","abfb7d063e1fec54e92667874089870f6b0d8337","BepInEx/plugins/LandscapeAnimals/",17),("runtime/abi/receipts/20261013-160902.json","7e1c37c2dbfb74955ff49402803ca3130583a57d3c384e6aab509da19b644fc1","0.1.2","451e729425e8e3a2891da1d3592c6ef95fe4e837","BepInEx/plugins/ByzantineRawhide/",2)};
        var installs=value.GetProperty("lateCommittedInstalls").EnumerateArray().ToArray();Require(installs.Length==2,"Only two exact committed late installs permitted");
        var result=new Dictionary<string,(string Before,string After)>(StringComparer.Ordinal);
        for(int i=0;i<2;i++)
        {
            var item=installs[i];var d=declarations[i];var binding=item.GetProperty("sourceReceipt");string raw=item.GetProperty("sourceReceiptUTF8").GetString();
            Require(item.EnumerateObject().Select(p=>p.Name).ToHashSet(StringComparer.Ordinal).SetEquals(new[]{"sourceReceipt","sourceReceiptUTF8","version","sourceCommit","allowedChanges"})&&binding.EnumerateObject().Count()==2&&binding.GetProperty("path").GetString()==d.Item1&&binding.GetProperty("sha256").GetString()==d.Item2&&ContextTextHash(raw)==d.Item2&&item.GetProperty("version").GetString()==d.Item3&&item.GetProperty("sourceCommit").GetString()==d.Item4,"Late committed receipt/version/commit binding differs");
            using var document=JsonDocument.Parse(raw);var receipt=document.RootElement;
            Require(receipt.GetProperty("schema").GetString()=="byzantine_abi_migration_install/1"&&receipt.GetProperty("toolsCommit").GetString()=="e29b436ddc5c2449df1d9f5fc9a74739c6dadd07"&&receipt.GetProperty("seSha256").GetString().ToLowerInvariant()=="b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780"&&receipt.GetProperty("abicheckAfterExit").GetInt32()==0&&!receipt.GetProperty("gameStarted").GetBoolean(),"Late install identity/exit differs");
            var entries=receipt.GetProperty("newFiles").EnumerateArray().ToArray();var rows=item.GetProperty("allowedChanges").EnumerateArray().ToArray();Require(entries.Length==d.Item6&&rows.Length==d.Item6,"Late target count differs");
            for(int j=0;j<entries.Length;j++)
            {
                var entry=entries[j];var row=rows[j];string target=entry.GetProperty("target").GetString();
                Require(target.StartsWith(d.Item5,StringComparison.Ordinal)&&oldProtected.ContainsKey(target)&&(i==0?before.ContainsKey(target):target=="BepInEx/plugins/ByzantineRawhide/ByzantineRawhide.dll"||target=="BepInEx/plugins/ByzantineRawhide/info.json"),"Late foreign/extra target refused");
                string original=i==0?before[target]:oldProtected[target],after=entry.GetProperty("sha256").GetString().ToLowerInvariant(),input=entry.GetProperty("inputSha256").GetString().ToLowerInvariant();
                Require(row.EnumerateObject().Select(p=>p.Name).ToHashSet(StringComparer.Ordinal).SetEquals(new[]{"target","beforeSHA256","afterSHA256","sourceInputSHA256","sourceCommit","version"})&&row.GetProperty("target").GetString()==target&&row.GetProperty("beforeSHA256").GetString()==original&&row.GetProperty("afterSHA256").GetString()==after&&row.GetProperty("sourceInputSHA256").GetString()==input&&row.GetProperty("sourceCommit").GetString()==d.Item4&&row.GetProperty("version").GetString()==d.Item3&&entry.GetProperty("sourceCommit").GetString()==d.Item4&&entry.GetProperty("version").GetString()==d.Item3&&ContextHash(original)&&ContextHash(after)&&ContextHash(input)&&result.TryAdd(target,(original,after)),"Late target/source/before/after differs");
            }
        }
        Require(result.Count==19&&result.Keys.Distinct(StringComparer.OrdinalIgnoreCase).Count()==19,"Late exact target union differs");return result;
    }
    private static void ContextLateDrift(string root,JsonElement authorization,Dictionary<string,string> oldProtected,Dictionary<string,string> protectedFiles,Dictionary<string,(string Before,string After)> allowed,Dictionary<string,(string Before,string After,long Bytes)> generated,Dictionary<string,(string Before,string After)> late)
    {
        using var document=JsonDocument.Parse(File.ReadAllText(Within(root,"drift.json")));var drift=document.RootElement;
        var effective=new Dictionary<string,(string Before,string After)>(allowed,StringComparer.Ordinal);
        foreach(var pair in late)effective[pair.Key]=(oldProtected[pair.Key],pair.Value.After);
        var final=effective.Where(p=>p.Value.Before!=p.Value.After).ToDictionary(p=>p.Key,p=>p.Value,StringComparer.Ordinal);
        var actual=oldProtected.Where(p=>protectedFiles[p.Key]!=p.Value).ToDictionary(p=>p.Key,p=>(Before:p.Value,After:protectedFiles[p.Key]),StringComparer.Ordinal);
        var expected=new Dictionary<string,(string Before,string After)>(final,StringComparer.Ordinal);foreach(var pair in generated)expected.Add(pair.Key,(pair.Value.Before,pair.Value.After));
        Require(actual.Count==expected.Count&&expected.All(p=>actual.TryGetValue(p.Key,out var row)&&row==p.Value),"Unlisted late current protected drift");
        Require(drift.GetProperty("lateCommittedInstalls").GetInt32()==2&&drift.GetProperty("lateCommittedTargets").GetInt32()==19&&drift.GetProperty("lateCommittedChangedFiles").GetInt32()==late.Count(p=>p.Value.Before!=p.Value.After)&&drift.GetProperty("currentAllowedInstalledTargets").GetInt32()==effective.Count&&drift.GetProperty("currentActualChangedFiles").GetInt32()==final.Count&&drift.GetProperty("currentUnchangedAuthorizedTargets").GetInt32()==effective.Count-final.Count&&drift.GetProperty("currentActualProtectedChangedFiles").GetInt32()==actual.Count,"Late exact drift counts differ");
        var changes=drift.GetProperty("currentChanges").EnumerateArray().ToDictionary(r=>r.GetProperty("target").GetString(),r=>(Before:r.GetProperty("beforeSHA256").GetString(),After:r.GetProperty("afterSHA256").GetString()),StringComparer.Ordinal);Require(changes.Count==final.Count&&final.All(p=>changes.TryGetValue(p.Key,out var row)&&row==p.Value),"Late current changes differ");
        var rows=authorization.GetProperty("lateCommittedInstalls").EnumerateArray().SelectMany(i=>i.GetProperty("allowedChanges").EnumerateArray()).ToArray();var recorded=drift.GetProperty("lateCommittedChanges").EnumerateArray().ToArray();Require(rows.Length==recorded.Length&&rows.Zip(recorded).All(p=>ContextJsonEqual(p.First,p.Second)),"Late recorded receipt change order/identity differs");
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
        // Capture original object identities before any operand/body or Border
        // ownership moves; declared indices always address frozen instructions.
        var artOriginals=recipe.ArtDiagnostics.Select(d=>d.Method).Concat(recipe.ArtBootstraps.Select(d=>d.Method)).Distinct().ToDictionary(s=>s,s=>Method(module,s).Body.Instructions.ToArray());
        foreach(var declaration in recipe.ArtDiagnostics)
        {
            var m=Method(module,declaration.Method);Require(m.MetadataToken.ToInt32()==declaration.Token&&BodyHash(m)==declaration.BeforeBodySHA256,"Art scope original token/body changed");
        }
        foreach(var declaration in recipe.ArtBootstraps)
        {
            var m=Method(module,declaration.Method);Require(m.MetadataToken.ToInt32()==declaration.Token&&BodyHash(m)==declaration.BeforeBodySHA256,"Owner bootstrap original token/body changed");
        }
        if(recipe.AddSeReference)
        {
            Require(!module.AssemblyReferences.Any(r=>r.Name=="SHCDESE"), "Heraldry already has unexpected SE reference");
            using var se=ModuleDefinition.ReadModule(Within(arguments[1],"BepInEx/plugins/000shcdese/SHCDESE.dll"),read);
            Require(se.Assembly.Name.Version.ToString()==(currentPreservationContext?"2.14.2.0":"2.14.1.0") && Hash(Within(arguments[1],"BepInEx/plugins/000shcdese/SHCDESE.dll"))==(currentPreservationContext?"577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175":"b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780"), "Approved Heraldry SE reference differs");
            module.AssemblyReferences.Add(AssemblyNameReference.Parse(se.Assembly.Name.FullName));
        }
        if(recipe.AddBepInExReference)
        {
            Require(recipe.ArtEvidenceIntegration&&recipe.Provider=="ByzantineTeamHeraldry"&&!module.AssemblyReferences.Any(r=>r.Name=="BepInEx"),"Only Heraldry's declared art identity may add BepInEx");
            string path=Within(arguments[1],"BepInEx/core/BepInEx.dll");Require(Hash(path)=="8255b28902886085c578b9e427d3073c97002db85176d2090cdeda90ef14ce70","Approved Heraldry BepInEx bytes differ");
            using var bep=ModuleDefinition.ReadModule(path,read);module.AssemblyReferences.Add(AssemblyNameReference.Parse(bep.Assembly.Name.FullName));
        }
        using var merge = new HelperMerge(module, compiled); merge.Copy();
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
                Require((replacement.DeclaringType.Namespace == "ByzantineTroopDds" || IsHeraldryHashFactoryEdit(change,method)) && replacement.IsStatic && !old.HasThis && replacement.ReturnType.FullName == old.ReturnType.FullName && replacement.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(old.Parameters.Select(p => p.ParameterType.FullName)), "Replacement signature is not stack-equivalent or the exact Heraldry fingerprint factory");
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
        foreach(var group in recipe.ArtDiagnostics.GroupBy(d=>d.Method))ApplyArtScopes(module,Method(module,group.Key),artOriginals[group.Key],group.ToArray());
        foreach(var bootstrap in recipe.ArtBootstraps)
        {
            var m=Method(module,bootstrap.Method);var anchor=artOriginals[bootstrap.Method][bootstrap.Index];
            InsertBefore(m,anchor,new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Call,Guard(module,"BootstrapOwner"))});
        }
        Version(module).ConstructorArguments[VersionIndex] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterVersion);
        if(recipe.VersionKind == "library"||recipe.ArtEvidenceIntegration) InformationalVersion(module).ConstructorArguments[0] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterInformationalVersion);
    }

    private static MethodDefinition Guard(ModuleDefinition module,string name)=>Types(module.Types).Single(t=>t.FullName=="ByzantineTroopDds.ArtScopeGuard").Methods.Single(m=>m.Name==name);
    private static void InsertBefore(MethodDefinition method,Instruction anchor,IEnumerable<Instruction> added)
    {
        var values=added.ToArray();Require(values.Length>0,"Empty diagnostic insertion");var il=method.Body.GetILProcessor();
        foreach(var i in values)il.InsertBefore(anchor,i);
        // Every path that previously entered the original boundary now includes
        // its guarded instrumentation. No new gameplay branch is introduced.
        foreach(var i in method.Body.Instructions)
        {
            if(i.Operand is Instruction target&&target==anchor)i.Operand=values[0];
            if(i.Operand is Instruction[] targets)for(int n=0;n<targets.Length;n++)if(targets[n]==anchor)targets[n]=values[0];
        }
        foreach(var e in method.Body.ExceptionHandlers)
        {
            if(e.TryStart==anchor)e.TryStart=values[0];if(e.TryEnd==anchor)e.TryEnd=values[0];
            if(e.HandlerStart==anchor)e.HandlerStart=values[0];if(e.HandlerEnd==anchor)e.HandlerEnd=values[0];if(e.FilterStart==anchor)e.FilterStart=values[0];
        }
    }
    private static void InsertAfter(MethodDefinition method,Instruction anchor,IEnumerable<Instruction> added)
    {var il=method.Body.GetILProcessor();foreach(var i in added){il.InsertAfter(anchor,i);anchor=i;}}
    private static IEnumerable<Instruction> Asset(MethodDefinition method,ArtDiagnostic d)
    {
        if(d.Asset=="method")return new[]{Instruction.Create(OpCodes.Ldstr,method.FullName)};
        if(d.Asset.StartsWith("argument-",StringComparison.Ordinal))
        {
            int index=int.Parse(d.Asset.Substring(9),System.Globalization.CultureInfo.InvariantCulture);
            Require(index>=0&&index<method.Parameters.Count&&method.Parameters[index].ParameterType.FullName=="System.String","Art asset must use an original string argument");
            return new[]{Instruction.Create(OpCodes.Ldarg,method.Parameters[index])};
        }
        Require(d.Asset=="frame-name"&&method.Parameters[0].ParameterType.FullName=="ByzantineStartupArt.DeferredArt/Frame","Undeclared art identity source");
        var frame=Types(method.Module.Types).Single(t=>t.FullName=="ByzantineStartupArt.DeferredArt/Frame");
        return new[]{Instruction.Create(OpCodes.Ldarg,method.Parameters[0]),Instruction.Create(OpCodes.Ldfld,frame.Fields.Single(f=>f.Name=="Name"&&f.FieldType.FullName=="System.String"))};
    }
    private static void ApplyArtScopes(ModuleDefinition module,MethodDefinition method,Instruction[] original,ArtDiagnostic[] declarations)
    {
        Require(method.HasBody&&!method.Body.ExceptionHandlers.Any(e=>e.HandlerType==ExceptionHandlerType.Filter),"Scoped art requires the audited filter-free body");
        var body=method.Body;var il=body.GetILProcessor();var handlers=body.ExceptionHandlers.ToArray();
        var protectedInstructions=body.Instructions.ToDictionary(i=>i,i=>(i.OpCode,i.Operand));
        var protectedVariables=body.Variables.ToArray();
        var protectedHandlers=handlers.ToDictionary(e=>e,e=>(e.HandlerType,e.CatchType,e.TryStart,e.TryEnd,e.HandlerStart,e.HandlerEnd,e.FilterStart));
        var opType=Guard(module,"Begin").ReturnType;
        var ops=declarations.ToDictionary(d=>d,d=>{var v=new VariableDefinition(opType);body.Variables.Add(v);return v;});
        var byteCounts=declarations.ToDictionary(d=>d,d=>{var v=new VariableDefinition(module.TypeSystem.Int64);body.Variables.Add(v);return v;});
        var exceptionType=Guard(module,"Fail").Parameters[1].ParameterType;var error=new VariableDefinition(exceptionType);body.Variables.Add(error);
        foreach(var d in declarations)
        {
            Require(d.BeginIndex>=0&&d.CompleteIndex>=d.BeginIndex&&d.CompleteIndex<original.Length,"Art instruction index outside frozen body");
            var first=original[d.BeginIndex];var last=original[d.CompleteIndex];
            if(d.Kind=="call")Require(first==last&&first.Operand is MethodReference&&first.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj,"Art call scope is not an original call");
            else Require(d.Kind is "region" or "metadata","Undeclared art scope kind");
            var begin=new List<Instruction>{Instruction.Create(OpCodes.Ldstr,d.Stage)};begin.AddRange(Asset(method,d));begin.Add(Instruction.Create(OpCodes.Call,Guard(module,IsOriginalContext(d)?"BeginOriginalContext":"Begin")));begin.Add(Instruction.Create(OpCodes.Stloc,ops[d]));
            if(d.Bytes is "array-argument" or "stream-argument")
            {begin.InsertRange(0,new[]{Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Call,Guard(module,d.Bytes=="array-argument"?"Bytes":"StreamBytes")),Instruction.Create(OpCodes.Stloc,byteCounts[d])});}
            InsertBefore(method,first,begin);
            var complete=new List<Instruction>();
            if(d.Bytes=="array-result")complete.AddRange(new[]{Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Call,Guard(module,"Bytes")),Instruction.Create(OpCodes.Stloc,byteCounts[d])});
            else Require(d.Bytes is "none" or "array-argument" or "stream-argument","Undeclared art byte source");
            complete.AddRange(new[]{Instruction.Create(OpCodes.Ldloc,ops[d]),Instruction.Create(OpCodes.Ldloc,byteCounts[d]),Instruction.Create(OpCodes.Ldc_I8,0L),Instruction.Create(OpCodes.Call,Guard(module,"Complete")),Instruction.Create(OpCodes.Ldloc,ops[d]),Instruction.Create(OpCodes.Call,Guard(module,"Dispose")),Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Stloc,ops[d])});
            InsertAfter(method,last,complete);
            if(d.Kind=="metadata")ReplaceMetadataNotice(module,method,original,d.CompleteIndex+1);
        }
        // Report an original caught failure before its existing cleanup/rethrow.
        // The original exception remains at the same handler-stack position.
        foreach(var e in handlers.Where(e=>e.HandlerType==ExceptionHandlerType.Catch&&body.ExceptionHandlers.Contains(e)))
        {
            var fail=new List<Instruction>{Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Isinst,exceptionType),Instruction.Create(OpCodes.Stloc,error)};
            foreach(var d in declarations.Reverse())fail.AddRange(new[]{Instruction.Create(OpCodes.Ldloc,ops[d]),Instruction.Create(OpCodes.Ldloc,error),Instruction.Create(OpCodes.Call,Guard(module,"Fail"))});
            InsertBefore(method,e.HandlerStart,fail);
        }
        // Enclose the actual original body. Original inner finally/catch regions
        // remain nested and run first; return values survive in an added local.
        var start=method.Name==".ctor"?original[5]:original[0];
        // Earlier Begin/bootstrap insertions at that original anchor belong in
        // the outer region; constructors keep their original base init outside.
        if(method.Name!=".ctor")start=body.Instructions[0];
        else while(start.Previous!=null&&start.Previous!=original[4])start=start.Previous;
        // Some original leaf methods have InitLocals=false. Initialize only
        // added diagnostic locals, preserving that original method-header flag
        // and every original local's initialization semantics.
        var initialize=new List<Instruction>();
        foreach(var d in declarations){initialize.Add(Instruction.Create(OpCodes.Ldnull));initialize.Add(Instruction.Create(OpCodes.Stloc,ops[d]));initialize.Add(Instruction.Create(OpCodes.Ldc_I8,0L));initialize.Add(Instruction.Create(OpCodes.Stloc,byteCounts[d]));}
        InsertBefore(method,start,initialize);
        start=initialize[0];
        VariableDefinition result=null;if(method.ReturnType.FullName!="System.Void"){result=new VariableDefinition(method.ReturnType);body.Variables.Add(result);}
        var finish=Instruction.Create(OpCodes.Nop);var catchStart=Instruction.Create(OpCodes.Stloc,error);var finallyStart=Instruction.Create(OpCodes.Nop);var end=Instruction.Create(OpCodes.Nop);
        foreach(var ret in original.Where(i=>i.OpCode==OpCodes.Ret))
        {
            if(result!=null){ret.OpCode=OpCodes.Stloc;ret.Operand=result;il.InsertAfter(ret,Instruction.Create(OpCodes.Leave,finish));}
            else{ret.OpCode=OpCodes.Leave;ret.Operand=finish;}
        }
        // Null old EH ends mean old end-of-method, not our appended handlers.
        foreach(var e in body.ExceptionHandlers){if(e.TryEnd==null)e.TryEnd=catchStart;if(e.HandlerEnd==null)e.HandlerEnd=catchStart;}
        il.Append(catchStart);foreach(var d in declarations.Reverse()){il.Append(Instruction.Create(OpCodes.Ldloc,ops[d]));il.Append(Instruction.Create(OpCodes.Ldloc,error));il.Append(Instruction.Create(OpCodes.Call,Guard(module,"Fail")));}il.Append(Instruction.Create(OpCodes.Rethrow));
        il.Append(finallyStart);foreach(var d in declarations.Reverse()){il.Append(Instruction.Create(OpCodes.Ldloc,ops[d]));il.Append(Instruction.Create(OpCodes.Call,Guard(module,"Dispose")));}il.Append(Instruction.Create(OpCodes.Endfinally));
        il.Append(end);il.Append(finish);if(result!=null)il.Append(Instruction.Create(OpCodes.Ldloc,result));il.Append(Instruction.Create(OpCodes.Ret));
        body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch){CatchType=exceptionType,TryStart=start,TryEnd=catchStart,HandlerStart=catchStart,HandlerEnd=finallyStart});
        body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally){TryStart=start,TryEnd=finallyStart,HandlerStart=finallyStart,HandlerEnd=end});
        body.MaxStackSize=Math.Max(body.MaxStackSize,12);
        // Every original short branch may now cross instrumentation. Widen only
        // its encoding, retaining the exact original branch target and condition.
        foreach(var i in body.Instructions)i.OpCode=i.OpCode.Code switch {Code.Br_S=>OpCodes.Br,Code.Brfalse_S=>OpCodes.Brfalse,Code.Brtrue_S=>OpCodes.Brtrue,Code.Beq_S=>OpCodes.Beq,Code.Bge_S=>OpCodes.Bge,Code.Bge_Un_S=>OpCodes.Bge_Un,Code.Bgt_S=>OpCodes.Bgt,Code.Bgt_Un_S=>OpCodes.Bgt_Un,Code.Ble_S=>OpCodes.Ble,Code.Ble_Un_S=>OpCodes.Ble_Un,Code.Blt_S=>OpCodes.Blt,Code.Blt_Un_S=>OpCodes.Blt_Un,Code.Bne_Un_S=>OpCodes.Bne_Un,Code.Leave_S=>OpCodes.Leave,_=>i.OpCode};
        if(recipe.Provider=="ByzantineTeamHeraldry")InsertBefore(method,start,new[]{Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Call,Guard(module,"Bootstrap"))});
        AssertProtectedArtProjection(method,original,declarations,protectedInstructions,protectedVariables,protectedHandlers,catchStart);
    }
    private static string BranchEncoding(OpCode value)=>value.Name.EndsWith(".s",StringComparison.Ordinal)&&value.OperandType==OperandType.ShortInlineBrTarget?value.Name.Substring(0,value.Name.Length-2):value.Name;
    private static void AssertProtectedArtProjection(MethodDefinition method,Instruction[] original,ArtDiagnostic[] declarations,Dictionary<Instruction,(OpCode OpCode,object Operand)> instructions,VariableDefinition[] variables,Dictionary<ExceptionHandler,(ExceptionHandlerType Kind,TypeReference Catch,Instruction TryStart,Instruction TryEnd,Instruction HandlerStart,Instruction HandlerEnd,Instruction Filter)> handlers,Instruction oldEnd)
    {
        var removed=new HashSet<Instruction>();
        var metadata=declarations.SingleOrDefault(d=>d.Kind=="metadata");
        if(metadata!=null)foreach(var i in original.Skip(metadata.CompleteIndex+1).Take((recipe.Provider=="ByzantinePreview"?378:503)-metadata.CompleteIndex))removed.Add(i);
        Instruction Project(Instruction target)
        {
            if(target==null||target==oldEnd)return null;
            while(target!=null&&!instructions.ContainsKey(target))target=target.Next;
            return target;
        }
        Require(method.Body.Variables.Take(variables.Length).SequenceEqual(variables),"Original art locals/type/order changed");
        foreach(var pair in instructions)
        {
            var i=pair.Key;var prior=pair.Value;
            if(removed.Contains(i)){Require(!method.Body.Instructions.Contains(i),"Metadata cap/log block remained");continue;}
            Require(method.Body.Instructions.Contains(i),"Protected original art instruction removed");
            if(prior.OpCode==OpCodes.Ret)continue; // exactly declared common return epilogue
            Require(BranchEncoding(prior.OpCode)==BranchEncoding(i.OpCode),"Protected art/native/renderer opcode changed");
            if(prior.Operand is Instruction target)Require(Project(i.Operand as Instruction)==target,"Original art branch target changed");
            else if(prior.Operand is Instruction[] targets)Require(i.Operand is Instruction[] actual&&actual.Select(Project).SequenceEqual(targets),"Original art switch routing changed");
            else Require(ReferenceEquals(prior.Operand,i.Operand)||Equals(prior.Operand,i.Operand),"Original art/native/renderer argument or operand changed");
        }
        foreach(var pair in handlers)
        {
            var prior=pair.Value;var actual=pair.Key;
            if(removed.Contains(prior.TryStart)){Require(!method.Body.ExceptionHandlers.Contains(actual),"Original first16-only logging handler remained");continue;}
            Require(method.Body.ExceptionHandlers.Contains(actual)&&actual.HandlerType==prior.Kind&&actual.CatchType==prior.Catch&&Project(actual.TryStart)==prior.TryStart&&Project(actual.TryEnd)==prior.TryEnd&&Project(actual.HandlerStart)==prior.HandlerStart&&Project(actual.HandlerEnd)==prior.HandlerEnd&&Project(actual.FilterStart)==prior.Filter,"Original art cleanup/rethrow exception region changed");
        }
    }
    private static void ReplaceMetadataNotice(ModuleDefinition module,MethodDefinition method,Instruction[] original,int first)
    {
        int last=module.Assembly.Name.Name=="ByzantinePreview"?378:503;var removed=original.Skip(first).Take(last-first+1).ToHashSet();
        Require(original[first].Operand is FieldReference field&&field.Name=="metadataNotices"&&original[first+2].OpCode==OpCodes.Ldc_I4_S&&(sbyte)original[first+2].Operand==16,"Original metadata first16 guard differs");
        var notice=method.Body.ExceptionHandlers.Single(e=>e.TryStart==original[first+4]&&removed.Contains(e.HandlerStart)&&e.HandlerEnd==original[last+1]);
        method.Body.ExceptionHandlers.Remove(notice);
        Require(!method.Body.Instructions.Where(i=>!removed.Contains(i)).Any(i=>i.Operand is Instruction t&&removed.Contains(t)||i.Operand is Instruction[] ts&&ts.Any(removed.Contains)),"Removed metadata block has an external entry");
        Require(!method.Body.ExceptionHandlers.Any(e=>removed.Contains(e.TryStart)||removed.Contains(e.TryEnd)||removed.Contains(e.HandlerStart)||removed.Contains(e.HandlerEnd)||removed.Contains(e.FilterStart)),"Removed metadata block overlaps a protected handler");
        InsertBefore(method,original[first],new[]{Instruction.Create(OpCodes.Ldstr,"metadata-published"),Instruction.Create(OpCodes.Call,Guard(module,"Summary"))});
        var il=method.Body.GetILProcessor();foreach(var i in removed)il.Remove(i);
    }

    private static void Verify(ModuleDefinition original, ModuleDefinition candidate, bool report)
    {
        using var input = ModuleDefinition.ReadModule(arguments[2], read); Apply(input);
        using var stream = new MemoryStream(); input.Write(stream); stream.Position = 0; using var expected = ModuleDefinition.ReadModule(stream, read);
        string info=(string)InformationalVersion(candidate).ConstructorArguments[0].Value;
        if(recipe.ArtEvidenceIntegration)
        {
            Require(info==recipe.AfterInformationalVersion,"Approved art informational version changed");
            InformationalVersion(candidate).ConstructorArguments[0]=new CustomAttributeArgument(candidate.TypeSystem.String,(string)InformationalVersion(original).ConstructorArguments[0].Value);
        }
        bool originalModule;
        try{originalModule=Metadata.ModuleSig(original,recipe.VersionKind=="library")==Metadata.ModuleSig(candidate,recipe.VersionKind=="library");}
        finally{if(recipe.ArtEvidenceIntegration)InformationalVersion(candidate).ConstructorArguments[0]=new CustomAttributeArgument(candidate.TypeSystem.String,info);}
        Require(originalModule&&Metadata.ModuleSig(expected)==Metadata.ModuleSig(candidate),"Original module/assembly identity or explicitly approved file/informational version metadata changed");
        Require(expected.AssemblyReferences.Select(Metadata.AssemblySig).SequenceEqual(candidate.AssemblyReferences.Select(Metadata.AssemblySig)), "Managed reference inventory differs from original plus explicitly approved Heraldry SE/BepInEx references");
        Require(original.AssemblyReferences.Select(Metadata.AssemblySig).SequenceEqual(candidate.AssemblyReferences.Take(original.AssemblyReferences.Count).Select(Metadata.AssemblySig)),"Original managed reference order/identity changed");
        Require(expected.ModuleReferences.Select(r => r.Name).SequenceEqual(candidate.ModuleReferences.Select(r => r.Name)), "Native import inventory changed");
        Require(original.Resources.Select(Metadata.ResourceSig).SequenceEqual(candidate.Resources.Select(Metadata.ResourceSig)), "Original resources changed");
        Require(original.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier).SequenceEqual(candidate.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier)), "Exported type inventory changed");
        var et = Types(expected.Types).ToArray(); var ct = Types(candidate.Types).ToArray();
        Require(et.Select(t => t.FullName).SequenceEqual(ct.Select(t => t.FullName)), "Type inventory/order changed");
        var originals = Types(original.Types).ToDictionary(t => t.FullName); int preserved=0,changed=0,injected=0;
        var allowedChanges=recipe.Edits.Select(e=>e.Method).Concat(recipe.Bodies.Select(e=>e.Method)).Concat(recipe.ArtDiagnostics.Select(e=>e.Method)).Concat(recipe.ArtBootstraps.Select(e=>e.Method)).ToHashSet(StringComparer.Ordinal);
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
                    Require(Metadata.MethodSig(old)==Metadata.MethodSig(a),"Original method signature/API/native contract changed: "+old.FullName);
                    if (Metadata.Body(old)==Metadata.Body(a)) preserved++;
                    else{Require(allowedChanges.Contains(old.FullName),"Undeclared original/stat/native-hook/renderer body changed: "+old.FullName);changed++;}
                }
                else injected++;
            }
            if(originals.TryGetValue(x.FullName,out var oldType)) Require(oldType.MetadataToken==y.MetadataToken && oldType.Fields.Select(f=>f.MetadataToken).SequenceEqual(y.Fields.Select(f=>f.MetadataToken)) && oldType.Properties.Select(p=>p.MetadataToken).SequenceEqual(y.Properties.Select(p=>p.MetadataToken)) && oldType.Events.Select(e=>e.MetadataToken).SequenceEqual(y.Events.Select(e=>e.MetadataToken)) && Metadata.TypeSig(oldType,true)==Metadata.TypeSig(y,true), "Original type/field/property/event token/layout/API changed");
        }
        Require(changed==allowedChanges.Count, "Changed original method scope differs");
        Require(!candidate.AssemblyReferences.Any(r=>r.Name==compiled.Assembly.Name.Name), "Helper assembly dependency escaped injection");
        if(report)
        {
            Write(arguments[6],new {schema="troop_dds_transform_scope/1",result="PASS",recipe.Provider, beforeSHA256=Hash(arguments[2]),afterSHA256=Hash(arguments[3]),helperSHA256=Hash(arguments[4]),recipeSHA256=Hash(arguments[5]),recipe.AssetContractSHA256,recipe.BeforeVersion,recipe.AfterVersion,recipe.VersionKind,assetConversionComplete,currentInstallationStackOnly=currentPreservationContext,changedOriginalMethods=changed,preservedMethods=preserved,injectedMethods=injected,allowedOperandEdits=recipe.Edits,allowedBodyTemplates=recipe.Bodies,allowedArtDiagnostics=recipe.ArtDiagnostics,allowedOriginalArtTimeContexts=recipe.ArtDiagnostics.Where(IsOriginalContext).ToArray(),originalArtTimeContextAllocationSHA256=OriginalContextAllocationSHA256,allowedOwnerBootstraps=recipe.ArtBootstraps,diagnosticTickReadiness=false,approvedBorderIlChanges=recipe.Provider=="ByzantineBorderRiderActions"?new {cachePayloadExpression="PayloadBytes(colour)+PayloadBytes(mask)",originalBudgetInstructionIndices="105..114",materialOwnershipBeforeSetters=true,originalMaterialStoreIndex=128,originalRegistrationInstructionIndices="150..153",trimLruInUseBodyPreserved=true}:null,allowedMetadataChanges=new {pluginSeMinimumVersion=recipe.VersionKind=="plugin"?"2.14.2":null,heraldrySeReferenceAdded=recipe.AddSeReference,heraldryBepInExReferenceAdded=recipe.AddBepInExReference,fileVersion=recipe.VersionKind=="library"?recipe.AfterVersion:null,informationalVersion=recipe.VersionKind=="library"||recipe.ArtEvidenceIntegration?recipe.AfterInformationalVersion:null},allowedNativeAdditions=candidate.ModuleReferences.Where(r=>!original.ModuleReferences.Any(x=>x.Name==r.Name)).Select(r=>r.Name),originalDefinitionTokensLayoutsApiResourcesPreserved=true,managedReferencesPreservedExceptExplicitHeraldrySeBepInEx=true,originalStaticInitializersAndGameNativeHooksPreserved=true,originalTokensLayoutsApiMetadataResourcesReferencesPreserved=true,originalStaticInitializersAndNativeHooksPreserved=true,exactInjectedAndReusedSourceVerified=true,liveAcceptance="PENDING"});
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
        var replacement=new CustomAttribute(ctor);replacement.ConstructorArguments.Add(new CustomAttributeArgument(module.TypeSystem.String,"000shcdese"));replacement.ConstructorArguments.Add(new CustomAttributeArgument(module.TypeSystem.String,"2.14.2"));
        owner.CustomAttributes[owner.CustomAttributes.IndexOf(prior)]=replacement;
    }

    private static void NegativeControls(ModuleDefinition baseline)
    {
        Reject(baseline,"silent-baseline");
        foreach(string fault in new[]{"approved-operand","unrelated-method","static-initializer","original-layout","version","injected-body","reference","resource","native-import","source-body"})
        {
            using var candidate=ModuleDefinition.ReadModule(arguments[3],read);
            if(fault=="approved-operand") { var m=Method(candidate,recipe.Edits.Length>0?recipe.Edits[0].Method:recipe.Bodies[0].Method);m.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop)); }
            if(fault=="unrelated-method") Types(candidate.Types).SelectMany(t=>t.Methods).First(m=>m.HasBody&&!recipe.Edits.Any(e=>e.Method==m.FullName)&&!recipe.Bodies.Any(e=>e.Method==m.FullName)&&!recipe.ArtDiagnostics.Any(e=>e.Method==m.FullName)&&!recipe.ArtBootstraps.Any(e=>e.Method==m.FullName)&&m.DeclaringType.Namespace!="ByzantineTroopDds").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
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
        if(recipe.ArtEvidenceIntegration)
        {
            var diagnostics=recipe.ArtDiagnostics;var bootstraps=recipe.ArtBootstraps;
            foreach(var d in diagnostics.Where(IsOriginalContext))
            {
                Require(IsOriginalContext(recipe.Provider,recipe.BeforeSHA256,d),"Approved original context not selected");
                var mutations=new[]{d with{Method=d.Method+"/unapproved"},d with{Token=d.Token+1},d with{BeforeBodySHA256=new string('0',64)},d with{Kind=d.Kind=="call"?"region":"call"},d with{BeginIndex=d.BeginIndex+1},d with{CompleteIndex=d.CompleteIndex+1},d with{Stage="material-looking-unapproved"},d with{Asset="unapproved"},d with{Bytes="unapproved"}};
                Require(mutations.All(x=>!IsOriginalContext(recipe.Provider,recipe.BeforeSHA256,x))&&!IsOriginalContext("foreign-provider",recipe.BeforeSHA256,d)&&!IsOriginalContext(recipe.Provider,new string('0',64),d),"Time context selected an incomplete/unapproved original tuple");
            }
            Require(diagnostics.Where(d=>!IsOriginalContext(d)).All(d=>!IsOriginalContext(recipe.Provider,recipe.BeforeSHA256,d)),"Ordinary metadata/keep/hash scope granted time context");
            Console.WriteLine("PASS exact-original-art-context-tuples");
            using(var omittedContext=ModuleDefinition.ReadModule(arguments[3],read))
            {
                var call=Types(omittedContext.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.DeclaringType.Namespace!="ByzantineTroopDds").SelectMany(m=>m.Body.Instructions).First(i=>i.Operand is MethodReference mr&&mr.FullName=="ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::BeginOriginalContext(System.String,System.String)");
                call.Operand=Guard(omittedContext,"Begin");Reject(omittedContext,"original-context-omitted");
            }
            using(var arbitraryContext=ModuleDefinition.ReadModule(arguments[3],read))
            {
                var call=Types(arbitraryContext.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.DeclaringType.Namespace!="ByzantineTroopDds").SelectMany(m=>m.Body.Instructions).First(i=>i.Operand is MethodReference mr&&mr.FullName=="ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::Begin(System.String,System.String)");
                call.Operand=Guard(arbitraryContext,"BeginOriginalContext");Reject(arbitraryContext,"original-context-unallocated");
            }
            foreach(string fault in new[]{"time-type-extra-state","time-type-extra-nested","time-body","time-private-field","time-generic-context","time-guard-observation"})
            {
                using var helper=ModuleDefinition.ReadModule(arguments[4],read);
                var guard=Types(helper.Types).Single(t=>t.FullName=="ByzantineTroopDds.ArtScopeGuard");
                var time=Types(helper.Types).Single(t=>t.FullName=="ByzantineTroopDds.ArtTimeCapability");
                var metadata=Types(helper.Types).Single(t=>t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata");
                var context=guard.Methods.Single(m=>m.Name=="BeginOriginalContext");
                if(fault=="time-type-extra-state")time.Fields.Add(new FieldDefinition("unexpected",FieldAttributes.Private|FieldAttributes.Static,helper.TypeSystem.Int64));
                if(fault=="time-type-extra-nested")Types(helper.Types).Single(t=>t.FullName=="ByzantineTroopDds.IArtTimeMetadata").NestedTypes.Add(new TypeDefinition("","Unapproved",TypeAttributes.NestedPrivate,helper.TypeSystem.Object));
                if(fault=="time-body")time.Methods.Single(m=>m.Name=="TryBindCore").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
                if(fault=="time-private-field")metadata.Methods.Single(m=>m.Name=="Validate").Body.Instructions.First(i=>i.OpCode==OpCodes.Ldstr&&(string)i.Operand=="_lazy").Operand="_unapproved";
                if(fault=="time-generic-context")guard.Methods.Single(m=>m.Name=="Begin").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Call,context.Body.Instructions.First(i=>i.Operand is MethodReference mr&&mr.Name=="ObserveOriginalArtContext").Operand as MethodReference));
                if(fault=="time-guard-observation"){var call=context.Body.Instructions.First(i=>i.Operand is MethodReference mr&&mr.Name=="ObserveOriginalArtContext");call.OpCode=OpCodes.Nop;call.Operand=null;}
                refused=false;try{HelperMerge.ValidateTimeCapability(helper);HelperMerge.ValidateArtGuard(helper);}catch(InvalidDataException){refused=true;}
                Require(refused,"Accepted original-context/time helper mutation: "+fault);Console.WriteLine("PASS rejects "+fault);
            }

            foreach(string fault in new[]{"scope-index","scope-stage","scope-original-body","missing-scope","tick-readiness","undeclared-managed-reference","informational-version"})
            {
                bool savedBep=recipe.AddBepInExReference;string savedInfo=recipe.AfterInformationalVersion;refused=false;
                try
                {
                    if(fault=="scope-index")recipe.ArtDiagnostics=diagnostics.Select((d,n)=>n==0?d with{BeginIndex=d.BeginIndex+1}:d).ToArray();
                    if(fault=="scope-stage")recipe.ArtDiagnostics=diagnostics.Select((d,n)=>n==0?d with{Stage="pretend-ready"}:d).ToArray();
                    if(fault=="scope-original-body")recipe.ArtDiagnostics=diagnostics.Select((d,n)=>n==0?d with{BeforeBodySHA256=new string('0',64)}:d).ToArray();
                    if(fault=="missing-scope")recipe.ArtDiagnostics=diagnostics.Skip(1).ToArray();
                    if(fault=="tick-readiness")
                    {
                        if(bootstraps.Length>0)recipe.ArtBootstraps=bootstraps.Select((d,n)=>n==0?d with{Ready=true}:d).ToArray();
                        else recipe.ArtBootstraps=new[]{new ArtBootstrap(diagnostics[0].Method,diagnostics[0].Token,diagnostics[0].BeforeBodySHA256,0,true)};
                    }
                    if(fault=="undeclared-managed-reference")recipe.AddBepInExReference=!savedBep;
                    if(fault=="informational-version")recipe.AfterInformationalVersion="99+unreviewed";
                    ValidateArtDeclaration(baseline);
                }
                catch(InvalidDataException){refused=true;}
                finally{recipe.ArtDiagnostics=diagnostics;recipe.ArtBootstraps=bootstraps;recipe.AddBepInExReference=savedBep;recipe.AfterInformationalVersion=savedInfo;}
                Require(refused,"Accepted art declaration mutation: "+fault);Console.WriteLine("PASS rejects "+fault);
            }
            using var missingComplete=ModuleDefinition.ReadModule(arguments[3],read);
            var completed=Method(missingComplete,diagnostics[0].Method).Body.Instructions.First(i=>i.Operand is MethodReference mr&&mr.DeclaringType.FullName=="ByzantineTroopDds.ArtScopeGuard"&&mr.Name=="Complete");
            completed.OpCode=OpCodes.Nop;completed.Operand=null;Reject(missingComplete,"missing-publication-complete");
            using var leakedReady=ModuleDefinition.ReadModule(arguments[3],read);
            var bootstrap=Types(leakedReady.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).First(i=>i.Operand is MethodReference mr&&mr.DeclaringType.FullName=="ByzantineTroopDds.ArtScopeGuard"&&mr.Name is "Bootstrap" or "BootstrapOwner");
            Require(bootstrap.Previous.OpCode==OpCodes.Ldc_I4_0,"Original art bootstrap readiness is not explicit false");bootstrap.Previous.OpCode=OpCodes.Ldc_I4_1;Reject(leakedReady,"unproven-live-tick-bootstrap");
            foreach(string fault in new[]{"guard-extra-state","guard-field-type","guard-field-access","guard-field-initializer","guard-cctor","guard-extra-method","guard-writable-property","guard-getter-mutation","guard-recursive-fault-emitter"})
            {
                // Fresh compiled-source metadata only; neither source files nor
                // candidate assemblies are overwritten by these controls.
                using var helper=ModuleDefinition.ReadModule(arguments[4],read);
                var guard=Types(helper.Types).Single(t=>t.FullName=="ByzantineTroopDds.ArtScopeGuard");
                if(fault=="guard-extra-state")guard.Fields.Add(new FieldDefinition("unexpected",FieldAttributes.Private|FieldAttributes.Static,helper.TypeSystem.Int64));
                if(fault=="guard-field-type")guard.Fields[0].FieldType=helper.TypeSystem.Byte;
                if(fault=="guard-field-access")guard.Fields[0].Attributes=(guard.Fields[0].Attributes&~FieldAttributes.FieldAccessMask)|FieldAttributes.Public;
                if(fault=="guard-field-initializer")guard.Fields[0].InitialValue=new byte[]{1};
                if(fault is "guard-cctor" or "guard-extra-method")
                {
                    var m=new MethodDefinition(fault=="guard-cctor"?".cctor":"Unexpected",MethodAttributes.Private|MethodAttributes.Static|MethodAttributes.HideBySig|(fault=="guard-cctor"?MethodAttributes.SpecialName|MethodAttributes.RTSpecialName:0),helper.TypeSystem.Void);
                    m.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));guard.Methods.Add(m);
                }
                if(fault=="guard-writable-property")guard.Properties[0].SetMethod=guard.Properties[0].GetMethod;
                if(fault=="guard-getter-mutation")guard.Properties[0].GetMethod.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
                if(fault=="guard-recursive-fault-emitter")guard.Methods.Single(m=>m.Name=="RecordFault").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Call,guard.Methods.Single(m=>m.Name=="RecordFault")));
                refused=false;try{HelperMerge.ValidateArtGuard(helper);}catch(InvalidDataException){refused=true;}
                Require(refused,"Accepted guard source mutation: "+fault);Console.WriteLine("PASS rejects "+fault);
            }
        }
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
        Write(output,new {schema="troop_dds_il_audit/1",provider=module.Assembly.Name.Name,sha256=Hash(path),pluginVersion=plugin == null ? null : (string)plugin.ConstructorArguments[2].Value,dependencies=Types(module.Types).SelectMany(t=>t.CustomAttributes).Where(a=>a.AttributeType.FullName=="BepInEx.BepInDependency").Select(a=>new {constructor=a.Constructor.FullName,arguments=a.ConstructorArguments.Select(v=>new {type=v.Type.FullName,value=v.Value})}),assemblyVersion=module.Assembly.Name.Version.ToString(),assemblyVersionAttributes=module.Assembly.CustomAttributes.Where(a=>a.AttributeType.FullName.Contains("Version",StringComparison.Ordinal)).Select(a=>new {type=a.AttributeType.FullName,arguments=a.ConstructorArguments.Select(v=>v.Value)}),assemblyReferences=module.AssemblyReferences.Select(Metadata.AssemblySig),recommendedArtDiagnostics=DiagnosticPlans(module),recommendedArtBootstraps=BootstrapPlans(module),recommendedArtNoticeBodies=Types(module.Types).SelectMany(t=>t.Methods).Where(m=>m.DeclaringType.FullName=="ByzantineStartupArt.DeferredArt"&&m.Name is "ReadyNotice" or "FailureNotice").Select(m=>new {method=m.FullName,token=m.MetadataToken.ToInt32(),beforeBodySHA256=BodyHash(m),templateName=m.Name=="ReadyNotice"?"DeferredReadyNotice":"DeferredFailureNotice"}),methods=Types(module.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&(Methods.Contains(m.DeclaringType.FullName+"::"+m.Name)||ArtMethods.Contains(m.DeclaringType.FullName+"::"+m.Name)||OwnerAwake.Values.Contains(m.FullName))).Select(m=>new {method=m.FullName,token=m.MetadataToken.ToInt32(),bodySHA256=BodyHash(m),instructions=m.Body.Instructions.Select((i,index)=>new {index,offset=i.Offset,opCode=i.OpCode.Name,operand=Operand(i.Operand)}),body=Metadata.Body(m)})});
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
        public bool ArtEvidenceIntegration{get;set;} public bool AddBepInExReference{get;set;} public ArtDiagnostic[] ArtDiagnostics{get;set;}=Array.Empty<ArtDiagnostic>();public ArtBootstrap[] ArtBootstraps{get;set;}=Array.Empty<ArtBootstrap>();
        public string OriginalArtBaselinePath{get;set;}="";public string OriginalArtBaselineIndexSHA256{get;set;}="";public string InstallationStackBaselinePath{get;set;}="";public string InstallationStackBaselineIndexSHA256{get;set;}="";public string InstallationStackBaselineSchema{get;set;}="";
        public string Schema{get;set;}="";public bool AddSeReference{get;set;} public string VersionKind{get;set;}="plugin";public string BeforeInformationalVersion{get;set;}="";public string AfterInformationalVersion{get;set;}="";public string Provider{get;set;}="";public string BeforeSHA256{get;set;}="";public string BeforeVersion{get;set;}="";public string AfterVersion{get;set;}="";public string Target{get;set;}="";public string HelperSHA256{get;set;}="";public string HelperAssemblyName{get;set;}="";public Dictionary<string,string> Dependencies{get;set;}=new();public string AssetContractPath{get;set;}="";public string AssetContractSHA256{get;set;}="";public string AssetContractSchema{get;set;}="";public Edit[] Edits{get;set;}=Array.Empty<Edit>();public BodyChange[] Bodies{get;set;}=Array.Empty<BodyChange>();
    }
    private sealed record Edit(string Method,int Token,int Index,int Offset,string OpCode,string Before,string Kind,string After);
    private sealed record BodyChange(string Method,int Token,string BeforeBodySHA256,string TemplateMethod);
    private sealed record ArtDiagnostic(string Method,int Token,string BeforeBodySHA256,string Kind,int BeginIndex,int CompleteIndex,string Stage,string Asset,string Bytes);
    private sealed record OriginalArtContext(string Provider,string ModuleSHA256,ArtDiagnostic Diagnostic);
    private sealed record ArtBootstrap(string Method,int Token,string BeforeBodySHA256,int Index,bool Ready);
}

