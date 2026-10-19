using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

internal static class Program
{
    internal const string Baseline = "b7015cd7476f0022fdfaed2bcdcac44fdca03caf1cdb7d3842413ceac140ee69";
    internal const string OriginalManifest = "a33678a6903d0365542024b742ca048a933a5d1d30f05a20c55cc2368803174f";
    internal const string TransportManifest = "27a752cdaff41313c6ecd0ea88a8fbd57ce5becc0779b2bafe1cfe45829125e6";
    internal const string FrameHash = "7e02f66e36c0d63165e30b050afbc065320341bbefb85602c96ed10c9b149514";
    internal const string SocketHash = "0e10b1839e543ec910490d46aa4797e9b4b9e92ae92a81062d0d1153e1e8ffd7";
    internal const string MappingHash = "a9faac75f7bcd9c5c90c58708043ad4ef9d25e016e3e6e84b14db661dd323a57";
    internal const string Constructor = "System.Void ByzantineUnits.FireSiphonerFlames::.ctor(BepInEx.Logging.ManualLogSource,ByzantineUnits.UnitPlacement,System.String)";
    private const string TypeName = "ByzantineUnits.FireSiphonerFlames";
    private const string BeforeVersion = "0.1.72", AfterVersion = "0.1.73";
    private const string ConstructorBody = "f92e18640d03f17f7c814b0369718d659d81158f073c06c2ea6a994989ad50fd";
    private const string OriginalUnits = "178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec";
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = true };
    private static ReaderParameters reader;

    internal static int Main(string[] args)
    {
        Require(args.Length >= 4, "inspect <before> <game> <out>; patch|verify|test <before> <candidate> <recipe> <game> <out>");
        string mode = args[0], beforePath = Path.GetFullPath(args[1]);
        Require(mode is "inspect" or "patch" or "verify" or "test", "Unknown repair mode");
        Require(args.Length == (mode == "inspect" ? 4 : 6), "Repair argument count differs");
        string game = Path.GetFullPath(args[mode == "inspect" ? 2 : 4]);
        void OutsideGame(string path) => Require(!Path.GetFullPath(path).StartsWith(game.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase), "Repair outputs must remain outside the game");
        OutsideGame(args[^1]);
        if (mode != "inspect") OutsideGame(args[2]);
        var resolver = new DefaultAssemblyResolver();
        foreach (string relative in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            resolver.AddSearchDirectory(Path.Combine(game, relative));
        reader = new ReaderParameters { AssemblyResolver = resolver, InMemory = true, ReadSymbols = false };
        string beforeSHA = Hash(beforePath);
        if (mode == "inspect") Require(beforeSHA == Baseline, "Canonical inspection requires exact b701 DDS baseline");
        using var before = ModuleDefinition.ReadModule(beforePath, reader);
        var method = Ctor(before); var instruction = method.Body.Instructions.Single(i => i.OpCode == OpCodes.Ldstr && Equals(i.Operand, OriginalManifest.ToUpperInvariant()));
        if (mode == "inspect")
        {
            byte[] socketBytes = before.Resources.OfType<EmbeddedResource>().Single(r => r.Name == "ByzantineUnits.FireSockets").GetResourceData();
            Write(args[3], new { schema = "fire_manifest_operand_inspection/1", baselineSHA256 = Baseline,
                method = method.FullName, token = method.MetadataToken.ToInt32(), bodySHA256 = BodyHash(method),
                instructionIndex = method.Body.Instructions.IndexOf(instruction), instructionOffset = instruction.Offset,
                opcode = instruction.OpCode.Name, oldOperand = instruction.Operand,
                fieldToken = PinField(before).MetadataToken.ToInt32(), fieldConstant = PinField(before).Constant,
                pluginVersion = Plugin(before).ConstructorArguments[2].Value,
                socketSHA256 = ResourceHash(before), socketBytes = socketBytes.Length,
                socketLFNormalizedSHA256 = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(socketBytes).Replace("\r\n", "\n")))).ToLowerInvariant(),
                candidateOrInstallAccepted = false });
            return 0;
        }
        string candidatePath = Path.GetFullPath(args[2]), recipePath = Path.GetFullPath(args[3]);
        Require(beforePath != candidatePath, "Candidate must not overwrite baseline");
        var recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(recipePath), Json);
        ValidateRecipe(recipe);
        Require(beforeSHA == recipe.BeforeSHA256, "Exact recipe-bound input DLL required");
        ValidateTransform(recipe); ValidateArt(recipe); ValidateBefore(before, recipe);
        var inputPins = recipe.Inputs.Concat(new[] { recipe.TransformReceipt, recipe.TransformScope }).Select(p => new { p.Path, sha256 = Hash(p.Path), bytes = new FileInfo(p.Path).Length }).ToArray();
        if (mode == "patch")
        {
            Require(!File.Exists(candidatePath), "Use a fresh candidate path");
            using var changed = ModuleDefinition.ReadModule(beforePath, reader);
            Apply(changed, recipe); Directory.CreateDirectory(Path.GetDirectoryName(candidatePath));
            WritePreservingTokens(changed, beforePath, candidatePath);
        }
        using var actual = ModuleDefinition.ReadModule(candidatePath, reader);
        var counts = Verify(beforePath, actual, recipe);
        var negatives = mode == "test" ? NegativeControls(beforePath, candidatePath, recipe) : Array.Empty<string>();
        Require(Hash(beforePath) == recipe.BeforeSHA256, "Baseline changed during repair");
        Require(inputPins.All(p => Hash(p.Path) == p.sha256 && new FileInfo(p.Path).Length == p.bytes), "Repair metadata input changed");
        Write(args[5], new { schema = "fire_manifest_pin_scope/1", result = "PASS", mode,
            beforeSHA256 = recipe.BeforeSHA256, afterSHA256 = Hash(candidatePath), recipeSHA256 = Hash(recipePath),
            beforeVersion = BeforeVersion, afterVersion = AfterVersion,
            allowedChanges = new[] { "Exact constructor ldstr manifest hash", "AtlasHash literal field constant", "BepInPlugin version third argument" },
            originalManifestSHA256 = OriginalManifest, transportedManifestSHA256 = TransportManifest,
            frameSHA256 = FrameHash, socketResourceSHA256 = ResourceHash(actual),
            counts = new { counts.types, counts.methods, counts.fields, counts.resources },
            exactExpectedModuleVerified = true, originalDefinitionTokensPreserved = true,
            allOtherMethodsMetadataResourcesReferencesNativeAndAudioPreserved = true,
            negativeControls = negatives, inputPins,
            committedSourceAccepted = false, candidateOnly = true, gameStartedOrModified = false,
            limits = "Static exact-delta proof; no native startup, visual, gameplay, audio or installation acceptance." });
        Console.WriteLine($"PASS {mode}: exact constructor/constant/version delta; {counts.methods} method bodies checked; {negatives.Length} negative controls.");
        return 0;
    }

    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
    private static MethodDefinition Ctor(ModuleDefinition m) => Types(m.Types).SelectMany(t => t.Methods).Single(x => x.FullName == Constructor);
    private static FieldDefinition PinField(ModuleDefinition m) => Types(m.Types).Single(t => t.FullName == TypeName).Fields.Single(f => f.Name == "AtlasHash");
    private static CustomAttribute Plugin(ModuleDefinition m) => Types(m.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
    private static string Hash(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
    private static string BodyHash(MethodDefinition m) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(Metadata.Body(m)))).ToLowerInvariant();
    private static string ResourceHash(ModuleDefinition m) => Convert.ToHexString(SHA256.HashData(m.Resources.OfType<EmbeddedResource>().Single(r => r.Name == "ByzantineUnits.FireSockets").GetResourceData())).ToLowerInvariant();
    private static void Require(bool value, string message) { if (!value) throw new InvalidDataException(message); }
    private static void Write(string path, object value)
    {
        Require(!File.Exists(path), "Use a fresh repair report path");
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
        File.WriteAllText(path, JsonSerializer.Serialize(value, Json) + "\n");
    }
    private static void ValidateRecipe(Recipe r)
    {
        Require(r != null && r.Schema == "fire_manifest_pin_recipe/1" && r.BeforeSHA256?.Length == 64 && r.BeforeSHA256.All(Uri.IsHexDigit) && r.BeforeSHA256 == r.BeforeSHA256.ToLowerInvariant(), "Exact input-bound fire manifest repair recipe required");
        Require(r.Method == Constructor && r.OpCode == "ldstr" && r.Old == OriginalManifest.ToUpperInvariant() && r.New == TransportManifest.ToUpperInvariant(), "Exact closed constructor/hash change required");
        Require(r.BeforeVersion == BeforeVersion && r.AfterVersion == AfterVersion && r.UpdateLiteralField, "Explicit field and version scope required");
        Require(r.Token == 100663606 && r.BeforeBodySHA256 == ConstructorBody && r.InstructionIndex == 36 && r.InstructionOffset == 128 && r.FieldToken == 67109294, "Independently captured canonical constructor selector required");
        Require(r.Inputs.Length == 5 && r.Inputs.Select(p => p.Role).Order().SequenceEqual(new[] { "mapping", "newFrames", "newManifest", "oldFrames", "oldManifest" }.Order()), "Exact five metadata inputs required");
        foreach (var p in r.Inputs) Require(Path.IsPathFullyQualified(p.Path) && Hash(p.Path) == p.SHA256 && new FileInfo(p.Path).Length == p.Bytes, "Pinned repair input differs: " + p.Role);
        foreach (var p in new[] { r.TransformReceipt, r.TransformScope })
            Require(p != null && Path.IsPathFullyQualified(p.Path) && Hash(p.Path) == p.SHA256 && new FileInfo(p.Path).Length == p.Bytes, "Pinned transform receipt/scope required");
    }
    private static void ValidateTransform(Recipe r)
    {
        var receipt = JsonNode.Parse(File.ReadAllBytes(r.TransformReceipt.Path));
        var scope = JsonNode.Parse(File.ReadAllBytes(r.TransformScope.Path));
        const string target = "BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll";
        Require((string)receipt["schema"] == "troop_dds_transform_release/1" && (string)receipt["mode"] == "build" && (bool)receipt["deployable"], "Genuine existing transform build receipt required");
        Require((string)receipt["assetContractSHA256"] == MappingHash && (string)scope["AssetContractSHA256"] == MappingHash, "Exact accepted transport mapping required");
        var provider = receipt["providers"].AsArray().Single(p => (string)p["target"] == target);
        Require((string)provider["beforeSHA256"] == OriginalUnits && (string)provider["afterSHA256"] == r.BeforeSHA256 && (string)provider["scopeSHA256"] == r.TransformScope.SHA256, "Transform input/provider/scope identity differs");
        Require((string)scope["schema"] == "troop_dds_transform_scope/1" && (string)scope["result"] == "PASS" && (string)scope["Provider"] == "ByzantineUnits", "Actual Units transform scope required");
        Require((string)scope["beforeSHA256"] == OriginalUnits && (string)scope["afterSHA256"] == r.BeforeSHA256 && (string)scope["BeforeVersion"] == "0.1.71" && (string)scope["AfterVersion"] == BeforeVersion, "Exact existing transform baseline/version required");
        Require((string)scope["recipeSHA256"] == (string)provider["recipeSHA256"] && (string)scope["helperSHA256"] == (string)provider["helperSHA256"], "Transform helper/recipe joins differ");
        Require((bool)scope["originalTokensLayoutsApiMetadataResourcesReferencesPreserved"] && (bool)scope["originalStaticInitializersAndNativeHooksPreserved"] && (bool)scope["exactInjectedAndReusedSourceVerified"], "Transform preservation scope not qualified");
        // Receipt authenticity/current helper source admission remains Root's separate integration gate.
    }
    private static void ValidateArt(Recipe r)
    {
        var paths = r.Inputs.ToDictionary(p => p.Role, p => p.Path);
        Require(Hash(paths["oldManifest"]) == OriginalManifest && Hash(paths["newManifest"]) == TransportManifest && Hash(paths["mapping"]) == MappingHash, "Reviewed manifest/map pin differs");
        Require(Hash(paths["oldFrames"]) == FrameHash && Hash(paths["newFrames"]) == FrameHash, "Exact unchanged frame geometry required");
        var old = JsonNode.Parse(File.ReadAllBytes(paths["oldManifest"])).AsObject();
        var current = JsonNode.Parse(File.ReadAllBytes(paths["newManifest"])).AsObject();
        var oldPages = old["pages"].DeepClone().AsArray(); var newPages = current["pages"].DeepClone().AsArray();
        old.Remove("pages"); current.Remove("pages");
        Require(JsonNode.DeepEquals(old, current), "Nozzle source provenance/frame/scale metadata changed");
        Require(oldPages.Count == 2 && newPages.Count == 2, "Exact two-page Fire atlas required");
        var map = JsonNode.Parse(File.ReadAllBytes(paths["mapping"])).AsObject();
        var rows = map["files"].AsArray().ToDictionary(x => (string)x["target"]);
        const string root = "BepInEx/plugins/ByzantineUnits/units/FireSiphoner/body_arab_grenadier/";
        for (int i = 0; i < 2; i++)
        {
            var a = oldPages[i].DeepClone().AsObject(); var b = newPages[i].DeepClone().AsObject();
            foreach (var pair in new[] { ("name", "sha256", ""), ("mask", "maskSha256", "_m") })
            {
                var row = rows[root + $"page{i}{pair.Item3}.dds"];
                Require((string)a[pair.Item1] == $"page{i}{pair.Item3}.png" && (string)b[pair.Item1] == $"page{i}{pair.Item3}.dds", "Exact page transport names differ");
                Require(((string)a[pair.Item2]).ToLowerInvariant() == (string)row["oldSHA256"] && ((string)b[pair.Item2]).ToLowerInvariant() == (string)row["newSHA256"], "Page source/transport identity differs");
                Require((int)a["width"] == (int)row["logicalWidth"] && (int)a["height"] == (int)row["logicalHeight"] && (int)b["width"] == (int)row["width"] && (int)b["height"] == (int)row["height"], "Nozzle atlas geometry changed");
                a.Remove(pair.Item1); a.Remove(pair.Item2); b.Remove(pair.Item1); b.Remove(pair.Item2);
            }
            Require(JsonNode.DeepEquals(a, b), "Nontransport page metadata changed");
        }
    }
    private static void ValidateBefore(ModuleDefinition m, Recipe r)
    {
        var method = Ctor(m); var field = PinField(m);
        Require(method.MetadataToken.ToInt32() == r.Token && BodyHash(method) == r.BeforeBodySHA256, "Constructor token/body differs");
        Require(field.MetadataToken.ToInt32() == r.FieldToken && field.IsLiteral && Equals(field.Constant, r.Old), "Literal field baseline differs");
        Require((string)Plugin(m).ConstructorArguments[2].Value == r.BeforeVersion && ResourceHash(m) == SocketHash, "Plugin/socket baseline differs");
        Require(r.InstructionIndex >= 0 && r.InstructionIndex < method.Body.Instructions.Count, "Instruction index outside constructor");
        var i = method.Body.Instructions[r.InstructionIndex];
        Require(i.Offset == r.InstructionOffset && i.OpCode == OpCodes.Ldstr && Equals(i.Operand, r.Old), "Exact constructor instruction differs");
        Require(method.Body.Instructions.Count(i => i.OpCode == OpCodes.Ldstr && Equals(i.Operand, r.Old)) == 1, "Expected exactly one manifest comparison literal");
    }
    private static void Apply(ModuleDefinition m, Recipe r)
    {
        ValidateBefore(m, r);
        Ctor(m).Body.Instructions[r.InstructionIndex].Operand = r.New;
        PinField(m).Constant = r.New;
        var attr = Plugin(m); attr.ConstructorArguments[2] = new CustomAttributeArgument(attr.ConstructorArguments[2].Type, r.AfterVersion);
    }
    private static (int types, int methods, int fields, int resources) Verify(string beforePath, ModuleDefinition actual, Recipe r)
    {
        using var expected = ModuleDefinition.ReadModule(beforePath, reader); Apply(expected, r);
        Require(Metadata.ModuleSig(expected) == Metadata.ModuleSig(actual), "Module/assembly metadata changed");
        Require(expected.AssemblyReferences.Select(x => (x.MetadataToken.ToInt32(), Metadata.AssemblySig(x))).SequenceEqual(actual.AssemblyReferences.Select(x => (x.MetadataToken.ToInt32(), Metadata.AssemblySig(x)))), "Managed references/order/tokens changed");
        Require(expected.ModuleReferences.Select(x => (x.MetadataToken.ToInt32(), x.Name)).SequenceEqual(actual.ModuleReferences.Select(x => (x.MetadataToken.ToInt32(), x.Name))), "Native references/order/tokens changed");
        Require(expected.Resources.Select(Metadata.ResourceSig).SequenceEqual(actual.Resources.Select(Metadata.ResourceSig)), "Embedded resources changed");
        Require(expected.ExportedTypes.Select(t => (t.MetadataToken.ToInt32(), t.FullName, t.Attributes, Metadata.Scope(t.Scope), t.Identifier)).SequenceEqual(actual.ExportedTypes.Select(t => (t.MetadataToken.ToInt32(), t.FullName, t.Attributes, Metadata.Scope(t.Scope), t.Identifier))), "Exported type inventory changed");
        var et = Types(expected.Types).ToArray(); var at = Types(actual.Types).ToArray();
        Require(et.Select(x => x.FullName).SequenceEqual(at.Select(x => x.FullName)), "Type inventory/order changed");
        int methods = 0, fields = 0;
        for (int n = 0; n < et.Length; n++)
        {
            var a = et[n]; var b = at[n]; SameToken(a, b);
            Require(Metadata.TypeSig(a) == Metadata.TypeSig(b), "Type/field/property/event metadata changed: " + a.FullName);
            Require(a.Fields.Count == b.Fields.Count && a.Methods.Count == b.Methods.Count && a.Properties.Count == b.Properties.Count && a.Events.Count == b.Events.Count, "Original member inventory changed");
            for (int i = 0; i < a.Fields.Count; i++) { SameToken(a.Fields[i], b.Fields[i]); fields++; }
            for (int i = 0; i < a.Properties.Count; i++) SameToken(a.Properties[i], b.Properties[i]);
            for (int i = 0; i < a.Events.Count; i++) SameToken(a.Events[i], b.Events[i]);
            for (int i = 0; i < a.Methods.Count; i++)
            {
                var x = a.Methods[i]; var y = b.Methods[i]; SameToken(x, y);
                Require(Metadata.MethodSig(x) == Metadata.MethodSig(y) && Metadata.Body(x) == Metadata.Body(y), "Unexpected method signature/body/native/EH change: " + x.FullName);
                for (int k = 0; k < x.Parameters.Count; k++) SameToken(x.Parameters[k], y.Parameters[k]);
                SameToken(x.MethodReturnType, y.MethodReturnType); methods++;
            }
        }
        Require(ResourceHash(actual) == SocketHash, "Fire socket resource changed");
        return (et.Length, methods, fields, expected.Resources.Count);
    }
    private static void SameToken(IMetadataTokenProvider a, IMetadataTokenProvider b) => Require(a.MetadataToken == b.MetadataToken, "Original definition token changed");
    private static string[] NegativeControls(string beforePath, string candidatePath, Recipe r)
    {
        var passed = new List<string>();
        void Reject(string name, Action action)
        {
            try { action(); } catch (InvalidDataException) { passed.Add(name); return; }
            throw new Exception("Scope corruption accepted: " + name);
        }
        using (var old = ModuleDefinition.ReadModule(beforePath, reader)) Reject("old baseline is RED", () => Verify(beforePath, old, r));
        foreach (string name in new[] { "foreign-body", "audio-body", "constructor-extra", "constructor-hash", "field-only", "literal-field", "layout", "resource", "managed-reference", "reference-added", "native-import", "native-reference-added", "version", "definition-token", "exported-type" })
        {
            using var bad = ModuleDefinition.ReadModule(candidatePath, reader);
            var types = Types(bad.Types).ToArray(); var methods = types.SelectMany(x => x.Methods).ToArray();
            switch (name)
            {
                case "foreign-body": methods.First(m => m.HasBody && m.FullName != Constructor).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop)); break;
                case "audio-body": methods.Single(m => m.DeclaringType.FullName == "ByzantineUnits.SentinelGameplay" && m.Name == "OnMelee").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop)); break;
                case "constructor-extra": Ctor(bad).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop)); break;
                case "constructor-hash": Ctor(bad).Body.Instructions[r.InstructionIndex].Operand = new string('0', 64); break;
                case "field-only": Ctor(bad).Body.Instructions[r.InstructionIndex].Operand = r.Old; break;
                case "literal-field": PinField(bad).Constant = r.Old; break;
                case "layout": types.SelectMany(t => t.Fields).First(f => !f.IsLiteral).Name += "_changed"; break;
                case "resource": var resource = bad.Resources.OfType<EmbeddedResource>().Single(x => x.Name == "ByzantineUnits.FireSockets"); bad.Resources.Remove(resource); bad.Resources.Add(new EmbeddedResource(resource.Name, resource.Attributes, new byte[] { 0 })); break;
                case "managed-reference": bad.AssemblyReferences[0].Version = new Version(99, 0); break;
                case "reference-added": bad.AssemblyReferences.Add(new AssemblyNameReference("UnexpectedRepairDependency", new Version(1, 0))); break;
                case "native-import": methods.First(m => m.HasPInvokeInfo).PInvokeInfo.EntryPoint += "_changed"; break;
                case "native-reference-added": bad.ModuleReferences.Add(new ModuleReference("unexpected-repair.dll")); break;
                case "version": var attr = Plugin(bad); attr.ConstructorArguments[2] = new CustomAttributeArgument(attr.ConstructorArguments[2].Type, "99.0.0"); break;
                case "definition-token": Ctor(bad).MetadataToken = new MetadataToken(TokenType.Method, 1); break;
                case "exported-type": bad.ExportedTypes.Add(new ExportedType("Unexpected", "RepairForwarder", bad, bad.AssemblyReferences[0]) { IsForwarder = true }); break;
            }
            Reject(name, () => Verify(beforePath, bad, r));
        }
        foreach (var pair in new[] { ("selector-token", r with { Token = 1 }), ("selector-body", r with { BeforeBodySHA256 = new string('0', 64) }), ("selector-index", r with { InstructionIndex = -1 }), ("selector-offset", r with { InstructionOffset = -1 }) })
        {
            using var old = ModuleDefinition.ReadModule(beforePath, reader);
            Reject(pair.Item1, () => ValidateBefore(old, pair.Item2));
        }
        foreach (var pair in new[] { ("recipe-opcode", r with { OpCode = "nop" }), ("recipe-old", r with { Old = new string('0', 64) }), ("recipe-new", r with { New = new string('0', 64) }), ("recipe-field-scope", r with { UpdateLiteralField = false }), ("recipe-version", r with { AfterVersion = "99.0.0" }) })
            Reject(pair.Item1, () => ValidateRecipe(pair.Item2));
        return passed.ToArray();
    }
    private static void WritePreservingTokens(ModuleDefinition changed, string beforePath, string output)
    {
        // Exact existing DDS writer pattern: Cecil owns the edit; dnlib only restores original RIDs.
        using var prior = ModuleDefinition.ReadModule(beforePath, reader);
        using var buffer = new MemoryStream(); changed.Write(buffer);
        using var serialized = ModuleDefinition.ReadModule(new MemoryStream(buffer.ToArray()), reader);
        using var image = dnlib.DotNet.ModuleDefMD.Load(buffer.ToArray()); image.LoadEverything();
        var previous = Types(prior.Types).ToDictionary(t => t.FullName);
        var updates = new List<(dnlib.DotNet.IMDTokenProvider Definition, uint Rid)>();
        void Restore(IMetadataTokenProvider actual, IMetadataTokenProvider frozen)
        {
            if (frozen.MetadataToken.RID == 0) return;
            var definition = image.ResolveToken(actual.MetadataToken.ToInt32()); Require(definition != null, "Definition token serialization failed");
            updates.Add((definition, (uint)frozen.MetadataToken.RID));
        }
        foreach (var type in Types(serialized.Types))
        {
            var frozen = previous[type.FullName]; Restore(type, frozen);
            foreach (var field in type.Fields) Restore(field, frozen.Fields.Single(f => f.FullName == field.FullName));
            foreach (var method in type.Methods)
            {
                var old = frozen.Methods.Single(m => m.FullName == method.FullName); Restore(method, old);
                for (int i = 0; i < method.Parameters.Count; i++) Restore(method.Parameters[i], old.Parameters[i]);
                if (method.MethodReturnType.MetadataToken.RID != 0) Restore(method.MethodReturnType, old.MethodReturnType);
            }
            foreach (var property in type.Properties) Restore(property, frozen.Properties.Single(p => p.FullName == property.FullName));
            foreach (var e in type.Events) Restore(e, frozen.Events.Single(p => p.FullName == e.FullName));
        }
        Require(updates.Select(x => (x.Definition.MDToken.Table, x.Rid)).Distinct().Count() == updates.Count, "Ambiguous definition token restoration");
        foreach (var update in updates) update.Definition.Rid = update.Rid;
        foreach (var method in image.GetTypes().SelectMany(t => t.Methods).Where(m => m.HasBody)) method.Body.KeepOldMaxStack = true;
        var options = new dnlib.DotNet.Writer.ModuleWriterOptions(image); options.MetadataOptions.Flags = dnlib.DotNet.Writer.MetadataFlags.PreserveAll;
        var managed = image.GetAssemblyRefs().OrderBy(x => x.Rid).ToArray(); var native = image.GetModuleRefs().OrderBy(x => x.Rid).ToArray();
        options.WriterEvent += (_, e) => { if (e.Event == dnlib.DotNet.Writer.ModuleWriterEvent.MDAllocateTypeDefRids) { foreach (var x in managed) e.Writer.Metadata.GetToken(x); foreach (var x in native) e.Writer.Metadata.GetToken(x); } };
        using var stream = File.OpenRead(beforePath); using var pe = new System.Reflection.PortableExecutable.PEReader(stream);
        options.PEHeadersOptions.TimeDateStamp = (uint)pe.PEHeaders.CoffHeader.TimeDateStamp; image.Write(output, options);
    }
    internal sealed record Input(string Role, string Path, string SHA256, long Bytes);
    internal sealed record Recipe(string Schema, string BeforeSHA256, string Method, int Token, string BeforeBodySHA256,
        int InstructionIndex, int InstructionOffset, string OpCode, string Old, string New, int FieldToken,
        bool UpdateLiteralField, string BeforeVersion, string AfterVersion, Input[] Inputs,
        Input TransformReceipt, Input TransformScope);
}
