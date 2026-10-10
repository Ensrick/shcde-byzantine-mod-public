using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 6) throw new ArgumentException("patch|verify|test <game> <before> <after> <recipe> <receipt>");
var recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[4]), new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
var resolver = new DefaultAssemblyResolver();
resolver.AddSearchDirectory(Path.Combine(args[1], "BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed"));
foreach (var d in Directory.GetDirectories(Path.Combine(args[1], "BepInEx/plugins"), "*", SearchOption.AllDirectories)) resolver.AddSearchDirectory(d);
var rp = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
Require(Hash(args[2]) == recipe.BeforeSHA256, "Installed baseline differs");
Require(Path.GetFullPath(args[2]) != Path.GetFullPath(args[3]), "Cannot overwrite baseline");
string gameAssembly = Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll");
Require(Hash(gameAssembly) == recipe.ManagedGameSHA256, "Managed game contract differs");
using var game = ModuleDefinition.ReadModule(gameAssembly, rp);
using var before = ModuleDefinition.ReadModule(args[2], rp);
CheckEntry(before);
if (args[0] == "patch") {
    Apply(before); before.Write(args[3]);
    using var original = ModuleDefinition.ReadModule(args[2], rp);
    using var candidate = ModuleDefinition.ReadModule(args[3], rp);
    Verify(original, candidate);
} else if (args[0] == "verify") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(before, candidate);
} else if (args[0] == "test") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp);
    Verify(before, candidate);
    bool rejected = false; try { Verify(before, before); } catch { rejected = true; }
    Require(rejected, "Old silent baseline accepted");
    Console.WriteLine("RED: old production Place has no click/gate diagnostic; candidate contract rejects it.");
    for (int mask = 0; mask < 16; mask++) {
        var a = Execute(Place(before), mask); var b = Execute(Place(candidate), mask);
        Require(a.Calls.SequenceEqual(b.Calls), "Protected evaluation/Begin/warning changed, case " + mask);
        Require(b.Stages.First() == "entry", "No actual Place entry diagnostic");
        string expected = (mask & 1) == 0 ? "reject-viewmodel" : (mask & 2) == 0 ? "reject-hidden" : (mask & 4) == 0 ? "reject-disabled" : (mask & 8) == 0 ? "cursor-not-armed" : "cursor-armed";
        Require(b.Stages.Last() == expected, "Wrong failed gate, case " + mask);
    }
    Console.WriteLine("GREEN: 16 actual before/candidate Place IL paths preserve gate evaluation, Begin exactly once and original warning. UI and native callees simulated.");
    foreach (string mutation in new[] { "foreign-method", "place-method", "helper", "field-layout", "version" }) {
        using var corrupt = ModuleDefinition.ReadModule(args[3], rp);
        if (mutation == "foreign-method") Types(corrupt.Types).SelectMany(t => t.Methods).First(m => m.HasBody && m.Name != "Place" && m.DeclaringType.FullName != recipe.Helper).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
        if (mutation == "place-method") Place(corrupt).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
        if (mutation == "helper") Types(corrupt.Types).Single(t => t.FullName == recipe.Helper).Fields[0].Name += "bad";
        if (mutation == "field-layout") Types(corrupt.Types).SelectMany(t => t.Fields).First(f => !f.IsLiteral).Name += "bad";
        if (mutation == "version") Version(corrupt).ConstructorArguments[2] = new CustomAttributeArgument(corrupt.TypeSystem.String, "99.0.0");
        rejected = false; try { Verify(before, corrupt); } catch { rejected = true; }
        Require(rejected, "Mutation accepted: " + mutation); Console.WriteLine("PASS rejects " + mutation);
    }
} else throw new ArgumentException("Unknown mode");

MethodDefinition Place(ModuleDefinition m) => Types(m.Types).Single(t => t.FullName == "StrongholdStaticPreview.GarrisonBuildButton").Methods.Single(m => m.Name == "Place");
CustomAttribute Version(ModuleDefinition m) => Types(m.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
void CheckEntry(ModuleDefinition m) {
    var place = Place(m);
    var callers = Types(m.Types).SelectMany(t => t.Methods).Where(x => x.HasBody && x.Body.Instructions.Any(i => i.Operand is MethodReference r && r.FullName == place.FullName)).ToArray();
    Require(callers.Length == 2 && callers.Any(x => x.Name == "PlaceForAudit") && callers.Any(x => x.Name.Contains("<Attach>")), "Actual Click delegate/Place contract changed");
    var attach = place.DeclaringType.Methods.Single(x => x.Name == "Attach");
    Require(attach.Body.Instructions.Count(i => i.Operand is MethodReference r && r.Name == "add_Click") == 1, "Click binding differs");
}
void Apply(ModuleDefinition m) {
    Require((string)Version(m).ConstructorArguments[2].Value == recipe.BeforeVersion, "Plugin version differs");
    Require(recipe.Budget == 64, "Unexpected budget");
    var place = Place(m); var original = place.Body.Instructions;
    MethodReference Call(string name) => original.Select(i => i.Operand).OfType<MethodReference>().Single(x => x.Name == name);
    var vm = Call("ViewModel"); var visible = Call("get_Visible"); var enabled = Call("get_IsEnabled"); var begin = Call("Begin"); var warning = Call("LogWarning");
    FieldReference Field(string name) => original.Select(i => i.Operand).OfType<FieldReference>().Single(x => x.Name == name);
    var logger = Field("log"); var button = Field("garrison"); var placement = Field("placement");
    var helper = new TypeDefinition("ByzantineGarrisonDiagnostics", "ClickTrace", TypeAttributes.NotPublic | TypeAttributes.Abstract | TypeAttributes.Sealed | TypeAttributes.BeforeFieldInit, m.TypeSystem.Object);
    m.Types.Add(helper);
    var count = new FieldDefinition("count", FieldAttributes.Private | FieldAttributes.Static, m.TypeSystem.Int32); helper.Fields.Add(count);
    var emit = new MethodDefinition("Emit", MethodAttributes.Assembly | MethodAttributes.Static | MethodAttributes.HideBySig, m.TypeSystem.Void);
    emit.Parameters.Add(new ParameterDefinition("log", ParameterAttributes.None, m.ImportReference(logger.FieldType)));
    emit.Parameters.Add(new ParameterDefinition("stage", ParameterAttributes.None, m.TypeSystem.String)); helper.Methods.Add(emit);
    // Guarded diagnostic: no output after64 records; logging failures cannot alter placement.
    var e = emit.Body.GetILProcessor(); var end = Instruction.Create(OpCodes.Ret); var catchStart = Instruction.Create(OpCodes.Pop);
    var logInfo = new MethodReference("LogInfo", m.TypeSystem.Void, m.ImportReference(logger.FieldType)) { HasThis = true }; logInfo.Parameters.Add(new ParameterDefinition(m.TypeSystem.Object));
    // Bind primitives directly to the module's existing mscorlib, without tool-runtime references.
    var increment = new MethodReference("Increment", m.TypeSystem.Int32, new TypeReference("System.Threading", "Interlocked", m, m.TypeSystem.CoreLibrary)); increment.Parameters.Add(new ParameterDefinition(new ByReferenceType(m.TypeSystem.Int32)));
    var concat = new MethodReference("Concat", m.TypeSystem.String, m.TypeSystem.String); concat.Parameters.Add(new ParameterDefinition(m.TypeSystem.String)); concat.Parameters.Add(new ParameterDefinition(m.TypeSystem.String));
    e.Append(Instruction.Create(OpCodes.Ldsflda, count)); e.Append(Instruction.Create(OpCodes.Call, increment)); e.Append(Instruction.Create(OpCodes.Ldc_I4, 64));
    var allowed = Instruction.Create(OpCodes.Ldarg_0); e.Append(Instruction.Create(OpCodes.Ble, allowed)); e.Append(Instruction.Create(OpCodes.Leave, end));
    e.Append(allowed); e.Append(Instruction.Create(OpCodes.Ldstr, "GARRISON_CLICK schema=1 stage=")); e.Append(Instruction.Create(OpCodes.Ldarg_1)); e.Append(Instruction.Create(OpCodes.Call, concat)); e.Append(Instruction.Create(OpCodes.Callvirt, logInfo)); e.Append(Instruction.Create(OpCodes.Leave, end)); e.Append(catchStart); e.Append(Instruction.Create(OpCodes.Leave, end)); e.Append(end);
    emit.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = m.TypeSystem.Object, TryStart = emit.Body.Instructions[0], TryEnd = catchStart, HandlerStart = catchStart, HandlerEnd = end });
    // Read-only native pause gate. The named getter must remain a plain field read.
    var director = game.Types.Single(t => t.FullName == "Director"); var paused = director.Methods.Single(x => x.Name == "get_Paused");
    Require(paused.Body.Instructions.Count == 3 && paused.Body.Instructions[0].OpCode == OpCodes.Ldarg_0 && paused.Body.Instructions[1].Operand is FieldReference f && f.Name == "paused" && f.FieldType.FullName == "System.Boolean" && paused.Body.Instructions[2].OpCode == OpCodes.Ret, "Pause getter is no longer a pure read");
    var context = new MethodDefinition("Context", emit.Attributes, m.TypeSystem.Void); context.Parameters.Add(new ParameterDefinition("log", ParameterAttributes.None, m.ImportReference(logger.FieldType))); helper.Methods.Add(context);
    var c = context.Body.GetILProcessor(); var finish = Instruction.Create(OpCodes.Ret); var failure = Instruction.Create(OpCodes.Pop);
    var missing = Instruction.Create(OpCodes.Ldarg_0); var isPaused = Instruction.Create(OpCodes.Ldarg_0); var instance = m.ImportReference(director.Fields.Single(f => f.Name == "instance" && f.IsPublic && f.IsStatic));
    c.Append(Instruction.Create(OpCodes.Ldsfld, instance)); c.Append(Instruction.Create(OpCodes.Brfalse, missing)); c.Append(Instruction.Create(OpCodes.Ldsfld, instance)); c.Append(Instruction.Create(OpCodes.Callvirt, m.ImportReference(paused))); c.Append(Instruction.Create(OpCodes.Brtrue, isPaused));
    c.Append(Instruction.Create(OpCodes.Ldarg_0)); c.Append(Instruction.Create(OpCodes.Ldstr, "native-unpaused")); c.Append(Instruction.Create(OpCodes.Call, emit)); c.Append(Instruction.Create(OpCodes.Leave, finish));
    c.Append(isPaused); c.Append(Instruction.Create(OpCodes.Ldstr, "native-paused")); c.Append(Instruction.Create(OpCodes.Call, emit)); c.Append(Instruction.Create(OpCodes.Leave, finish));
    c.Append(missing); c.Append(Instruction.Create(OpCodes.Ldstr, "director-missing")); c.Append(Instruction.Create(OpCodes.Call, emit)); c.Append(Instruction.Create(OpCodes.Leave, finish));
    c.Append(failure); c.Append(Instruction.Create(OpCodes.Leave, finish)); c.Append(finish);
    context.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = m.TypeSystem.Object, TryStart = context.Body.Instructions[0], TryEnd = failure, HandlerStart = failure, HandlerEnd = finish });
    place.Body = new MethodBody(place); var il = place.Body.GetILProcessor();
    void Trace(string stage) { il.Append(Instruction.Create(OpCodes.Ldarg_0)); il.Append(Instruction.Create(OpCodes.Ldfld, logger)); il.Append(Instruction.Create(OpCodes.Ldstr, stage)); il.Append(Instruction.Create(OpCodes.Call, emit)); }
    var haveVM = Instruction.Create(OpCodes.Ldarg_0); var shown = Instruction.Create(OpCodes.Ldarg_0); var canBegin = Instruction.Create(OpCodes.Ldarg_0); var armed = Instruction.Create(OpCodes.Ldarg_0);
    Trace("entry"); il.Append(Instruction.Create(OpCodes.Call, vm)); il.Append(Instruction.Create(OpCodes.Brtrue, haveVM)); Trace("reject-viewmodel"); il.Append(Instruction.Create(OpCodes.Ret));
    il.Append(haveVM); il.Append(Instruction.Create(OpCodes.Call, visible)); il.Append(Instruction.Create(OpCodes.Brtrue, shown)); Trace("reject-hidden"); il.Append(Instruction.Create(OpCodes.Ret));
    il.Append(shown); il.Append(Instruction.Create(OpCodes.Ldfld, button)); il.Append(Instruction.Create(OpCodes.Callvirt, enabled)); il.Append(Instruction.Create(OpCodes.Brtrue, canBegin)); Trace("reject-disabled"); il.Append(Instruction.Create(OpCodes.Ret));
    il.Append(canBegin); il.Append(Instruction.Create(OpCodes.Ldfld, logger)); il.Append(Instruction.Create(OpCodes.Call, context)); Trace("begin");
    il.Append(Instruction.Create(OpCodes.Ldarg_0)); il.Append(Instruction.Create(OpCodes.Ldfld, placement)); il.Append(Instruction.Create(OpCodes.Callvirt, begin)); il.Append(Instruction.Create(OpCodes.Brtrue, armed)); Trace("cursor-not-armed");
    il.Append(Instruction.Create(OpCodes.Ldarg_0)); il.Append(Instruction.Create(OpCodes.Ldfld, logger)); il.Append(Instruction.Create(OpCodes.Ldstr, "Imperial Garrison placement did not arm.")); il.Append(Instruction.Create(OpCodes.Callvirt, warning)); il.Append(Instruction.Create(OpCodes.Ret));
    il.Append(armed); il.Append(Instruction.Create(OpCodes.Ldfld, logger)); il.Append(Instruction.Create(OpCodes.Ldstr, "cursor-armed")); il.Append(Instruction.Create(OpCodes.Call, emit)); il.Append(Instruction.Create(OpCodes.Ret));
    Version(m).ConstructorArguments[2] = new CustomAttributeArgument(m.TypeSystem.String, recipe.AfterVersion);
}
void Verify(ModuleDefinition a, ModuleDefinition b) {
    using var expected = ModuleDefinition.ReadModule(args[2], rp); Apply(expected);
    Require(a.Assembly.Name.FullName == b.Assembly.Name.FullName && Attrs(a.Assembly.CustomAttributes, false) == Attrs(b.Assembly.CustomAttributes, false), "Assembly identity/attributes changed");
    Require(a.AssemblyReferences.Select(r => r.FullName).SequenceEqual(b.AssemblyReferences.Select(r => r.FullName)), "Dependencies changed");
    Require(a.Resources.Select(Resource).SequenceEqual(b.Resources.Select(Resource)), "Resources changed");
    var et = Types(expected.Types).ToDictionary(t => t.FullName); var bt = Types(b.Types).ToDictionary(t => t.FullName);
    Require(et.Keys.Order().SequenceEqual(bt.Keys.Order()), "Types changed"); int preserved = 0;
    foreach (var p in et) {
        var x = p.Value; var y = bt[p.Key]; Require(TypeSig(x) == TypeSig(y), "Type layout/attributes changed: " + x.FullName);
        Require(x.Methods.Select(m => m.FullName).SequenceEqual(y.Methods.Select(m => m.FullName)), "Method inventory differs");
        foreach (var xm in x.Methods) { var ym = y.Methods.Single(m => m.FullName == xm.FullName); Require(MethodSig(xm) == MethodSig(ym) && Body(xm) == Body(ym), "Unexpected IL/metadata: " + xm.FullName); if (x.FullName != recipe.Helper && xm.FullName != Place(expected).FullName) preserved++; }
    }
    Require((string)Version(b).ConstructorArguments[2].Value == recipe.AfterVersion, "Version differs"); CheckEntry(b);
    File.WriteAllText(args[5], JsonSerializer.Serialize(new { schema = "garrison_click_scope/1", result = "PASS", beforeSHA256 = Hash(args[2]), afterSHA256 = Hash(args[3]), beforeVersion = recipe.BeforeVersion, afterVersion = recipe.AfterVersion, preservedMethods = preserved, changedOriginalMethods = 1, helperMethods = 2, originalLayoutsPreserved = Types(a.Types).Count(), nativeHooksAdded = false, placementSemanticsChanged = false, budget = 64 }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
    Console.WriteLine($"PASS exact diagnostic delta: {preserved} other methods and all original layouts/resources/references preserved.");
}

(List<string> Calls, List<string> Stages) Execute(MethodDefinition method, int mask) {
    // Execute the actual production Place instruction stream, with explicitly modeled callees.
    var calls = new List<string>(); var stages = new List<string>(); var stack = new Stack<object>(); var code = method.Body.Instructions;
    int pc = 0, steps = 0;
    while (pc < code.Count) {
        Require(++steps < 250, "IL interpreter loop"); var i = code[pc++];
        switch (i.OpCode.Code) {
            case Code.Ldarg_0: stack.Push(new object()); break;
            case Code.Ldstr: stack.Push((string)i.Operand); break;
            case Code.Ldfld: stack.Pop(); stack.Push(new object()); break;
            case Code.Call: case Code.Callvirt:
                var m = (MethodReference)i.Operand;
                if (m.Name == "Emit") { stages.Add((string)stack.Pop()); stack.Pop(); }
                else if (m.Name == "Context") stack.Pop();
                else if (m.Name == "LogWarning") { stack.Pop(); stack.Pop(); calls.Add("warning"); }
                else {
                    if (m.HasThis) stack.Pop(); calls.Add(m.Name);
                    stack.Push(m.Name switch { "ViewModel" => (mask & 1) == 0 ? null : new object(), "get_Visible" => (mask & 2) != 0, "get_IsEnabled" => (mask & 4) != 0, "Begin" => (mask & 8) != 0, _ => throw new Exception("Unexpected callee " + m.FullName) });
                }
                break;
            case Code.Brtrue: case Code.Brtrue_S: case Code.Brfalse: case Code.Brfalse_S:
                object value = stack.Pop(); bool condition = value != null && (!(value is bool flag) || flag);
                if (condition == (i.OpCode.Code is Code.Brtrue or Code.Brtrue_S)) pc = code.IndexOf((Instruction)i.Operand); break;
            case Code.Ret: Require(stack.Count == 0, "Unbalanced return"); return (calls, stages);
            default: throw new Exception("Unmodeled production instruction " + i);
        }
    }
    throw new Exception("No return");
}

// Metadata and instruction-index fingerprints adapted from the committed quarantine verifier.
static void Require(bool pass, string why) { if (!pass) throw new Exception(why); }
static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> input) { foreach (var t in input) { yield return t; foreach (var n in Types(t.NestedTypes)) yield return n; } }
static string Attrs(IEnumerable<CustomAttribute> attrs, bool maskVersion) => string.Join("\n", attrs.Select(a => a.Constructor.FullName + "|" + string.Join(",", a.ConstructorArguments.Select((v, i) => maskVersion && a.AttributeType.FullName == "BepInEx.BepInPlugin" && i == 2 ? "<version>" : v.Type.FullName + ":" + v.Value)) + "|" + string.Join(",", a.Fields.Concat(a.Properties).Select(n => n.Name + ":" + n.Argument.Value))));
static string TypeSig(TypeDefinition t) => t.FullName + "|" + t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" + Attrs(t.CustomAttributes, true) + "|" + string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + f.Constant + ":" + Convert.ToHexString(f.InitialValue ?? Array.Empty<byte>()) + ":" + Attrs(f.CustomAttributes, false))) + "|" + string.Join("\n", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" + string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" + string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
static string MethodSig(MethodDefinition m) => m.FullName + "|" + m.Attributes + "|" + m.ImplAttributes + "|" + Attrs(m.CustomAttributes, false) + "|" + string.Join(",", m.Parameters.Select(p => p.Name + ":" + p.Attributes + ":" + p.Constant));
static string Resource(Resource r) => r.Name + ":" + r.Attributes + ":" + (r is EmbeddedResource e ? Convert.ToHexString(SHA256.HashData(e.GetResourceData())) : r.ToString());
static string Body(MethodDefinition m) {
    if (!m.HasBody) return "none";
    var positions = m.Body.Instructions.Select((i, n) => (i, n)).ToDictionary(p => p.i, p => p.n);
    string Pos(Instruction i) => i == null ? "end" : positions[i].ToString();
    string Operand(object o) => o switch { null => "", Instruction i => "@" + Pos(i), Instruction[] a => string.Join(",", a.Select(Pos)), VariableDefinition v => "V" + v.Index, ParameterDefinition p => "P" + p.Index, MemberReference r => r.FullName, _ => o.GetType().Name + ":" + Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture) };
    return m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" + string.Join("\n", m.Body.Instructions.Select(i => i.OpCode.Code + ":" + Operand(i.Operand))) + "|" + string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" + Pos(e.TryStart) + ":" + Pos(e.TryEnd) + ":" + Pos(e.HandlerStart) + ":" + Pos(e.HandlerEnd)));
}
sealed record Recipe(string BeforeSHA256, string BeforeVersion, string AfterVersion, string ManagedGameSHA256, string Target, string Helper, int Budget);
