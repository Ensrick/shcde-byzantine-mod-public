using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 7) throw new ArgumentException("patch|verify|test <game> <before> <candidate> <helper> <recipe> <scope>");
var recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[5]), new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
var resolver = new DefaultAssemblyResolver();
foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "BepInEx/plugins/ByzantineSdk", "Stronghold Crusader Definitive Edition_Data/Managed" }) resolver.AddSearchDirectory(Path.Combine(args[1], directory));
var rp = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
Require(Hash(args[2]) == recipe.BeforeSHA256, "Exact installed SDK baseline differs");
Require(Path.GetFullPath(args[2]) != Path.GetFullPath(args[3]), "Cannot overwrite preserved SDK");
Require(Hash(Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll")) == recipe.ManagedGameSHA256, "Managed game differs");
Require(Hash(Path.Combine(args[1], "BepInEx/plugins/000shcdese/SHCDESE.dll")) == recipe.ExtenderSHA256, "SE differs");
Require(Hash(Path.Combine(args[1], "BepInEx/core/BepInEx.dll")) == recipe.BepInExSHA256, "BepInEx registry contract differs");
using var compiled = ModuleDefinition.ReadModule(args[4], rp);
using var before = ModuleDefinition.ReadModule(args[2], rp);
if (args[0] == "fixture") {
    using var fixture = ModuleDefinition.ReadModule(args[3], rp);
    if (Hash(args[3]) != recipe.BeforeSHA256) Verify(before, fixture);
    var install = Method(fixture, "ByzantineSdk.ManagedHooks", "Install");
    install.Body = new MethodBody(install);
    foreach (string api in new[] { "ByzantineSdk.GameMapperAPI", "ByzantineSdk.GameBuildingUIAPI" }) { install.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_I4_1)); install.Body.Instructions.Add(Instruction.Create(OpCodes.Call, Method(fixture, api, "SetAvailable"))); }
    install.Body.Instructions.Add(Instruction.Create(OpCodes.Ret)); fixture.Write(args[6]);
    Console.WriteLine("FIXTURE ONLY: actual Awake/OnDestroy retained; Install replaces detour construction with readiness writes. Not deployable.");
}
else if (args[0] == "patch") { Apply(before); before.Write(args[3]); using var original = ModuleDefinition.ReadModule(args[2], rp); using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(original, candidate); }
else if (args[0] is "verify" or "test") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(before, candidate);
    if (args[0] == "test") {
        Reject(before, "silent-baseline");
        foreach (string fault in new[] { "foreign-method", "owned-store", "helper", "layout", "cctor", "version" }) {
            using var corrupt = ModuleDefinition.ReadModule(args[3], rp);
            if (fault == "foreign-method") Types(corrupt.Types).SelectMany(t => t.Methods).First(m => m.HasBody && !Owned(m) && m.DeclaringType.FullName != recipe.Helper).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "owned-store") Method(corrupt, "ByzantineSdk.GameMapperAPI", "set_IsAvailable").Body.Instructions.Single(i => i.OpCode == OpCodes.Stsfld).OpCode = OpCodes.Pop;
            if (fault == "helper") Types(corrupt.Types).Single(t => t.FullName == recipe.Helper).Fields[0].Name += "bad";
            if (fault == "layout") Types(corrupt.Types).SelectMany(t => t.Fields).First(f => !f.IsLiteral).Name += "bad";
            if (fault == "cctor") Method(corrupt, "ByzantineSdk.GameMapperAPI", ".cctor").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "version") Version(corrupt).ConstructorArguments[2] = new CustomAttributeArgument(corrupt.TypeSystem.String, "99.0.0");
            Reject(corrupt, fault);
        }
        Console.WriteLine("PASS exact original flag store, static initializer, event/hook/lifecycle forwarding and scope protected; actual CLR tests supply behavior coverage.");
    }
} else throw new ArgumentException("Unknown mode");

void Reject(ModuleDefinition candidate, string fault) { bool rejected = false; try { Verify(before, candidate); } catch { rejected = true; } Require(rejected, "Accepted " + fault); Console.WriteLine("PASS rejects " + fault); }

void Apply(ModuleDefinition module) {
    Require(recipe.Budget == 64 && recipe.Helper == "ByzantineSdkDiagnostics.LifetimeTrace", "Probe scope differs");
    Require((string)Version(module).ConstructorArguments[2].Value == recipe.BeforeVersion, "SDK plugin version differs");
    var helper = CloneHelper(module);
    var mark = helper.Methods.Single(m => m.Name == "Mark");
    var written = helper.Methods.Single(m => m.Name == "Written");
    var click = helper.Methods.Single(m => m.Name == "Click");
    var logField = helper.Fields.Single(f => f.Name == "Log");
    var setter = Method(module, "ByzantineSdk.GameMapperAPI", "set_IsAvailable");
    Require(setter.Body.Instructions.Count == 3 && setter.Body.Instructions[0].OpCode == OpCodes.Ldarg_0 && setter.Body.Instructions[1].OpCode == OpCodes.Stsfld && setter.Body.Instructions[2].OpCode == OpCodes.Ret, "Availability store contract differs");
    // Do not read the field before its original first store or initialize its type earlier.
    InsertAfter(setter, setter.Body.Instructions[1], new[] { Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, written) });
    var awake = Method(module, "ByzantineSdk.SdkPlugin", "Awake");
    var assigned = awake.Body.Instructions.Single(i => i.OpCode == OpCodes.Stsfld && i.Operand is FieldReference f && f.FullName == "BepInEx.Logging.ManualLogSource ByzantineSdk.LogHelper::Source");
    var actionCtor = new MethodReference(".ctor", module.TypeSystem.Void, logField.FieldType) { HasThis = true }; actionCtor.Parameters.Add(new ParameterDefinition(module.TypeSystem.Object)); actionCtor.Parameters.Add(new ParameterDefinition(module.TypeSystem.IntPtr));
    InsertAfter(awake, assigned, new[] { Instruction.Create(OpCodes.Ldnull), Instruction.Create(OpCodes.Ldftn, Method(module, "ByzantineSdk.LogHelper", "Information")), Instruction.Create(OpCodes.Newobj, actionCtor), Instruction.Create(OpCodes.Stsfld, logField), Instruction.Create(OpCodes.Ldstr, "awake"), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, mark) });
    var destroy = Method(module, "ByzantineSdk.SdkPlugin", "OnDestroy");
    InsertBefore(destroy, destroy.Body.Instructions[0], new[] { Instruction.Create(OpCodes.Ldstr, "destroy"), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, mark) });
    var begin = Method(module, "ByzantineSdk.GameMapperAPI", "BeginPlacement");
    InsertBefore(begin, begin.Body.Instructions[0], new[] { Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, click) });
    Version(module).ConstructorArguments[2] = new CustomAttributeArgument(module.TypeSystem.String, recipe.AfterVersion);
}

TypeDefinition CloneHelper(ModuleDefinition module) {
    // Retain the baseline SDK's assembly-reference identities. The actual BepInEx
    // getter contracts are independently pinned; importing its current file must
    // not silently add a second versioned BepInEx reference.
    foreach (var reference in compiled.AssemblyReferences.Where(r => r.Name != module.Assembly.Name.Name)) {
        var existing = module.AssemblyReferences.Single(r => r.Name == reference.Name);
        reference.Version = existing.Version; reference.Culture = existing.Culture; reference.PublicKeyToken = existing.PublicKeyToken;
    }
    var source = compiled.Types.Single(t => t.FullName == recipe.Helper);
    Require(!source.CustomAttributes.Any() && !source.NestedTypes.Any() && !source.Methods.Any(m => m.CustomAttributes.Any()), "Unexpected helper metadata");
    var clone = new TypeDefinition(source.Namespace, source.Name, source.Attributes, module.TypeSystem.Object); module.Types.Add(clone);
    var methods = new Dictionary<string, MethodDefinition>(); var fields = new Dictionary<string, FieldDefinition>();
    TypeReference Type(TypeReference type) {
        if (type.FullName == source.FullName) return clone;
        if (type.Scope.Name == "ByzantineSdk" || type.Scope.Name == "ByzantineSdk.dll") return Types(module.Types).Single(t => t.FullName == type.FullName);
        return module.ImportReference(type);
    }
    foreach (var field in source.Fields) { var copy = new FieldDefinition(field.Name, field.Attributes, Type(field.FieldType)); clone.Fields.Add(copy); fields.Add(field.FullName, copy); }
    foreach (var method in source.Methods) {
        var copy = new MethodDefinition(method.Name, method.Attributes, Type(method.ReturnType)) { ImplAttributes = method.ImplAttributes };
        foreach (var p in method.Parameters) copy.Parameters.Add(new ParameterDefinition(p.Name, p.Attributes, Type(p.ParameterType)));
        clone.Methods.Add(copy); methods.Add(method.FullName, copy);
    }
    object Operand(object value, MethodDefinition sourceMethod, MethodDefinition targetMethod, Dictionary<Instruction, Instruction> instructions, Dictionary<VariableDefinition, VariableDefinition> variables) => value switch {
        null => null,
        Instruction instruction => instructions[instruction],
        Instruction[] targets => targets.Select(t => instructions[t]).ToArray(),
        VariableDefinition variable => variables[variable],
        ParameterDefinition parameter => targetMethod.Parameters[parameter.Index],
        TypeReference type => Type(type),
        MethodReference method when method.DeclaringType.FullName == source.FullName => methods[method.FullName],
        MethodReference method when method.DeclaringType.Scope.Name is "ByzantineSdk" or "ByzantineSdk.dll" => Types(module.Types).SelectMany(t => t.Methods).Single(m => m.FullName == method.FullName),
        MethodReference method => module.ImportReference(method),
        FieldReference field when field.DeclaringType.FullName == source.FullName => fields[field.FullName],
        FieldReference field => module.ImportReference(field),
        _ => value
    };
    foreach (var method in source.Methods) {
        var copy = methods[method.FullName]; if (!method.HasBody) continue;
        copy.Body.InitLocals = method.Body.InitLocals; copy.Body.MaxStackSize = method.Body.MaxStackSize;
        var variables = new Dictionary<VariableDefinition, VariableDefinition>();
        foreach (var variable in method.Body.Variables) { var v = new VariableDefinition(Type(variable.VariableType)); copy.Body.Variables.Add(v); variables.Add(variable, v); }
        var instructions = method.Body.Instructions.ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
        foreach (var instruction in method.Body.Instructions) { var c = instructions[instruction]; c.OpCode = instruction.OpCode; c.Operand = Operand(instruction.Operand, method, copy, instructions, variables); copy.Body.Instructions.Add(c); }
        Instruction At(Instruction i) => i == null ? null : instructions[i];
        foreach (var e in method.Body.ExceptionHandlers) copy.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType) { CatchType = e.CatchType == null ? null : Type(e.CatchType), TryStart = At(e.TryStart), TryEnd = At(e.TryEnd), HandlerStart = At(e.HandlerStart), HandlerEnd = At(e.HandlerEnd), FilterStart = At(e.FilterStart) });
    }
    return clone;
}

void Verify(ModuleDefinition original, ModuleDefinition candidate) {
    using var expected = ModuleDefinition.ReadModule(args[2], rp); Apply(expected);
    Require((string)Version(candidate).ConstructorArguments[2].Value == recipe.AfterVersion, "Candidate plugin version differs");
    Require(original.Mvid == candidate.Mvid && original.Assembly.Name.FullName == candidate.Assembly.Name.FullName && Attrs(original.Assembly.CustomAttributes, false) == Attrs(candidate.Assembly.CustomAttributes, false), "Assembly identity changed");
    Require(original.AssemblyReferences.Select(r => r.FullName).SequenceEqual(candidate.AssemblyReferences.Select(r => r.FullName)), "Dependencies changed: " + string.Join(";", candidate.AssemblyReferences.Select(r => r.FullName)));
    Require(original.Resources.Select(Resource).SequenceEqual(candidate.Resources.Select(Resource)), "Resources changed");
    var et = Types(expected.Types).ToDictionary(t => t.FullName); var ct = Types(candidate.Types).ToDictionary(t => t.FullName);
    Require(et.Keys.Order().SequenceEqual(ct.Keys.Order()), "Type inventory changed"); int preserved = 0;
    foreach (var pair in et) {
        var x = pair.Value; var y = ct[pair.Key]; Require(TypeSig(x) == TypeSig(y), "Type metadata/layout differs: " + x.FullName);
        Require(x.Methods.Select(m => m.FullName).SequenceEqual(y.Methods.Select(m => m.FullName)), "Method inventory differs");
        foreach (var xm in x.Methods) { var ym = y.Methods.Single(m => m.FullName == xm.FullName); Require(MethodSig(xm) == MethodSig(ym) && Body(xm) == Body(ym), "Unexpected IL/metadata: " + xm.FullName); if (!Owned(xm) && x.FullName != recipe.Helper) preserved++; }
    }
    File.WriteAllText(args[6], JsonSerializer.Serialize(new { schema = "garrison_lifetime_scope/1", result = "PASS", beforeSHA256 = Hash(args[2]), afterSHA256 = Hash(args[3]), helperSHA256 = Hash(args[4]), beforeVersion = recipe.BeforeVersion, afterVersion = recipe.AfterVersion, changedOriginalMethods = 4, preservedMethods = preserved, helperMethods = 4, allOriginalLayoutsResourcesReferencesPreserved = true, originalStaticInitializerAndFlagStorePreserved = true, placementSemanticsChanged = false, hooksAdded = false, independentLifetimeBudget = recipe.Budget }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
    Console.WriteLine($"PASS exact lifetime diagnostic delta: {preserved} other methods, original flag store/static initializer/layouts/resources/references preserved.");
}

static void InsertBefore(MethodDefinition method, Instruction anchor, IEnumerable<Instruction> values) { var il = method.Body.GetILProcessor(); foreach (var instruction in values) il.InsertBefore(anchor, instruction); }
static void InsertAfter(MethodDefinition method, Instruction anchor, IEnumerable<Instruction> values) { var il = method.Body.GetILProcessor(); foreach (var instruction in values) { il.InsertAfter(anchor, instruction); anchor = instruction; } }
static bool Owned(MethodDefinition method) => method.DeclaringType.FullName == "ByzantineSdk.GameMapperAPI" && method.Name is "BeginPlacement" or "set_IsAvailable" || method.DeclaringType.FullName == "ByzantineSdk.SdkPlugin" && method.Name is "Awake" or "OnDestroy";
static MethodDefinition Method(ModuleDefinition module, string type, string name) => Types(module.Types).Single(t => t.FullName == type).Methods.Single(m => m.Name == name);
static CustomAttribute Version(ModuleDefinition module) => Types(module.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
static void Require(bool condition, string reason) { if (!condition) throw new Exception(reason); }
static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> input) { foreach (var type in input) { yield return type; foreach (var nested in Types(type.NestedTypes)) yield return nested; } }
static string Attrs(IEnumerable<CustomAttribute> attrs, bool maskVersion) => string.Join("\n", attrs.Select(a => a.Constructor.FullName + "|" + string.Join(",", a.ConstructorArguments.Select((v, i) => maskVersion && a.AttributeType.FullName == "BepInEx.BepInPlugin" && i == 2 ? "<version>" : v.Type.FullName + ":" + v.Value)) + "|" + string.Join(",", a.Fields.Concat(a.Properties).Select(n => n.Name + ":" + n.Argument.Value))));
static string TypeSig(TypeDefinition t) => t.FullName + "|" + t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" + Attrs(t.CustomAttributes, true) + "|" + string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + f.Constant + ":" + Convert.ToHexString(f.InitialValue ?? Array.Empty<byte>()) + ":" + Attrs(f.CustomAttributes, false))) + "|" + string.Join("\n", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" + string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" + string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
static string MethodSig(MethodDefinition m) => m.FullName + "|" + m.Attributes + "|" + m.ImplAttributes + "|" + Attrs(m.CustomAttributes, false) + "|" + string.Join(",", m.Parameters.Select(p => p.Name + ":" + p.Attributes + ":" + p.Constant));
static string Resource(Resource r) => r.Name + ":" + r.Attributes + ":" + (r is EmbeddedResource e ? Convert.ToHexString(SHA256.HashData(e.GetResourceData())) : r.ToString());
static string Body(MethodDefinition method) {
    if (!method.HasBody) return "none";
    var positions = method.Body.Instructions.Select((i, n) => (i, n)).ToDictionary(p => p.i, p => p.n);
    string Pos(Instruction i) => i == null ? "end" : positions[i].ToString();
    string Operand(object o) => o switch { null => "", Instruction i => "@" + Pos(i), Instruction[] a => string.Join(",", a.Select(Pos)), VariableDefinition v => "V" + v.Index, ParameterDefinition p => "P" + p.Index, MemberReference r => r.FullName, _ => o.GetType().Name + ":" + Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture) };
    return method.Body.InitLocals + "|" + string.Join(",", method.Body.Variables.Select(v => v.VariableType.FullName)) + "|" + string.Join("\n", method.Body.Instructions.Select(i => i.OpCode.Code + ":" + Operand(i.Operand))) + "|" + string.Join("\n", method.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" + Pos(e.TryStart) + ":" + Pos(e.TryEnd) + ":" + Pos(e.HandlerStart) + ":" + Pos(e.HandlerEnd)));
}
sealed record Recipe(string BeforeSHA256, string BeforeVersion, string AfterVersion, string ManagedGameSHA256, string ExtenderSHA256, string BepInExSHA256, string Target, string Helper, int Budget);
