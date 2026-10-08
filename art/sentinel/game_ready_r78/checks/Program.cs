using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

void Check(bool ok,string why) { if(!ok) throw new Exception(why); }
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
var resolver=new DefaultAssemblyResolver();
string game=args[1];
foreach(var d in Directory.GetDirectories(Path.Combine(game,"BepInEx/plugins"))) resolver.AddSearchDirectory(d);
resolver.AddSearchDirectory(Path.Combine(game,"BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"));
ModuleDefinition Read(string p)=>ModuleDefinition.ReadModule(p,new ReaderParameters{AssemblyResolver=resolver});
IEnumerable<TypeDefinition> Types(ModuleDefinition m)=>m.Types.SelectMany(Flatten);
IEnumerable<TypeDefinition> Flatten(TypeDefinition t)=>new[]{t}.Concat(t.NestedTypes.SelectMany(Flatten));
int Number(Instruction i)=>i.OpCode.Code switch {
 Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,
 Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
 Code.Ldc_I4_S=>Convert.ToInt32(i.Operand),Code.Ldc_I4=>(int)i.Operand,_=>throw new Exception("Expected constant "+i)};
void Set(Instruction i,int n){i.OpCode=OpCodes.Ldc_I4;i.Operand=n;}
string Body(MethodDefinition m) {
 if(!m.HasBody)return "none";
 string Operand(object x)=>x switch {Instruction i=>"@"+m.Body.Instructions.IndexOf(i),
 Instruction[] a=>string.Join(",",a.Select(i=>m.Body.Instructions.IndexOf(i))),null=>"",_=>x.ToString()};
 return m.Body.InitLocals+"|"+string.Join(";",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+
 string.Join(";",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Operand(i.Operand)))+"|"+
 string.Join(";",m.Body.ExceptionHandlers.Select(h=>h.HandlerType+":"+Operand(h.TryStart)+":"+Operand(h.TryEnd)+":"+Operand(h.HandlerStart)+":"+Operand(h.HandlerEnd)+":"+h.CatchType));
}
if(args[0]=="inspect" || args[0].StartsWith("patch-")) {
 using var m=Read(args[2]);
 bool roster=args[0]=="patch-roster" || args[0]=="inspect" && m.Assembly.Name.Name=="ByzantineRosterBalance";
 string type=roster?"ByzantineStats.StatProfile":"StrongholdStaticPreview.GarrisonRecruitment";
 var c=Types(m).Single(t=>t.FullName==type).Methods.Single(x=>x.Name==".cctor");
 var il=c.Body.Instructions;int start=il.Select((x,i)=>(x,i)).Single(x=>x.x.Operand as string=="byzantine:sentinel").i;
 if(args[0]=="inspect") {for(int i=start;i<Math.Min(start+25,il.Count);i++)Console.WriteLine($"{i}: {il[i]}");return;}
 if(roster) {
   int[] expected={10000,15000,2000,1000,15000,3000,10,14,10,12,1,2};
   for(int i=0;i<expected.Length;i++)Check(Number(il[start+2+i])==expected[i],"Unknown Sentinel stat ctor "+i);
   Set(il[start+3],17000);Set(il[start+9],16);Set(il[start+11],14);
 } else {
   Check((string)il[start+1].Operand=="Sentinel" && Number(il[start+2])==22 && Number(il[start+3])==60,"Unknown Sentinel recruitment ctor");
   using var se=Read(Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll"));
   int Enum(string name)=>Convert.ToInt32(se.GetType("SHCDESE.Interop.eGoods32").Fields.Single(f=>f.Name==name).Constant);
   Check(Number(il[start+4])==Enum("STORED_BOWS") && Number(il[start+5])==Enum("STORED_NULL"),"Unknown original bill");
   Set(il[start+3],20);Set(il[start+5],Enum("STORED_LEATHER_ARMOUR"));
 }
 var plugin=Types(m).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
 plugin.ConstructorArguments[2]=new CustomAttributeArgument(m.TypeSystem.String,roster?"0.1.4":"0.5.5");
 m.Assembly.Name.Version=Version.Parse(roster?"0.1.4.0":"0.5.5.0");
 m.Write(args[3]);Console.WriteLine("PATCHED "+Sha(args[3]));return;
}
if(args[0]=="scope") {
 using var b=Read(args[2]);using var a=Read(args[3]);
 var bt=Types(b).ToDictionary(t=>t.FullName);var at=Types(a).ToDictionary(t=>t.FullName);
 Check(bt.Keys.Order().SequenceEqual(at.Keys.Order()),"Types changed");
 var allowed=new HashSet<string>();int unchanged=0;
 string assembly=a.Assembly.Name.Name;
 foreach(var (name,t) in bt) {
   var n=at[name];Check(t.Fields.Select(f=>f.FullName).SequenceEqual(n.Fields.Select(f=>f.FullName)),"Fields changed "+name);
   foreach(var field in t.Fields) {
     var other=n.Fields.Single(f=>f.FullName==field.FullName);
     Check(field.InitialValue.SequenceEqual(other.InitialValue),"Static data changed "+field.FullName);
     if(name=="ByzantineUnits.UnitsPlugin" && field.Name=="Version")
       Check((string)field.Constant=="0.1.57" && (string)other.Constant=="0.1.58","Wrong version constant");
     else Check(Equals(field.Constant,other.Constant),"Constant changed "+field.FullName);
   }
   var oldMethods=t.Methods.ToDictionary(m=>m.FullName);var newMethods=n.Methods.ToDictionary(m=>m.FullName);
   bool helper=name.StartsWith("ByzantineUnits.SentinelRangedAnimation");
   if(!helper)Check(oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order()),"Methods changed "+name);
   foreach(var (signature,m) in oldMethods) {
     if(helper) {allowed.Add(name);continue;}
     var other=newMethods[signature];if(Body(m)==Body(other)){unchanged++;continue;}
     if(assembly=="ByzantineUnits" && name=="ByzantineUnits.UnitsPlugin" && m.Name=="Awake" &&
       Body(m).Replace("0.1.57","0.1.58")==Body(other)){allowed.Add("version diagnostic only: "+signature);continue;}
     bool accept=assembly=="ByzantineUnits" &&
       (name=="ByzantineUnits.UnitSprites" && (m.Name=="RemapChanged"||m.Name=="SetBodySpriteHook") ||
        name=="ByzantineUnits.GarrisonEquipmentContract" && m.Name=="Matches" ||
        name=="ByzantineUnits.GarrisonReceiptBridge" && m.Name=="Handle") ||
       assembly=="ByzantineRosterBalance" && name=="ByzantineStats.StatProfile" && m.Name==".cctor" ||
       assembly=="StrongholdStaticPreview" && name=="StrongholdStaticPreview.GarrisonRecruitment" && m.Name==".cctor";
     Check(accept,"Unexpected method delta "+signature);allowed.Add(signature);
     // Patched companions may differ ONLY in the guarded table constants.
     if(assembly!="ByzantineUnits") {
       Check(m.Body.Instructions.Count==other.Body.Instructions.Count,"Companion instruction count changed");
       var changed=m.Body.Instructions.Zip(other.Body.Instructions).Where(p=>p.First.OpCode.Code!=p.Second.OpCode.Code || p.First.Operand?.ToString()!=p.Second.Operand?.ToString()).ToArray();
       Check(changed.Length==(assembly=="ByzantineRosterBalance"?3:2),"Unexpected companion constant changes");
       foreach(var p in changed)Check(p.First.OpCode.Code.ToString().StartsWith("Ldc_I4") && p.Second.OpCode.Code==Code.Ldc_I4,"Nonconstant companion mutation");
     }
   }
 }
 Check(b.Resources.Select(r=>r.Name).SequenceEqual(a.Resources.Select(r=>r.Name)),"Resources changed");
 foreach(var resource in b.Resources.OfType<EmbeddedResource>())
   Check(resource.GetResourceData().SequenceEqual(a.Resources.OfType<EmbeddedResource>().Single(r=>r.Name==resource.Name).GetResourceData()),"Resource bytes changed");
 if(assembly=="ByzantineUnits") {
   var sprites=at["ByzantineUnits.UnitSprites"];
   foreach(string name in new[]{"RemapChanged","SetBodySpriteHook"}) {
     var m=sprites.Methods.Single(m=>m.Name==name);
     var call=m.Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Single(m=>m.DeclaringType.FullName=="ByzantineUnits.SentinelRangedAnimation" && m.Name=="ArtSlot");
     Check(call.Parameters.Count==11 && call.Parameters[^1].ParameterType.FullName=="System.Int32","Raw native state missing at production route "+name);
   }
   foreach(var m in at["ByzantineUnits.SentinelRangedAnimation"].Methods.Where(m=>m.HasBody))
     Check(!m.Body.Instructions.Select(i=>i.Operand).OfType<FieldReference>().Any(f=>f.DeclaringType.FullName.StartsWith("SHCDESE.Interop")),"Selector touches native memory");
 }
 File.WriteAllText(args[4],JsonSerializer.Serialize(new{baseline=Sha(args[2]),candidate=Sha(args[3]),unchanged,allowed,selfAudit="Sol",liveExecution=false},new JsonSerializerOptions{WriteIndented=true}));
 Console.WriteLine($"PASS scope: {unchanged} unchanged methods, {allowed.Count} allowed owners");return;
}
if(args[0]=="sequence" || args[0]=="values") {
 AppDomain.CurrentDomain.AssemblyResolve+=(_,e)=>{
   string name=new AssemblyName(e.Name).Name+".dll";
   foreach(var d in Directory.GetDirectories(Path.Combine(game,"BepInEx/plugins")).Concat(new[]{Path.Combine(game,"BepInEx/core"),Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed")})) {
     string p=Path.Combine(d,name);if(File.Exists(p))return Assembly.LoadFrom(p);
   }return null;
 };
 if(args[0]=="values") {
   var units=Assembly.LoadFrom(Path.GetFullPath(args[2]));
   var roster=Assembly.LoadFrom(Path.GetFullPath(args[3]));
   var garrison=Assembly.LoadFrom(Path.GetFullPath(args[4]));
   const BindingFlags flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
   object Field(object x,string name)=>x.GetType().GetField(name,flags).GetValue(x);
   var profile=roster.GetType("ByzantineStats.StatProfile",true);object[] v={"byzantine:sentinel",null};
   Check((bool)profile.GetMethod("TryGet",flags).Invoke(null,v),"No Sentinel profile");object p=v[1];
   Check((int)Field(p,"Hp")==17000 && (int)Field(p,"Light")==16 && (int)Field(p,"Heavy")==14,"Wrong combat values");
   Check((int)Field(p,"Speed")==2 && (int)Field(p,"Arrow")==1000 && (int)Field(p,"Bolt")==3000,"Protected values changed");
   var chimp=Field(p,"Carrier").GetType();
   var melee=roster.GetType("ByzantineStats.ExactMeleePolicy").GetMethod("TrySelect",flags);
   foreach(var victim in new[]{("CHIMP_TYPE_ARCHER",16),("CHIMP_TYPE_SWORDSMAN",14),("CHIMP_TYPE_KNIGHT",14)}) {
     object[] hit={0,10,10,Enum.Parse(chimp,"CHIMP_TYPE_ARCHER"),Enum.Parse(chimp,victim.Item1),p,null,0};
     melee.Invoke(null,hit);Check((int)hit[7]==victim.Item2,"Wrong effective melee "+victim.Item1);
   }
   object[] stock={0,10,10,Enum.Parse(chimp,"CHIMP_TYPE_ARCHER"),Enum.Parse(chimp,"CHIMP_TYPE_ARCHER"),null,null,0};
   Check(!(bool)melee.Invoke(null,stock) && (int)stock[7]==10,"Stock damage changed");
   var entries=(Array)garrison.GetType("StrongholdStaticPreview.GarrisonRecruitment").GetField("Entries",flags).GetValue(null);
   object entry=entries.Cast<object>().Single(x=>(string)Field(x,"Key")=="byzantine:sentinel");
   Check((int)Field(entry,"Gold")==20,"Wrong UI/recruitment gold");
   object offer=Field(entry,"Offer");Check((int)offer.GetType().GetProperty("Gold").GetValue(offer)==20,"Offer gold mismatch");
   object goods=Field(entry,"Goods");
   Check(Field(goods,"cost1").ToString()=="STORED_BOWS" && Field(goods,"cost2").ToString()=="STORED_LEATHER_ARMOUR" &&
     Field(goods,"cost3").ToString()=="STORED_NULL" && Field(goods,"cost4").ToString()=="STORED_NULL","Wrong native goods bill");
   var contract=units.GetType("ByzantineUnits.GarrisonEquipmentContract").GetMethod("Matches",flags);
   var dictionaryType=contract.GetParameters()[1].ParameterType;var goodType=dictionaryType.GenericTypeArguments[0];
   var concrete=typeof(Dictionary<,>).MakeGenericType(goodType,typeof(int));
   object paid=Activator.CreateInstance(concrete);var add=concrete.GetMethod("Add");
   add.Invoke(paid,new object[]{Enum.Parse(goodType,"STORED_BOWS"),1});
   Check(!(bool)contract.Invoke(null,new[]{"byzantine:sentinel",paid,(object)0,false}),"Bow-only accepted");
   add.Invoke(paid,new object[]{Enum.Parse(goodType,"STORED_LEATHER_ARMOUR"),1});
   Check((bool)contract.Invoke(null,new[]{"byzantine:sentinel",paid,(object)0,false}),"Bow+leather rejected");
   Check(!(bool)contract.Invoke(null,new[]{"byzantine:sentinel",paid,(object)1,false}),"Unexpected medium accepted");
   Check(!(bool)contract.Invoke(null,new[]{"byzantine:sentinel",paid,(object)0,true}),"Unexpected horse accepted");
   concrete.GetProperty("Item").SetValue(paid,2,new object[]{Enum.Parse(goodType,"STORED_BOWS")});
   Check(!(bool)contract.Invoke(null,new[]{"byzantine:sentinel",paid,(object)0,false}),"Incorrect quantity accepted");
   Console.WriteLine("PASS actual compiled stats/melee/offer/equipment values and rejection cases; native engine not executed");return;
 }
 var asm=Assembly.LoadFrom(Path.GetFullPath(args[2]));var t=asm.GetType("ByzantineUnits.SentinelRangedAnimation",true);
 var stateType=t.GetNestedType("State");var method=t.GetMethod("ArtSlot");var pattern=asm.GetType("ByzantineUnits.SentinelSlots").GetMethod("Pattern");
 int Pattern(int id)=>(int)pattern.Invoke(null,new object[]{id});
 object New()=>Activator.CreateInstance(stateType);int checks=0,failures=0;
 int Call(ref object state,long tick,int id,int owner,int slot,int facing,int band,bool target=true,int raw=-1,Func<int,bool> has=null) {
   object[] values={state,tick,id,owner,slot,facing,band,target,-42,has??new Func<int,bool>(_=>true)};
   if(method.GetParameters().Length==11)values=values.Concat(new object[]{raw}).ToArray();
   int answer=(int)method.Invoke(null,values);state=values[0];checks++;return answer;
 }
 void Equal(int actual,int expected,string label){if(actual!=expected){failures++;if(failures<6)Console.WriteLine($"FAIL {label}: {actual} != {expected}");}}
 int[] ids=Enumerable.Range(1,1000).GroupBy(Pattern).OrderBy(x=>x.Key).Select(x=>x.First()).ToArray();
 int[] ds={0,12,21,27,33,39,45,51},rs={0,3,9,18,30,45,48,51};
 int Phase(int p,int[] starts)=>Enumerable.Range(0,starts.Length).Last(i=>starts[i]<=p);
 foreach(int id in ids)for(int height=0;height<3;height++)for(int facing=0;facing<8;facing++) {
   int first=43008+Pattern(id)*8192+height*2048,band=height==1?1:height==2?-1:0;
   int aim=height==1?448:height==2?544:320,release=height==1?480:height==2?576:384;
   object state=New();long tick=100;
   for(int cycle=0;cycle<2;cycle++) {
     for(int p=0;p<57;p++,tick++)Equal(Call(ref state,tick,id,4,256+Phase(p,ds)*8+facing,facing,band),first+p*8+facing,"draw");
     Equal(Call(ref state,tick++,id,5,312+facing,facing,band),first+56*8+facing,"4→5 retained draw");
     Equal(Call(ref state,tick++,id,5,aim+facing,facing,band),first+456+facing,"aim");
     Equal(Call(ref state,tick++,id,6,aim+facing,facing,band),first+456+facing,"5→6 retained aim");
     for(int p=0;p<46;p++,tick++)Equal(Call(ref state,tick,id,6,release+Phase(p,rs)*8+facing,facing,band),first+464+p*8+facing,"release");
     for(int p=46;p<69;p++,tick++)Equal(Call(ref state,tick,id,5,release+40+facing,facing,band),first+464+p*8+facing,"6→5 retained release recovery");
     Equal(Call(ref state,tick++,id,5,release+40+facing,facing,band),first+464+68*8+facing,"post-release hold");
     Equal(Call(ref state,tick++,id,5,release+40+facing,facing,band),first+464+68*8+facing,"repaint hold");
     Equal(Call(ref state,tick++,id,5,release+40+facing,facing,band,true,0),first+facing,"decision0");
     Equal(Call(ref state,tick++,id,8,release+40+facing,facing,band),first+facing,"0→8 retained release");
     Equal(Call(ref state,tick++,id,8,688,facing,band),first+facing,"alert wait");
     Equal(Call(ref state,tick++,id,11,release+40+facing,facing,band),first+facing,"0→11 retained release");
     Equal(Call(ref state,tick++,id,11,688,facing,band),first+facing,"relaxed wait");
     Equal(Call(ref state,tick++,id,4,688,facing,band),first+facing,"0→4 retained idle");
     Equal(Call(ref state,tick++,id,4,release+40+facing,facing,band),first+facing,"0→4 retained release");
   }
   // Cancelling, real exits, stale identities and missing art cannot retain archery.
   foreach(int owner in new[]{2,7,101,104,105,106,107,110,111,112,113,114,115,116,122,123,124,125}) {
     state=New();Call(ref state,200,id,4,256+facing,facing,band);
     Equal(Call(ref state,201,id,owner,release+40+facing,facing,band),-42,"exit "+owner);
     Equal(Call(ref state,202,id,11,688,facing,band),49664+Pattern(id)*8192+facing,"no ready after exit");
   }
   state=New();Call(ref state,200,id,4,256+facing,facing,band);
   Equal(Call(ref state,201,id,5,release+40+facing,facing,band,false),-42,"cancelled target");
   foreach(int owner in new[]{8,11,4}) {
     state=New();Call(ref state,200,id,4,256+facing,facing,band);
     Equal(Call(ref state,201,id,owner,owner==4?688:release+40+facing,facing,band,false),-42,"cancelled retained idle "+owner);
   }
   state=New();Call(ref state,200,id,4,256+facing,facing,band);
   Equal(Call(ref state,201,id+10000,5,release+40+facing,facing,band),-42,"recycled identity");
   state=New();Call(ref state,200,id,4,256+facing,facing,band);
   Equal(Call(ref state,10,id,5,release+40+facing,facing,band),-42,"rewound clock");
   state=New();Call(ref state,200,id,4,256+facing,facing,band);t.GetMethod("ResetSession").Invoke(null,null);
   Equal(Call(ref state,201,id,5,release+40+facing,facing,band),-42,"session reset");
   state=New();Call(ref state,200,id,4,256+facing,facing,band);
   Equal(Call(ref state,201,id,5,release+40+facing,facing,band,true,-1,_=>false),-42,"missing frame");
   state=New();for(int p=0;p<321;p++)Equal(Call(ref state,300+p,id,11,688+p%16,facing,band,false),49664+Pattern(id)*8192+(p%320/5)*8+facing,"idle clock");
 }
 File.WriteAllText(args[3],JsonSerializer.Serialize(new{dll=Sha(args[2]),checks,failures,patterns=7,heights=3,facings=8,shots=2,liveUnity=false},new JsonSerializerOptions{WriteIndented=true}));
 Console.WriteLine($"{(failures==0?"PASS":"RED")} actual compiled native handoffs: {checks} calls, {failures} failures");
 Environment.ExitCode=failures==0?0:2;return;
}
throw new Exception("Unknown mode");
