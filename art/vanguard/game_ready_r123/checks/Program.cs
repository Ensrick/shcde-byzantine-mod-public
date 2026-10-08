using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineUnits;

void Require(bool value,string message){if(!value)throw new Exception(message);}
int cases=0;
bool All(int slot)=>slot>=0&&slot<=VanguardAnimation.MaxSlot;
foreach(int facing in Enumerable.Range(0,8))
{
    foreach(int state in new[]{8,11}) foreach(int kit in new[]{0,1})
    foreach(long tick in Enumerable.Range(-1,522).Select(n=>(long)n))
    {
        int first=984+kit*256, bank=3552+(kit*2+(state==11?1:0))*256;
        int expected=bank+(int)(((tick%260+260)%260)*32/260)*8+facing;
        foreach(int native in new[]{first+facing,first+8+facing,first+128+facing,first+248+facing})
        {
            Require(VanguardAnimation.ArtSlot(native,native,state,facing,0,-1,All,tick)==expected,"idle phase/direction/state independent of native short-loop phase");cases++;
            Require(VanguardAnimation.ArtSlot(native,native,state,facing,0,-1,s=>s<3552,tick)==native,"missing current idle keeps legacy fallback");cases++;
        }
    }
    foreach(int tick in Enumerable.Range(0,140))
    {
        Require(VanguardAnimation.ArtSlot(1240,1240,11,facing,0,tick,All,99)==3328+(tick/5)*8+facing,"approved Cheer unchanged");cases++;
    }
    Require(VanguardAnimation.IsCurrentIdle(VanguardAnimation.ArtSlot(1240,1240,11,facing,0,140,All,0)),"Cheer returns to current idle");cases++;
    foreach(int phase in Enumerable.Range(0,16))
    {
        int native=640+phase*8+facing;
        Require(VanguardAnimation.ArtSlot(native,native,106,facing,2,-1,All,99)==3200+phase*8+facing,"approved passing cut unchanged");cases++;
        Require(VanguardAnimation.ArtSlot(native,native,107,facing,2,-1,All,99)==native,"building path preserved");cases++;
    }
    foreach(int state in new[]{0,2,4,5,6,104,105,106,107,111,114,123,124})
    {Require(VanguardAnimation.ArtSlot(984,984,state,facing,0,-1,All,55)==984,"unrelated state not forced into idle");cases++;}
}
Require(VanguardAnimation.ArtSlot(984,1000,8,-1,0,-1,All,1)==1000,"invalid facing fallback");
Require(VanguardAnimation.ArtSlot(984,1000,8,8,0,-1,All,1)==1000,"invalid facing fallback");cases+=2;
Require(!EditorCheerSequence.HasVictoryArt(212),"stock carrier must not gain private Cheer");
if(args.Length!=7)throw new Exception("Pass baseline DLL, candidate DLL, game, old version, new version, baseline SHA, report.");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
Require(Sha(args[0])==args[5],"Installed baseline changed");
var resolver=new DefaultAssemblyResolver();
foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],dir));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
string Norm(object v)=>System.Text.RegularExpressions.Regex.Replace((v?.ToString()??"null").Replace(args[3],"RELEASE_VERSION").Replace(args[4],"RELEASE_VERSION"),@"<\.cctor>b__\d+_(\d+)","<.cctor>b__STABLE_$1");
bool Allowed(MethodDefinition m)=>(m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&new[]{"RemapChanged","SetBodySpriteHook"}.Contains(m.Name))||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitVariant"&&m.Name=="get_MaxArtSlot");
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>Norm(v.Value)));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)))+"|"+string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
var oldTypes=Types(before.Types).Where(t=>t.FullName!="ByzantineUnits.VanguardAnimation").ToDictionary(t=>t.FullName);
var newTypes=Types(after.Types).Where(t=>t.FullName!="ByzantineUnits.VanguardAnimation").ToDictionary(t=>t.FullName);
var errors=new List<string>();int preserved=0;
if(!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order()))errors.Add("unrelated types changed");
foreach(var p in oldTypes)
{
    if(!newTypes.TryGetValue(p.Key,out var other)){errors.Add(p.Key);continue;}
    if(Layout(p.Value)!=Layout(other))errors.Add("layout "+p.Key);
    var oldMethods=p.Value.Methods.Where(m=>!Allowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    var newMethods=other.Methods.Where(m=>!Allowed(m)).ToDictionary(m=>Norm(m.FullName),Method);
    if(!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order()))errors.Add("members "+p.Key);
    foreach(var method in oldMethods)if(!newMethods.TryGetValue(method.Key,out var body)||body!=method.Value)errors.Add(method.Key);else preserved++;
}
string Ref(AssemblyNameReference r)=>r.Name=="SHCDESE"?r.Name+"|"+r.Culture+"|"+Convert.ToHexString(r.PublicKeyToken):r.FullName;
Require(before.AssemblyReferences.Select(Ref).Order().SequenceEqual(after.AssemblyReferences.Select(Ref).Order()),"unrelated assembly references changed");
Require(after.AssemblyReferences.Single(r=>r.Name=="SHCDESE").Version==System.Reflection.AssemblyName.GetAssemblyName(Path.Combine(args[2],"BepInEx/plugins/000shcdese/SHCDESE.dll")).Version,"candidate must compile against exact installed SE version");
Require(after.Assembly.Name.Version.ToString()==args[4]+".0","candidate version");
var sprites=after.Types.Single(t=>t.FullName=="ByzantineUnits.UnitSprites");
foreach(string name in new[]{"SetBodySpriteHook","RemapChanged"})
{
    var m=sprites.Methods.Single(m=>m.Name==name);
    Require(m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.DeclaringType.FullName=="ByzantineUnits.VanguardAnimation"&&r.Name=="ArtSlot"&&r.Parameters.Count==8),"production visual clock absent: "+name);
    Require(m.Body.Instructions.Any(i=>i.OpCode.Code==Mono.Cecil.Cil.Code.Ldstr&&Equals(i.Operand,"byzantine:vanguard")),"exact identity gate absent: "+name);
}
Require(sprites.Methods.Single(m=>m.Name=="RemapChanged").Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.Name=="IsCurrentIdle"),"old occasional idle overwrite not guarded");
Require(errors.Count==0,"Unrelated compiled changes: "+string.Join("\n",errors));
File.WriteAllText(args[6],JsonSerializer.Serialize(new{baselineSha256=args[5],candidateSha256=Sha(args[1]),version=args[4],selectorCases=cases,preservedMethods=preserved,preservedTypes=oldTypes.Count,scope="Vanguard current-model idle clock and appearance only; native hooks/damage/identity/other units preserved",live_Unity_execution=false,author_acceptance="pending",self_review=true},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS: {cases} current-idle, fallback, Cheer and preserved-state cases; {preserved} unrelated methods/{oldTypes.Count} type layouts preserved");
