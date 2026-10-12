using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;

internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = true, PropertyNameCaseInsensitive = true };
    private static ReaderParameters read;
    private static ModuleDefinition compiled;
    private static Recipe recipe;
    private static string kind;
    private static string[] arguments;
    private static readonly string ShaFactory = "System.Security.Cryptography.SHA256 System.Security.Cryptography.SHA256::Create()";
    private static readonly string WholeFile = "System.Byte[] System.IO.File::ReadAllBytes(System.String)";
    private static readonly CallChange[] PreviewCalls = {
        new("System.Void ByzantinePreview.HopliteAppearanceArt::Preflight(System.String,ByzantinePreview.CarrierFile)", 11, 0x23, "header"),
        new("System.Void ByzantinePreview.HopliteAppearanceArt::Preflight(System.String,ByzantinePreview.CarrierFile)", 19, 0x3f, "header"),
        new("System.Void ByzantinePreview.HopliteAppearanceArt::VerifyHashes(System.String)", 65, 0xa5, "hash"),
        new("UnityEngine.Texture2D ByzantineStartupArt.DeferredArt::LoadTexture(ByzantineStartupArt.DeferredArt/Page,System.String,System.String,System.String)", 10, 0x1a, "hash"),
        new("System.Void ByzantineStartupArt.DemandLoader::ReadPage(System.String,System.Int32&,System.Int32&,System.String&,System.Int64&)", 124, 0xc1, "hash")
    };
    private static readonly CallChange[] UnitsCalls = {
        new("System.String ByzantineUnits.AtlasManifest::Sha256(System.Byte[])", 0, 0, "hash"),
        new("UnityEngine.Texture2D ByzantineStartupArt.DeferredArt::LoadTexture(ByzantineStartupArt.DeferredArt/Page,System.String,System.String,System.String)", 10, 0x1a, "hash"),
        new("System.Void ByzantineStartupArt.DemandLoader::ReadPage(System.String,System.String,System.String,System.Int32&,System.Int32&,System.Int64&)", 70, 0x91, "hash")
    };
    private static IEnumerable<CallChange> Changes => kind == "Preview" ? PreviewCalls : UnitsCalls;

    internal static int Main(string[] args)
    {
        arguments = args;
        Require(args.Length >= 4, "audit <stack> <module> <output>; patch|verify|test|fixture <stack> <before> <candidate> <helper> <recipe> <scope-or-fixture-directory>");
        var resolver = new DefaultAssemblyResolver();
        foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "BepInEx/plugins/ByzantineSdk", "BepInEx/plugins/ByzantineTeamHeraldry", "Stronghold Crusader Definitive Edition_Data/Managed" }) resolver.AddSearchDirectory(Path.Combine(args[1], directory));
        if (Directory.Exists(Path.Combine(args[1], "BepInEx/plugins"))) foreach (string directory in Directory.GetDirectories(Path.Combine(args[1], "BepInEx/plugins"))) resolver.AddSearchDirectory(directory);
        resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(args[2])));
        read = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
        using var before = ModuleDefinition.ReadModule(args[2], read);
        kind = before.Assembly.Name.Name == "ByzantinePreview" ? "Preview" : before.Assembly.Name.Name == "ByzantineUnits" ? "Units" : throw new InvalidDataException("Unsupported module");
        if (args[0] == "audit") { Audit(before, args[2], args[3]); return 0; }
        Require(args.Length == 7, "Transformation requires seven arguments");
        Baseline(before, args[2]);
        recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[5]), Json);
        Require(recipe != null && recipe.BeforeSHA256 == Hash(args[2]), "Recipe baseline differs");
        Require(recipe.BeforeVersion == (kind == "Preview" ? "0.1.11" : "0.1.70") && recipe.AfterVersion == (kind == "Preview" ? "0.1.12" : "0.1.71"), "Version scope differs");
        Require(Path.GetFileNameWithoutExtension(recipe.Target) == before.Assembly.Name.Name, "Recipe target differs");
        foreach (var pin in recipe.Dependencies ?? new Dictionary<string, string>()) Require(Hash(Path.Combine(args[1], pin.Key)) == pin.Value, "Dependency differs: " + pin.Key);
        if (!string.IsNullOrEmpty(recipe.HelperSHA256)) Require(Hash(args[4]) == recipe.HelperSHA256, "Compiled source binding differs");
        using var helper = ModuleDefinition.ReadModule(args[4], read); compiled = helper;
        Require(Path.GetFullPath(args[2]) != Path.GetFullPath(args[3]) || args[0] == "fixture", "Candidate must not overwrite preserved baseline");
        if (args[0] == "patch") { Apply(before); Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[3]))); before.Write(args[3]); using var original = ModuleDefinition.ReadModule(args[2], read); using var candidate = ModuleDefinition.ReadModule(args[3], read); Verify(original, candidate, true); return 0; }
        Require(args[0] is "verify" or "test" or "fixture", "Unknown mode");
        using var actual = ModuleDefinition.ReadModule(args[3], read);
        if (args[0] == "fixture")
        {
            if (Hash(args[3]) != Hash(args[2])) Verify(before, actual, false);
            var fixtureType = typeof(Program).Assembly.GetType("FixtureHost") ?? throw new InvalidOperationException("FixtureHost is not compiled");
            return (int)fixtureType.GetMethod("Run", System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic).Invoke(null, new object[] { args[3], args[6], args[1] });
        }
        Verify(before, actual, true); if (args[0] == "test") NegativeControls(before); return 0;
    }

    private static void Audit(ModuleDefinition module, string input, string output)
    {
        var calls = Types(module.Types).SelectMany(t => t.Methods).Where(m => m.HasBody).SelectMany(m => m.Body.Instructions.Select((i, index) => new { method = m.FullName, index, instruction = i })).Where(p => p.instruction.Operand is MethodReference mr && ((mr.DeclaringType.FullName == "System.Security.Cryptography.SHA256" && mr.Name == "Create") || (mr.DeclaringType.FullName == "System.IO.File" && mr.Name == "ReadAllBytes"))).Select(p => new { p.method, p.index, offset = p.instruction.Offset, call = ((MethodReference)p.instruction.Operand).FullName, body = string.Join("\n", Types(module.Types).SelectMany(t => t.Methods).Single(m => m.FullName == p.method).Body.Instructions.Select(i => i.ToString())) }).ToArray();
        WriteJson(output, new { module = module.Assembly.Name.Name, sha256 = Hash(input), calls }); Console.WriteLine($"AUDIT {kind}: {calls.Length} SHA256.Create/File.ReadAllBytes calls");
    }

    private static void Baseline(ModuleDefinition module, string path)
    {
        Require(Hash(path) == (kind == "Preview" ? "48115a0cdb00157956f0491e84eeaa86b441f3c45c184a0afa51ac49a1d012e0" : "ce2c5759ca85335539785cf9a4177daa69c410572b8ad913c5b32f72f1b49eb1"), "Exact preserved baseline differs");
        Require((string)Version(module).ConstructorArguments[2].Value == (kind == "Preview" ? "0.1.11" : "0.1.70"), "Baseline plugin version differs");
    }
    private static void Apply(ModuleDefinition module)
    {
        Require(!Types(module.Types).Any(t => t.Namespace.StartsWith("ByzantineStartupHash", StringComparison.Ordinal)), "Already transformed");
        new HelperMerge(module, compiled).Copy();
        foreach (var change in Changes)
        {
            var method = Types(module.Types).SelectMany(t => t.Methods).Single(m => m.FullName == change.Method);
            var instruction = method.Body.Instructions[change.Index];
            Require(instruction.Offset == change.Offset && instruction.OpCode == OpCodes.Call && instruction.Operand is MethodReference mr && mr.FullName == (change.Kind == "header" ? WholeFile : ShaFactory), "Allowlisted call contract changed: " + change.Method);
            var replacement = Method(module, change.Kind == "header" ? "ByzantineStartupHash.HeaderOnly" : "ByzantineStartupHash.FastHash", change.Kind == "header" ? "Read" : "Create");
            var original = (MethodReference)instruction.Operand;
            Require(replacement.IsStatic && replacement.ReturnType.FullName == original.ReturnType.FullName && replacement.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(original.Parameters.Select(p => p.ParameterType.FullName)), "Replacement signature differs");
            instruction.Operand = replacement;
        }
        Version(module).ConstructorArguments[2] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterVersion);
    }

    private static void Verify(ModuleDefinition original, ModuleDefinition candidate, bool report)
    {
        using var expectedInput = ModuleDefinition.ReadModule(arguments[2], read); Apply(expectedInput);
        using var buffer = new MemoryStream(); expectedInput.Write(buffer); buffer.Position = 0; using var expected = ModuleDefinition.ReadModule(buffer, read);
        Require(ModuleSig(original) == ModuleSig(candidate), "Original module identity/flags/attributes changed");
        Require(expected.AssemblyReferences.Select(AssemblySig).SequenceEqual(candidate.AssemblyReferences.Select(AssemblySig)) && original.AssemblyReferences.Select(AssemblySig).SequenceEqual(candidate.AssemblyReferences.Select(AssemblySig)), "Assembly reference inventory or identity changed");
        Require(expected.ModuleReferences.Select(r => r.Name).SequenceEqual(candidate.ModuleReferences.Select(r => r.Name)), "Native module references changed");
        Require(original.Resources.Select(ResourceSig).SequenceEqual(candidate.Resources.Select(ResourceSig)), "Resources changed");
        Require(original.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier).SequenceEqual(candidate.ExportedTypes.Select(t => t.FullName + ":" + t.Attributes + ":" + t.Scope + ":" + t.Identifier)), "Exported types changed");
        var et = Types(expected.Types).ToArray(); var ct = Types(candidate.Types).ToArray(); Require(et.Select(t => t.FullName).SequenceEqual(ct.Select(t => t.FullName)), "Type inventory/order changed");
        var originals = Types(original.Types).ToDictionary(t => t.FullName); int preserved = 0, changed = 0, injected = 0;
        for (int index = 0; index < et.Length; index++)
        {
            var x = et[index]; var y = ct[index]; Require(TypeSig(x) == TypeSig(y), "Type/member metadata differs: " + x.FullName); Require(x.Methods.Select(m => m.FullName).SequenceEqual(y.Methods.Select(m => m.FullName)), "Method inventory differs");
            foreach (var xm in x.Methods)
            {
                var ym = y.Methods.Single(m => m.FullName == xm.FullName); Require(MethodSig(xm) == MethodSig(ym) && Body(xm) == Body(ym), "Unexpected method IL/metadata: " + xm.FullName);
                if (originals.TryGetValue(x.FullName, out var prior)) { var om = prior.Methods.Single(m => m.FullName == xm.FullName); Require(om.MetadataToken == ym.MetadataToken, "Original method token changed"); if (Body(om) == Body(ym)) preserved++; else changed++; } else injected++;
            }
            if (originals.TryGetValue(x.FullName, out var oldType)) { Require(oldType.MetadataToken == y.MetadataToken && oldType.Fields.Select(f => f.MetadataToken).SequenceEqual(y.Fields.Select(f => f.MetadataToken)), "Original tokens changed"); Require(TypeSig(oldType, true) == TypeSig(y, true), "Original type layout/API changed"); }
        }
        Require(changed == Changes.Select(c => c.Method).Distinct().Count(), "Owned method count differs");
        Require(!candidate.AssemblyReferences.Any(r => r.Name == compiled.Assembly.Name.Name), "Helper assembly dependency escaped injection");
        if (report)
        {
            WriteJson(arguments[6], new { schema = "byzantine_startup_hash_scope/1", result = "PASS", kind, beforeSHA256 = Hash(arguments[2]), afterSHA256 = Hash(arguments[3]), helperSHA256 = Hash(arguments[4]), recipeSHA256 = Hash(arguments[5]), recipe.BeforeVersion, recipe.AfterVersion, changedOriginalMethods = changed, preservedMethods = preserved, injectedMethods = injected, allowedCallOperands = Changes, originalLayoutsAndTokensPreserved = true, nativeRenderHooksAndAllOtherMethodBodiesUnchanged = true, originalResourcesReferencesAndStaticInitializersPreserved = true, allInjectedBodiesMatchCompiledSource = true, windowsCryptoImportsOnly = true, hooksAdded = false, liveAcceptance = "PENDING" });
            Console.WriteLine($"PASS {kind}: {changed} methods/{Changes.Count()} exact call operands; {preserved} original methods, all metadata/tokens/resources/references/render/native hooks and exact injected source preserved");
        }
    }

    private static void NegativeControls(ModuleDefinition baseline)
    {
        Reject(baseline, "silent-baseline");
        foreach (string fault in new[] { "hash-call", "skip-validation", "native-call-order", "unrelated-method", "original-layout", "static-initializer", "version", "injected-body", "source-binding", "crypto-source-signature", "crypto-source-convention", "crypto-source-count", "crypto-import", "crypto-signature", "crypto-convention", "crypto-module", "reference", "resource" }.Concat(kind == "Preview" ? new[] { "header-call", "preflight-coverage" } : Array.Empty<string>()))
        {
            using var candidate = ModuleDefinition.ReadModule(arguments[3], read);
            if (fault == "source-binding") { var bound = Method(compiled, "ByzantineStartupHash.FastHash", "Create"); var nop = Instruction.Create(OpCodes.Nop); bound.Body.Instructions.Insert(0, nop); try { Reject(candidate, fault); } finally { bound.Body.Instructions.Remove(nop); } continue; }
            if (fault.StartsWith("crypto-source-", StringComparison.Ordinal))
            {
                var native = Method(compiled, "ByzantineStartupHash.WindowsCng", "BCryptHashData");
                if (fault == "crypto-source-signature") { var prior = native.Parameters[0].ParameterType; native.Parameters[0].ParameterType = compiled.TypeSystem.Int32; try { Reject(candidate, fault); } finally { native.Parameters[0].ParameterType = prior; } }
                if (fault == "crypto-source-convention") { var prior = native.PInvokeInfo.Attributes; native.PInvokeInfo.Attributes = (prior & ~PInvokeAttributes.CallConvMask) | PInvokeAttributes.CallConvCdecl; try { Reject(candidate, fault); } finally { native.PInvokeInfo.Attributes = prior; } }
                if (fault == "crypto-source-count") { var extra = new MethodDefinition("UnexpectedNative", native.Attributes, compiled.TypeSystem.Int32) { PInvokeInfo = new PInvokeInfo(native.PInvokeInfo.Attributes, native.PInvokeInfo.EntryPoint, native.PInvokeInfo.Module) }; native.DeclaringType.Methods.Add(extra); try { Reject(candidate, fault); } finally { native.DeclaringType.Methods.Remove(extra); } }
                continue;
            }
            if (fault is "hash-call" or "header-call")
            {
                var change = Changes.First(c => c.Kind == (fault == "hash-call" ? "hash" : "header"));
                var original = Types(baseline.Types).SelectMany(t => t.Methods).Single(m => m.FullName == change.Method);
                Types(candidate.Types).SelectMany(t => t.Methods).Single(m => m.FullName == change.Method).Body.Instructions[change.Index].Operand = candidate.ImportReference((MethodReference)original.Body.Instructions[change.Index].Operand);
            }
            if (fault is "skip-validation" or "preflight-coverage") { var m = Types(candidate.Types).SelectMany(t => t.Methods).Single(m => m.FullName == Changes.First().Method); m.Body.Instructions.Insert(0, Instruction.Create(OpCodes.Ret)); }
            if (fault == "native-call-order") { var hook = Types(candidate.Types).SelectMany(t => t.Methods).Single(m => m.Name == "SetBodySpriteHook"); var first = hook.Body.Instructions[8]; hook.Body.Instructions.Remove(first); hook.Body.Instructions.Insert(0, first); }
            if (fault == "unrelated-method") Types(candidate.Types).SelectMany(t => t.Methods).First(m => m.HasBody && m.Name == "Install").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "original-layout") Types(candidate.Types).First(t => t.Name == "FrameArt").Fields[0].Attributes ^= FieldAttributes.InitOnly;
            if (fault == "static-initializer") Types(candidate.Types).SelectMany(t => t.Methods).First(m => m.HasBody && m.Name == ".cctor").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "version") Version(candidate).ConstructorArguments[2] = new CustomAttributeArgument(candidate.TypeSystem.String, "99.0.0");
            if (fault == "injected-body") Method(candidate, "ByzantineStartupHash.HeaderOnly", "Read").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "crypto-import") Types(candidate.Types).SelectMany(t => t.Methods).First(m => m.HasPInvokeInfo && m.DeclaringType.FullName.StartsWith("ByzantineStartupHash.", StringComparison.Ordinal)).PInvokeInfo.EntryPoint = "UnexpectedNativeFunction";
            if (fault == "crypto-signature") Method(candidate, "ByzantineStartupHash.WindowsCng", "BCryptHashData").Parameters[0].ParameterType = candidate.TypeSystem.Int32;
            if (fault == "crypto-convention") { var native = Method(candidate, "ByzantineStartupHash.WindowsCng", "BCryptHashData").PInvokeInfo; native.Attributes = (native.Attributes & ~PInvokeAttributes.CallConvMask) | PInvokeAttributes.CallConvCdecl; }
            if (fault == "crypto-module") candidate.ModuleReferences.Single(r => r.Name.Equals("bcrypt.dll", StringComparison.OrdinalIgnoreCase)).Name = "UnexpectedNative.dll";
            if (fault == "reference") candidate.AssemblyReferences[0].Version = new Version(99, 0);
            if (fault == "resource") candidate.Resources.Add(new EmbeddedResource("Unexpected.fixture", ManifestResourceAttributes.Private, new byte[] { 1 }));
            Reject(candidate, fault);
        }
    }
    private static void Reject(ModuleDefinition candidate, string fault) { bool rejected = false; try { using var before = ModuleDefinition.ReadModule(arguments[2], read); Verify(before, candidate, false); } catch { rejected = true; } Require(rejected, "Accepted mutation: " + fault); Console.WriteLine("PASS rejects " + fault); }
    private sealed record Recipe(string BeforeSHA256, string BeforeVersion, string AfterVersion, string Target, string HelperSHA256, Dictionary<string, string> Dependencies);
    private sealed record CallChange(string Method, int Index, int Offset, string Kind);
    internal static MethodDefinition Method(ModuleDefinition module, string type, string name) => Types(module.Types).Single(t => t.FullName == type).Methods.Single(m => m.Name == name);
    private static void WriteJson(string path, object value) { Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))); File.WriteAllText(path, JsonSerializer.Serialize(value, Json) + "\n"); }
    private static CustomAttribute Version(ModuleDefinition module) => Types(module.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
    internal static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> input) { foreach (var type in input) { yield return type; foreach (var nested in Types(type.NestedTypes)) yield return nested; } }
    internal static void Require(bool condition, string reason) { if (!condition) throw new InvalidDataException(reason); }
    internal static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static string Scope(IMetadataScope s) => s is AssemblyNameReference a ? AssemblySig(a) : s?.Name ?? "";
    private static string AssemblySig(AssemblyNameReference a) => a.FullName + ":" + a.Attributes + ":" + Convert.ToHexString(a.Hash ?? Array.Empty<byte>());
    private static string Ref(TypeReference t) => t == null ? "" : t.FullName + "@" + (t is TypeSpecification ts ? Scope(ts.ElementType.Scope) : Scope(t.Scope));
    private static string Value(object o) => o switch { null => "null", TypeReference t => Ref(t), CustomAttributeArgument[] a => string.Join(",", a.Select(Arg)), byte[] b => Convert.ToHexString(b), _ => o.GetType().FullName + ":" + Convert.ToString(o, CultureInfo.InvariantCulture) };
    private static string Arg(CustomAttributeArgument a) => Ref(a.Type) + ":" + Value(a.Value);
    private static string Attrs(IEnumerable<CustomAttribute> attrs, bool maskVersion = false) => string.Join("\n", attrs.Select(a => a.Constructor.FullName + "@" + Scope(a.Constructor.DeclaringType.Scope) + "|" + string.Join(",", a.ConstructorArguments.Select((v, i) => maskVersion && a.AttributeType.FullName == "BepInEx.BepInPlugin" && i == 2 ? "<version>" : Arg(v))) + "|" + string.Join(",", a.Fields.Select(n => "F:" + n.Name + ":" + Arg(n.Argument)).Concat(a.Properties.Select(n => "P:" + n.Name + ":" + Arg(n.Argument))))));
    private static string Generic(IEnumerable<GenericParameter> ps) => string.Join("\n", ps.Select(p => p.Name + ":" + p.Position + ":" + p.Attributes + ":" + Attrs(p.CustomAttributes) + ":" + string.Join(",", p.Constraints.Select(c => Ref(c.ConstraintType) + ":" + Attrs(c.CustomAttributes)))));
    private static string Security(IEnumerable<SecurityDeclaration> ds) => string.Join("\n", ds.Select(d => d.Action + ":" + Convert.ToHexString(d.GetBlob())));
    private static string Marshal(MarshalInfo m) => m == null ? "" : JsonSerializer.Serialize(m, m.GetType(), Json);
    private static string Parameter(ParameterDefinition p) => p.Name + ":" + p.Attributes + ":" + Ref(p.ParameterType) + ":" + p.HasConstant + ":" + Value(p.Constant) + ":" + Marshal(p.MarshalInfo) + ":" + Attrs(p.CustomAttributes);
    private static string ModuleSig(ModuleDefinition m) => m.Mvid + ":" + m.Name + ":" + m.Kind + ":" + m.RuntimeVersion + ":" + m.Architecture + ":" + m.Attributes + ":" + m.Characteristics + ":" + m.Assembly.Name.FullName + ":" + m.Assembly.Name.Attributes + ":" + m.Assembly.Name.HashAlgorithm + ":" + Convert.ToHexString(m.Assembly.Name.PublicKey ?? Array.Empty<byte>()) + ":" + Attrs(m.CustomAttributes) + ":" + Attrs(m.Assembly.CustomAttributes) + ":" + Security(m.Assembly.SecurityDeclarations) + ":" + m.EntryPoint;
    private static string TypeSig(TypeDefinition t, bool originalLayout = false) => t.FullName + "|" + t.Attributes + "|" + Ref(t.BaseType) + "|" + t.PackingSize + "|" + t.ClassSize + "|" + Attrs(t.CustomAttributes, originalLayout) + "|" + Generic(t.GenericParameters) + "|" + Security(t.SecurityDeclarations) + "|" + string.Join("\n", t.Fields.Select(f => f.Name + ":" + Ref(f.FieldType) + ":" + f.Attributes + ":" + f.Offset + ":" + f.HasConstant + ":" + Value(f.Constant) + ":" + Convert.ToHexString(f.InitialValue ?? Array.Empty<byte>()) + ":" + Marshal(f.MarshalInfo) + ":" + Attrs(f.CustomAttributes))) + "|" + string.Join("\n", t.Interfaces.Select(i => Ref(i.InterfaceType) + ":" + Attrs(i.CustomAttributes))) + "|" + string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + Value(p.Constant) + ":" + p.GetMethod + ":" + p.SetMethod + ":" + string.Join(",", p.OtherMethods.Select(m => m.FullName)) + ":" + string.Join(",", p.Parameters.Select(Parameter)) + ":" + Attrs(p.CustomAttributes))) + "|" + string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod + ":" + e.InvokeMethod + ":" + string.Join(",", e.OtherMethods.Select(m => m.FullName)) + ":" + Attrs(e.CustomAttributes)));
    private static string MethodSig(MethodDefinition m) => m.FullName + "|" + m.Attributes + "|" + m.ImplAttributes + "|" + m.CallingConvention + "|" + m.SemanticsAttributes + "|" + m.HasThis + "|" + m.ExplicitThis + "|" + Attrs(m.CustomAttributes) + "|" + Generic(m.GenericParameters) + "|" + Security(m.SecurityDeclarations) + "|" + string.Join(",", m.Parameters.Select(Parameter)) + "|" + m.MethodReturnType.Attributes + ":" + Value(m.MethodReturnType.Constant) + ":" + Marshal(m.MethodReturnType.MarshalInfo) + ":" + Attrs(m.MethodReturnType.CustomAttributes) + "|" + string.Join(",", m.Overrides.Select(o => o.FullName + "@" + Scope(o.DeclaringType.Scope))) + "|" + (m.HasPInvokeInfo ? m.PInvokeInfo.EntryPoint + ":" + m.PInvokeInfo.Attributes + ":" + m.PInvokeInfo.Module.Name : "");
    private static string ResourceSig(Resource r) => r.Name + ":" + r.Attributes + ":" + (r is EmbeddedResource e ? Convert.ToHexString(SHA256.HashData(e.GetResourceData())) : r is LinkedResource l ? l.File + ":" + Convert.ToHexString(l.Hash ?? Array.Empty<byte>()) : r is AssemblyLinkedResource a ? a.Assembly.FullName : r.ToString());
    internal static string Body(MethodDefinition m)
    {
        if (!m.HasBody) return "none";
        var positions = m.Body.Instructions.Select((i, n) => (i, n)).ToDictionary(p => p.i, p => p.n);
        string Pos(Instruction i) => i == null ? "end" : positions[i].ToString(CultureInfo.InvariantCulture);
        string Operand(object o) => o switch { null => "", Instruction i => "@" + Pos(i), Instruction[] a => string.Join(",", a.Select(Pos)), VariableDefinition v => "V" + v.Index, ParameterDefinition p => "P" + p.Index, TypeReference t => Ref(t), MemberReference r => r.FullName + "@" + Scope(r.DeclaringType.Scope), CallSite s => s.FullName + ":" + s.CallingConvention + ":" + s.HasThis + ":" + s.ExplicitThis, _ => Value(o) };
        return m.Body.InitLocals + "|" + m.Body.MaxStackSize + "|" + string.Join(",", m.Body.Variables.Select(v => Ref(v.VariableType))) + "|" + string.Join("\n", m.Body.Instructions.Select(i => i.OpCode.Code + ":" + Operand(i.Operand))) + "|" + string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + Ref(e.CatchType) + ":" + Pos(e.TryStart) + ":" + Pos(e.TryEnd) + ":" + Pos(e.HandlerStart) + ":" + Pos(e.HandlerEnd) + ":" + Pos(e.FilterStart)));
    }

}

internal sealed class HelperMerge
{
    private readonly ModuleDefinition target;
    private readonly ModuleDefinition source;
    private readonly Dictionary<TypeDefinition, TypeDefinition> types = new();
    private readonly Dictionary<MethodDefinition, MethodDefinition> methods = new();
    private readonly Dictionary<FieldDefinition, FieldDefinition> fields = new();
    private readonly Dictionary<GenericParameter, GenericParameter> generics = new();
    private readonly Dictionary<string, TypeDefinition> original;
    public HelperMerge(ModuleDefinition target, ModuleDefinition source) { this.target = target; this.source = source; original = Program.Types(target.Types).ToDictionary(t => t.FullName); }

    public void Copy()
    {
        ValidateCrypto(source);
        Program.Require(source.ModuleReferences.Count == 1 && source.ModuleReferences[0].Name == "bcrypt.dll", "Only the fixed Windows crypto module may be imported");
        Program.Require(!target.ModuleReferences.Any(r => r.Name.Equals("bcrypt.dll", StringComparison.OrdinalIgnoreCase)), "Baseline crypto module inventory changed");
        target.ModuleReferences.Add(new ModuleReference("bcrypt.dll"));
        foreach (var reference in source.AssemblyReferences.Where(r => r.Name != target.Assembly.Name.Name))
        {
            Program.Require(new[] { "mscorlib", "System", "System.Core", "System.Security" }.Contains(reference.Name), "Hash helper may reference only framework assemblies: " + reference.FullName);
            var identity = target.AssemblyReferences.SingleOrDefault(r => r.Name == reference.Name);
            Program.Require(identity != null, "Helper introduces dependency: " + reference.FullName);
            reference.Version = identity.Version; reference.Culture = identity.Culture; reference.PublicKeyToken = identity.PublicKeyToken; reference.Attributes = identity.Attributes;
        }
        foreach (var type in source.Types.Where(t => t.Name != "<Module>"))
        {
            Program.Require(type.Namespace == "ByzantineStartupHash" || type.Name == "<PrivateImplementationDetails>" || type.FullName is "Microsoft.CodeAnalysis.EmbeddedAttribute" or "System.Runtime.CompilerServices.RefSafetyRulesAttribute", "Unexpected compiled type: " + type.FullName);
            Declare(type, null);
        }
        foreach (var pair in types)
        {
            var s = pair.Key; var c = pair.Value; c.BaseType = Type(s.BaseType);
            foreach (var f in s.Fields) { var copy = new FieldDefinition(f.Name, f.Attributes, Type(f.FieldType)) { Offset = f.Offset, InitialValue = f.InitialValue }; if (f.HasConstant) copy.Constant = f.Constant; Program.Require(!f.HasMarshalInfo, "Helper field marshal unsupported"); c.Fields.Add(copy); fields.Add(f, copy); }
            foreach (var m in s.Methods)
            {
                Program.Require(!m.HasSecurityDeclarations, "Injected security declaration forbidden");
                var copy = new MethodDefinition(m.Name, m.Attributes, target.TypeSystem.Void) { ImplAttributes = m.ImplAttributes, CallingConvention = m.CallingConvention, HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, SemanticsAttributes = m.SemanticsAttributes };
                c.Methods.Add(copy); methods.Add(m, copy); DeclareGenerics(m, copy); copy.ReturnType = Type(m.ReturnType);
                if (m.HasPInvokeInfo) {
                    var native = m.PInvokeInfo;
                    Program.Require(native.Module.Name == "bcrypt.dll" && (native.Attributes & PInvokeAttributes.CallConvMask) == PInvokeAttributes.CallConvWinapi && new[] { "BCryptOpenAlgorithmProvider", "BCryptGetProperty", "BCryptCreateHash", "BCryptHashData", "BCryptFinishHash", "BCryptDestroyHash", "BCryptCloseAlgorithmProvider" }.Contains(native.EntryPoint), "Unapproved native import: " + native.Module.Name + ":" + native.EntryPoint);
                    var library = target.ModuleReferences.Single(r => r.Name == "bcrypt.dll"); copy.PInvokeInfo = new PInvokeInfo(native.Attributes, native.EntryPoint, library);
                }
                foreach (var p in m.Parameters) copy.Parameters.Add(Parameter(p));
                copy.MethodReturnType.Attributes = m.MethodReturnType.Attributes; if (m.MethodReturnType.HasConstant) copy.MethodReturnType.Constant = m.MethodReturnType.Constant;
                Program.Require(!m.MethodReturnType.HasMarshalInfo, "Helper return marshal unsupported");
            }
        }
        foreach (var pair in types)
        {
            var s = pair.Key; var c = pair.Value; Attributes(s.CustomAttributes, c.CustomAttributes); Constraints(s.GenericParameters);
            foreach (var i in s.Interfaces) { var copy = new InterfaceImplementation(Type(i.InterfaceType)); Attributes(i.CustomAttributes, copy.CustomAttributes); c.Interfaces.Add(copy); }
            foreach (var f in s.Fields) Attributes(f.CustomAttributes, fields[f].CustomAttributes);
            foreach (var p in s.Properties)
            {
                var copy = new PropertyDefinition(p.Name, p.Attributes, Type(p.PropertyType)) { GetMethod = p.GetMethod == null ? null : methods[p.GetMethod], SetMethod = p.SetMethod == null ? null : methods[p.SetMethod] };
                if (p.HasConstant) copy.Constant = p.Constant; foreach (var parameter in p.Parameters) copy.Parameters.Add(Parameter(parameter)); foreach (var m in p.OtherMethods) copy.OtherMethods.Add(methods[m]); Attributes(p.CustomAttributes, copy.CustomAttributes); c.Properties.Add(copy);
            }
            foreach (var e in s.Events)
            {
                var copy = new EventDefinition(e.Name, e.Attributes, Type(e.EventType)) { AddMethod = e.AddMethod == null ? null : methods[e.AddMethod], RemoveMethod = e.RemoveMethod == null ? null : methods[e.RemoveMethod], InvokeMethod = e.InvokeMethod == null ? null : methods[e.InvokeMethod] };
                foreach (var m in e.OtherMethods) copy.OtherMethods.Add(methods[m]); Attributes(e.CustomAttributes, copy.CustomAttributes); c.Events.Add(copy);
            }
        }
        foreach (var pair in methods)
        {
            var s = pair.Key; var c = pair.Value; Attributes(s.CustomAttributes, c.CustomAttributes); Attributes(s.MethodReturnType.CustomAttributes, c.MethodReturnType.CustomAttributes); Constraints(s.GenericParameters);
            for (int i = 0; i < s.Parameters.Count; i++) Attributes(s.Parameters[i].CustomAttributes, c.Parameters[i].CustomAttributes);
            foreach (var o in s.Overrides) c.Overrides.Add(Method(o));
            if (!s.HasBody) continue;
            c.Body = new MethodBody(c) { InitLocals = s.Body.InitLocals, MaxStackSize = s.Body.MaxStackSize };
            var vars = new Dictionary<VariableDefinition, VariableDefinition>(); foreach (var v in s.Body.Variables) { var copy = new VariableDefinition(Type(v.VariableType)); c.Body.Variables.Add(copy); vars.Add(v, copy); }
            var instructions = s.Body.Instructions.ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
            foreach (var i in s.Body.Instructions) { var copy = instructions[i]; copy.OpCode = i.OpCode; copy.Operand = Operand(i.Operand, c, instructions, vars); c.Body.Instructions.Add(copy); }
            Instruction At(Instruction i) => i == null ? null : instructions[i];
            foreach (var e in s.Body.ExceptionHandlers) c.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType) { CatchType = Type(e.CatchType), TryStart = At(e.TryStart), TryEnd = At(e.TryEnd), HandlerStart = At(e.HandlerStart), HandlerEnd = At(e.HandlerEnd), FilterStart = At(e.FilterStart) });
        }
        // Injection must not grant access to original private members.
        foreach (var method in methods.Values.Where(m => m.HasBody)) foreach (var instruction in method.Body.Instructions)
        {
            if (instruction.Operand is MethodReference mr && mr.DeclaringType.Scope == target && original.ContainsKey(mr.DeclaringType.FullName))
            {
                var actual = original[mr.DeclaringType.FullName].Methods.Single(m => m.FullName == mr.FullName);
                Program.Require(actual.IsPublic || actual.IsAssembly || actual.IsFamilyOrAssembly, "Illegal original private/protected method access: " + actual.FullName);
            }
            if (instruction.Operand is FieldReference fr && fr.DeclaringType.Scope == target && original.ContainsKey(fr.DeclaringType.FullName))
            {
                var actual = original[fr.DeclaringType.FullName].Fields.Single(f => f.FullName == fr.FullName);
                Program.Require(actual.IsPublic || actual.IsAssembly || actual.IsFamilyOrAssembly, "Illegal original private/protected field access: " + actual.FullName);
            }
        }
    }

    private static void ValidateCrypto(ModuleDefinition module)
    {
        var contracts = new[] {
            new NativeContract("BCryptOpenAlgorithmProvider", "System.IntPtr&,System.String,System.String,System.UInt32", "Out,None,None,None", true),
            new NativeContract("BCryptGetProperty", "System.IntPtr,System.String,System.UInt32&,System.UInt32,System.UInt32&,System.UInt32", "None,None,Out,None,Out,None", true),
            new NativeContract("BCryptCreateHash", "System.IntPtr,System.IntPtr&,System.IntPtr,System.UInt32,System.IntPtr,System.UInt32,System.UInt32", "None,Out,None,None,None,None,None", false),
            new NativeContract("BCryptHashData", "System.IntPtr,System.IntPtr,System.UInt32,System.UInt32", "None,None,None,None", false),
            new NativeContract("BCryptFinishHash", "System.IntPtr,System.Byte[],System.UInt32,System.UInt32", "None,Out,None,None", false),
            new NativeContract("BCryptDestroyHash", "System.IntPtr", "None", false),
            new NativeContract("BCryptCloseAlgorithmProvider", "System.IntPtr,System.UInt32", "None,None", false)
        };
        var natives = Program.Types(module.Types).SelectMany(t => t.Methods).Where(m => m.HasPInvokeInfo).ToArray();
        Program.Require(natives.Length == contracts.Length, "Exact seven Windows crypto imports required");
        foreach (var contract in contracts)
        {
            var m = natives.Single(n => n.Name == contract.Name); var native = m.PInvokeInfo;
            Program.Require(m.DeclaringType.FullName == "ByzantineStartupHash.WindowsCng" && m.ReturnType.FullName == "System.Int32" && string.Join(",", m.Parameters.Select(p => p.ParameterType.FullName)) == contract.Parameters, "Windows crypto signature differs: " + contract.Name);
            Program.Require(m.Attributes == (MethodAttributes.Private | MethodAttributes.Static | MethodAttributes.HideBySig | MethodAttributes.PInvokeImpl) && m.ImplAttributes == MethodImplAttributes.PreserveSig && m.CallingConvention == MethodCallingConvention.Default && !m.HasThis && !m.ExplicitThis && !m.HasBody, "Windows crypto method flags differ: " + contract.Name);
            var expectedFlags = PInvokeAttributes.CallConvWinapi | (contract.Unicode ? PInvokeAttributes.CharSetUnicode : PInvokeAttributes.CharSetNotSpec);
            Program.Require(native.Module.Name == "bcrypt.dll" && native.EntryPoint == contract.Name && native.Attributes == expectedFlags, "Windows crypto import flags differ: " + contract.Name);
            Program.Require(string.Join(",", m.Parameters.Select(p => p.Attributes.ToString())) == contract.ParameterAttributes && m.Parameters.All(p => !p.HasMarshalInfo && !p.HasConstant && !p.HasCustomAttributes) && m.MethodReturnType.Attributes == ParameterAttributes.None && !m.MethodReturnType.HasMarshalInfo && !m.MethodReturnType.HasConstant && !m.MethodReturnType.HasCustomAttributes, "Windows crypto marshaling contract differs: " + contract.Name);
        }
    }
    private sealed record NativeContract(string Name, string Parameters, string ParameterAttributes, bool Unicode);

    private void Declare(TypeDefinition s, TypeDefinition parent)
    {
        Program.Require(!s.HasSecurityDeclarations, "Injected security declaration forbidden");
        string ns = s.FullName is "Microsoft.CodeAnalysis.EmbeddedAttribute" or "System.Runtime.CompilerServices.RefSafetyRulesAttribute" ? "ByzantineStartupHash.CompilerMetadata" : s.Namespace;
        var c = new TypeDefinition(ns, s.Name == "<PrivateImplementationDetails>" ? "<ByzantineStartupHash.PrivateImplementationDetails>" : s.Name, s.Attributes) { PackingSize = s.PackingSize, ClassSize = s.ClassSize };
        Program.Require(!original.ContainsKey(c.FullName), "Injected type collision"); if (parent == null) target.Types.Add(c); else parent.NestedTypes.Add(c); types.Add(s, c); DeclareGenerics(s, c);
        foreach (var nested in s.NestedTypes) Declare(nested, c);
    }
    private void DeclareGenerics(IGenericParameterProvider s, IGenericParameterProvider c) { foreach (var p in s.GenericParameters) { var copy = new GenericParameter(p.Name, c) { Attributes = p.Attributes }; c.GenericParameters.Add(copy); generics.Add(p, copy); } }
    private void Constraints(IEnumerable<GenericParameter> ps) { foreach (var p in ps) { var c = generics[p]; Attributes(p.CustomAttributes, c.CustomAttributes); foreach (var v in p.Constraints) { var copy = new GenericParameterConstraint(Type(v.ConstraintType)); Attributes(v.CustomAttributes, copy.CustomAttributes); c.Constraints.Add(copy); } } }
    private ParameterDefinition Parameter(ParameterDefinition p) { Program.Require(!p.HasMarshalInfo, "Helper parameter marshal unsupported"); var copy = new ParameterDefinition(p.Name, p.Attributes, Type(p.ParameterType)); if (p.HasConstant) copy.Constant = p.Constant; return copy; }
    private bool Own(TypeReference t) => t.Scope == source || t.Scope.Name == source.Assembly.Name.Name || t.Scope.Name == source.Name;
    private bool Self(TypeReference t) => t.Scope.Name == target.Assembly.Name.Name || t.Scope.Name == target.Name;

    private TypeReference Type(TypeReference t)
    {
        if (t == null) return null;
        if (t is GenericParameter p)
        {
            if (generics.TryGetValue(p, out var copy)) return copy;
            if (p.Owner is TypeReference owner) return Type(owner).GenericParameters[p.Position];
            if (p.Owner is MethodReference method) return Method(method).GenericParameters[p.Position];
            throw new InvalidDataException("Unmapped generic parameter");
        }
        if (t is GenericInstanceType gi) { var copy = new GenericInstanceType(Type(gi.ElementType)); foreach (var a in gi.GenericArguments) copy.GenericArguments.Add(Type(a)); return copy; }
        if (t is ArrayType array) { var copy = new ArrayType(Type(array.ElementType), array.Rank); for (int i = 0; i < array.Dimensions.Count; i++) copy.Dimensions[i] = array.Dimensions[i]; return copy; }
        if (t is ByReferenceType by) return new ByReferenceType(Type(by.ElementType));
        if (t is PointerType ptr) return new PointerType(Type(ptr.ElementType));
        if (t is PinnedType pin) return new PinnedType(Type(pin.ElementType));
        if (t is SentinelType sentinel) return new SentinelType(Type(sentinel.ElementType));
        if (t is OptionalModifierType opt) return new OptionalModifierType(Type(opt.ModifierType), Type(opt.ElementType));
        if (t is RequiredModifierType req) return new RequiredModifierType(Type(req.ModifierType), Type(req.ElementType));
        if (t is FunctionPointerType fn) { var copy = new FunctionPointerType { HasThis = fn.HasThis, ExplicitThis = fn.ExplicitThis, CallingConvention = fn.CallingConvention, ReturnType = Type(fn.ReturnType) }; foreach (var p2 in fn.Parameters) copy.Parameters.Add(Parameter(p2)); return copy; }
        if (Own(t)) return types.Single(pair => pair.Key.FullName == t.FullName).Value;
        if (Self(t)) return original[t.FullName];
        return target.ImportReference(t);
    }
    private MethodReference Method(MethodReference m)
    {
        if (m is GenericInstanceMethod gi) { var copy = new GenericInstanceMethod(Method(gi.ElementMethod)); foreach (var a in gi.GenericArguments) copy.GenericArguments.Add(Type(a)); return copy; }
        if (m.DeclaringType is not TypeSpecification)
        {
            if (Own(m.DeclaringType)) return methods.Single(pair => pair.Key.FullName == m.FullName).Value;
            if (Self(m.DeclaringType)) return original[m.DeclaringType.FullName].Methods.Single(x => x.FullName == m.FullName);
        }
        var reference = new MethodReference(m.Name, target.TypeSystem.Void, Type(m.DeclaringType)) { HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, CallingConvention = m.CallingConvention };
        var temp = new List<GenericParameter>(); foreach (var p in m.GenericParameters) { if (generics.ContainsKey(p)) continue; var copy = new GenericParameter(p.Name, reference) { Attributes = p.Attributes }; reference.GenericParameters.Add(copy); generics.Add(p, copy); temp.Add(p); }
        reference.ReturnType = Type(m.ReturnType); foreach (var p in m.Parameters) reference.Parameters.Add(Parameter(p)); foreach (var p in temp) generics.Remove(p); return reference;
    }
    private FieldReference Field(FieldReference f)
    {
        if (f.DeclaringType is not TypeSpecification)
        {
            if (Own(f.DeclaringType)) return fields.Single(pair => pair.Key.FullName == f.FullName).Value;
            if (Self(f.DeclaringType)) return original[f.DeclaringType.FullName].Fields.Single(x => x.FullName == f.FullName);
        }
        return new FieldReference(f.Name, Type(f.FieldType), Type(f.DeclaringType));
    }
    private CallSite Site(CallSite s) { var copy = new CallSite(Type(s.ReturnType)) { CallingConvention = s.CallingConvention, HasThis = s.HasThis, ExplicitThis = s.ExplicitThis }; foreach (var p in s.Parameters) copy.Parameters.Add(Parameter(p)); return copy; }
    private object Operand(object o, MethodDefinition m, Dictionary<Instruction, Instruction> ins, Dictionary<VariableDefinition, VariableDefinition> vars) => o switch { null => null, Instruction i => ins[i], Instruction[] a => a.Select(i => ins[i]).ToArray(), VariableDefinition v => vars[v], ParameterDefinition p => p.Index < 0 ? m.Body.ThisParameter : m.Parameters[p.Index], TypeReference t => Type(t), MethodReference method => Method(method), FieldReference f => Field(f), CallSite s => Site(s), _ => o };
    private CustomAttributeArgument Argument(CustomAttributeArgument a) => new(Type(a.Type), a.Value switch { TypeReference t => Type(t), CustomAttributeArgument[] values => values.Select(Argument).ToArray(), CustomAttributeArgument value => Argument(value), _ => a.Value });
    private void Attributes(IEnumerable<CustomAttribute> sourceAttributes, Mono.Collections.Generic.Collection<CustomAttribute> targetAttributes)
    {
        foreach (var a in sourceAttributes) { var copy = new CustomAttribute(Method(a.Constructor)); foreach (var v in a.ConstructorArguments) copy.ConstructorArguments.Add(Argument(v)); foreach (var f in a.Fields) copy.Fields.Add(new CustomAttributeNamedArgument(f.Name, Argument(f.Argument))); foreach (var p in a.Properties) copy.Properties.Add(new CustomAttributeNamedArgument(p.Name, Argument(p.Argument))); targetAttributes.Add(copy); }
    }
}
