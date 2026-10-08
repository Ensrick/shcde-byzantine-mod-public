using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;

if(args.Length!=4)throw new Exception("Pass installed DLL, candidate DLL, game directory, report path.");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
const string baseline="A4289025483D1566E725F9FB2E9A06058FC707AC172A5E4558EF78F8D55B140D";
if(Sha(args[0])!=baseline)throw new Exception("Installed 0.1.49 baseline changed; re-audit.");
var resolver=new DefaultAssemblyResolver();
foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],dir));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
bool NewOwned(string n)=>n=="ByzantineUnits.SentinelMeleeAnimation"||n.StartsWith("ByzantineUnits.SentinelMeleeAnimation/",StringComparison.Ordinal);
string Norm(object v)=>(v?.ToString()??"null").Replace("0.1.49","RELEASE_VERSION").Replace("0.1.50","RELEASE_VERSION");
bool FieldAllowed(FieldDefinition f)=>(f.DeclaringType.FullName=="ByzantineUnits.UnitSprites/Binding"&&f.Name=="SentinelMelee")||
 (f.DeclaringType.FullName=="ByzantineUnits.SentinelSlots"&&f.Name=="MaxSlot");
bool MethodAllowed(MethodDefinition m)=>
 (m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&new[]{"Refresh","RemapChanged","SetBodySpriteHook","RefreshSentinelMeleeAnimations"}.Contains(m.Name))||
 (m.Name=="get_MaxArtSlot"&&m.DeclaringType.FullName=="ByzantineUnits.UnitVariant");
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+
 string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+
 string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>Norm(v.Value)));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+
 string.Join("\n",t.Fields.Where(f=>!FieldAllowed(f)).Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)))+"|"+
 string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+
 string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
var oldTypes=Types(before.Types).ToDictionary(t=>t.FullName);var newTypes=Types(after.Types).Where(t=>!NewOwned(t.FullName)).ToDictionary(t=>t.FullName);
var errors=new List<string>();int preserved=0;
if(!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order()))errors.Add("unrelated types added/removed");
foreach(var pair in oldTypes){
 if(!newTypes.TryGetValue(pair.Key,out var other)){errors.Add(pair.Key);continue;}
 if(Layout(pair.Value)!=Layout(other))errors.Add("layout: "+pair.Key);
 var oldMethods=pair.Value.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
 var newMethods=other.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
 if(!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order()))errors.Add("members: "+pair.Key);
 foreach(var method in oldMethods)if(!newMethods.TryGetValue(method.Key,out var body)||body!=method.Value)errors.Add(method.Key);else preserved++;
}
if(!before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()))errors.Add("assembly references");
if(after.Assembly.Name.Version!=new Version(0,1,50,0))errors.Add("candidate version");
var selector=after.Types.Single(t=>t.FullName=="ByzantineUnits.SentinelMeleeAnimation");
if(!selector.Methods.Any(m=>m.Name=="ArtSlot")||!after.Types.Single(t=>t.FullName=="ByzantineUnits.UnitSprites").Methods.Any(m=>m.Name=="RefreshSentinelMeleeAnimations"))errors.Add("new route absent");
if(errors.Count!=0)throw new Exception("Unrelated compiled changes: "+string.Join("\n",errors));
File.WriteAllText(args[3],JsonSerializer.Serialize(new{baselineSha256=baseline,candidateSha256=Sha(args[1]),version="0.1.50",preservedMethods=preserved,preservedTypes=oldTypes.Count,
 scope="Sentinel dense cosmetic melee selector, its exact refresh/paint integration and enlarged Sentinel atlas bound only; all gameplay, audio, Fire Siphoner removal, Garrison and other methods preserved.",liveAcceptance="pending author"},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS Sentinel R70 compiled preservation: {preserved} unrelated methods / {oldTypes.Count} types");
