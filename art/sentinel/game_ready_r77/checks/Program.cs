using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;

if(args.Length!=6)throw new Exception("baseline DLL, candidate DLL, game, old version, new version, report directory");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
void Require(bool b,string message){if(!b)throw new Exception(message);}
string oldVersion=args[3],newVersion=args[4];string root=args[5];Directory.CreateDirectory(root);
var resolver=new DefaultAssemblyResolver();
foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],dir));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
var oldStaticData=before.Types.Single(t=>t.Name=="<PrivateImplementationDetails>").Fields.Select(f=>f.Name).ToHashSet();
var selectorInitializer=after.Types.Single(t=>t.FullName=="ByzantineUnits.SentinelRangedAnimation").Methods.Single(m=>m.Name==".cctor");
var newSelectorData=selectorInitializer.Body.Instructions.Select(i=>i.Operand).OfType<FieldReference>()
    .Where(f=>f.DeclaringType.Name=="<PrivateImplementationDetails>"&&!oldStaticData.Contains(f.Name)).Select(f=>f.Name).ToHashSet();
var expectedData=new[]{new[]{0,12,21,27,33,39,45,51},new[]{0,3,9,18,30,45,48,51}}.Select(a=>Convert.ToHexString(a.SelectMany(BitConverter.GetBytes).ToArray())).ToHashSet();
foreach(var f in after.Types.Single(t=>t.Name=="<PrivateImplementationDetails>").Fields.Where(f=>newSelectorData.Contains(f.Name)))
    Require(expectedData.Contains(Convert.ToHexString(f.InitialValue)),"Unexpected selector static data");
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
bool Owned(string n)=>n.StartsWith("ByzantineUnits.SentinelRangedAnimation",StringComparison.Ordinal)||n.StartsWith("ByzantineUnits.SentinelMeleeAnimation",StringComparison.Ordinal);
string Norm(object v)=>(v?.ToString()??"null").Replace(oldVersion,"RELEASE_VERSION").Replace(newVersion,"RELEASE_VERSION");
bool FieldAllowed(FieldDefinition f)=>(f.DeclaringType.FullName=="ByzantineUnits.SentinelSlots"&&f.Name=="MaxSlot")||
    (f.DeclaringType.FullName=="ByzantineUnits.UnitSprites/Binding"&&f.Name=="SentinelRanged")||
    (f.DeclaringType.Name=="<PrivateImplementationDetails>"&&newSelectorData.Contains(f.Name));
bool MethodAllowed(MethodDefinition m)=>(m.DeclaringType.FullName=="ByzantineUnits.UnitVariant"&&m.Name=="get_MaxArtSlot")||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitSprites"&&(m.Name=="RemapChanged"||m.Name=="SetBodySpriteHook"))||
    (m.DeclaringType.FullName=="ByzantineUnits.UnitPlacement"&&m.Name=="SentinelAimBand");
bool EpochCall(MethodDefinition m,Mono.Cecil.Cil.Instruction i)=>m.DeclaringType.FullName=="ByzantineUnits.UnitPlacement" &&
    i.OpCode.Code==Mono.Cecil.Cil.Code.Call && i.Operand?.ToString().Contains("SentinelRangedAnimation::ResetSession")==true;
string Method(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+
 string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Where(i=>!EpochCall(m,i)).Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+
 string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset+":"+e.FilterStart?.Offset)));
string Attr(CustomAttribute a)=>a.AttributeType.FullName+":"+string.Join(",",a.ConstructorArguments.Select(v=>Norm(v.Value)));
string Layout(TypeDefinition t)=>t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+string.Join(",",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+
 string.Join("\n",t.Fields.Where(f=>!FieldAllowed(f)).Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)+":"+Convert.ToHexString(f.InitialValue)))+"|"+
 string.Join("\n",t.CustomAttributes.Select(Attr))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+
 string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
var bt=Types(before.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
var at=Types(after.Types).Where(t=>!Owned(t.FullName)).ToDictionary(t=>t.FullName);
Require(bt.Keys.Order().SequenceEqual(at.Keys.Order()),"Unrelated types changed");int preserved=0;
foreach(var pair in bt){
    var other=at[pair.Key];Require(Layout(pair.Value)==Layout(other),"Unrelated layout "+pair.Key);
    var bm=pair.Value.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
    var am=other.Methods.Where(m=>!MethodAllowed(m)).ToDictionary(m=>m.FullName,Method);
    Require(bm.Keys.Order().SequenceEqual(am.Keys.Order()),"Unrelated members "+pair.Key+" removed: "+string.Join(";",bm.Keys.Except(am.Keys))+" added: "+string.Join(";",am.Keys.Except(bm.Keys)));
    foreach(var p in bm){Require(p.Value==am[p.Key],"Unrelated method "+p.Key);preserved++;}
}
Require(before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()),"Assembly references changed");
Require(after.Assembly.Name.Version==Version.Parse(newVersion+".0"),"Wrong version");
var sprites=at["ByzantineUnits.UnitSprites"];
var epochs=at["ByzantineUnits.UnitPlacement"].Methods.Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>EpochCall(m,i))).ToArray();
Require(epochs.Length==3&&epochs.All(m=>m.Body.Instructions.Count(i=>EpochCall(m,i))==1),"Load/unload/disposal epoch reset count");
Require(epochs.Any(m=>m.Name=="Dispose")&&epochs.Any(m=>m.Body.Instructions.Any(i=>i.Operand?.ToString().Contains("UnitIdentities::Load")==true))&&epochs.Any(m=>m.Body.Instructions.Any(i=>i.Operand?.ToString().Contains("UnitIdentities::Clear")==true)),"Native persistence lifecycle reset absent");
foreach(var name in new[]{"RemapChanged","SetBodySpriteHook"}){
    var m=sprites.Methods.Single(m=>m.Name==name);
    Require(m.Body.Instructions.Count(i=>i.Operand?.ToString().Contains("SentinelRangedAnimation::ArtSlot")==true)==1,"Production route absent "+name);
    Require(m.Body.Instructions.Count(i=>i.Operand?.ToString().Contains("UnitPlacement::SentinelAimBand")==true)==1,"Single locked target read absent "+name);
}
var target=at["ByzantineUnits.UnitPlacement"].Methods.Single(m=>m.Name=="SentinelAimBand");
Require(!target.Body.Instructions.Any(i=>new[]{"Stfld","Stsfld","Stobj","Cpobj","Stind_I","Stind_I4","Stind_I8"}.Contains(i.OpCode.Code.ToString())),"Native write in target reader");
Require(target.Body.Instructions.Any(i=>i.Operand?.ToString().Contains("r_RangedAttackTargetUnitId")==true),"Native target not read");
Require(target.Body.Instructions.Any(i=>i.Operand?.ToString().Contains("byzantine:sentinel")==true),"Exact identity guard absent");
Require(!before.Types.Any(t=>t.FullName=="ByzantineUnits.SentinelRangedAnimation"),"Baseline unexpectedly already corrected; re-audit");
File.WriteAllText(Path.Combine(root,"baseline_red.json"),JsonSerializer.Serialize(new{version=oldVersion,sha256=Sha(args[0]),missing_directional_idle_and_ready_chain_route=true,result="RED: actual baseline has no ranged helper or calls; original source has only front-facing idle and eight release poses.",source_causal_reproduction="art/sentinel/review/shooting_recovery_r73/baseline_evidence.json"},new JsonSerializerOptions{WriteIndented=true}));

// Invoke the real compiled plugin helper, never a copied selector implementation.
var assembly=Assembly.LoadFrom(Path.GetFullPath(args[1]));var type=assembly.GetType("ByzantineUnits.SentinelRangedAnimation",true);
var stateType=type.GetNestedType("State");var method=type.GetMethod("ArtSlot");var slots=assembly.GetType("ByzantineUnits.SentinelSlots",true);var pattern=slots.GetMethod("Pattern");
var resetSession=type.GetMethod("ResetSession");
var diagnostic=type.GetMethod("DiagnosticKey");var diagnosticKeys=new HashSet<string>();
foreach(int slot in new[]{0,1895,28672,43008,49152,99327})foreach(int owner in new[]{4,5,6,8,11,106})foreach(bool ready in new[]{false,true}){
    string key=(string)diagnostic.Invoke(null,new object[]{slot,owner,ready});
    if(slot<28672)Require(key==null,"Legacy diagnostics should not create pose keys");
    else diagnosticKeys.Add(key);
}
Require(diagnosticKeys.Count==7,"Diagnostic keys are not bounded to seven actions");
int Pattern(int g)=>(int)pattern.Invoke(null,new object[]{g});
int checks=0;var trace=new List<object>();
int Call(ref object state,long tick,int global,int owner,int slot,int facing,int height,bool targetAlive=true,Func<int,bool> has=null){
    object[] values={state,tick,global,owner,slot,facing,height,targetAlive,-42,has??new Func<int,bool>(_=>true)};
    int result=(int)method.Invoke(null,values);state=values[0];checks++;return result;
}
object New()=>Activator.CreateInstance(stateType);
int[] drawStarts={0,12,21,27,33,39,45,51},releaseStarts={0,3,9,18,30,45,48,51};
int Phase(int p,int[] starts)=>Enumerable.Range(0,starts.Length).Last(i=>starts[i]<=p);
int[] ids=Enumerable.Range(1,1000).GroupBy(Pattern).OrderBy(g=>g.Key).Select(g=>g.First()).Take(7).ToArray();Require(ids.Length==7,"Pattern coverage");
for(int bank=0;bank<7;bank++)for(int height=0;height<3;height++)for(int facing=0;facing<8;facing++){
    int global=ids[bank],first=43008+bank*8192+height*2048,band=height==1?1:height==2?-1:0;
    object state=New();long tick=100;
    for(int cycle=0;cycle<2;cycle++){
        for(int p=0;p<57;p++,tick++){
            int slot=256+Phase(p,drawStarts)*8+facing,result=Call(ref state,tick,global,4,slot,facing,band);
            Require(result==first+p*8+facing,$"draw {bank}/{height}/{facing}/{p}");
            Require(Call(ref state,tick,global,4,slot,facing,band)==result,"Repeated paint sped up");
            if(bank==0&&facing==3)trace.Add(new{bank,height,facing,cycle,tick,owner=4,pose=p,slot=result});
        }
        int aimNative=height==1?448:height==2?544:320,releaseNative=height==1?480:height==2?576:384;
        int aimUpdates=height==0?3:24;
        for(int p=0;p<aimUpdates;p++,tick++)Require(Call(ref state,tick,global,5,aimNative+(height==0?0:p/6*8)+facing,facing,band)==first+456+facing,"aim hold");
        for(int p=0;p<69;p++,tick++){
            int result=Call(ref state,tick,global,6,releaseNative+Phase(p,releaseStarts)*8+facing,facing,band);
            Require(result==first+464+p*8+facing,$"release {bank}/{height}/{facing}/{p}");
            if(bank==0&&facing==3)trace.Add(new{bank,height,facing,cycle,tick,owner=6,pose=p,slot=result});
        }
        for(int p=0;p<16;p++,tick++)Require(Call(ref state,tick,global,p%2==0?8:11,688+p,facing,band)==first+facing,"Inter-shot relaxed reset");
    }
    Require(Call(ref state,tick++,global,11,703,facing,band,false)==49664+bank*8192+facing,"Lost target failed to leave ready");
    for(int p=0;p<321;p++){
        int result=Call(ref state,tick-1+p,global,11,688+p%16,facing,band,false);
        Require(result==49664+bank*8192+(p%320/5)*8+facing,"Original eight-second idle pacing/facing");
    }
    state=New();Call(ref state,200,global,4,256+facing,facing,band);
    resetSession.Invoke(null,null);
    Require(Call(ref state,201,global,11,688,facing,band)==49664+bank*8192+facing,"Same-ID monotonic-tick load kept ready");
    state=New();Call(ref state,200,global,4,256+facing,facing,band);
    Require(Call(ref state,201,global,3,0,facing,band)==-42,"Walking swallowed");
    Require(Call(ref state,202,global,11,688,facing,band)==49664+bank*8192+facing,"Ready leaked after movement");
    foreach(var exit in new[]{(106,792),(21,640),(7,688),(4,999)}){
        state=New();Call(ref state,200,global,4,256+facing,facing,band);
        Require(Call(ref state,201,global,exit.Item1,exit.Item2,facing,band)==-42,"Native exit swallowed");
        Require(Call(ref state,202,global,8,688,facing,band)==49152+bank*8192+facing,"Ready leaked after native exit");
    }
    state=New();Call(ref state,200,global,4,256+facing,facing,band);
    Require(Call(ref state,10,global,11,688,facing,band)==49664+bank*8192+facing,"Tick rewind kept ready");
    state=New();Call(ref state,200,global,4,256+facing,facing,band);
    int newId=global+10000;Require(Call(ref state,201,newId,11,688,facing,band)==49664+Pattern(newId)*8192+facing,"Identity reuse kept ready");
    state=New();Require(Call(ref state,200,global,4,256+facing,facing,band,true,s=>s!=first+1015)==-42,"Partial bank failed closed");
    state=New();Require(Call(ref state,200,global,4,256+facing,facing,band,true,_=>false)==-42,"Old atlas fallback");
}
var options=new JsonSerializerOptions{WriteIndented=true};
File.WriteAllText(Path.Combine(root,"playback_trace.json"),JsonSerializer.Serialize(trace,options));
File.WriteAllText(Path.Combine(root,"checks.json"),JsonSerializer.Serialize(new{baselineSha256=Sha(args[0]),candidateSha256=Sha(args[1]),version=newVersion,compiled_preserved_methods=preserved,unchanged_methods=preserved-3,managed_epoch_resets=3,compiled_preserved_types=bt.Count,selector_calls=checks,diagnostic_keys=7,patterns=7,heights=3,facings=8,shots_each=2,release_event_update=45,idle_loop_updates=320,production_entrypoints_checked=true,exact_target_reader_no_native_writes=true,live_Unity_execution=false,self_audit="Sol",author_acceptance="pending"},options));
Console.WriteLine($"PASS R77 actual compiled selector: {checks} calls, all banks/heights/facings, two shots and lifecycle; {preserved} unrelated methods preserved.");
