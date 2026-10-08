using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;

if(args.Length!=7)throw new Exception("baseline DLL, candidate DLL, game, old version, new version, report directory, captured old SE");
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
void Require(bool b,string message){if(!b)throw new Exception(message);}
string oldVersion=args[3],newVersion=args[4];string root=args[5];Directory.CreateDirectory(root);
var resolver=new DefaultAssemblyResolver();
foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed"})resolver.AddSearchDirectory(Path.Combine(args[2],dir));
using var before=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver});
using var after=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
using var oldSE=ModuleDefinition.ReadModule(args[6]);
using var newSE=ModuleDefinition.ReadModule(Path.Combine(args[2],"BepInEx/plugins/000shcdese/SHCDESE.dll"));
int Size(TypeReference t)=>t.IsPointer?8:t.MetadataType switch {
 MetadataType.Byte or MetadataType.SByte=>1,MetadataType.UInt16 or MetadataType.Int16=>2,
 MetadataType.UInt32 or MetadataType.Int32 or MetadataType.Single=>4,
 MetadataType.UInt64 or MetadataType.Int64 or MetadataType.Double=>8,
 _=>t.Resolve().IsEnum?Size(t.Resolve().Fields.Single(f=>f.Name=="value__").FieldType):
 t.Resolve().ClassSize>0?t.Resolve().ClassSize:throw new Exception("Unknown native size "+t)};
Dictionary<string,(int offset,int size,string type)> NativeFields(ModuleDefinition module){
 var t=module.Types.Single(t=>t.FullName=="SHCDESE.Interop.GameUnit");
 Require(t.IsSequentialLayout&&t.PackingSize==1&&t.ClassSize==1168,"Unknown GameUnit layout");
 int offset=0;var fields=new Dictionary<string,(int,int,string)>();
 foreach(var f in t.Fields.Where(f=>!f.IsStatic)){int size=Size(f.FieldType);fields.Add(f.Name,(offset,size,f.FieldType.FullName));offset+=size;}
 Require(offset==1168,"Native total size changed");return fields;
}
var oldFields=NativeFields(oldSE);var newFields=NativeFields(newSE);
Require(oldFields["r_ControllableForPlayerId"]==(146,1,"System.Byte")&&oldFields["N00000569"]==(147,1,"System.Byte")&&newFields["r_ControllableForPlayerId"]==(146,2,"System.UInt16"),"Owner word layout changed");
Require(oldFields["N0000019A"]==(668,4,"System.UInt32")&&newFields["r_IsKilledByProjectile"]==(668,2,"System.UInt16"),"Low word layout changed");
var usedFields=before.GetMemberReferences().OfType<FieldReference>().Where(f=>f.DeclaringType.FullName=="SHCDESE.Interop.GameUnit").ToArray();
foreach(var f in usedFields.Where(f=>!new[]{"r_ControllableForPlayerId","N00000569","N0000019A"}.Contains(f.Name)))
 Require(newFields.ContainsKey(f.Name)&&oldFields[f.Name]==newFields[f.Name],"Unrelated native field changed "+f.Name);
foreach(var f in after.GetMemberReferences().OfType<FieldReference>().Where(f=>f.DeclaringType.FullName=="SHCDESE.Interop.GameUnit"))
 Require(newFields.ContainsKey(f.Name)&&f.FieldType.FullName==newFields[f.Name].type,"Invalid deployed native reference "+f);
for(int value=0;value<=ushort.MaxValue;value++){
 Require(((byte)value|((byte)(value>>8)<<8))==(ushort)value,"Owner little-endian equivalence");
 foreach(uint high in new uint[]{0,1,32768,65535})Require((ushort)((high<<16)|(uint)value)==(ushort)value,"Low-word equivalence");
}
int ownerCollapses=0,lowCollapses=0,ownerDiagnosticWidening=0,lowOwnerCasts=0;
var compatibilityMethods=new HashSet<string>();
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
string Method(MethodDefinition m){
 if(!m.HasBody)return m.Attributes+"|"+m.ImplAttributes+"|no-body";
 var raw=m.Body.Instructions.ToArray();var kept=new List<Mono.Cecil.Cil.Instruction>();var overrides=new Dictionary<Mono.Cecil.Cil.Instruction,string>();
 for(int n=0;n<raw.Length;n++){
  var i=raw[n];if(EpochCall(m,i))continue;
  // A pre-existing bounded Fire diagnostic printed the low owner byte.
  // The updated named field prints the complete owner word. Restrict this
  // metadata adaptation to that exact logging argument and ToString call.
  if(i.OpCode.Code==Mono.Cecil.Cil.Code.Ldflda&&i.Operand is FieldReference diagnosticField&&diagnosticField.FullName=="System.Byte SHCDESE.Interop.GameUnit::r_ControllableForPlayerId"){
   Require(m.FullName=="System.Void ByzantineUnits.FireSiphonerCombat::OnTick(System.Int32)"&&n+1<raw.Length&&raw[n+1].Operand?.ToString()=="System.String System.Byte::ToString()","Unexpected byte-owner address use");
   overrides[i]="System.UInt16 SHCDESE.Interop.GameUnit::r_ControllableForPlayerId";
   overrides[raw[n+1]]="System.String System.UInt16::ToString()";ownerDiagnosticWidening++;compatibilityMethods.Add(m.FullName);
  }
  if(i.OpCode.Code==Mono.Cecil.Cil.Code.Ldfld&&i.Operand is FieldReference f&&f.DeclaringType.FullName=="SHCDESE.Interop.GameUnit"){
   if(f.Name=="r_ControllableForPlayerId"&&f.FieldType.MetadataType==MetadataType.UInt16&&n+1<raw.Length&&raw[n+1].OpCode.Code==Mono.Cecil.Cil.Code.Conv_U1){
    overrides[i]="System.Byte SHCDESE.Interop.GameUnit::r_ControllableForPlayerId";n++;lowOwnerCasts++;compatibilityMethods.Add(m.FullName);
   }else if(f.Name=="r_ControllableForPlayerId"&&f.FieldType.MetadataType==MetadataType.Byte&&n+2<raw.Length&&raw[n+2].Operand is FieldReference next&&next.Name=="N00000569"){
    Require(n>=1&&n+5<raw.Length&&raw[n-1].OpCode==raw[n+1].OpCode&&Norm(raw[n-1].Operand)==Norm(raw[n+1].Operand)&&raw[n+2].Operand is FieldReference h&&h.Name=="N00000569"&&raw[n+2].OpCode.Code==Mono.Cecil.Cil.Code.Ldfld&&raw[n+3].OpCode.Code==Mono.Cecil.Cil.Code.Ldc_I4_8&&raw[n+4].OpCode.Code==Mono.Cecil.Cil.Code.Shl&&raw[n+5].OpCode.Code==Mono.Cecil.Cil.Code.Or,"Unrecognized owner read "+m);
    overrides[i]="System.UInt16 SHCDESE.Interop.GameUnit::r_ControllableForPlayerId";n+=5;ownerCollapses++;compatibilityMethods.Add(m.FullName);
   }else if(f.Name=="N0000019A"){
    Require(n+1<raw.Length&&raw[n+1].OpCode.Code==Mono.Cecil.Cil.Code.Conv_U2,"Only proven low-word read may migrate "+m);
    overrides[i]="System.UInt16 SHCDESE.Interop.GameUnit::r_IsKilledByProjectile";n++;lowCollapses++;compatibilityMethods.Add(m.FullName);
   }
  }
  kept.Add(i);
 }
 string Position(Mono.Cecil.Cil.Instruction i){if(i==null)return "end";int index=kept.IndexOf(i);Require(index>=0,"Branch targets removed compatibility instruction "+m);return index.ToString();}
 string Operand(Mono.Cecil.Cil.Instruction i)=>overrides.TryGetValue(i,out var v)?v:i.Operand is Mono.Cecil.Cil.Instruction target?"@"+Position(target):i.Operand is Mono.Cecil.Cil.Instruction[] targets?string.Join(",",targets.Select(Position)):Norm(i.Operand);
 string Code(Mono.Cecil.Cil.Instruction i)=>i.OpCode.FlowControl is Mono.Cecil.Cil.FlowControl.Branch or Mono.Cecil.Cil.FlowControl.Cond_Branch?i.OpCode.Code.ToString().Replace("_S",""):i.OpCode.Code.ToString();
 return m.Attributes+"|"+m.ImplAttributes+"|"+m.Body.InitLocals+"|"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",kept.Select(i=>Code(i)+":"+Operand(i)))+"|"+string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+Position(e.TryStart)+":"+Position(e.TryEnd)+":"+Position(e.HandlerStart)+":"+Position(e.HandlerEnd)+":"+Position(e.FilterStart)));
}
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
    foreach(var p in bm){if(p.Value!=am[p.Key]){File.WriteAllText(Path.Combine(root,"unexpected_before.txt"),p.Value);File.WriteAllText(Path.Combine(root,"unexpected_after.txt"),am[p.Key]);}Require(p.Value==am[p.Key],"Unrelated method "+p.Key);preserved++;}
}
using var newBep=ModuleDefinition.ReadModule(Path.Combine(args[2],"BepInEx/core/BepInEx.dll"));
Require(before.AssemblyReferences.Single(r=>r.Name=="BepInEx").Version==Version.Parse("5.4.23.4"),"Unexpected baseline bootstrap reference");
Require(newBep.Assembly.Name.Version==Version.Parse("5.4.23.5"),"Unexpected updated bootstrap");
Require(after.AssemblyReferences.Single(r=>r.Name=="BepInEx").Version==newBep.Assembly.Name.Version,"Candidate not bound to actual updated bootstrap");
string AssemblyRef(AssemblyNameReference r)=>r.Name is "SHCDESE" or "BepInEx"?r.Name+", current supported bundle":r.FullName;
Require(before.AssemblyReferences.Select(AssemblyRef).Order().SequenceEqual(after.AssemblyReferences.Select(AssemblyRef).Order()),"Unrelated assembly references changed");
Require(after.AssemblyReferences.Single(r=>r.Name=="SHCDESE").Version==newSE.Assembly.Name.Version,"Candidate not bound to actual updated SE");
Require(ownerCollapses==9&&lowCollapses==3,"Compatibility read count changed");
Require(ownerDiagnosticWidening==1,"Compatibility diagnostic count changed");
Require(lowOwnerCasts==4,"Low owner byte read changed");
Require(compatibilityMethods.Count==12,"Compatibility method scope changed");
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
File.WriteAllText(Path.Combine(root,"checks.json"),JsonSerializer.Serialize(new{baselineSha256=Sha(args[0]),candidateSha256=Sha(args[1]),version=newVersion,compiled_preserved_methods=preserved,unchanged_methods=preserved-3-compatibilityMethods.Count,se214_compatibility_methods=compatibilityMethods.Count,se214_owner_word_reads=ownerCollapses,se214_low_word_reads=lowCollapses,se214_low_owner_reads=lowOwnerCasts,se214_diagnostic_type_updates=ownerDiagnosticWidening,se214_native_fields_validated=usedFields.Length,se214_layout_bytes=1168,managed_epoch_resets=3,compiled_preserved_types=bt.Count,selector_calls=checks,diagnostic_keys=7,patterns=7,heights=3,facings=8,shots_each=2,release_event_update=45,idle_loop_updates=320,production_entrypoints_checked=true,exact_target_reader_no_native_writes=true,live_Unity_execution=false,self_audit="Sol",author_acceptance="pending"},options));
Console.WriteLine($"PASS R77 actual compiled selector: {checks} calls, all banks/heights/facings, two shots and lifecycle; {preserved} unrelated methods preserved.");
