using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;

// diff  <a.dll> <b.dll> <game> <versions,comma>                       method/layout/reference diff
// graft <base.dll> <donor.dll> <target.dll> <out.dll> <game> <versions,comma> <owned,comma>
//   Copies every non-owned method body that differs base->donor into target, but only where target's
//   body still equals base's (otherwise the two edits conflict and the graft refuses).
string Sha(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
// fire  <installed.dll> <compiled-fix.dll> <out.dll> <game> <versions,comma> <newVersion>
//   Grafts the compiled F-07 Range/Planner types into the installed assembly; every other byte-level
//   member stays as installed, apart from the plugin version metadata.
string game = args[0] == "diff" ? args[3] : args[0] == "fire" ? args[4] : args[5];
string[] versions = (args[0] == "diff" ? args[4] : args[0] == "fire" ? args[5] : args[6]).Split(',', StringSplitOptions.RemoveEmptyEntries);
var resolver = new DefaultAssemblyResolver();
foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    resolver.AddSearchDirectory(Path.Combine(game, dir));
ModuleDefinition Load(string p) => ModuleDefinition.ReadModule(p, new ReaderParameters { AssemblyResolver = resolver, InMemory = true });
string Normalize(object v) { var s = v?.ToString() ?? "null"; foreach (var x in versions) s = s.Replace(x, "RELEASE_VERSION"); return s; }
string Ins(MethodDefinition m, Instruction i)
{
    if (i.Operand is Instruction t) return i.OpCode.Code + ":instruction:" + m.Body.Instructions.IndexOf(t);
    if (i.Operand is Instruction[] ts) return i.OpCode.Code + ":instructions:" + string.Join(",", ts.Select(x => m.Body.Instructions.IndexOf(x)));
    if (i.Operand is VariableDefinition vd) return i.OpCode.Code + ":var:" + vd.Index;
    if (i.Operand is ParameterDefinition pd) return i.OpCode.Code + ":par:" + pd.Index;
    return i.OpCode.Code + ":" + Normalize(i.Operand);
}
string Method(MethodDefinition m) => m.Attributes + "|" + m.ImplAttributes + "|" + m.ReturnType.FullName + "|" +
    string.Join(";", m.CustomAttributes.Select(a => a.AttributeType.FullName + "(" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value))) + ")")) + "|" +
    (!m.HasBody ? "no-body" : m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" +
    string.Join("\n", m.Body.Instructions.Select(i => Ins(m, i))) + "|" +
    string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" +
        m.Body.Instructions.IndexOf(e.TryStart) + ":" + m.Body.Instructions.IndexOf(e.TryEnd) + ":" +
        m.Body.Instructions.IndexOf(e.HandlerStart) + ":" + m.Body.Instructions.IndexOf(e.HandlerEnd) + ":" + m.Body.Instructions.IndexOf(e.FilterStart))));
string Layout(TypeDefinition t) => t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" +
    string.Join(",", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" +
    string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + Normalize(f.Constant) + ":" + (f.InitialValue == null ? "" : Convert.ToHexString(f.InitialValue)))) + "|" +
    string.Join("\n", t.CustomAttributes.Select(a => a.AttributeType.FullName + ":" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value))))) + "|" +
    string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" +
    string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
string Asm(ModuleDefinition m) =>
    "refs:" + string.Join(";", m.AssemblyReferences.Select(r => r.FullName).Order()) + "\nattrs:" +
    string.Join(";", m.Assembly.CustomAttributes.Select(a => a.AttributeType.FullName + "(" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value))) + ")").Order()) +
    "\nres:" + string.Join(";", m.Resources.OfType<EmbeddedResource>().Select(r => r.Name + "=" + Convert.ToHexString(SHA256.HashData(r.GetResourceData())))) +
    "\nmodrefs:" + string.Join(";", m.ModuleReferences.Select(r => r.Name).Order());

List<string> Diff(ModuleDefinition a, ModuleDefinition b, Func<string, bool> skip, List<(string type, string method)> methods)
{
    var report = new List<string>();
    var ta = Types(a.Types).Where(t => !skip(t.FullName)).ToDictionary(t => t.FullName);
    var tb = Types(b.Types).Where(t => !skip(t.FullName)).ToDictionary(t => t.FullName);
    foreach (var k in ta.Keys.Except(tb.Keys)) report.Add("TYPE-REMOVED " + k);
    foreach (var k in tb.Keys.Except(ta.Keys)) report.Add("TYPE-ADDED " + k);
    if (Asm(a) != Asm(b)) report.Add("ASSEMBLY " + "\n  A " + Asm(a).Replace("\n", "\n  A ") + "\n  B " + Asm(b).Replace("\n", "\n  B "));
    foreach (var k in ta.Keys.Intersect(tb.Keys).Order())
    {
        if (Layout(ta[k]) != Layout(tb[k])) report.Add("LAYOUT " + k);
        var ma = ta[k].Methods.ToDictionary(m => m.FullName); var mb = tb[k].Methods.ToDictionary(m => m.FullName);
        foreach (var x in ma.Keys.Except(mb.Keys)) report.Add("METHOD-REMOVED " + x);
        foreach (var x in mb.Keys.Except(ma.Keys)) report.Add("METHOD-ADDED " + x);
        foreach (var x in ma.Keys.Intersect(mb.Keys).Order())
            if (Method(ma[x]) != Method(mb[x])) { report.Add("METHOD " + x); methods.Add((k, x)); }
    }
    return report;
}

if (args[0] == "diff")
{
    var a = Load(args[1]); var b = Load(args[2]);
    Console.WriteLine($"A {Sha(args[1])[..16]} v{a.Assembly.Name.Version}  B {Sha(args[2])[..16]} v{b.Assembly.Name.Version}");
    var r = Diff(a, b, _ => false, new());
    foreach (var l in r) Console.WriteLine(l);
    Console.WriteLine(r.Count == 0 ? "IDENTICAL (normalized)" : $"{r.Count} differences");
    return r.Count == 0 ? 0 : 3;
}

if (args[0] == "fire") return Fire.Run(args, Load, Diff, Method, Layout, Sha, Types);
if (args[0] != "graft") throw new Exception("diff|graft|fire");
string[] owned = args[7].Split(',');
bool Owned(string n) => owned.Any(o => n == "ByzantineUnits." + o || n.StartsWith("ByzantineUnits." + o + "/", StringComparison.Ordinal));
var baseM = Load(args[1]); var donor = Load(args[2]); var target = ModuleDefinition.ReadModule(args[3], new ReaderParameters { AssemblyResolver = resolver, ReadWrite = false, InMemory = true });
var toGraft = new List<(string type, string method)>();
var structural = Diff(baseM, donor, Owned, toGraft).Where(l => !l.StartsWith("METHOD ")).ToList();
// The donor's only permitted non-method differences are the assembly version attributes.
foreach (var l in structural) Console.WriteLine("base->donor " + l.Split('\n')[0]);
if (structural.Any(l => !l.StartsWith("ASSEMBLY"))) throw new Exception("REFUSED: donor changes types/layouts/members, not only method bodies.");
var targetVsBase = new List<(string, string)>();
var tReport = Diff(baseM, target, Owned, targetVsBase);
foreach (var l in tReport) Console.WriteLine("base->target " + l.Split('\n')[0]);
if (tReport.Any(l => !l.StartsWith("ASSEMBLY") && !l.StartsWith("METHOD "))) throw new Exception("REFUSED: target changes non-owned types/layouts/members.");
var conflict = toGraft.Intersect(targetVsBase).ToList();
if (conflict.Count > 0) throw new Exception("REFUSED: both donor and target change " + string.Join(", ", conflict.Select(c => c.Item2)));

var tTypes = Types(target.Types).ToDictionary(t => t.FullName);
TypeReference MapType(TypeReference t)
{
    switch (t)
    {
        case GenericInstanceType g:
            var gi = new GenericInstanceType(MapType(g.ElementType));
            foreach (var x in g.GenericArguments) gi.GenericArguments.Add(MapType(x));
            return gi;
        case ArrayType at: return new ArrayType(MapType(at.ElementType), at.Rank);
        case ByReferenceType br: return new ByReferenceType(MapType(br.ElementType));
        case PointerType pt: return new PointerType(MapType(pt.ElementType));
        case PinnedType pn: return new PinnedType(MapType(pn.ElementType));
        case RequiredModifierType rm: return new RequiredModifierType(MapType(rm.ModifierType), MapType(rm.ElementType));
        case OptionalModifierType om: return new OptionalModifierType(MapType(om.ModifierType), MapType(om.ElementType));
        case GenericParameter: throw new Exception("REFUSED: open generic parameter in grafted body: " + t.FullName);
    }
    if (t.Module == donor && (t is TypeDefinition || t.Scope == donor || t.Scope is ModuleDefinition))
        return tTypes.TryGetValue(t.FullName, out var d) ? d : throw new Exception("REFUSED: target lacks type " + t.FullName);
    return target.ImportReference(t);
}
MethodReference MapMethod(MethodReference m)
{
    if (m is GenericInstanceMethod gm)
    {
        var r = new GenericInstanceMethod(MapMethod(gm.ElementMethod));
        foreach (var x in gm.GenericArguments) r.GenericArguments.Add(MapType(x));
        return r;
    }
    var decl = m.DeclaringType;
    var elem = decl is GenericInstanceType gd ? gd.ElementType : decl;
    if (elem.Module == donor && (elem is TypeDefinition || elem.Scope is ModuleDefinition))
    {
        var td = tTypes[elem.FullName];
        var def = td.Methods.SingleOrDefault(x => x.FullName == (m.Resolve()?.FullName ?? m.FullName)) ?? throw new Exception("REFUSED: target lacks method " + m.FullName);
        if (decl is GenericInstanceType)
        {
            var mr = new MethodReference(m.Name, def.ReturnType, MapType(decl)) { HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, CallingConvention = m.CallingConvention };
            foreach (var p in def.Parameters) mr.Parameters.Add(new ParameterDefinition(p.ParameterType));
            foreach (var gp in def.GenericParameters) mr.GenericParameters.Add(new GenericParameter(gp.Name, mr));
            return mr;
        }
        return def;
    }
    return target.ImportReference(m);
}
FieldReference MapField(FieldReference f)
{
    var decl = f.DeclaringType; var elem = decl is GenericInstanceType gd ? gd.ElementType : decl;
    if (elem.Module == donor && (elem is TypeDefinition || elem.Scope is ModuleDefinition))
    {
        var def = tTypes[elem.FullName].Fields.Single(x => x.Name == f.Name);
        return decl is GenericInstanceType ? new FieldReference(f.Name, def.FieldType, MapType(decl)) : def;
    }
    return target.ImportReference(f);
}
var dTypes = Types(donor.Types).ToDictionary(t => t.FullName);
foreach (var (typeName, methodName) in toGraft)
{
    var src = dTypes[typeName].Methods.Single(m => m.FullName == methodName);
    var dst = tTypes[typeName].Methods.Single(m => m.FullName == methodName);
    var body = dst.Body;
    body.Instructions.Clear(); body.Variables.Clear(); body.ExceptionHandlers.Clear();
    body.InitLocals = src.Body.InitLocals; body.MaxStackSize = src.Body.MaxStackSize;
    foreach (var v in src.Body.Variables) body.Variables.Add(new VariableDefinition(MapType(v.VariableType)));
    var map = new Dictionary<Instruction, Instruction>();
    foreach (var i in src.Body.Instructions)
    {
        var n = Instruction.Create(OpCodes.Nop); n.OpCode = i.OpCode;
        n.Operand = i.Operand switch
        {
            TypeReference t => MapType(t),
            MethodReference m => MapMethod(m),
            FieldReference f => MapField(f),
            VariableDefinition vd => body.Variables[vd.Index],
            ParameterDefinition pd => pd.Index < 0 ? body.ThisParameter : dst.Parameters[pd.Index],
            CallSite => throw new Exception("REFUSED: calli in grafted body"),
            _ => i.Operand,
        };
        map[i] = n; body.Instructions.Add(n);
    }
    foreach (var n in body.Instructions)
    {
        if (n.Operand is Instruction t) n.Operand = map[t];
        else if (n.Operand is Instruction[] ts) n.Operand = ts.Select(x => map[x]).ToArray();
    }
    foreach (var e in src.Body.ExceptionHandlers)
        body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType)
        {
            CatchType = e.CatchType == null ? null : MapType(e.CatchType),
            TryStart = e.TryStart == null ? null : map[e.TryStart], TryEnd = e.TryEnd == null ? null : map[e.TryEnd],
            HandlerStart = e.HandlerStart == null ? null : map[e.HandlerStart], HandlerEnd = e.HandlerEnd == null ? null : map[e.HandlerEnd],
            FilterStart = e.FilterStart == null ? null : map[e.FilterStart],
        });
    Console.WriteLine("GRAFTED " + methodName);
}
target.Write(args[4]);
// Re-read and prove: grafted bodies equal the donor's; every other non-owned body equals the target's.
var outM = Load(args[4]);
var afterDonor = new List<(string, string)>(); var afterTarget = new List<(string, string)>();
var vsDonor = Diff(donor, outM, Owned, afterDonor).Where(l => l.StartsWith("METHOD") || l.StartsWith("TYPE") || l.StartsWith("LAYOUT")).ToList();
var vsTarget = Diff(target, outM, Owned, afterTarget);
var unexpectedTarget = afterTarget.Except(toGraft).ToList();
if (afterTarget.Count != toGraft.Count || unexpectedTarget.Count > 0) throw new Exception("VERIFY FAILED: out differs from target outside grafted set: " + string.Join(", ", unexpectedTarget.Select(x => x.Item2)));
var stillDiffDonor = afterDonor.Except(targetVsBase).ToList();
if (stillDiffDonor.Count > 0) throw new Exception("VERIFY FAILED: out differs from donor on " + string.Join(", ", stillDiffDonor.Select(x => x.Item2)));
if (outM.AssemblyReferences.Any(r => r.Name == outM.Assembly.Name.Name)) throw new Exception("VERIFY FAILED: self-reference added");
if (Asm(outM) != Asm(target)) throw new Exception("VERIFY FAILED: assembly refs/attributes/resources changed by graft");
Console.WriteLine($"PASS grafted {toGraft.Count}; out={Sha(args[4])}; non-owned methods differing from donor only where target changed them: {afterDonor.Count}");
return 0;
