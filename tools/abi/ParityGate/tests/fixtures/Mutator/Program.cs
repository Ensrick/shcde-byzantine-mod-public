// ParityGate self-test mutator: Mutator <in.dll> <out.dll> <mutation> [args...]
// Writes a rewritten copy; the input is never modified. Exit 0 = at least one site rewritten, 3 = none.
//
//   flip-valuetype-return <type>          member references returning <type> re-encoded as CLASS (fp15)
//   replace-attr-string <old>=<new>[,...] string arguments of type and assembly attributes
//   rename-pid <name>                     renames <PrivateImplementationDetails> (an injector-style copy)
//   strip-accessor-metadata <type> <prop> [CompilerGenerated] off the getter, InitOnly off its backing field
//   strip-compiler-generated <type> <method-prefix>   [CompilerGenerated] off a method
//   strip-initonly <type> <field>         InitOnly off a field
//   graft-resolve <type>                  heraldry Graft.cs sprite shape before each set_Sprite
//   graft-standing <type>                 heraldry Graft.cs standing shape around each set_Material
//   remove-call-keep-args <type> <method> <callee>    quiet recipe "remove-call": the call becomes pops
//   naturalize-heraldry [direct]          rewrites real heraldry graft sites into what C# compiles
//   strip-dead-loads <type> <method>      deletes "loads then as many pops" runs (an L1 fold, done in IL)
//   set-ref-version <name> <version> [token hex]   an assembly reference built against another release (A7)
using Mono.Cecil;
using Mono.Cecil.Cil;

if (args.Length < 3) { Console.Error.WriteLine("usage: Mutator <in> <out> <mutation> [args...]"); return 1; }
string input = args[0], output = args[1], mut = args[2];
var rest = args.Skip(3).ToArray();
var resolver = new DefaultAssemblyResolver();
resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(input)));
foreach (var d in (Environment.GetEnvironmentVariable("MUT_REFS") ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries)) resolver.AddSearchDirectory(d);
var mod = ModuleDefinition.ReadModule(input, new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
int n = 0;

TypeDefinition Type(string fullName) => mod.GetTypes().Single(t => t.FullName == fullName);
IEnumerable<MethodDefinition> Bodies() => mod.GetTypes().SelectMany(t => t.Methods).Where(m => m.HasBody);

switch (mut)
{
    case "flip-valuetype-return":
        foreach (var m in Bodies())
            foreach (var ins in m.Body.Instructions)
                if (ins.Operand is MethodReference mr && mr is not MethodDefinition && mr.ReturnType.FullName == rest[0])
                {
                    var old = mr.ReturnType;
                    mr.ReturnType = new TypeReference(old.Namespace, old.Name, mod, old.Scope, valueType: false);
                    n++;
                }
        break;
    case "replace-attr-string":
    {
        var map = rest[0].Split(',').Select(x => x.Split('=')).ToDictionary(x => x[0], x => x[1]);
        var owners = mod.GetTypes().Cast<ICustomAttributeProvider>().Append(mod.Assembly);
        foreach (var o in owners)
            foreach (var ca in o.CustomAttributes)
                for (int i = 0; i < ca.ConstructorArguments.Count; i++)
                    if (ca.ConstructorArguments[i].Value is string sv && map.TryGetValue(sv, out var nv))
                    {
                        ca.ConstructorArguments[i] = new CustomAttributeArgument(ca.ConstructorArguments[i].Type, nv);
                        n++;
                    }
        break;
    }
    case "rename-pid":
        foreach (var t in mod.Types.Where(t => t.Name == "<PrivateImplementationDetails>").ToList()) { t.Name = rest[0]; n++; }
        break;
    case "strip-accessor-metadata":
    {
        var t = Type(rest[0]);
        var p = t.Properties.Single(x => x.Name == rest[1]);
        n += p.GetMethod.CustomAttributes.Where(a => a.AttributeType.Name == "CompilerGeneratedAttribute").ToList().Count(a => p.GetMethod.CustomAttributes.Remove(a));
        var f = t.Fields.Single(x => x.Name == "<" + rest[1] + ">k__BackingField");
        if (f.IsInitOnly) { f.IsInitOnly = false; n++; }
        break;
    }
    case "strip-compiler-generated":
        foreach (var m in Type(rest[0]).Methods.Where(x => x.Name.StartsWith(rest[1], StringComparison.Ordinal)))
            n += m.CustomAttributes.Where(a => a.AttributeType.Name == "CompilerGeneratedAttribute").ToList().Count(a => m.CustomAttributes.Remove(a));
        break;
    case "strip-initonly":
    {
        var f = Type(rest[0]).Fields.Single(x => x.Name == rest[1]);
        if (f.IsInitOnly) { f.IsInitOnly = false; n++; }
        break;
    }
    case "graft-resolve":
    {
        var getColor = mod.GetTypes().SelectMany(t => t.Methods).Single(m => m.Name == "get_Color");
        var resolve = mod.GetTypes().SelectMany(t => t.Methods).Single(m => m.Name == "Resolve");
        foreach (var m in Type(rest[0]).Methods.Where(x => x.HasBody))
            foreach (var set in m.Body.Instructions.Where(i => i.Operand is MethodReference r && r.Name == "set_Sprite").ToList())
            {
                var setter = (MethodReference)set.Operand;
                var temp = new VariableDefinition(setter.Parameters[0].ParameterType);
                m.Body.Variables.Add(temp);
                m.Body.InitLocals = true;
                InsertBefore(m, set, Instruction.Create(OpCodes.Stloc, temp), Instruction.Create(OpCodes.Dup), Instruction.Create(OpCodes.Callvirt, getColor),
                    Instruction.Create(OpCodes.Ldloc, temp), Instruction.Create(OpCodes.Call, resolve));
                n++;
            }
        break;
    }
    case "graft-standing":
    {
        var apply = mod.GetTypes().SelectMany(t => t.Methods).Single(m => m.Name == "Apply");
        foreach (var m in Type(rest[0]).Methods.Where(x => x.HasBody))
            foreach (var set in m.Body.Instructions.Where(i => i.Operand is MethodReference r && r.Name == "set_Material").ToList())
            {
                var setter = (MethodReference)set.Operand;
                var mat = new VariableDefinition(setter.Parameters[0].ParameterType);
                var renderer = new VariableDefinition(setter.DeclaringType);
                m.Body.Variables.Add(mat);
                m.Body.Variables.Add(renderer);
                m.Body.InitLocals = true;
                InsertBefore(m, set, Instruction.Create(OpCodes.Stloc, mat), Instruction.Create(OpCodes.Dup), Instruction.Create(OpCodes.Stloc, renderer), Instruction.Create(OpCodes.Ldloc, mat));
                InsertBefore(m, set.Next, Instruction.Create(OpCodes.Ldloc, renderer), Instruction.Create(OpCodes.Castclass, apply.Parameters[0].ParameterType), Instruction.Create(OpCodes.Call, apply));
                n++;
            }
        break;
    }
    case "remove-call-keep-args":
    {
        var m = Type(rest[0]).Methods.Single(x => x.Name == rest[1]);
        foreach (var call in m.Body.Instructions.Where(i => i.OpCode.FlowControl == FlowControl.Call && i.Operand is MethodReference r && r.Name == rest[2]).ToList())
        {
            var callee = (MethodReference)call.Operand;
            if (callee.ReturnType.MetadataType != MetadataType.Void) throw new Exception("remove-call needs a void callee");
            int k = callee.Parameters.Count + (callee.HasThis ? 1 : 0);
            call.OpCode = OpCodes.Pop;
            call.Operand = null;
            var il = m.Body.GetILProcessor();
            for (int i = 1; i < k; i++) il.InsertAfter(call, Instruction.Create(OpCodes.Pop));
            n++;
        }
        break;
    }
    case "strip-dead-loads":
    {
        var m = Type(rest[0]).Methods.Single(x => x.Name == rest[1]);
        var ins = m.Body.Instructions;
        for (int i = 0; i < ins.Count; i++)
        {
            if (ins[i].OpCode.Code != Code.Pop || i > 0 && ins[i - 1].OpCode.Code == Code.Pop) continue;
            int pops = 0;
            while (i + pops < ins.Count && ins[i + pops].OpCode.Code == Code.Pop) pops++;
            int j = i - 1, units = 0;
            while (units < pops && j >= 0)
            {
                if (ins[j].OpCode.Code == Code.Ldfld && j > 0 && IsLoad(ins[j - 1])) j -= 2;
                else if (IsLoad(ins[j])) j -= 1;
                else break;
                units++;
            }
            if (units != pops) continue;
            for (int k = j + 1; k < i + pops; k++) { ins[k].OpCode = OpCodes.Nop; ins[k].Operand = null; }
            n++;
        }
        break;
    }
    case "naturalize-heraldry":
        n = Naturalize(mod, rest.Contains("direct"));
        break;
    case "set-ref-version":
        foreach (var r in mod.AssemblyReferences.Where(x => x.Name == rest[0]))
        {
            r.Version = Version.Parse(rest[1]);
            if (rest.Length > 2) r.PublicKeyToken = Convert.FromHexString(rest[2]);
            n++;
        }
        break;
    default:
        Console.Error.WriteLine("unknown mutation " + mut);
        return 1;
}
mod.Write(output);
Console.WriteLine(mut + " " + string.Join(" ", rest) + ": " + n + " site(s)");
return n > 0 ? 0 : 3;

static bool IsLoad(Instruction i) => i.OpCode.Code is Code.Ldarg or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg_S
    or Code.Ldloc or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc_S or Code.Ldnull or Code.Ldstr or Code.Ldsfld
    or Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5
    or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I4_M1 or Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8;

static void InsertBefore(MethodDefinition m, Instruction at, params Instruction[] seq)
{
    var il = m.Body.GetILProcessor();
    foreach (var s in seq) il.InsertBefore(at, s);
}

static Instruction Clone(Instruction i) => i.Operand switch
{
    ParameterDefinition p => Instruction.Create(i.OpCode, p),
    VariableDefinition v => Instruction.Create(i.OpCode, v),
    null => Instruction.Create(i.OpCode),
    _ => throw new Exception("cannot clone " + i),
};

static bool IsStableLoad(Instruction i) => i != null && i.OpCode.Code is Code.Ldarg or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg_S
    or Code.Ldloc or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc_S;

// The graft sites of runtime/team-heraldry/tools/Graft.cs, rewritten into the IL a C# fold compiles to:
//   r.sprite = SpriteArtwork.Resolve(r.color, s)            (value a plain load)
//   var s = <value>; r.sprite = SpriteArtwork.Resolve(r.color, s)   (value with effects; "direct" keeps it inline)
//   r.sharedMaterial = m; [Observe(...);] StandingPreview.Apply(r)
static int Naturalize(ModuleDefinition mod, bool direct)
{
    int n = 0;
    foreach (var m in mod.GetTypes().SelectMany(t => t.Methods).Where(x => x.HasBody).ToList())
    {
        var body = m.Body;
        var ins = body.Instructions;
        var producers = Producers(body);
        for (int i = 0; i + 5 < ins.Count; i++)
        {
            // stloc tmp; dup; callvirt get_color; ldloc tmp; call Resolve; callvirt set_sprite
            if (ins[i].OpCode.Code is Code.Stloc or Code.Stloc_S && ins[i + 1].OpCode.Code == Code.Dup
                && ins[i + 2].Operand is MethodReference gc && gc.Name == "get_color"
                && ins[i + 3].OpCode.Code is Code.Ldloc or Code.Ldloc_S && ins[i + 3].Operand == ins[i].Operand
                && ins[i + 4].Operand is MethodReference rs && rs.Name == "Resolve"
                && ins[i + 5].Operand is MethodReference ss && ss.Name == "set_sprite")
            {
                var before = producers[ins[i + 1]];
                var p = before?[^1];
                if (!IsStableLoad(p)) throw new Exception("renderer is not a plain load in " + m.FullName);
                var v = producers[ins[i]]?[^1];
                bool simple = v == ins[i - 1] && IsStableLoad(v);
                if (simple)
                {
                    var vClone = Clone(v);
                    Nop(v); Nop(ins[i]);
                    Replace(ins[i + 1], Clone(p));
                    Replace(ins[i + 3], vClone);
                }
                else if (!direct)
                {
                    var p1 = Clone(p);
                    var p2 = Clone(p);
                    Nop(p);
                    Replace(ins[i + 1], p1);
                    body.GetILProcessor().InsertAfter(ins[i + 1], p2);
                }
                else
                {
                    var il = body.GetILProcessor();
                    var getColor = ins[i + 2].Operand;
                    Nop(ins[i]); Nop(ins[i + 1]); Nop(ins[i + 2]); Nop(ins[i + 3]);
                    il.InsertAfter(p, Instruction.Create(OpCodes.Callvirt, (MethodReference)getColor));
                    il.InsertAfter(p, Clone(p));
                }
                n++;
                producers = Producers(body);
                continue;
            }
            // stloc mat; dup; stloc renderer; ldloc mat; callvirt set_sharedMaterial ... ldloc renderer; castclass; call Apply
            if (ins[i].OpCode.Code is Code.Stloc or Code.Stloc_S && ins[i + 1].OpCode.Code == Code.Dup
                && ins[i + 2].OpCode.Code is Code.Stloc or Code.Stloc_S
                && ins[i + 3].OpCode.Code is Code.Ldloc or Code.Ldloc_S && ins[i + 3].Operand == ins[i].Operand
                && ins[i + 4].Operand is MethodReference sm && sm.Name == "set_sharedMaterial")
            {
                var p = producers[ins[i + 1]]?[^1];
                if (!IsStableLoad(p)) throw new Exception("renderer is not a plain load in " + m.FullName);
                var renderer = ins[i + 2].Operand;
                int k = i + 5;
                while (k + 2 < ins.Count && !(ins[k].OpCode.Code is Code.Ldloc or Code.Ldloc_S && ins[k].Operand == renderer)) k++;
                if (k + 2 >= ins.Count || ins[k + 1].OpCode.Code != Code.Castclass || ins[k + 2].Operand is not MethodReference ap || ap.Name != "Apply")
                    throw new Exception("standing shape not found in " + m.FullName);
                Nop(ins[i]); Nop(ins[i + 1]); Nop(ins[i + 2]); Nop(ins[i + 3]);
                Replace(ins[k], Clone(p));
                Nop(ins[k + 1]);
                n++;
                producers = Producers(body);
            }
        }
    }
    return n;
}

static void Nop(Instruction i) { i.OpCode = OpCodes.Nop; i.Operand = null; }
static void Replace(Instruction at, Instruction with) { at.OpCode = with.OpCode; at.Operand = with.Operand; }

// For each instruction, the instructions that produced the values on the stack before it (null when the
// paths into it disagree). Enough for the straight-line graft sites; not a verifier.
static Dictionary<Instruction, Instruction[]> Producers(MethodBody body)
{
    var state = new Dictionary<Instruction, Instruction[]>();
    var work = new Queue<Instruction>();
    void Flow(Instruction at, Instruction[] st)
    {
        if (at == null) return;
        if (state.TryGetValue(at, out var have))
        {
            if (have.Length != st.Length) throw new Exception("stack depth mismatch at " + at);
            bool changed = false;
            var merged = new Instruction[have.Length];
            for (int i = 0; i < have.Length; i++)
            {
                merged[i] = have[i] == st[i] ? have[i] : null;
                if (merged[i] != have[i]) changed = true;
            }
            if (!changed) return;
            state[at] = merged;
        }
        else state[at] = st;
        work.Enqueue(at);
    }
    Flow(body.Instructions[0], Array.Empty<Instruction>());
    foreach (var h in body.ExceptionHandlers)
        Flow(h.HandlerStart, h.HandlerType is ExceptionHandlerType.Catch or ExceptionHandlerType.Filter ? new Instruction[] { null } : Array.Empty<Instruction>());
    while (work.Count > 0)
    {
        var at = work.Dequeue();
        var st = state[at].ToList();
        int pop = Pops(at, body.Method);
        if (pop < 0) st.Clear();
        else if (st.Count < pop) throw new Exception("stack underflow at " + at + " in " + body.Method.FullName);
        else st.RemoveRange(st.Count - pop, pop);
        if (at.OpCode.Code == Code.Dup) { st.Add(state[at][^1]); st.Add(state[at][^1]); }
        else for (int k = 0; k < Pushes(at); k++) st.Add(at);
        var next = st.ToArray();
        if (at.Operand is Instruction t) Flow(t, at.OpCode.Code is Code.Leave or Code.Leave_S ? Array.Empty<Instruction>() : next);
        if (at.Operand is Instruction[] ts) foreach (var x in ts) Flow(x, next);
        if (at.OpCode.FlowControl is not (FlowControl.Branch or FlowControl.Return or FlowControl.Throw)) Flow(at.Next, next);
    }
    return state;
}

static int Pops(Instruction i, MethodDefinition method)
{
    switch (i.OpCode.StackBehaviourPop)
    {
        case StackBehaviour.Pop0: return 0;
        case StackBehaviour.Pop1: case StackBehaviour.Popi: case StackBehaviour.Popref: return 1;
        case StackBehaviour.Pop1_pop1: case StackBehaviour.Popi_pop1: case StackBehaviour.Popi_popi: case StackBehaviour.Popi_popi8:
        case StackBehaviour.Popi_popr4: case StackBehaviour.Popi_popr8: case StackBehaviour.Popref_pop1: case StackBehaviour.Popref_popi: return 2;
        case StackBehaviour.PopAll: return -1;
        case StackBehaviour.Varpop:
            if (i.OpCode.Code == Code.Ret) return method.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
            if (i.Operand is MethodReference mr) return mr.Parameters.Count + (i.OpCode.Code != Code.Newobj && mr.HasThis ? 1 : 0);
            if (i.Operand is CallSite cs) return cs.Parameters.Count + (cs.HasThis ? 1 : 0) + 1;
            return 0;
        default: return 3;
    }
}

static int Pushes(Instruction i)
{
    switch (i.OpCode.StackBehaviourPush)
    {
        case StackBehaviour.Push0: return 0;
        case StackBehaviour.Push1_push1: return 2;
        case StackBehaviour.Varpush:
            if (i.Operand is MethodReference mr) return mr.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
            if (i.Operand is CallSite cs) return cs.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
            return 0;
        default: return 1;
    }
}
