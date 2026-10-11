using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 6) throw new ArgumentException("patch|verify|test <game> <before> <candidate> <recipe> <scope>");
var recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[4]), new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
var resolver = new DefaultAssemblyResolver();
resolver.AddSearchDirectory(Path.Combine(args[1], "BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed"));
foreach (var d in Directory.GetDirectories(Path.Combine(args[1], "BepInEx/plugins"), "*", SearchOption.AllDirectories)) resolver.AddSearchDirectory(d);
var rp = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
Require(Hash(args[2]) == recipe.BeforeSHA256, "Exact installed SDK baseline differs");
Require(Path.GetFullPath(args[2]) != Path.GetFullPath(args[3]), "Cannot overwrite preserved SDK");
string managed = Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll");
Require(Hash(managed) == recipe.ManagedGameSHA256, "Managed production contract differs");
Require(Hash(Path.Combine(args[1], "BepInEx/plugins/000shcdese/SHCDESE.dll")) == recipe.ExtenderSHA256, "Extender baseline differs");
using var game = ModuleDefinition.ReadModule(managed, rp);
using var before = ModuleDefinition.ReadModule(args[2], rp);
if (args[0] == "patch") {
    Apply(before); before.Write(args[3]);
    using var original = ModuleDefinition.ReadModule(args[2], rp);
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(original, candidate);
} else if (args[0] == "verify") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(before, candidate);
} else if (args[0] == "test") {
    using var candidate = ModuleDefinition.ReadModule(args[3], rp); Verify(before, candidate);
    bool rejected = false; try { Verify(before, before); } catch { rejected = true; }
    Require(rejected, "Silent old SDK accepted diagnostic contract");
    Console.WriteLine("RED: installed SDK has no boundary/rejection/hook/native-result traces.");
    TestBoundaries(before, candidate);
    foreach (string mutation in new[] { "foreign-method", "edited-method", "helper", "field-layout", "version" }) {
        using var corrupt = ModuleDefinition.ReadModule(args[3], rp);
        if (mutation == "foreign-method") Types(corrupt.Types).SelectMany(t => t.Methods).First(m => m.HasBody && !Owned(m) && m.DeclaringType.FullName != recipe.Helper).Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
        if (mutation == "edited-method") Method(corrupt, "ByzantineSdk.GameMapperAPI", "BeginPlacement").Body.Instructions.Insert(0, Instruction.Create(OpCodes.Nop));
        if (mutation == "helper") Types(corrupt.Types).Single(t => t.FullName == recipe.Helper).Fields[0].Name += "bad";
        if (mutation == "field-layout") Types(corrupt.Types).SelectMany(t => t.Fields).First(f => !f.IsLiteral).Name += "bad";
        if (mutation == "version") Version(corrupt).ConstructorArguments[2] = new CustomAttributeArgument(corrupt.TypeSystem.String, "99.0.0");
        rejected = false; try { Verify(before, corrupt); } catch { rejected = true; }
        Require(rejected, "Mutation accepted: " + mutation); Console.WriteLine("PASS rejects " + mutation);
    }
} else throw new ArgumentException("Unknown mode");

void Apply(ModuleDefinition m) {
    Require(recipe.Mapper == 87 && recipe.Budget == 64, "Diagnostic scope changed");
    Require((string)Version(m).ConstructorArguments[2].Value == recipe.BeforeVersion, "SDK plugin version differs");
    var begin = Method(m, "ByzantineSdk.GameMapperAPI", "BeginPlacement");
    var start = Method(m, "ByzantineSdk.ManagedHooks", "StartMapperHook");
    var place = Method(m, "ByzantineSdk.ManagedHooks", "PlaceMapperHook");
    var uninstall = Method(m, "ByzantineSdk.ManagedHooks", "Uninstall");
    Require(begin.Body.Instructions.Count(i => i.Operand is MethodReference r && r.Name == "placeBuildingInteraction") == 1, "Native dispatch contract differs");
    Require(start.Body.Instructions.Count(i => i.Operand is MethodReference r && r.Name == "Raise") == 1, "Start event contract differs");
    Require(place.Body.Instructions.Count(i => i.Operand is MethodReference r && r.Name == "Raise") == 2, "Placement event contract differs");
    var helper = new TypeDefinition("ByzantineSdkDiagnostics", "MapperTrace", TypeAttributes.NotPublic | TypeAttributes.Abstract | TypeAttributes.Sealed | TypeAttributes.BeforeFieldInit, m.TypeSystem.Object); m.Types.Add(helper);
    var count = new FieldDefinition("count", FieldAttributes.Private | FieldAttributes.Static, m.TypeSystem.Int32); helper.Fields.Add(count);
    var active = new FieldDefinition("active", FieldAttributes.Private | FieldAttributes.Static, m.TypeSystem.Boolean); helper.Fields.Add(active);
    var emit = NewMethod("Emit", m.TypeSystem.Void, m.TypeSystem.Int32, m.TypeSystem.String, m.TypeSystem.Int32);
    var e = emit.Body.GetILProcessor(); var end = Instruction.Create(OpCodes.Ret); var catchStart = Instruction.Create(OpCodes.Pop);
    emit.Body.InitLocals = true; var record = new VariableDefinition(m.TypeSystem.Int32); emit.Body.Variables.Add(record);
    var increment = new MethodReference("Increment", m.TypeSystem.Int32, new TypeReference("System.Threading", "Interlocked", m, m.TypeSystem.CoreLibrary)); increment.Parameters.Add(new ParameterDefinition(new ByReferenceType(m.TypeSystem.Int32)));
    var concat = new MethodReference("Concat", m.TypeSystem.String, m.TypeSystem.String); for (int i = 0; i < 4; i++) concat.Parameters.Add(new ParameterDefinition(m.TypeSystem.String));
    var number = new MethodReference("ToString", m.TypeSystem.String, m.TypeSystem.Int32) { HasThis = true };
    var tryStart = Instruction.Create(OpCodes.Ldsflda, count);
    e.Append(Instruction.Create(OpCodes.Ldsfld, active)); e.Append(Instruction.Create(OpCodes.Brfalse, end));
    e.Append(Instruction.Create(OpCodes.Ldarg_2)); e.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Mapper)); e.Append(Instruction.Create(OpCodes.Beq, tryStart));
    e.Append(Instruction.Create(OpCodes.Ret)); e.Append(tryStart); e.Append(Instruction.Create(OpCodes.Call, increment)); e.Append(Instruction.Create(OpCodes.Stloc, record)); e.Append(Instruction.Create(OpCodes.Ldloc, record)); e.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Budget));
    var allowed = Instruction.Create(OpCodes.Ldloc, record); e.Append(Instruction.Create(OpCodes.Ble, allowed)); e.Append(Instruction.Create(OpCodes.Leave, end)); e.Append(allowed);
    var message = Instruction.Create(OpCodes.Ldstr, "GARRISON_MAPPER schema=1 stage=");
    e.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Budget)); e.Append(Instruction.Create(OpCodes.Bne_Un, message)); e.Append(Instruction.Create(OpCodes.Ldstr, "budget-exhausted")); e.Append(Instruction.Create(OpCodes.Starg, emit.Parameters[1])); e.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Budget)); e.Append(Instruction.Create(OpCodes.Starg, emit.Parameters[0])); e.Append(message);
    e.Append(Instruction.Create(OpCodes.Ldarg_1)); e.Append(Instruction.Create(OpCodes.Ldstr, " mapper=87 value=")); e.Append(Instruction.Create(OpCodes.Ldarga, emit.Parameters[0])); e.Append(Instruction.Create(OpCodes.Call, number)); e.Append(Instruction.Create(OpCodes.Call, concat));
    e.Append(Instruction.Create(OpCodes.Call, Method(m, "ByzantineSdk.LogHelper", "Information"))); e.Append(Instruction.Create(OpCodes.Leave, end)); e.Append(catchStart); e.Append(Instruction.Create(OpCodes.Leave, end)); e.Append(end);
    emit.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = m.TypeSystem.Object, TryStart = tryStart, TryEnd = catchStart, HandlerStart = catchStart, HandlerEnd = end });
    var gate = NewMethod("Gate", m.TypeSystem.Int32, m.TypeSystem.Int32, m.TypeSystem.String, m.TypeSystem.Int32); var g = gate.Body.GetILProcessor();
    g.Append(Instruction.Create(OpCodes.Ldarg_0)); g.Append(Instruction.Create(OpCodes.Ldarg_1)); g.Append(Instruction.Create(OpCodes.Ldarg_2)); g.Append(Instruction.Create(OpCodes.Call, emit)); g.Append(Instruction.Create(OpCodes.Ldarg_0)); g.Append(Instruction.Create(OpCodes.Ret));
    var placementEmit = NewMethod("Placement", m.TypeSystem.Void, m.TypeSystem.Int32, m.TypeSystem.String, m.TypeSystem.Int32, m.TypeSystem.Boolean, m.TypeSystem.Int32);
    var pe = placementEmit.Body.GetILProcessor(); var peEnd = Instruction.Create(OpCodes.Ret);
    pe.Append(Instruction.Create(OpCodes.Ldarg_3)); pe.Append(Instruction.Create(OpCodes.Brtrue, peEnd)); pe.Append(Instruction.Create(OpCodes.Ldarg, placementEmit.Parameters[4])); pe.Append(Instruction.Create(OpCodes.Ldc_I4_1)); pe.Append(Instruction.Create(OpCodes.Bne_Un, peEnd));
    pe.Append(Instruction.Create(OpCodes.Ldarg_0)); pe.Append(Instruction.Create(OpCodes.Ldarg_1)); pe.Append(Instruction.Create(OpCodes.Ldarg_2)); pe.Append(Instruction.Create(OpCodes.Call, emit)); pe.Append(peEnd);
    var placementGate = NewMethod("PlacementGate", m.TypeSystem.Int32, m.TypeSystem.Int32, m.TypeSystem.String, m.TypeSystem.Int32, m.TypeSystem.Boolean, m.TypeSystem.Int32);
    var pg = placementGate.Body.GetILProcessor(); for (int i = 0; i < 5; i++) pg.Append(Instruction.Create(OpCodes.Ldarg, placementGate.Parameters[i])); pg.Append(Instruction.Create(OpCodes.Call, placementEmit)); pg.Append(Instruction.Create(OpCodes.Ldarg_0)); pg.Append(Instruction.Create(OpCodes.Ret));
    var identity = NewMethod("Identity", m.TypeSystem.Void, m.TypeSystem.Int32);
    var ident = identity.Body.GetILProcessor(); var finish = Instruction.Create(OpCodes.Ret); var failure = Instruction.Create(OpCodes.Pop);
    ident.Append(Instruction.Create(OpCodes.Ldarg_0)); ident.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Mapper)); ident.Append(Instruction.Create(OpCodes.Bne_Un, finish));
    ident.Append(Instruction.Create(OpCodes.Ldsfld, count)); ident.Append(Instruction.Create(OpCodes.Ldc_I4, recipe.Budget)); ident.Append(Instruction.Create(OpCodes.Bge, finish));
    ident.Append(Instruction.Create(OpCodes.Ldc_I4_1)); ident.Append(Instruction.Create(OpCodes.Stsfld, active));
    var identityTryStart = Instruction.Create(OpCodes.Nop); ident.Append(identityTryStart);
    var reflectionType = new TypeReference("System", "Type", m, m.TypeSystem.CoreLibrary);
    var reflectionModule = new TypeReference("System.Reflection", "Module", m, m.TypeSystem.CoreLibrary);
    var guid = new TypeReference("System", "Guid", m, m.TypeSystem.CoreLibrary, true);
    var fromHandle = new MethodReference("GetTypeFromHandle", reflectionType, reflectionType); fromHandle.Parameters.Add(new ParameterDefinition(new TypeReference("System", "RuntimeTypeHandle", m, m.TypeSystem.CoreLibrary, true)));
    var getModule = new MethodReference("get_Module", reflectionModule, reflectionType) { HasThis = true };
    var getMvid = new MethodReference("get_ModuleVersionId", guid, reflectionModule) { HasThis = true };
    var guidString = new MethodReference("ToString", m.TypeSystem.String, guid) { HasThis = true };
    var concat2 = new MethodReference("Concat", m.TypeSystem.String, m.TypeSystem.String); concat2.Parameters.Add(new ParameterDefinition(m.TypeSystem.String)); concat2.Parameters.Add(new ParameterDefinition(m.TypeSystem.String));
    identity.Body.InitLocals = true; var idLocal = new VariableDefinition(guid); identity.Body.Variables.Add(idLocal);
    foreach (var pair in new[] { ("game-mvid=", m.ImportReference(game.Types.Single(t => t.FullName == "EngineInterface"))), ("sdk-mvid=", (TypeReference)begin.DeclaringType) }) {
        ident.Append(Instruction.Create(OpCodes.Ldc_I4_0)); ident.Append(Instruction.Create(OpCodes.Ldstr, pair.Item1)); ident.Append(Instruction.Create(OpCodes.Ldtoken, pair.Item2)); ident.Append(Instruction.Create(OpCodes.Call, fromHandle)); ident.Append(Instruction.Create(OpCodes.Callvirt, getModule)); ident.Append(Instruction.Create(OpCodes.Callvirt, getMvid)); ident.Append(Instruction.Create(OpCodes.Stloc, idLocal)); ident.Append(Instruction.Create(OpCodes.Ldloca, idLocal)); ident.Append(Instruction.Create(OpCodes.Call, guidString)); ident.Append(Instruction.Create(OpCodes.Call, concat2)); ident.Append(Instruction.Create(OpCodes.Ldarg_0)); ident.Append(Instruction.Create(OpCodes.Call, emit));
    }
    ident.Append(Instruction.Create(OpCodes.Leave, finish)); ident.Append(failure); ident.Append(Instruction.Create(OpCodes.Ldc_I4_0)); ident.Append(Instruction.Create(OpCodes.Ldstr, "identity-unavailable")); ident.Append(Instruction.Create(OpCodes.Ldarg_0)); ident.Append(Instruction.Create(OpCodes.Call, emit)); ident.Append(Instruction.Create(OpCodes.Leave, finish)); ident.Append(finish);
    identity.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch) { CatchType = m.TypeSystem.Object, TryStart = identityTryStart, TryEnd = failure, HandlerStart = failure, HandlerEnd = finish });
    foreach (var method in new[] { begin, start, place, uninstall }) method.Body.SimplifyMacros();
    InsertBefore(begin, begin.Body.Instructions[0], new[] { Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, identity) });
    foreach (var call in begin.Body.Instructions.Where(i => i.Operand is MethodReference r && (r.Name is "get_IsAvailable" or "op_Equality" or "get_CurrentAction")).ToArray()) {
        var r = (MethodReference)call.Operand;
        string stage = r.Name == "get_IsAvailable" ? "sdk-available" : r.Name == "get_CurrentAction" ? "action-after" : call.Previous.Previous.Operand is FieldReference f && f.DeclaringType.Name == "EditorDirector" ? "editor-shell-null" : "controls-shell-null";
        InsertAfter(begin, call, new[] { Instruction.Create(OpCodes.Ldstr, stage), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, gate) });
    }
    var dispatch = begin.Body.Instructions.Single(i => i.Operand is MethodReference r && r.Name == "placeBuildingInteraction");
    InsertBefore(begin, dispatch, Trace("dispatch-enter", null)); InsertAfter(begin, dispatch, Trace("dispatch-exit", null));
    var action = begin.Body.Instructions.Single(i => i.Operand is MethodReference r && r.Name == "get_CurrentAction");
    var controlsInstance = begin.Body.Instructions.Select(i => i.Operand).OfType<FieldReference>().First(f => f.DeclaringType.Name == "MainControls");
    var subAction = game.Types.Single(t => t.FullName == "MainControls").Methods.Single(x => x.Name == "get_CurrentSubAction");
    InsertBefore(begin, action.Previous, new[] { Instruction.Create(OpCodes.Ldsfld, controlsInstance), Instruction.Create(OpCodes.Callvirt, m.ImportReference(subAction)), Instruction.Create(OpCodes.Ldstr, "subaction-after"), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, gate), Instruction.Create(OpCodes.Pop) });
    InsertBefore(start, start.Body.Instructions[0], Trace("hook-enter", null));
    var storeResult = start.Body.Instructions.First(i => i.OpCode == OpCodes.Stloc); var resultLocal = (VariableDefinition)storeResult.Operand;
    InsertAfter(start, storeResult, Trace("native-result", resultLocal));
    var startRaise = start.Body.Instructions.Single(i => i.Operand is MethodReference r && r.Name == "Raise"); InsertAfter(start, startRaise, Trace("event-raised", null));
    var startCatch = start.Body.ExceptionHandlers.Single().HandlerStart; InsertBefore(start, startCatch, Trace("event-error", null));
    InsertBefore(place, place.Body.Instructions[0], PlaceTrace("placement-enter"));
    var raises = place.Body.Instructions.Where(i => i.Operand is MethodReference r && r.Name == "Raise").ToArray();
    InsertAfter(place, raises[0], PlaceTrace("placement-pre-raised")); InsertAfter(place, raises[1], PlaceTrace("placement-post-raised"));
    var skip = place.Body.Instructions.First(i => i.Operand is MethodReference r && r.Name == "get_SkipOriginal");
    InsertAfter(place, skip, new[] { Instruction.Create(OpCodes.Ldstr, "placement-skiporiginal"), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldarg, place.Parameters[6]), Instruction.Create(OpCodes.Ldarg, place.Parameters[7]), Instruction.Create(OpCodes.Call, placementGate) });
    InsertBefore(uninstall, uninstall.Body.Instructions[0], new[] { Instruction.Create(OpCodes.Ldc_I4_0), Instruction.Create(OpCodes.Ldstr, "sdk-uninstall"), Instruction.Create(OpCodes.Ldc_I4, recipe.Mapper), Instruction.Create(OpCodes.Call, emit) });
    foreach (var method in new[] { begin, start, place, uninstall }) method.Body.OptimizeMacros();
    Version(m).ConstructorArguments[2] = new CustomAttributeArgument(m.TypeSystem.String, recipe.AfterVersion);
    MethodDefinition NewMethod(string name, TypeReference returns, params TypeReference[] parameters) {
        var method = new MethodDefinition(name, MethodAttributes.Assembly | MethodAttributes.Static | MethodAttributes.HideBySig, returns); foreach (var p in parameters) method.Parameters.Add(new ParameterDefinition(p)); helper.Methods.Add(method); return method;
    }
    Instruction[] Trace(string stage, VariableDefinition value) => new[] { value == null ? Instruction.Create(OpCodes.Ldc_I4_0) : Instruction.Create(OpCodes.Ldloc, value), Instruction.Create(OpCodes.Ldstr, stage), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Call, emit) };
    Instruction[] PlaceTrace(string stage) => new[] { Instruction.Create(OpCodes.Ldc_I4_0), Instruction.Create(OpCodes.Ldstr, stage), Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldarg, place.Parameters[6]), Instruction.Create(OpCodes.Ldarg, place.Parameters[7]), Instruction.Create(OpCodes.Call, placementEmit) };
}

void Verify(ModuleDefinition original, ModuleDefinition candidate) {
    using var expected = ModuleDefinition.ReadModule(args[2], rp); Apply(expected);
    Require(original.Assembly.Name.FullName == candidate.Assembly.Name.FullName && Attrs(original.Assembly.CustomAttributes, false) == Attrs(candidate.Assembly.CustomAttributes, false), "Assembly identity changed");
    Require(original.AssemblyReferences.Select(r => r.FullName).SequenceEqual(candidate.AssemblyReferences.Select(r => r.FullName)), "Dependencies changed");
    Require(original.Resources.Select(Resource).SequenceEqual(candidate.Resources.Select(Resource)), "Resources changed");
    var et = Types(expected.Types).ToDictionary(t => t.FullName); var ct = Types(candidate.Types).ToDictionary(t => t.FullName);
    Require(et.Keys.Order().SequenceEqual(ct.Keys.Order()), "Type inventory changed"); int preserved = 0;
    foreach (var pair in et) {
        var x = pair.Value; var y = ct[pair.Key]; Require(TypeSig(x) == TypeSig(y), "Type metadata/layout differs: " + x.FullName);
        Require(x.Methods.Select(m => m.FullName).SequenceEqual(y.Methods.Select(m => m.FullName)), "Method inventory differs");
        foreach (var xm in x.Methods) { var ym = y.Methods.Single(m => m.FullName == xm.FullName); Require(MethodSig(xm) == MethodSig(ym) && Body(xm) == Body(ym), "Unexpected IL/metadata: " + xm.FullName); if (!Owned(xm) && x.FullName != recipe.Helper) preserved++; }
    }
    Require((string)Version(candidate).ConstructorArguments[2].Value == recipe.AfterVersion, "Version differs");
    File.WriteAllText(args[5], JsonSerializer.Serialize(new { schema = "garrison_mapper_scope/1", result = "PASS", beforeSHA256 = Hash(args[2]), afterSHA256 = Hash(args[3]), beforeVersion = recipe.BeforeVersion, afterVersion = recipe.AfterVersion, changedOriginalMethods = 4, preservedMethods = preserved, helperMethods = 5, allOriginalLayoutsResourcesReferencesPreserved = true, placementSemanticsChanged = false, hooksAdded = false, budget = recipe.Budget, mapper = recipe.Mapper, expectedGameMVID = game.Mvid.ToString(), expectedSdkMVID = original.Mvid.ToString() }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
    Console.WriteLine($"PASS exact diagnostic delta: {preserved} other methods, all original layouts/resources/references preserved.");
}

void TestBoundaries(ModuleDefinition old, ModuleDefinition candidate) {
    // Actual before/candidate SDK Begin instruction streams; native/UI callees are controlled boundaries.
    foreach (int mapper in new[] { 87, 272, 100 }) for (int mask = 0; mask < 32; mask++) {
        var a = Execute(Method(old, "ByzantineSdk.GameMapperAPI", "BeginPlacement"), mask, mapper);
        var b = Execute(Method(candidate, "ByzantineSdk.GameMapperAPI", "BeginPlacement"), mask, mapper);
        Require(a.Calls.SequenceEqual(b.Calls) && a.Result == b.Result, "Protected Begin native dispatch/result differs, mask=" + mask);
        if (mapper == 87) Require(b.Traces.Any(s => s.StartsWith("sdk-available=")), "Missing SDK availability trace");
        else Require(b.Traces.Count == 0, "Foreign mapper diagnostics leaked");
    }
    Console.WriteLine("GREEN:96 actual SDK Begin IL cases preserve call ordering, zero/one native dispatch and return across unavailable/delayed/destroyed editor/controls/paused/native-negative/native-success states. Native/UI callees modeled.");
}

(List<string> Calls, List<string> Traces, bool Result) Execute(MethodDefinition method, int mask, int mapper) {
    var calls = new List<string>(); var traces = new List<string>(); var stack = new Stack<object>(); var code = method.Body.Instructions;
    int pc = 0, steps = 0, action = 0, subAction = 0;
    while (pc < code.Count) {
        Require(++steps < 400, "IL interpreter loop"); var i = code[pc++];
        switch (i.OpCode.Code) {
            case Code.Ldarg_0: stack.Push(mapper); break;
            case Code.Ldstr: stack.Push((string)i.Operand); break;
            case Code.Ldc_I4_0: stack.Push(0); break;
            case Code.Ldc_I4_5: stack.Push(5); break;
            case Code.Ldnull: stack.Push(null); break;
            case Code.Ldsfld: var f = (FieldReference)i.Operand; stack.Push((mask & (f.DeclaringType.Name == "EditorDirector" ? 2 : 4)) != 0 ? null : f.DeclaringType.Name); break;
            case Code.Call: case Code.Callvirt:
                var m = (MethodReference)i.Operand;
                if (m.DeclaringType.FullName == recipe.Helper) {
                    if (m.Name == "Identity") { stack.Pop(); }
                    else { int mp = Convert.ToInt32(stack.Pop()); string stage = (string)stack.Pop(); int value = Convert.ToInt32(stack.Pop()); if (mp == 87) traces.Add(stage + "=" + value); if (m.Name == "Gate") stack.Push(value); }
                } else if (m.Name == "get_IsAvailable") { calls.Add(m.Name); stack.Push((mask & 1) == 0 ? 1 : 0); }
                else if (m.Name == "op_Equality") { object right = stack.Pop(), left = stack.Pop(); calls.Add(m.Name); stack.Push(Equals(right, left) ? 1 : 0); }
                else if (m.Name == "placeBuildingInteraction") { int mp = Convert.ToInt32(stack.Pop()); stack.Pop(); calls.Add(m.Name + ":" + mp); if ((mask & 8) == 0 && (mask & 16) == 0) { action = 5; subAction = mp; } }
                else if (m.Name is "get_CurrentAction" or "get_CurrentSubAction") { stack.Pop(); if (m.Name == "get_CurrentAction") calls.Add(m.Name); stack.Push(m.Name == "get_CurrentAction" ? action : subAction); }
                else throw new Exception("Unmodeled callee " + m.FullName);
                break;
            case Code.Ceq: stack.Push(Equals(stack.Pop(), stack.Pop()) ? 1 : 0); break;
            case Code.Pop: stack.Pop(); break;
            case Code.Brfalse: case Code.Brfalse_S: case Code.Brtrue: case Code.Brtrue_S:
                int condition = Convert.ToInt32(stack.Pop()); if ((condition != 0) == (i.OpCode.Code is Code.Brtrue or Code.Brtrue_S)) pc = code.IndexOf((Instruction)i.Operand); break;
            case Code.Ret: bool result = Convert.ToInt32(stack.Pop()) != 0; Require(stack.Count == 0, "Unbalanced return"); return (calls, traces, result);
            default: throw new Exception("Unmodeled instruction " + i);
        }
    }
    throw new Exception("No SDK return");
}

static void InsertBefore(MethodDefinition method, Instruction anchor, IEnumerable<Instruction> input) {
    var values = input.ToArray(); var il = method.Body.GetILProcessor();
    foreach (var i in values) il.InsertBefore(anchor, i);
    foreach (var i in method.Body.Instructions) { if (ReferenceEquals(i.Operand, anchor)) i.Operand = values[0]; else if (i.Operand is Instruction[] targets) for (int n = 0; n < targets.Length; n++) if (ReferenceEquals(targets[n], anchor)) targets[n] = values[0]; }
    foreach (var e in method.Body.ExceptionHandlers) { if (e.TryStart == anchor) e.TryStart = values[0]; if (e.TryEnd == anchor) e.TryEnd = values[0]; if (e.HandlerStart == anchor) e.HandlerStart = values[0]; if (e.HandlerEnd == anchor) e.HandlerEnd = values[0]; }
}
static void InsertAfter(MethodDefinition method, Instruction anchor, IEnumerable<Instruction> input) { var il = method.Body.GetILProcessor(); foreach (var i in input) { il.InsertAfter(anchor, i); anchor = i; } }
static bool Owned(MethodDefinition m) => m.DeclaringType.FullName == "ByzantineSdk.GameMapperAPI" && m.Name == "BeginPlacement" || m.DeclaringType.FullName == "ByzantineSdk.ManagedHooks" && m.Name is "StartMapperHook" or "PlaceMapperHook" or "Uninstall";
static MethodDefinition Method(ModuleDefinition m, string type, string name) => Types(m.Types).Single(t => t.FullName == type).Methods.Single(m => m.Name == name);
static CustomAttribute Version(ModuleDefinition m) => Types(m.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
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
sealed record Recipe(string BeforeSHA256, string BeforeVersion, string AfterVersion, string ManagedGameSHA256, string ExtenderSHA256, string Target, string Helper, int Mapper, int Budget);
