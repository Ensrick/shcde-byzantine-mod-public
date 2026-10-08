using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 6) throw new Exception("Pass installed DLL, candidate DLL, game directory, report, expected installed hash, candidate version.");
string Sha(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
if (Sha(args[0]) != args[4]) throw new Exception("Installed baseline changed.");
var resolver = new DefaultAssemblyResolver();
foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    resolver.AddSearchDirectory(Path.Combine(args[2], dir));
using var before = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
using var after = ModuleDefinition.ReadModule(args[1], new ReaderParameters { AssemblyResolver = resolver });
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
string[] owned = { "FireSiphonerRange", "FireSiphonerPlanner" };
bool Owned(string name) => owned.Any(n => name == "ByzantineUnits." + n || name.StartsWith("ByzantineUnits." + n + "/", StringComparison.Ordinal));
string Normalize(object value) => (value?.ToString() ?? "null").Replace(before.Assembly.Name.Version.ToString(3), "RELEASE_VERSION").Replace(after.Assembly.Name.Version.ToString(3), "RELEASE_VERSION");
string Instruction(MethodDefinition m, Mono.Cecil.Cil.Instruction i)
{
    // C# inlines constants in the two existing exact-ID range adapters. Permit
    // only these constant changes; every other instruction stays identical.
    if (m.DeclaringType.Name == "FireSiphonerRange")
    {
        if (m.Name == "OnSearch" && (i.OpCode.Code == Mono.Cecil.Cil.Code.Ldc_I4_7 ||
            (i.OpCode.Code == Mono.Cecil.Cil.Code.Ldc_I4_S && Convert.ToInt32(i.Operand) == 11))) return "SEARCH_RANGE";
        if (m.Name == "InRange" && i.OpCode.Code == Mono.Cecil.Cil.Code.Ldc_I4 &&
            (Convert.ToInt32(i.Operand) == 7056 || Convert.ToInt32(i.Operand) == 3136)) return "EXACT_RANGE_SQUARED";
    }
    if (i.Operand is Mono.Cecil.Cil.Instruction target) return i.OpCode.Code + ":instruction:" + m.Body.Instructions.IndexOf(target);
    if (i.Operand is Mono.Cecil.Cil.Instruction[] targets) return i.OpCode.Code + ":instructions:" + string.Join(",",targets.Select(t => m.Body.Instructions.IndexOf(t)));
    return i.OpCode.Code + ":" + Normalize(i.Operand);
}
string Method(MethodDefinition m) => m.Attributes + "|" + m.ImplAttributes + "|" +
    (!m.HasBody ? "no-body" : m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" +
    string.Join("\n", m.Body.Instructions.Select(i => Instruction(m,i))) + "|" +
    string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" +
        m.Body.Instructions.IndexOf(e.TryStart) + ":" + m.Body.Instructions.IndexOf(e.TryEnd) + ":" +
        m.Body.Instructions.IndexOf(e.HandlerStart) + ":" + m.Body.Instructions.IndexOf(e.HandlerEnd) + ":" + m.Body.Instructions.IndexOf(e.FilterStart))));
string Layout(TypeDefinition t) => t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" +
    string.Join(",", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" +
    string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + Normalize(f.Constant))) + "|" +
    string.Join("\n", t.CustomAttributes.Select(a => a.AttributeType.FullName + ":" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value))))) + "|" +
    string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" +
    string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
var oldTypes = Types(before.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
var newTypes = Types(after.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
if (!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order())) throw new Exception("Unrelated type set changed.");
int preserved = 0;
foreach (var pair in oldTypes)
{
    var other = newTypes[pair.Key];
    if (Layout(pair.Value) != Layout(other)) throw new Exception("Unrelated layout: " + pair.Key);
    var oldMethods = pair.Value.Methods.ToDictionary(m => m.FullName, Method);
    var newMethods = other.Methods.ToDictionary(m => m.FullName, Method);
    if (!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order())) throw new Exception("Unrelated members: " + pair.Key);
    foreach (var method in oldMethods)
        if (!newMethods.TryGetValue(method.Key, out var body) || body != method.Value) throw new Exception("Unrelated method: " + method.Key);
        else preserved++;
}
// Existing native patch ABI, byte guards, attach/detach and burn delegate remain byte-for-byte IL-identical.
foreach (string method in new[] { ".ctor", "Dispose" })
{
    var a = before.Types.Single(t => t.Name == "FireDamageHook").Methods.Single(m => m.Name == method);
    var b = after.Types.Single(t => t.Name == "FireDamageHook").Methods.Single(m => m.Name == method);
    if (Method(a) != Method(b)) throw new Exception("Native attach/detach changed: " + method);
}
string sePath = Path.Combine(args[2], "BepInEx/plugins/000shcdese/SHCDESE.dll");
using var runtimeSe = ModuleDefinition.ReadModule(sePath);
var baselineReferences = before.AssemblyReferences.Select(DependencyIdentity.Read).ToArray();
var candidateReferences = after.AssemblyReferences.Select(DependencyIdentity.Read).ToArray();
var runtimeIdentity = DependencyIdentity.Read(runtimeSe.Assembly.Name);
var dependencyScope = DependencyScope.Validate(baselineReferences, candidateReferences, runtimeIdentity,
    Sha(sePath), Sha(args[0]), before.Assembly.Name.Version.ToString());
var dependencyValidatorChecks = DependencyScope.SelfCheck(baselineReferences, runtimeIdentity);
if (after.Assembly.Name.Version != new Version(args[5]+".0")) throw new Exception("Expected " + args[5] + " candidate.");
foreach (var t in Types(after.Types).Where(t => Owned(t.FullName)))
foreach (var m in t.Methods.Where(m => m.HasBody))
    if (m.Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().Any(c => c.Name == "playSFX" || c.Name == "OnUnitTakeMeleeDamage")) throw new Exception("Forbidden attack audio call.");
File.WriteAllText(args[3], JsonSerializer.Serialize(new { baselineSha256=Sha(args[0]), candidateSha256=Sha(args[1]), preservedMethods=preserved, preservedTypes=oldTypes.Count, version=args[5], allowedTypes=owned, dependencyScope, dependencyValidatorChecks, liveAcceptance="pending author" },new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS {preserved} unrelated methods / {oldTypes.Count} type layouts preserved; no added attack audio; {dependencyScope.UnchangedOtherReferences} other references exact; {dependencyScope.Mode}; {dependencyValidatorChecks.Length} validator checks.");
