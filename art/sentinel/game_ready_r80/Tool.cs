using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;
using System.Reflection;
using System.Runtime.Loader;

var resolver=new DefaultAssemblyResolver();string game=args[1];
foreach(string d in Directory.GetDirectories(Path.Combine(game,"BepInEx/plugins"),"*",SearchOption.AllDirectories))resolver.AddSearchDirectory(d);
resolver.AddSearchDirectory(Path.Combine(game,"BepInEx/core"));resolver.AddSearchDirectory(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"));
ModuleDefinition Read(string p)=>ModuleDefinition.ReadModule(p,new ReaderParameters{AssemblyResolver=resolver,InMemory=true});
IEnumerable<TypeDefinition> Types(ModuleDefinition m)=>m.Types.SelectMany(Flatten);
IEnumerable<TypeDefinition> Flatten(TypeDefinition t)=>new[]{t}.Concat(t.NestedTypes.SelectMany(Flatten));
void Check(bool ok,string why){if(!ok)throw new Exception(why);}
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
string Body(MethodDefinition m){if(!m.HasBody)return "none";string O(object x)=>x switch{Instruction i=>"@"+m.Body.Instructions.IndexOf(i),Instruction[] a=>string.Join(",",a.Select(i=>m.Body.Instructions.IndexOf(i))),null=>"",_=>x.ToString()};return m.Body.InitLocals+"|"+string.Join(";",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join(";",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+O(i.Operand)))+"|"+string.Join(";",m.Body.ExceptionHandlers.Select(h=>h.HandlerType+":"+O(h.TryStart)+":"+O(h.TryEnd)+":"+O(h.HandlerStart)+":"+O(h.HandlerEnd)));}
if(args[0]=="patch"){
 using var b=Read(args[2]);using var donor=Read(args[3]);
 var type=b.GetType("ByzantineUnits.SentinelMeleeAnimation");var method=type.Methods.Single(m=>m.Name=="ArtSlot");
 var dm=donor.GetType(type.FullName).Methods.Single(m=>m.Name=="ArtSlot");
 var local=Types(b).ToDictionary(t=>t.FullName);
 TypeReference T(TypeReference t)=>t switch{ByReferenceType r=>new ByReferenceType(T(r.ElementType)),ArrayType a=>new ArrayType(T(a.ElementType),a.Rank),_=>local.TryGetValue(t.FullName,out var found)?found:b.ImportReference(t)};
 MethodReference M(MethodReference m)=>local.TryGetValue(m.DeclaringType.FullName,out var t)?t.Methods.Single(n=>n.FullName==m.FullName):b.ImportReference(m);
 FieldReference F(FieldReference f)=>local.TryGetValue(f.DeclaringType.FullName,out var t)?t.Fields.Single(n=>n.FullName==f.FullName):b.ImportReference(f);
 Check(dm.Body.ExceptionHandlers.Count==0,"Unexpected helper EH");method.Body=new Mono.Cecil.Cil.MethodBody(method){InitLocals=dm.Body.InitLocals,MaxStackSize=dm.Body.MaxStackSize};
 foreach(var v in dm.Body.Variables)method.Body.Variables.Add(new VariableDefinition(T(v.VariableType)));
 var map=dm.Body.Instructions.ToDictionary(i=>i,i=>Instruction.Create(OpCodes.Nop));
 foreach(var i in dm.Body.Instructions){var n=map[i];n.OpCode=i.OpCode;n.Operand=i.Operand switch{MethodReference m=>M(m),FieldReference f=>F(f),TypeReference t=>T(t),Instruction target=>map[target],Instruction[] targets=>targets.Select(t=>map[t]).ToArray(),VariableDefinition v=>method.Body.Variables[v.Index],ParameterDefinition p=>method.Parameters[p.Index],_=>i.Operand};method.Body.Instructions.Add(n);}
 var plugin=Types(b).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");Check((string)plugin.ConstructorArguments[2].Value=="0.1.60.2","Installed baseline advanced");plugin.ConstructorArguments[2]=new CustomAttributeArgument(b.TypeSystem.String,"0.1.60.3");
 b.Write(args[4]);Console.WriteLine("PATCHED "+Sha(args[4]));return;
}
if(args[0]=="scope"){
 try{
 using var before=Read(args[2]);using var after=Read(args[3]);var b=Types(before).ToDictionary(t=>t.FullName);var a=Types(after).ToDictionary(t=>t.FullName);Check(b.Keys.Order().SequenceEqual(a.Keys.Order()),"Types changed");int kept=0;
 Check(before.Assembly.Name.FullName==after.Assembly.Name.FullName,"Assembly identity changed");Check(before.AssemblyReferences.Select(r=>r.FullName).SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName)),"Dependencies changed");
 Check(Attrs(before.Assembly.CustomAttributes,false)==Attrs(after.Assembly.CustomAttributes,false),"Assembly attributes changed");
 using var helper=Read(args[5]);var expected=helper.GetType("ByzantineUnits.SentinelMeleeAnimation").Methods.Single(m=>m.Name=="ArtSlot");
 Check(before.Resources.Select(r=>r.Name+":"+Convert.ToHexString(((EmbeddedResource)r).GetResourceData())).SequenceEqual(after.Resources.Select(r=>r.Name+":"+Convert.ToHexString(((EmbeddedResource)r).GetResourceData()))),"Resources changed");
 foreach(var (name,t) in b){var n=a[name];Check(TypeSig(t)==TypeSig(n),"Type layout changed: "+name);Check(t.Methods.Select(m=>m.FullName).SequenceEqual(n.Methods.Select(m=>m.FullName)),"Method inventory changed");
 foreach(var m in t.Methods){var next=n.Methods.Single(x=>x.FullName==m.FullName);Check(MethodSig(m)==MethodSig(next),"Method contract changed");if(name=="ByzantineUnits.SentinelMeleeAnimation" && m.Name=="ArtSlot"){Check(Body(m)!=Body(next),"Dig route not changed");Check(Body(next)==Body(expected),"Selector does not match compiled source");continue;}Check(Body(m)==Body(next),"Foreign method changed: "+m);kept++;}}
 var callers=Types(after).SelectMany(t=>t.Methods).Where(m=>m.HasBody && m.Body.Instructions.Any(i=>i.Operand is MethodReference r && r.DeclaringType.FullName=="ByzantineUnits.SentinelMeleeAnimation" && r.Name=="ArtSlot")).Select(m=>m.FullName).ToArray();
 Check(callers.Any(n=>n.Contains("SetBodySpriteHook")) && callers.Any(n=>n.Contains("RemapChanged")),"Missing production painting/refresh caller");
 var version=Types(after).SelectMany(t=>t.CustomAttributes).Single(x=>x.AttributeType.FullName=="BepInEx.BepInPlugin");Check((string)version.ConstructorArguments[2].Value=="0.1.60.3","Wrong plugin version");
 File.WriteAllText(args[4],JsonSerializer.Serialize(new{passed=true,before_sha256=Sha(args[2]),after_sha256=Sha(args[3]),preserved_methods=kept,changed_methods=1,types=b.Count,callers,only_cosmetic_selector_and_plugin_version_changed=true},new JsonSerializerOptions{WriteIndented=true}));Console.WriteLine("SCOPE PASS "+kept+" preserved methods");return;
 }catch(Exception e){Console.Error.WriteLine("SCOPE REJECTED: "+e.Message);Environment.ExitCode=2;return;}
}
if(args[0]=="sequence"){
 // The real compiled selector, isolated from Unity. Native/Unity execution is
 // deliberately outside this offline method-call boundary.
 var alc=new AssemblyLoadContext("selector",true);alc.Resolving+=(c,n)=>{
  var paths=Directory.GetFiles(Path.Combine(game,"BepInEx"),n.Name+".dll",SearchOption.AllDirectories).Concat(Directory.GetFiles(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"),n.Name+".dll"));return paths.Any()?c.LoadFromAssemblyPath(paths.First()):null;};
 var asm=alc.LoadFromAssemblyPath(Path.GetFullPath(args[2]));var t=asm.GetType("ByzantineUnits.SentinelMeleeAnimation",true);var s=asm.GetType(t.FullName+"+State",true);var method=t.GetMethod("ArtSlot");var slots=asm.GetType("ByzantineUnits.SentinelSlots",true);int failures=0,calls=0;
 int Call(ref object state,long tick,int global,int owner,int native,int facing,int fallback,Func<int,bool> has){object[] p={state,tick,global,owner,native,facing,fallback,has};int result=(int)method.Invoke(null,p);state=p[0];calls++;return result;}
 for(int global=1;global<=42;global++)for(int facing=0;facing<8;facing++)foreach(int owner in new[]{12,13,124,125}){
  int bank=(int)slots.GetMethod("Pattern").Invoke(null,new object[]{global})*2048;object state=Activator.CreateInstance(s);
  for(int tick=0;tick<128;tick++){int progress=tick%64;bool reverse=owner==13||owner==125;int native=1048+(reverse?15-progress/4:progress/4)*8+facing;int want=29952+bank+(reverse?63-progress:progress)*8+facing;int got=Call(ref state,tick,global,owner,native,facing,-777,_=>true);if(got!=want)failures++;}
  int missing=Call(ref state,129,global,owner,1048,facing,77,_=>false);if(missing!=77)failures++;
  int exit=Call(ref state,130,global,11,688,facing,78,_=>true);if(exit!=78)failures++;
  int invalid=Call(ref state,131,0,owner,1048,facing,79,_=>true);if(invalid!=79)failures++;
  object rewind=Activator.CreateInstance(s);Call(ref rewind,200,global,owner,owner==13||owner==125?1168:1048,facing,80,_=>true);int reset=Call(ref rewind,0,global,owner,owner==13||owner==125?1168:1048,facing,80,_=>true);int wanted=29952+bank+(owner==13||owner==125?63*8:0)+facing;if(reset!=wanted)failures++;
  bool back=owner==13||owner==125;
  for(int phase=0;phase<16;phase++){object late=Activator.CreateInstance(s);int got=Call(ref late,999,global,owner,1048+phase*8+facing,facing,81,_=>true);int want=29952+bank+(back?63-(15-phase)*4:phase*4)*8+facing;if(got!=want)failures++;}
  foreach(int missingSlot in new[]{29952+bank,29952+bank+511,29952+bank+(back?63*8:0)+facing}){object absent=Activator.CreateInstance(s);if(Call(ref absent,0,global,owner,back?1168:1048,facing,82,x=>x!=missingSlot)!=82)failures++;}
  foreach(int badFacing in new[]{-1,8}){object invalidFacing=Activator.CreateInstance(s);if(Call(ref invalidFacing,0,global,owner,1048,badFacing,83,_=>true)!=83)failures++;}
  foreach(int badNative in new[]{1047,1176}){object invalidNative=Activator.CreateInstance(s);if(Call(ref invalidNative,0,global,owner,badNative,facing,84,_=>true)!=84)failures++;}
 }
 File.WriteAllText(args[3],JsonSerializer.Serialize(new{calls,failures,passed=failures==0,scope="Actual compiled selector; no Unity/native hooks"},new JsonSerializerOptions{WriteIndented=true}));Console.WriteLine($"SEQUENCE {calls} calls / {failures} failures");alc.Unload();Environment.ExitCode=failures==0?0:2;return;
}
if(args[0]=="pipeline"){
 var context=new AssemblyLoadContext("pipeline",true);context.Resolving+=(c,n)=>{var paths=Directory.GetFiles(Path.Combine(game,"BepInEx"),n.Name+".dll",SearchOption.AllDirectories).Concat(Directory.GetFiles(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"),n.Name+".dll"));return paths.Any()?c.LoadFromAssemblyPath(paths.First()):null;};
 var assembly=context.LoadFromAssemblyPath(Path.GetFullPath(args[2]));var slots=assembly.GetType("ByzantineUnits.SentinelSlots",true);var melee=assembly.GetType("ByzantineUnits.SentinelMeleeAnimation",true);var ranged=assembly.GetType("ByzantineUnits.SentinelRangedAnimation",true);int calls=0;Func<int,bool> has=_=>true;
 for(int global=1;global<=42;global++)for(int facing=0;facing<8;facing++)foreach(int owner in new[]{12,13,124,125})foreach(int band in new[]{-1,0,1})foreach(bool target in new[]{false,true}){
  object ms=Activator.CreateInstance(assembly.GetType(melee.FullName+"+State",true)),rs=Activator.CreateInstance(assembly.GetType(ranged.FullName+"+State",true));int bank=(int)slots.GetMethod("Pattern").Invoke(null,new object[]{global})*2048;bool back=owner==13||owner==125;
  for(int tick=0;tick<128;tick++){int phase=tick%64,native=1048+(back?15-phase/4:phase/4)*8+facing;int fallback=(int)slots.GetMethod("ArtSlot").Invoke(null,new object[]{native,native,owner,band,global,false,has});object[] mp={ms,(long)tick,global,owner,native,facing,fallback,has};int dense=(int)melee.GetMethod("ArtSlot").Invoke(null,mp);ms=mp[0];object[] rp={rs,(long)tick,global,owner,native,facing,band,target,dense,has,owner};int result=(int)ranged.GetMethod("ArtSlot").Invoke(null,rp);rs=rp[0];Check(result==29952+bank+(back?63-phase:phase)*8+facing,"Ranged selector overwrote dense dig");calls++;}
 }
 File.WriteAllText(args[3],JsonSerializer.Serialize(new{passed=true,calls,scope="Actual compiled SentinelSlots -> Melee -> Ranged composition, as preserved production callers; Unity/native hook invocation not executed"}));Console.WriteLine("SELECTOR COMPOSITION PASS "+calls);context.Unload();return;
}
if(args[0]=="corruption"){
 Directory.CreateDirectory(args[4]);int rejected=0;
 foreach(string scenario in new[]{"foreign-method","selector-body","field-layout","plugin-version","dependency"}){
  using var changed=Read(args[3]);var methods=Types(changed).SelectMany(t=>t.Methods).ToArray();
  if(scenario=="foreign-method")methods.First(m=>m.HasBody && !m.IsConstructor && m.DeclaringType.FullName!="ByzantineUnits.SentinelMeleeAnimation").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
  if(scenario=="selector-body")changed.GetType("ByzantineUnits.SentinelMeleeAnimation").Methods.Single(m=>m.Name=="ArtSlot").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
  if(scenario=="field-layout")Types(changed).SelectMany(t=>t.Fields).First(f=>!f.IsLiteral).Name+="_corrupt";
  if(scenario=="plugin-version"){var attr=Types(changed).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");attr.ConstructorArguments[2]=new CustomAttributeArgument(changed.TypeSystem.String,"99.0.0");}
  if(scenario=="dependency")changed.AssemblyReferences.Add(new AssemblyNameReference("Unwanted",new Version(1,0)));
  string file=Path.Combine(args[4],scenario+".dll");changed.Write(file);
  var start=new System.Diagnostics.ProcessStartInfo("dotnet"){UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true};foreach(string arg in new[]{Assembly.GetExecutingAssembly().Location,"scope",game,args[2],file,Path.Combine(args[4],scenario+".json"),args[5]})start.ArgumentList.Add(arg);
  using var process=System.Diagnostics.Process.Start(start);string stdout=process.StandardOutput.ReadToEnd(),stderr=process.StandardError.ReadToEnd();process.WaitForExit();File.WriteAllText(Path.Combine(args[4],scenario+".log"),stdout+stderr);Check(process.ExitCode!=0,"Scope accepted "+scenario);rejected++;
 }
 File.WriteAllText(Path.Combine(args[4],"report.json"),JsonSerializer.Serialize(new{passed=true,rejected,scenarios=new[]{"foreign-method","selector-body","field-layout","plugin-version","dependency"}}));Console.WriteLine("SCOPE CORRUPTION PASS "+rejected);return;
}
if(args[0]=="melee"){
 (AssemblyLoadContext Context,Type State,MethodInfo Method) Load(string path){var context=new AssemblyLoadContext(path,true);context.Resolving+=(c,n)=>{var p=Directory.GetFiles(Path.Combine(game,"BepInEx"),n.Name+".dll",SearchOption.AllDirectories).Concat(Directory.GetFiles(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"),n.Name+".dll"));return p.Any()?c.LoadFromAssemblyPath(p.First()):null;};var assembly=context.LoadFromAssemblyPath(Path.GetFullPath(path));var type=assembly.GetType("ByzantineUnits.SentinelMeleeAnimation",true);return(context,assembly.GetType(type.FullName+"+State",true),type.GetMethod("ArtSlot"));}
 var old=Load(args[2]);var candidate=Load(args[3]);int calls=0;
 for(int global=1;global<=42;global++)for(int facing=0;facing<8;facing++)foreach(int owner in new[]{106,107})foreach(bool available in new[]{true,false}){
  object x=Activator.CreateInstance(old.State),y=Activator.CreateInstance(candidate.State);
  for(int tick=0;tick<320;tick++){Func<int,bool> has=_=>available;object[] left={x,(long)tick,global,owner,792+tick%12*8+facing,facing,-999,has},right={y,(long)tick,global,owner,792+tick%12*8+facing,facing,-999,has};Check(Equals(old.Method.Invoke(null,left),candidate.Method.Invoke(null,right)),"Existing melee changed");x=left[0];y=right[0];calls++;}
 }
 File.WriteAllText(args[4],JsonSerializer.Serialize(new{passed=true,paired_calls=calls,scope="Actual old/new compiled melee selectors, complete two paired cycles, all seven patterns/eight facings/both owners and missing bank"}));Console.WriteLine("MELEE PRESERVATION PASS "+calls);old.Context.Unload();candidate.Context.Unload();return;
}
throw new Exception("Unknown tool mode");

static string Attrs(IEnumerable<CustomAttribute> attrs,bool maskVersion)=>string.Join("\n",attrs.Select(a=>a.Constructor.FullName+"|"+string.Join(",",a.ConstructorArguments.Select((v,i)=>maskVersion && a.AttributeType.FullName=="BepInEx.BepInPlugin" && i==2?"<version>":v.Type.FullName+":"+v.Value))+"|"+string.Join(",",a.Fields.Concat(a.Properties).Select(n=>n.Name+":"+n.Argument.Value))));
static string TypeSig(TypeDefinition t)=>t.FullName+"|"+t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+Attrs(t.CustomAttributes,true)+"|"+string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+f.Constant+":"+Convert.ToHexString(f.InitialValue??Array.Empty<byte>())+":"+Attrs(f.CustomAttributes,false)))+"|"+string.Join("\n",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
static string MethodSig(MethodDefinition m)=>m.FullName+"|"+m.Attributes+"|"+m.ImplAttributes+"|"+Attrs(m.CustomAttributes,false)+"|"+string.Join(",",m.Parameters.Select(p=>p.Name+":"+p.Attributes+":"+p.Constant))+"|"+string.Join(",",m.GenericParameters.Select(p=>p.Name+":"+p.Attributes));
