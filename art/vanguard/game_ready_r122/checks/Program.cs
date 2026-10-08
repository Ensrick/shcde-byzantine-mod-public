using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineUnits;

void Require(bool yes,string message){if(!yes)throw new Exception(message);}
int cases=0;
bool All(int slot)=>slot>=0&&slot<=VanguardAnimation.MaxSlot;
foreach(int facing in Enumerable.Range(0,8))
{
    foreach(int phase in Enumerable.Range(0,16))
    {
        int native=640+phase*8+facing;
        Require(VanguardAnimation.ArtSlot(native,native,106,facing,2,-1,All)==3200+phase*8+facing,"passing cut phase");cases++;
        foreach(int variant in new[]{-1,0,1,3}){Require(VanguardAnimation.ArtSlot(native,native,106,facing,variant,-1,All)==native,"counter fallback");cases++;}
        Require(VanguardAnimation.ArtSlot(native,native,107,facing,2,-1,All)==native,"building state unaffected");cases++;
        Require(VanguardAnimation.ArtSlot(native,native,106,facing,2,-1,s=>s<3200)==native,"missing passing bank fallback");cases++;
    }
    foreach(int update in Enumerable.Range(0,140))
    {
        Require(VanguardAnimation.ArtSlot(1240,1240,11,facing,0,update,All)==3328+update/5*8+facing,"complete cheer cadence");cases++;
        Require(VanguardAnimation.ArtSlot(1240,1240,11,facing,0,update,s=>s<3328)==1240,"legacy cheer fallback");cases++;
    }
    foreach(int state in new[]{2,106,107,108,109,110,111,112,123})
    {Require(!VanguardAnimation.CanCheer(1240,state),"cheer while nonidle");cases++;}
    Require(VanguardAnimation.ArtSlot(1240,1240,11,facing,0,140,All)==1240,"cheer ends at140");cases++;
    foreach(int state in new[]{8,11})foreach(int slot in Enumerable.Range(984,512))
    {Require(VanguardAnimation.ArtSlot(slot,slot,state,facing,0,-1,All)==slot,"ordinary idle preserved");cases++;}
}
Require(!EditorCheerSequence.HasVictoryArt(212),"stock Skirmisher must not gain Vanguard Cheer");
if(args.Length!=4)throw new Exception("Pass installed DLL, candidate DLL, game directory, report path.");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
const string baseline="B94B1B68C882DC04BDF9395888B731DE457AC9B526DEF7B83C6FC3F68CA2D08E";
Require(Sha(args[0])==baseline,"Installed 0.1.55 baseline changed; re-audit");
var resolver=new DefaultAssemblyResolver();
foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],dir));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
bool NewOwned(string n)=>n=="ByzantineUnits.VanguardAnimation";
// Roslyn synthesizes the static-constructor lambda ordinal after all explicit
// methods. The appended read-only helper renumbers it; compare the full body,
// references and signature after normalizing only that generated ordinal.
string Norm(object v)=>System.Text.RegularExpressions.Regex.Replace(
    (v?.ToString()??"null").Replace("0.1.55","RELEASE_VERSION").Replace("0.1.56","RELEASE_VERSION"),
    @"<\.cctor>b__\d+_(\d+)","<.cctor>b__STABLE_$1");
bool MethodAllowed(MethodDefinition m)=>
    m.DeclaringType.FullName=="ByzantineUnits.UnitVariant"&&m.Name=="get_MaxArtSlot"||
    m.DeclaringType.FullName=="ByzantineUnits.UnitPlacement"&&m.Name=="VanguardMeleeVariant"||
    m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&new[]{"StartCheer","Refresh","RefreshCheer","RefreshVanguardAnimations","RemapChanged","SetBodySpriteHook"}.Contains(m.Name);
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+
    string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+
    string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>Norm(v.Value)));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+
    string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)))+"|"+string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+
    string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
var oldTypes=Types(before.Types).Where(t=>!NewOwned(t.FullName)).ToDictionary(t=>t.FullName);var newTypes=Types(after.Types).Where(t=>!NewOwned(t.FullName)).ToDictionary(t=>t.FullName);
var errors=new List<string>();int preserved=0;
if(!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order()))errors.Add("unrelated types added/removed");
foreach(var pair in oldTypes)
{
    if(!newTypes.TryGetValue(pair.Key,out var other)){errors.Add(pair.Key);continue;}
    if(Layout(pair.Value)!=Layout(other))errors.Add("layout: "+pair.Key);
    var oldMethods=pair.Value.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    var newMethods=other.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    if(!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order()))errors.Add("members: "+pair.Key);
    foreach(var method in oldMethods)if(!newMethods.TryGetValue(method.Key,out var body)||body!=method.Value)errors.Add(method.Key);else preserved++;
}
if(!before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()))errors.Add("assembly references");
if(after.Assembly.Name.Version!=new Version(0,1,56,0))errors.Add("candidate version");
var sprites=after.Types.Single(t=>t.FullName=="ByzantineUnits.UnitSprites");
foreach(string method in new[]{"SetBodySpriteHook","RemapChanged"})
{
    var m=sprites.Methods.Single(m=>m.Name==method);
    if(!m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.DeclaringType.FullName=="ByzantineUnits.VanguardAnimation"&&r.Name=="ArtSlot"))errors.Add("production route absent: "+method);
    if(!m.Body.Instructions.Any(i=>i.OpCode.Code==Mono.Cecil.Cil.Code.Ldstr&&Equals(i.Operand,"byzantine:vanguard")))errors.Add("identity gate absent: "+method);
}
Require(errors.Count==0,"Unrelated compiled changes: "+string.Join("\n",errors));
File.WriteAllText(args[3],JsonSerializer.Serialize(new{baselineSha256=baseline,candidateSha256=Sha(args[1]),version="0.1.56",selectorCases=cases,preservedMethods=preserved,preservedTypes=oldTypes.Count,
    scope="Exact-tagged Vanguard approved melee and Cheer routing only. Other compiled methods/layouts preserved; no combat damage/AI writes.",liveAcceptance="pending author"},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS Vanguard R122: {cases} selector cases; {preserved} unrelated methods / {oldTypes.Count} types preserved");
