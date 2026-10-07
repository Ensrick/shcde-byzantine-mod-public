using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;

if(args.Length!=4) throw new Exception("Pass installed DLL, candidate DLL, game directory, report path.");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
const string baseline="5E104D771F6162287865F944A2CF83ADE1A63331B985EBDD6DA033773FFB11E6";
if(Sha(args[0])!=baseline) throw new Exception("Installed 0.1.46 baseline changed; re-audit before replacing it.");
var resolver=new DefaultAssemblyResolver();
foreach(string d in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})
    resolver.AddSearchDirectory(Path.Combine(args[2],d));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
bool Owned(string n)=>n=="ByzantineUnits.SentinelSlots"||n.StartsWith("ByzantineUnits.SentinelSlots/",StringComparison.Ordinal);
// Adding SentinelAimBand before Install changes only Roslyn's lexical method
// ordinal in UnitPlacement's generated callback names. Keep callback identity,
// lambda ordinal, instructions, operands and all other names in the comparison.
string Norm(object v)=>Regex.Replace((v?.ToString()??"null").Replace("0.1.46","RELEASE_VERSION").Replace("0.1.47","RELEASE_VERSION"),
    @"(ByzantineUnits\.UnitPlacement(?:/<>c)?::<[^>]+>b__)\d+_(\d+)","$1ORDINAL_$2");
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+
    (!m.HasBody?"no-body":m.Body.InitLocals+"|"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+
    string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+
    string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>Norm(v.Value)));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+
    string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+
    string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)))+"|"+
    string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+
    string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+
    string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
bool Allowed(MethodDefinition m)=>
    (m.DeclaringType.FullName=="ByzantineUnits.UnitVariant"&&m.Name=="get_MaxArtSlot")||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitPlacement"&&m.Name=="SentinelAimBand")||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&new[]{"Install","SetBodySpriteHook","RemapChanged"}.Contains(m.Name))||
    (m.DeclaringType.FullName.StartsWith("ByzantineUnits.UnitSprites/",StringComparison.Ordinal)&&m.Name.StartsWith("<Install>",StringComparison.Ordinal));
var oldTypes=Types(before.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
var newTypes=Types(after.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
if(!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order()))throw new Exception("Unrelated types added/removed.");
var errors=new List<string>();int preserved=0;
foreach(var p in oldTypes)
{
    var other=newTypes[p.Key];if(Layout(p.Value)!=Layout(other))errors.Add("layout: "+p.Key);
    var oldMethods=p.Value.Methods.Where(m=>!Allowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    var newMethods=other.Methods.Where(m=>!Allowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    if(!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order()))errors.Add("members: "+p.Key);
    foreach(var m in oldMethods)
        if(!newMethods.TryGetValue(m.Key,out var body)||body!=m.Value)errors.Add(m.Key);else preserved++;
}
if(!before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()))errors.Add("assembly references");
if(after.Assembly.Name.Version!=new Version(0,1,47,0))errors.Add("candidate version");
if(errors.Count!=0)throw new Exception("Unrelated compiled changes: "+string.Join("\n",errors));
File.WriteAllText(args[3],JsonSerializer.Serialize(new{baselineSha256=baseline,candidateSha256=Sha(args[1]),version="0.1.47",
    preservedMethods=preserved,preservedTypes=oldTypes.Count,scope="Sentinel art routing and exact-identity aim read; all unrelated compiled methods, layouts and references preserved"},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS Sentinel compiled preservation: {preserved} unrelated methods / {oldTypes.Count} types");
