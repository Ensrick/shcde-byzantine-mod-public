using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;
if(args.Length!=4)throw new Exception("Pass preserved installed DLL, candidate DLL, game directory, report path.");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
const string baseline="9FFA80BD6C8EFD843AAC2E9C2F0A4EA22E56E11A63CFA803A494EC7FA1F91DD7";
if(Sha(args[0])!=baseline)throw new Exception("Baseline changed; re-audit.");
var resolver=new DefaultAssemblyResolver();
foreach(string d in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],d));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
bool Owned(string n)=>n=="ByzantineUnits.SentinelRangedAnimation"||n.StartsWith("ByzantineUnits.SentinelRangedAnimation/",StringComparison.Ordinal);
byte[] DrawData=new[]{0,12,21,27,33,39,45,51}.SelectMany(BitConverter.GetBytes).ToArray();
byte[] ReleaseData=new[]{0,3,9,18,30,45,48,51}.SelectMany(BitConverter.GetBytes).ToArray();
bool FieldAllowed(FieldDefinition f)=>(f.DeclaringType.FullName=="ByzantineUnits.SentinelSlots"&&f.Name=="MaxSlot")||
    (f.DeclaringType.FullName=="ByzantineUnits.UnitSprites/Binding"&&f.Name=="SentinelRanged"&&f.FieldType.FullName=="ByzantineUnits.SentinelRangedAnimation/State")||
    (f.DeclaringType.FullName=="<PrivateImplementationDetails>"&&f.InitialValue!=null&&
        (f.InitialValue.SequenceEqual(DrawData)||f.InitialValue.SequenceEqual(ReleaseData)));
bool MethodAllowed(MethodDefinition m)=>(m.DeclaringType.FullName=="ByzantineUnits.UnitVariant"&&m.Name=="get_MaxArtSlot")||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&new[]{"SetBodySpriteHook","RemapChanged","Refresh"}.Contains(m.Name));
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+
    string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+i.Operand))+"|"+
    string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>v.Value));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+
    string.Join("\n",t.Fields.Where(f=>!FieldAllowed(f)).Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+f.Constant))+"|"+
    string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+
    string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
var oldTypes=Types(before.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
var newTypes=Types(after.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
var errors=new List<string>();int preserved=0;
if(!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order()))errors.Add("unrelated types");
foreach(var pair in oldTypes)
{
    if(!newTypes.TryGetValue(pair.Key,out var other)){errors.Add(pair.Key);continue;}
    if(Layout(pair.Value)!=Layout(other))errors.Add("layout: "+pair.Key);
    var a=pair.Value.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
    var b=other.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
    if(!a.Keys.Order().SequenceEqual(b.Keys.Order()))errors.Add("members: "+pair.Key);
    foreach(var p in a)if(!b.TryGetValue(p.Key,out var body)||body!=p.Value)errors.Add(p.Key);else preserved++;
}
if(!before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()))errors.Add("references");
if(after.Assembly.Name.Version!=before.Assembly.Name.Version)errors.Add("preview version changed");
var hook=after.Types.Single(t=>t.FullName=="ByzantineUnits.UnitSprites");
foreach(string name in new[]{"SetBodySpriteHook","RemapChanged"})
    if(hook.Methods.Single(m=>m.Name==name).Body.Instructions.Count(i=>i.Operand is MethodReference m&&m.DeclaringType.FullName=="ByzantineUnits.SentinelRangedAnimation"&&m.Name=="ArtSlot")!=1)errors.Add(name+" missing production selector assignment");
if(!hook.Methods.Single(m=>m.Name=="Refresh").Body.Instructions.Any(i=>i.Operand is MethodReference m&&m.Name=="RefreshSentinelMeleeAnimations"))errors.Add("held-image refresh absent");
// Bound changed MaxArtSlot to the single Sentinel constant, leaving every other branch identical.
var oldGetter=before.Types.Single(t=>t.FullName=="ByzantineUnits.UnitVariant").Methods.Single(m=>m.Name=="get_MaxArtSlot").Body.Instructions;
var newGetter=after.Types.Single(t=>t.FullName=="ByzantineUnits.UnitVariant").Methods.Single(m=>m.Name=="get_MaxArtSlot").Body.Instructions;
if(oldGetter.Count!=newGetter.Count)errors.Add("MaxArtSlot instruction count");
else
{
    int changes=0;
    for(int i=0;i<oldGetter.Count;i++)if(oldGetter[i].ToString()!=newGetter[i].ToString())
    {if(oldGetter[i].OpCode.Code!=newGetter[i].OpCode.Code||oldGetter[i].Operand?.ToString()!="28095"||newGetter[i].Operand?.ToString()!="98679")errors.Add("non-Sentinel atlas limit changed");changes++;}
    if(changes!=1)errors.Add("Sentinel max-slot delta absent");
}
if(errors.Count>0)throw new Exception(string.Join("\n",errors));
File.WriteAllText(args[3],JsonSerializer.Serialize(new{baselineSha256=baseline,candidateSha256=Sha(args[1]),preservedMethods=preserved,preservedTypes=oldTypes.Count,
    changedMethods="Sentinel-only final assignment in both routes, bounded capability log, Sentinel atlas limit",installed=false,liveAcceptance="pending"},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS R73 compiled scope: {preserved} unrelated methods/{oldTypes.Count} types preserved; both production routing calls present.");
