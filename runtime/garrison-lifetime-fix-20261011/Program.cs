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
Require(Hash(Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.CoreModule.dll")) == recipe.UnityCoreSHA256, "Unity owner allocation contract differs");
using var compiled = ModuleDefinition.ReadModule(args[4], rp);
using var before = ModuleDefinition.ReadModule(args[2], rp);
if (args[0] == "fixture") {
    using var fixture = ModuleDefinition.ReadModule(args[3], rp);
    if (Hash(args[3]) != recipe.BeforeSHA256) Verify(before, fixture);
    var install = Method(fixture, "ByzantineSdk.ManagedHooks", "Install");
    install.Body = new MethodBody(install);
    var action = new TypeReference("System", "Action", fixture, fixture.TypeSystem.CoreLibrary);
    var invoke = new MethodReference("Invoke", fixture.TypeSystem.Void, action) { HasThis = true };
    var managedBoundary = new FieldDefinition("FixtureManagedBoundary", FieldAttributes.Public | FieldAttributes.Static, action); install.DeclaringType.Fields.Add(managedBoundary);
    install.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld, managedBoundary)); install.Body.Instructions.Add(Instruction.Create(OpCodes.Callvirt, invoke));
    foreach (string api in new[] { "ByzantineSdk.GameMapperAPI", "ByzantineSdk.GameBuildingUIAPI" }) { install.Body.Instructions.Add(Instruction.Create(OpCodes.Ldc_I4_1)); install.Body.Instructions.Add(Instruction.Create(OpCodes.Call, Method(fixture, api, "SetAvailable"))); }
    install.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    var plugin = Types(fixture.Types).Single(t => t.FullName == "ByzantineSdk.SdkPlugin");
    var libraryBoundary = new FieldDefinition("FixtureLibraryBoundary", FieldAttributes.Public | FieldAttributes.Static, action); plugin.Fields.Add(libraryBoundary);
    var callback = Method(fixture, plugin.FullName, Hash(args[3]) == recipe.BeforeSHA256 ? "OnLibraryLoaded" : "InitializeLibrary");
    callback.Body = new MethodBody(callback); callback.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld, libraryBoundary)); callback.Body.Instructions.Add(Instruction.Create(OpCodes.Callvirt, invoke)); callback.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    var native = Types(fixture.Types).Single(t => t.FullName == "ByzantineSdk.NativeHooks");
    var nativeBoundary = new FieldDefinition("FixtureNativeCleanup", FieldAttributes.Public | FieldAttributes.Static, action); native.Fields.Add(nativeBoundary);
    var dispose = native.Methods.Single(m => m.Name == "Dispose"); dispose.Body = new MethodBody(dispose);
    dispose.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld, nativeBoundary)); dispose.Body.Instructions.Add(Instruction.Create(OpCodes.Callvirt, invoke)); dispose.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    if (Hash(args[3]) != recipe.BeforeSHA256) {
        var owner = Types(fixture.Types).Single(t => t.FullName == recipe.Helper);
        var hostBoundary = new FieldDefinition("FixtureHostBoundary", FieldAttributes.Public | FieldAttributes.Static, action); owner.Fields.Add(hostBoundary);
        var create = owner.Methods.Single(m => m.Name == "CreateHost"); create.Body = new MethodBody(create);
        create.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld, hostBoundary)); create.Body.Instructions.Add(Instruction.Create(OpCodes.Callvirt, invoke)); create.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    }
    fixture.Write(args[6]);
    Console.WriteLine("NONDEPLOYABLE fixture: detour construction/native initialization/native transaction disposal/Unity host allocation replaced by controlled boundaries; actual SDK lifecycle, owner, callback guard, cleanup dispatch and SE library event bodies retained.");
}
else if (args[0] == "patch") { Apply(before); before.Write(args[3]); using var original = ModuleDefinition.ReadModule(args[2], rp); using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(original, candidate); }
else if (args[0] is "verify" or "test") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(before, candidate);
    if (args[0] == "test") {
        Reject(before, "silent-baseline");
        foreach (string fault in new[] { "foreign-method", "owned-awake", "cleanup", "callback", "helper", "layout", "cctor", "version" }) {
            using var corrupt = ModuleDefinition.ReadModule(args[3], rp);
            if (fault == "foreign-method") Types(corrupt.Types).SelectMany(t => t.Methods).First(m => m.HasBody && !Owned(m) && m.DeclaringType.FullName != recipe.Helper).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "owned-awake") Method(corrupt, "ByzantineSdk.SdkPlugin", "Awake").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "cleanup") Method(corrupt, "ByzantineSdk.SdkPlugin", "ShutdownResources").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "callback") Method(corrupt, "ByzantineSdk.SdkPlugin", "OnLibraryLoaded").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "helper") Types(corrupt.Types).Single(t => t.FullName == recipe.Helper).Fields[0].Name += "bad";
            if (fault == "layout") Types(corrupt.Types).SelectMany(t => t.Fields).First(f => !f.IsLiteral).Name += "bad";
            if (fault == "cctor") Method(corrupt, "ByzantineSdk.GameMapperAPI", ".cctor").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
            if (fault == "version") Version(corrupt).ConstructorArguments[2] = new CustomAttributeArgument(corrupt.TypeSystem.String, "99.0.0");
            Reject(corrupt, fault);
        }
        Console.WriteLine("PASS owner delta only; original flag stores, API bodies, static initializers, initialization and cleanup operations protected; controlled-boundary CLR tests supply lifecycle coverage.");
    }
} else throw new ArgumentException("Unknown mode");

void Reject(ModuleDefinition candidate, string fault) { bool rejected = false; try { Verify(before, candidate); } catch { rejected = true; } Require(rejected, "Accepted " + fault); Console.WriteLine("PASS rejects " + fault); }

void Apply(ModuleDefinition module) {
    Require(recipe.Helper == "ByzantineSdkLifetime.PersistentOwner", "Owner scope differs");
    Require((string)Version(module).ConstructorArguments[2].Value == recipe.BeforeVersion, "SDK plugin version differs");
    var helper = CloneHelper(module);
    var mark = Method(module, "ByzantineSdkDiagnostics.LifetimeTrace", "Mark");
    var plugin = Types(module.Types).Single(t => t.FullName == "ByzantineSdk.SdkPlugin");
    var cleanup = Method(module, plugin.FullName, "OnDestroy"); cleanup.Name = "ShutdownResources";
    cleanup.Body.Instructions.Single(i => i.OpCode == OpCodes.Ldstr && (string)i.Operand == "destroy").Operand = "owner-cleanup";
    var library = Method(module, plugin.FullName, "OnLibraryLoaded"); library.Name = "InitializeLibrary";
    var guarded = new MethodDefinition("OnLibraryLoaded", library.Attributes, module.TypeSystem.Void);
    guarded.Parameters.Add(new ParameterDefinition(library.Parameters[0].Name, library.Parameters[0].Attributes, library.Parameters[0].ParameterType)); plugin.Methods.Add(guarded);
    var ret = Instruction.Create(OpCodes.Ret); var bodyStart = Instruction.Create(OpCodes.Ldarg_0);
    var finallyStart = Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "ExitCallback"));
    var callbackFailure = Instruction.Create(OpCodes.Pop);
    foreach (var i in new[] { Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "EnterCallback")), Instruction.Create(OpCodes.Brtrue, bodyStart), Instruction.Create(OpCodes.Ret), bodyStart, Instruction.Create(OpCodes.Ldarg_1), Instruction.Create(OpCodes.Call, library), Instruction.Create(OpCodes.Leave, ret), callbackFailure, Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "StartupFailed")), Instruction.Create(OpCodes.Rethrow), finallyStart, Instruction.Create(OpCodes.Endfinally), ret }) guarded.Body.Instructions.Add(i);
    guarded.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = new TypeReference("System", "Exception", module, module.TypeSystem.CoreLibrary), TryStart = bodyStart, TryEnd = callbackFailure, HandlerStart = callbackFailure, HandlerEnd = finallyStart });
    guarded.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally) { TryStart = bodyStart, TryEnd = finallyStart, HandlerStart = finallyStart, HandlerEnd = ret });
    foreach (var method in plugin.Methods.Where(m => m.HasBody)) foreach (var instruction in method.Body.Instructions) if (ReferenceEquals(instruction.Operand, library) && method != guarded) instruction.Operand = guarded;
    var awake = Method(module, "ByzantineSdk.SdkPlugin", "Awake");
    var install = awake.Body.Instructions.Single(i => i.OpCode == OpCodes.Call && i.Operand is MethodReference m && m.FullName == "System.Void ByzantineSdk.ManagedHooks::Install()");
    Require(!awake.Body.ExceptionHandlers.Any(), "Awake exception scope changed");
    var oldReturn = awake.Body.Instructions.Last(); Require(oldReturn.OpCode == OpCodes.Ret, "Awake final return changed");
    var start = helper.Methods.Single(m => m.Name == "Start");
    MethodReference Ctor(TypeReference type) { var ctor = new MethodReference(".ctor", module.TypeSystem.Void, type) { HasThis = true }; ctor.Parameters.Add(new ParameterDefinition(module.TypeSystem.Object)); ctor.Parameters.Add(new ParameterDefinition(module.TypeSystem.IntPtr)); return ctor; }
    var cleanupCtor = Ctor(start.Parameters[0].ParameterType); var logCtor = Ctor(start.Parameters[1].ParameterType);
    var tryBoundary = Instruction.Create(OpCodes.Nop);
    InsertBefore(awake, install, new[] { Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldftn, cleanup), Instruction.Create(OpCodes.Newobj, cleanupCtor), Instruction.Create(OpCodes.Ldnull), Instruction.Create(OpCodes.Ldftn, Method(module, "ByzantineSdk.LogHelper", "Information")), Instruction.Create(OpCodes.Newobj, logCtor), Instruction.Create(OpCodes.Call, start), Instruction.Create(OpCodes.Brtrue, tryBoundary), Instruction.Create(OpCodes.Ret), tryBoundary, Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "EnterCallback")), Instruction.Create(OpCodes.Brtrue, install), Instruction.Create(OpCodes.Ret) });
    var finalReturn = Instruction.Create(OpCodes.Ret);
    var failure = Instruction.Create(OpCodes.Pop);
    var awakeFinally = Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "ExitCallback"));
    oldReturn.OpCode = OpCodes.Leave; oldReturn.Operand = finalReturn;
    foreach (var i in new[] { failure, Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "StartupFailed")), Instruction.Create(OpCodes.Rethrow), awakeFinally, Instruction.Create(OpCodes.Endfinally), finalReturn }) awake.Body.Instructions.Add(i);
    awake.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = new TypeReference("System", "Exception", module, module.TypeSystem.CoreLibrary), TryStart = install, TryEnd = failure, HandlerStart = failure, HandlerEnd = awakeFinally });
    awake.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally) { TryStart = install, TryEnd = awakeFinally, HandlerStart = awakeFinally, HandlerEnd = finalReturn });
    var destroy = new MethodDefinition("OnDestroy", cleanup.Attributes, module.TypeSystem.Void); plugin.Methods.Add(destroy);
    foreach (var i in new[] { Instruction.Create(OpCodes.Ldstr, "destroy"), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, mark), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldftn, cleanup), Instruction.Create(OpCodes.Newobj, cleanupCtor), Instruction.Create(OpCodes.Call, helper.Methods.Single(m => m.Name == "ShellDestroyed")), Instruction.Create(OpCodes.Ret) }) destroy.Body.Instructions.Add(i);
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
    var clone = new TypeDefinition(source.Namespace, source.Name, source.Attributes, module.ImportReference(source.BaseType)); module.Types.Add(clone);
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
    File.WriteAllText(args[6], JsonSerializer.Serialize(new { schema = "garrison_durable_owner_scope/1", result = "PASS", beforeSHA256 = Hash(args[2]), afterSHA256 = Hash(args[3]), helperSHA256 = Hash(args[4]), beforeVersion = recipe.BeforeVersion, afterVersion = recipe.AfterVersion, changedOriginalMethods = 3, preservedMethods = preserved, helperMethods = ct[recipe.Helper].Methods.Count, allOriginalLayoutsResourcesReferencesPreserved = true, originalStaticInitializersAndFlagStoresPreserved = true, placementAPIBodiesChanged = false, hooksAdded = false, cleanupOperationsPreserved = true }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
    Console.WriteLine($"PASS exact durable owner delta: {preserved} other methods, original stores/initializers/layouts/resources/references and cleanup operations preserved.");
}

static void InsertBefore(MethodDefinition method, Instruction anchor, IEnumerable<Instruction> values) { var il = method.Body.GetILProcessor(); foreach (var instruction in values) il.InsertBefore(anchor, instruction); }
static bool Owned(MethodDefinition method) => method.DeclaringType.FullName == "ByzantineSdk.SdkPlugin" && method.Name is "Awake" or "OnDestroy" or "OnLibraryLoaded" or "ShutdownResources" or "InitializeLibrary";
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
sealed record Recipe(string BeforeSHA256, string BeforeVersion, string AfterVersion, string ManagedGameSHA256, string ExtenderSHA256, string BepInExSHA256, string UnityCoreSHA256, string Target, string Helper, int Budget);
