using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 4) throw new Exception("Pass preserved baseline DLL, offline candidate DLL, output report, game directory.");
var resolver = new DefaultAssemblyResolver();
foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" }) resolver.AddSearchDirectory(Path.Combine(args[3], dir));
using var before = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
using var after = ModuleDefinition.ReadModule(args[1], new ReaderParameters { AssemblyResolver = resolver });
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
// Adding one method changes only the generated static-constructor callback
// ordinal. Normalize these two names; their bodies still must match exactly.
string Normalize(string s) => s.Replace("ByzantineUnits.UnitPlacement/<>c::<.cctor>b__50_0", "ByzantineUnits.UnitPlacement/<>c::<.cctor>b__49_0").Replace("ByzantineUnits.UnitPlacement/<>c::<.cctor>b__50_1", "ByzantineUnits.UnitPlacement/<>c::<.cctor>b__49_1");
string Instruction(MethodDefinition m, Mono.Cecil.Cil.Instruction i)
{
    if (i.Operand is Mono.Cecil.Cil.Instruction target) return i.OpCode.Code + ":" + m.Body.Instructions.IndexOf(target);
    if (i.Operand is Mono.Cecil.Cil.Instruction[] targets) return i.OpCode.Code + ":" + string.Join(",", targets.Select(t => m.Body.Instructions.IndexOf(t)));
    return i.OpCode.Code + ":" + Normalize(i.Operand?.ToString() ?? "");
}
string Body(MethodDefinition m) => m.Attributes + "|" + m.ImplAttributes + "|" +
    (!m.HasBody ? "no-body" : m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" +
    string.Join("\n", m.Body.Instructions.Select(i => Instruction(m, i))) + "|" +
    string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" +
        m.Body.Instructions.IndexOf(e.TryStart) + ":" + m.Body.Instructions.IndexOf(e.TryEnd) + ":" +
        m.Body.Instructions.IndexOf(e.HandlerStart) + ":" + m.Body.Instructions.IndexOf(e.HandlerEnd) + ":" + m.Body.Instructions.IndexOf(e.FilterStart))));
string Layout(TypeDefinition t) => t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" +
    string.Join(",", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" +
    string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + f.Constant)) + "|" +
    string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" +
    string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod)) + "|" +
    string.Join("\n", t.CustomAttributes.Select(a => a.AttributeType.FullName + ":" + string.Join(",", a.ConstructorArguments.Select(v => v.Value))));
bool NewType(TypeDefinition t) => t.FullName == "ByzantineUnits.VanguardMovement";
bool NewMethod(MethodDefinition m) => m.DeclaringType.FullName == "ByzantineUnits.UnitPlacement" && m.Name == "TryReadVanguardMovement";
bool Changed(MethodDefinition m) => m.DeclaringType.FullName == "ByzantineUnits.UnitSprites" && (m.Name == "RemapChanged" || m.Name == "SetBodySpriteHook");
var oldTypes = Types(before.Types).ToDictionary(t => t.FullName);
var newTypes = Types(after.Types).Where(t => !NewType(t)).ToDictionary(t => t.FullName);
if (!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order())) throw new Exception("Unexpected type set.");
if (!before.AssemblyReferences.Select(a => a.FullName).SequenceEqual(after.AssemblyReferences.Select(a => a.FullName))) throw new Exception("Dependency reference changed.");
int preserved = 0;
var changed = new List<string>();
foreach (var pair in oldTypes)
{
    var newer = newTypes[pair.Key];
    if (Layout(pair.Value) != Layout(newer)) throw new Exception("Layout changed: " + pair.Key);
    var oldMethods = pair.Value.Methods.ToDictionary(m => m.FullName);
    var newMethods = newer.Methods.Where(m => !NewMethod(m)).ToDictionary(m => Normalize(m.FullName));
    if (!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order())) throw new Exception("Unexpected method set: " + pair.Key + " removed " + string.Join(";",oldMethods.Keys.Except(newMethods.Keys)) + " added " + string.Join(";",newMethods.Keys.Except(oldMethods.Keys)));
    foreach (var old in oldMethods.Values)
    {
        if (Changed(old)) { changed.Add(old.FullName); continue; }
        if (Body(old) != Body(newMethods[old.FullName]))
        {
            File.WriteAllText(args[2]+".failed-before.txt",Body(old));
            File.WriteAllText(args[2]+".failed-after.txt",Body(newMethods[old.FullName]));
            throw new Exception("Unrelated method changed: " + old.FullName);
        }
        preserved++;
    }
}
if (changed.Count != 2 || Types(after.Types).Count(NewType) != 1 || Types(after.Types).SelectMany(t => t.Methods).Count(NewMethod) != 1) throw new Exception("Expected delta incomplete.");
string Sha(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
File.WriteAllText(args[2], JsonSerializer.Serialize(new { baselineSha256 = Sha(args[0]), candidateSha256 = Sha(args[1]), preservedMethods = preserved, preservedTypeLayouts = oldTypes.Count, allowedChangedMethods = changed, addedType = "VanguardMovement", addedMethod = "UnitPlacement.TryReadVanguardMovement", referencesUnchanged = true, generatedNameNormalization = "Exactly two UnitPlacement static-constructor lambda ordinals 50 to 49; callback bodies verified", limits = "Offline scope check only. API resolution, install and author game QA remain pending." }, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"PASS {preserved} unrelated method bodies and {oldTypes.Count} existing type layouts preserved.");
