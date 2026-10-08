// AbiMigrateVerify: independent proof that an AbiMigrate output differs from its input ONLY by the
// documented rewrites (tools/abi/AbiMigrate/Program.cs, rules R1-R5, T1, V1, A1).
//
// It shares no code with the migrator. Both files are read fresh from disk, every method body is put
// in canonical long-form IL, every recognised rewrite template in the migrated body is collapsed back
// to the single original instruction, and then the two assemblies must be identical: the same types,
// fields (with constants and initial data), method signatures, IL (opcode by opcode, operands by
// name, branch targets by position), locals, exception handlers, custom attributes, resources and
// references. The only tolerated differences are the [BepInPlugin] version string, the SHCDESE
// reference version, the ByzantineSdk reference with its [BepInDependency], and retargeted SDK types.
// Exit 0 = PASS, 2 = FAIL (with every difference listed), 1 = usage error.
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

if (args.Length < 3) { Console.Error.WriteLine("usage: AbiMigrateVerify <original.dll> <migrated.dll> <game folder> [extra search folder]..."); return 1; }
var diffs = new List<string>();
// Attribute arguments of enum type (BepInDependency flags) need their defining assemblies.
var resolver = new DefaultAssemblyResolver();
foreach (var d in new[] { "Stronghold Crusader Definitive Edition_Data/Managed", "BepInEx/core", "BepInEx/plugins/000shcdese" })
    resolver.AddSearchDirectory(Path.Combine(args[2], d));
foreach (var d in args.Skip(3)) resolver.AddSearchDirectory(d);
using var a = ModuleDefinition.ReadModule(args[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
using var b = ModuleDefinition.ReadModule(args[1], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
int collapsed = 0;
var ruleCounts = new SortedDictionary<string, int>();

// --- assembly and module identity ---
Check(a.Assembly.Name.FullName == b.Assembly.Name.FullName, "assembly name " + a.Assembly.Name.FullName + " vs " + b.Assembly.Name.FullName);
Check(a.Kind == b.Kind && a.Runtime == b.Runtime && a.Architecture == b.Architecture && a.Attributes == b.Attributes && a.Characteristics == b.Characteristics, "module header");
var aRefs = a.AssemblyReferences.ToDictionary(r => r.Name, r => r);
var bRefs = b.AssemblyReferences.ToDictionary(r => r.Name, r => r);
foreach (var r in aRefs.Values)
{
    if (!bRefs.TryGetValue(r.Name, out var br)) { diffs.Add("assembly reference removed: " + r.FullName); continue; }
    if (r.Name == "SHCDESE") Check(br.Version >= r.Version, "SHCDESE reference version went down");
    else Check(r.FullName == br.FullName, "assembly reference changed: " + r.FullName + " -> " + br.FullName);
}
foreach (var r in bRefs.Values.Where(r => !aRefs.ContainsKey(r.Name)))
    Check(r.Name == "ByzantineSdk", "unexpected new assembly reference " + r.FullName);
bool sdkRetarget = bRefs.ContainsKey("ByzantineSdk");

Check(a.Resources.Count == b.Resources.Count, "resource count");
foreach (var ra in a.Resources)
{
    var rb = b.Resources.FirstOrDefault(x => x.Name == ra.Name);
    if (rb == null) { diffs.Add("resource missing " + ra.Name); continue; }
    if (ra is EmbeddedResource ea && rb is EmbeddedResource eb) Check(ea.GetResourceData().AsSpan().SequenceEqual(eb.GetResourceData()), "resource bytes " + ra.Name);
    else Check(ra.ResourceType == rb.ResourceType, "resource type " + ra.Name);
}
CompareAttributes("assembly", a.Assembly.CustomAttributes, b.Assembly.CustomAttributes, false);
CompareAttributes("module", a.CustomAttributes, b.CustomAttributes, false);

// --- types ---
var aTypes = a.GetTypes().ToDictionary(t => t.FullName);
var bTypes = b.GetTypes().ToDictionary(t => t.FullName);
Check(aTypes.Keys.OrderBy(x => x, StringComparer.Ordinal).SequenceEqual(bTypes.Keys.OrderBy(x => x, StringComparer.Ordinal)), "type sets differ: " +
    string.Join(",", aTypes.Keys.Except(bTypes.Keys)) + " | " + string.Join(",", bTypes.Keys.Except(aTypes.Keys)));
foreach (var (name, ta) in aTypes)
{
    if (!bTypes.TryGetValue(name, out var tb)) continue;
    Check(ta.Attributes == tb.Attributes && ta.PackingSize == tb.PackingSize && ta.ClassSize == tb.ClassSize, "type header " + name);
    Check(N(ta.BaseType) == N(tb.BaseType), "base type " + name);
    Check(Seq(ta.Interfaces.Select(i => N(i.InterfaceType))) == Seq(tb.Interfaces.Select(i => N(i.InterfaceType))), "interfaces " + name);
    Check(Seq(ta.GenericParameters.Select(g => g.FullName + g.Attributes)) == Seq(tb.GenericParameters.Select(g => g.FullName + g.Attributes)), "generic parameters " + name);
    bool isPlugin = ta.CustomAttributes.Any(x => x.AttributeType.FullName == "BepInEx.BepInPlugin");
    CompareAttributes("type " + name, ta.CustomAttributes, tb.CustomAttributes, isPlugin);
    Check(ta.Fields.Count == tb.Fields.Count, "field count " + name);
    foreach (var (fa, fb) in ta.Fields.Zip(tb.Fields))
    {
        Check(fa.Name == fb.Name && N(fa.FieldType) == N(fb.FieldType) && fa.Attributes == fb.Attributes && fa.Offset == fb.Offset, "field " + name + "::" + fa.Name);
        Check(Equals(fa.Constant, fb.Constant), "field constant " + fa.FullName);
        Check((fa.InitialValue ?? Array.Empty<byte>()).AsSpan().SequenceEqual(fb.InitialValue ?? Array.Empty<byte>()), "field data " + fa.FullName);
        CompareAttributes("field " + fa.FullName, fa.CustomAttributes, fb.CustomAttributes, false);
    }
    Check(Seq(ta.Properties.Select(p => p.Name + ":" + N(p.PropertyType) + ":" + p.Attributes)) == Seq(tb.Properties.Select(p => p.Name + ":" + N(p.PropertyType) + ":" + p.Attributes)), "properties " + name);
    Check(Seq(ta.Events.Select(e => e.Name + ":" + N(e.EventType))) == Seq(tb.Events.Select(e => e.Name + ":" + N(e.EventType))), "events " + name);
    Check(ta.Methods.Count == tb.Methods.Count, "method count " + name);
    foreach (var (ma, mb) in ta.Methods.Zip(tb.Methods))
    {
        Check(Sig(ma) == Sig(mb) && ma.Attributes == mb.Attributes && ma.ImplAttributes == mb.ImplAttributes, "method signature " + ma.FullName);
        CompareAttributes("method " + ma.FullName, ma.CustomAttributes, mb.CustomAttributes, false);
        Check(Seq(ma.Overrides.Select(N)) == Seq(mb.Overrides.Select(N)), "overrides " + ma.FullName);
        Check(ma.HasBody == mb.HasBody, "body presence " + ma.FullName);
        if (ma.HasBody && mb.HasBody) CompareBody(ma, mb);
    }
}

Console.WriteLine($"collapsed rewrite templates: {collapsed} (" + string.Join(", ", ruleCounts.Select(k => k.Key + "=" + k.Value)) + ")" + (sdkRetarget ? "; SDK retarget present" : ""));
if (diffs.Count == 0) { Console.WriteLine("PASS: only the documented ABI rewrites differ."); return 0; }
foreach (var d in diffs.Take(200)) Console.WriteLine("DIFF " + d);
Console.WriteLine($"FAIL: {diffs.Count} differences.");
return 2;

void Check(bool ok, string what) { if (!ok) diffs.Add(what); }

void CompareBody(MethodDefinition ma, MethodDefinition mb)
{
    ma.Body.SimplifyMacros(); mb.Body.SimplifyMacros();
    Check(ma.Body.InitLocals == mb.Body.InitLocals, "init locals " + ma.FullName);
    Check(Seq(ma.Body.Variables.Select(v => N(v.VariableType))) == Seq(mb.Body.Variables.Select(v => N(v.VariableType))), "locals " + ma.FullName);
    var ia = ma.Body.Instructions.ToList();
    var units = Collapse(mb.Body.Instructions.ToList(), ma.FullName); // (first instruction, opcode, operand text)
    if (units == null) return;
    // position maps for branch targets
    var posA = new Dictionary<Instruction, int>(); for (int i = 0; i < ia.Count; i++) posA[ia[i]] = i;
    var posB = new Dictionary<Instruction, int>(); for (int i = 0; i < units.Count; i++) posB[units[i].first] = i;
    if (ia.Count != units.Count) { diffs.Add($"instruction count {ma.FullName}: {ia.Count} vs {units.Count} after collapse"); return; }
    for (int i = 0; i < ia.Count; i++)
    {
        string opA = ia[i].OpCode.Code.ToString(), operA = Operand(ia[i].Operand, posA);
        string opB = units[i].op, operB = units[i].operand ?? Operand(units[i].first.Operand, posB);
        if (opA != opB || operA != operB) { diffs.Add($"IL {ma.FullName} @{i}: {opA} {operA}  vs  {opB} {operB}"); return; }
    }
    Check(ma.Body.ExceptionHandlers.Count == mb.Body.ExceptionHandlers.Count, "handler count " + ma.FullName);
    foreach (var (ha, hb) in ma.Body.ExceptionHandlers.Zip(mb.Body.ExceptionHandlers))
    {
        string H(ExceptionHandler h, Dictionary<Instruction, int> pos) => h.HandlerType + ":" + N(h.CatchType) + ":" + P(h.TryStart, pos) + ":" + P(h.TryEnd, pos) + ":" + P(h.HandlerStart, pos) + ":" + P(h.HandlerEnd, pos) + ":" + P(h.FilterStart, pos);
        Check(H(ha, posA) == H(hb, posB), "exception handler " + ma.FullName);
    }
}

// Collapse each rewrite template back to the original instruction it replaced.
List<(Instruction first, string op, string operand)> Collapse(List<Instruction> l, string method)
{
    var result = new List<(Instruction, string, string)>();
    for (int i = 0; i < l.Count; i++)
    {
        var x = l[i];
        if (x.Operand is FieldReference f && f.DeclaringType.FullName == "SHCDESE.Interop.GameUnit")
        {
            string ft = f.FieldType.FullName;
            bool Is(int k, Code c, object operand = null) => i + k < l.Count && l[i + k].OpCode.Code == c && (operand == null || Equals(l[i + k].Operand, operand));
            bool IsField(int k, string fname) => i + k < l.Count && l[i + k].OpCode.Code == Code.Ldfld && l[i + k].Operand is FieldReference g && g.DeclaringType.FullName == "SHCDESE.Interop.GameUnit" && g.Name == fname;
            bool SameLoad(int k) => i + k < l.Count && i > 0 && l[i + k].OpCode == l[i - 1].OpCode && Equals(l[i + k].Operand, l[i - 1].Operand) && (l[i - 1].OpCode.Code is Code.Ldloc or Code.Ldarg);
            if (x.OpCode.Code == Code.Ldfld && f.Name == "r_ControllableForPlayerId" && ft == "System.UInt16")
            {
                if (Is(1, Code.Ldc_I4, 8) && Is(2, Code.Shr_Un) && Is(3, Code.Conv_U1)) { Add(x, "Ldfld", "System.Byte SHCDESE.Interop.GameUnit::N00000569", "R2"); i += 3; continue; }
                if (Is(1, Code.Conv_U1)) { Add(x, "Ldfld", "System.Byte SHCDESE.Interop.GameUnit::r_ControllableForPlayerId", "R1"); i += 1; continue; }
                diffs.Add("unexplained uint16 owner read in " + method); return null;
            }
            if (x.OpCode.Code == Code.Ldfld && f.Name == "r_IsKilledByProjectile" && ft == "System.UInt16")
            {
                if (Is(1, Code.Conv_U2)) { Add(x, "Ldfld", "System.UInt32 SHCDESE.Interop.GameUnit::N0000019A", "R3"); continue; }
                diffs.Add("unexplained r_IsKilledByProjectile read in " + method); return null;
            }
            if (x.OpCode.Code == Code.Ldfld && f.Name == "N00000206" && ft == "System.UInt16")
            {
                if (SameLoad(1) && IsField(2, "N00006A16") && Is(3, Code.Ldc_I4, 16) && Is(4, Code.Shl) && Is(5, Code.Or) &&
                    SameLoad(6) && IsField(7, "N00006A1A") && Is(8, Code.Ldc_I4, 24) && Is(9, Code.Shl) && Is(10, Code.Or))
                { Add(x, "Ldfld", "System.UInt32 SHCDESE.Interop.GameUnit::N00000206", "R4"); i += 10; continue; }
                diffs.Add("unexplained N00000206 read in " + method); return null;
            }
            if (x.OpCode.Code == Code.Ldflda && f.Name == "r_ControllableForPlayerId" && ft == "System.UInt16")
            { Add(x, "Ldflda", "System.Byte SHCDESE.Interop.GameUnit::r_ControllableForPlayerId", "R5"); continue; }
            if (f.Name is "N00006A16" or "N00006A1A" or "r_InterestingTodo4MaybeRandomPathing")
            { diffs.Add($"unexplained {f.Name} use in {method}"); return null; }
        }
        result.Add((x, x.OpCode.Code.ToString(), null));
    }
    return result;

    void Add(Instruction first, string op, string operand, string rule)
    {
        result.Add((first, op, operand)); collapsed++; ruleCounts[rule] = ruleCounts.GetValueOrDefault(rule) + 1;
    }
}

string Operand(object o, Dictionary<Instruction, int> pos) => o switch
{
    null => "",
    Instruction t => "@" + P(t, pos),
    Instruction[] ts => string.Join(",", ts.Select(t => "@" + P(t, pos))),
    VariableDefinition v => "V" + v.Index,
    ParameterDefinition p => "A" + p.Index + ":" + p.Name,
    MemberReference m => N(m),
    _ => o.GetType().Name + ":" + Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture),
};

static string P(Instruction t, Dictionary<Instruction, int> pos) => t == null ? "end" : pos.TryGetValue(t, out var i) ? i.ToString() : "?" + t.Offset;

// Names with SDK retargeting undone, so [ByzantineSdk]ByzantineSdk.X compares equal to [SHCDESE]SHCDESE.API.X.
static string N(MemberReference m)
{
    if (m == null) return "null";
    var s = m.FullName;
    return s.Replace("ByzantineSdk.", "SHCDESE.API.");
}

static string Sig(MethodDefinition m) => N(m);
static string Seq(IEnumerable<string> s) => string.Join("\n", s);

void CompareAttributes(string where, IList<CustomAttribute> xa, IList<CustomAttribute> xb, bool pluginType)
{
    var la = xa.Select(c => Attr(c, false)).ToList();
    var lb = xb.Where(c => !(pluginType && sdkRetarget && c.AttributeType.FullName == "BepInEx.BepInDependency" && Equals(c.ConstructorArguments[0].Value, SdkGuid())))
               .Select(c => Attr(c, pluginType)).ToList();
    if (pluginType) la = xa.Select(c => Attr(c, true)).ToList();
    Check(Seq(la) == Seq(lb), "custom attributes " + where);
}

static string Attr(CustomAttribute c, bool maskPluginVersion)
{
    var args = c.ConstructorArguments.Select((v, i) =>
        maskPluginVersion && c.AttributeType.FullName == "BepInEx.BepInPlugin" && i == 2 ? "<version>" : N(v.Type) + "=" + Convert.ToString(v.Value, System.Globalization.CultureInfo.InvariantCulture));
    var named = c.Fields.Concat(c.Properties).Select(n => n.Name + "=" + Convert.ToString(n.Argument.Value, System.Globalization.CultureInfo.InvariantCulture));
    return N(c.Constructor) + "(" + string.Join(",", args) + ")" + "{" + string.Join(",", named) + "}";
}

string SdkGuid() => "byzantine.sdk";
