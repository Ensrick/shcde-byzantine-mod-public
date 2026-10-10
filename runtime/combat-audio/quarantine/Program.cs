using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length < 3) throw new ArgumentException("inspect <game> <dll> | patch/verify <game> <before> <after> <recipe> <receipt>");
var resolver = new DefaultAssemblyResolver();
resolver.AddSearchDirectory(Path.Combine(args[1], "BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(args[1], "Stronghold Crusader Definitive Edition_Data/Managed"));
foreach (string dir in Directory.GetDirectories(Path.Combine(args[1], "BepInEx/plugins"), "*", SearchOption.AllDirectories)) resolver.AddSearchDirectory(dir);
var rp = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
using var before = ModuleDefinition.ReadModule(args[2], rp);
if(args[0] == "method" && args.Length==5)
{
    var t=Types(before.Types).Single(t=>t.FullName==args[3]);var m=t.Methods.Single(m=>m.Name==args[4]);
    Console.WriteLine(m.FullName);Console.WriteLine("BODY SHA256 "+Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(Body(m)))).ToLowerInvariant());
    foreach(var i in m.Body.Instructions) Console.WriteLine(i.ToString());
    foreach(var f in m.Body.Instructions.Select(i=>i.Operand).OfType<FieldReference>()) Console.WriteLine("FIELD "+f.FullName+" "+f.Resolve().Attributes);
    return;
}
if(args[0] == "inspect")
{
    foreach (var t in Types(before.Types))
    {
        foreach (var a in t.CustomAttributes.Where(a => a.AttributeType.FullName == "BepInEx.BepInPlugin")) Console.WriteLine("PLUGIN " + string.Join(" | ", a.ConstructorArguments.Select(a => a.Value)));
        foreach (var m in t.Methods.Where(m => m.HasBody)) foreach(var i in m.Body.Instructions)
        {
            if (i.Operand is MethodReference c && (c.Name is "PlayUnitySound" or "PlayUnitySoundEx" or "playSFX" or "StartScrollSwish" || c.FullName.Contains("Sound", StringComparison.OrdinalIgnoreCase))) Console.WriteLine("CALL " + m.FullName + " -> " + c.FullName);
            if(i.Operand is string s && (s.Contains("kill banks") || s.Contains("axe kill") || s.Contains("audio armed") || s.Contains("Sound"))) Console.WriteLine("TEXT " + m.FullName + " -> " + s);
        }
    }
    return;
}
if(args.Length is not (6 or 7) || args[0] is not ("patch" or "verify" or "test")) throw new ArgumentException("bad mode/arguments");
var recipe = JsonSerializer.Deserialize<Recipe>(File.ReadAllText(args[4]));
if(Hash(args[2]) != recipe.BeforeSHA256.ToLowerInvariant()) throw new Exception("Exact installed baseline changed.");
if(Path.GetFullPath(args[2]) == Path.GetFullPath(args[3])) throw new Exception("Output must not overwrite input.");
if(args[0] == "test")
{
    // Independent corrupted candidates exercise the preservation verifier.
    var owned=recipe.Edits.Select(e=>e.Type+"::"+e.Method).ToHashSet();
    foreach(string scenario in new[]{"foreign-method","edited-method","field-layout","plugin-version"})
    {
        using var changed=ModuleDefinition.ReadModule(args[3],rp);
        var methods=Types(changed.Types).SelectMany(t=>t.Methods).ToArray();
        if(scenario=="foreign-method") methods.First(m=>m.HasBody && !m.IsConstructor && !owned.Contains(m.DeclaringType.FullName+"::"+m.Name)).Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
        if(scenario=="edited-method") methods.First(m=>m.HasBody && owned.Contains(m.DeclaringType.FullName+"::"+m.Name)).Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));
        if(scenario=="field-layout") Types(changed.Types).SelectMany(t=>t.Fields).First(f=>!f.IsLiteral).Name+="_corrupt";
        if(scenario=="plugin-version")
        {
            var attr=Types(changed.Types).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
            attr.ConstructorArguments[2]=new CustomAttributeArgument(changed.TypeSystem.String,"99.0.0");
        }
        bool rejected=false;
        try { Verify(before,changed,recipe,args[5]); } catch(Exception) { rejected=true; }
        Require(rejected,"Mutation was not rejected: "+scenario);
        Console.WriteLine("PASS rejects "+scenario);
    }
    // The old production path must fail the new release contract.
    bool baselineRejected=false;
    try { Verify(before,before,recipe,args[5]); } catch(Exception) { baselineRejected=true; }
    Require(baselineRejected,"Old active-audio baseline was accepted.");
    Console.WriteLine("PASS RED: old active-audio baseline rejected; GREEN: scoped candidate and four corruption controls");
    return;
}
if(args[0] == "patch")
{
    Apply(before, recipe);
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[3])));
    before.Write(args[3]);
    using var original = ModuleDefinition.ReadModule(args[2], rp);
    using var result = ModuleDefinition.ReadModule(args[3], rp);
    Verify(original, result, recipe, args[5]);
}
else
{
    using var after = ModuleDefinition.ReadModule(args[3], rp);
    Verify(before, after, recipe, args[5]);
}

void Apply(ModuleDefinition module, Recipe r)
{
    MethodDefinition quiet=null;
    if(r.QuietUI)
    {
        if(args.Length!=7)throw new Exception("Missing compiled quiet UI source.");
        using var gameUI=ModuleDefinition.ReadModule(Path.Combine(args[1],"Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"),rp);
        Require(Hash(Path.Combine(args[1],"Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"))==r.ManagedUISHA256,"Managed UI baseline differs.");
        var hud=Types(gameUI.Types).Single(t=>t.FullName=="CrusaderDE.HUD_Main");
        var field=hud.Fields.Single(f=>f.Name=="scrollPosition");
        Require(field.IsPrivate && field.FieldType.FullName=="System.Int32","Named HUD state contract differs.");
        using var donor=ModuleDefinition.ReadModule(args[6],rp);
        quiet=CloneQuiet(module,donor);
    }
    foreach(var p in r.Edits)
    {
        var m = Types(module.Types).SelectMany(t => t.Methods).Single(m => m.DeclaringType.FullName == p.Type && m.Name == p.Method);
        if(!m.HasBody) throw new Exception("No body: " + m);
        if(p.Kind == "return")
        {
            if(m.ReturnType.FullName != "System.Void" || m.IsConstructor) throw new Exception("Return whitelist must be a void non-constructor.");
            m.Body = new MethodBody(m) { InitLocals = false };
            m.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        }
        else if(p.Kind == "remove-call")
        {
            var matches = m.Body.Instructions.Where(i => i.Operand is MethodReference c && c.FullName == p.Call).ToArray();
            if(matches.Length != p.Count) throw new Exception("Unexpected call count: " + m + " " + matches.Length);
            m.Body.SimplifyMacros();
            var il = m.Body.GetILProcessor();
            foreach(var i in matches)
            {
                var c = (MethodReference)i.Operand;
                if(c.ReturnType.FullName != "System.Void" || i.OpCode.Code is not (Code.Call or Code.Callvirt)) throw new Exception("Only void invocation removal is permitted.");
                int pops = c.Parameters.Count + (c.HasThis ? 1 : 0);
                if(pops < 1) throw new Exception("Unexpected stack contract.");
                i.OpCode=OpCodes.Pop; i.Operand=null;
                var cursor=i;
                for(int n=1;n<pops;n++) { var pop=Instruction.Create(OpCodes.Pop); il.InsertAfter(cursor,pop); cursor=pop; }
            }
        }
        else if(p.Kind == "replace-text")
        {
            var matches = m.Body.Instructions.Where(i => i.OpCode == OpCodes.Ldstr && Equals(i.Operand,p.Old)).ToArray();
            if(matches.Length != 1) throw new Exception("Unexpected diagnostic text count.");
            matches[0].Operand=p.New;
        }
        else if(p.Kind == "quiet-ui")
        {
            Require(quiet!=null,"No guarded quiet animation helper.");
            var matches=m.Body.Instructions.Where(i=>i.Operand is MethodReference c && c.FullName==p.Call).ToArray();
            Require(matches.Length==p.Count,"UI caller contract changed.");
            foreach(var i in matches){i.OpCode=OpCodes.Call;i.Operand=quiet;}
        }
        else throw new Exception("Unknown edit.");
    }
    var attr=Types(module.Types).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
    if((string)attr.ConstructorArguments[2].Value != r.BeforeVersion) throw new Exception("Version baseline changed.");
    attr.ConstructorArguments[2] = new CustomAttributeArgument(module.TypeSystem.String,r.AfterVersion);
}

void Verify(ModuleDefinition a, ModuleDefinition b, Recipe r, string receipt)
{
    var at=Types(a.Types).ToDictionary(t=>t.FullName); var bt=Types(b.Types).ToDictionary(t=>t.FullName);
    var extra=bt.Keys.Except(at.Keys).ToArray();
    Require(at.Keys.All(bt.ContainsKey) && (r.QuietUI?extra.SequenceEqual(new[]{"ByzantineAudioQuarantine.QuietPageTransition"}):extra.Length==0),"Type inventory changed.");
    Require(a.Assembly.Name.FullName == b.Assembly.Name.FullName,"Assembly identity changed.");
    Require(Attrs(a.Assembly.CustomAttributes,false)==Attrs(b.Assembly.CustomAttributes,false),"Assembly attributes changed.");
    Require(string.Join("\n",a.AssemblyReferences.Select(x=>x.FullName))==string.Join("\n",b.AssemblyReferences.Select(x=>x.FullName)),"Dependencies changed.");
    Require(a.Resources.Select(Resource).SequenceEqual(b.Resources.Select(Resource)),"Resources changed.");
    var owned=r.Edits.Select(p=>p.Type+"::"+p.Method).ToHashSet();
    int preserved=0,changed=0;
    foreach(var pair in at)
    {
        var x=pair.Value; var y=bt[pair.Key];
        Require(TypeSig(x)==TypeSig(y),"Type/field/property/attribute layout changed: "+x);
        var xm=x.Methods.ToDictionary(m=>m.FullName); var ym=y.Methods.ToDictionary(m=>m.FullName);
        Require(xm.Keys.Order().SequenceEqual(ym.Keys.Order()),"Method inventory changed: "+x);
        foreach(var mp in xm)
        {
            var am=mp.Value; var bm=ym[mp.Key];
            Require(MethodSig(am)==MethodSig(bm),"Method signature changed: "+am);
            if(!owned.Contains(x.FullName+"::"+am.Name)) { Require(Body(am)==Body(bm),"Unrelated method changed: "+am); preserved++; }
            else changed++;
        }
    }
    using var expected=ModuleDefinition.ReadModule(args[2],rp);
    Apply(expected,r);
    var em=Types(expected.Types).SelectMany(t=>t.Methods).ToDictionary(m=>m.FullName);
    foreach(var m in Types(b.Types).SelectMany(t=>t.Methods)) Require(Body(m)==Body(em[m.FullName]),"Unexpected edited IL: "+m);
    foreach(var t in Types(b.Types).Where(t=>!at.ContainsKey(t.FullName)))Require(TypeSig(t)==TypeSig(Types(expected.Types).Single(e=>e.FullName==t.FullName)),"Added helper metadata differs.");
    var versions=Types(b.Types).SelectMany(t=>t.CustomAttributes).Where(x=>x.AttributeType.FullName=="BepInEx.BepInPlugin").Select(x=>(string)x.ConstructorArguments[2].Value);
    Require(versions.Single()==r.AfterVersion,"Version was not bumped.");
    foreach(var p in r.Edits.Where(p=>p.Kind=="return"))
    {
        var m=Types(b.Types).SelectMany(t=>t.Methods).Single(m=>m.DeclaringType.FullName==p.Type && m.Name==p.Method);
        Require(m.Body.Instructions.Count==1 && m.Body.Instructions[0].OpCode==OpCodes.Ret,"Audio callback is not inert.");
    }
    var data=new { schema="byzantine_audio_quarantine_scope/1", beforeSHA256=Hash(args[2]), afterSHA256=Hash(args[3]), beforeVersion=r.BeforeVersion, afterVersion=r.AfterVersion,
       preservedMethods=preserved, changedMethods=changed, typeLayouts=at.Count, nativeOrGameplayHooksAdded=false, result="PASS", edits=r.Edits };
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(receipt)));
    File.WriteAllText(receipt,JsonSerializer.Serialize(data,new JsonSerializerOptions{WriteIndented=true})+"\n");
    Console.WriteLine($"PASS {r.AfterVersion}: {preserved} unrelated methods / {at.Count} layouts preserved; {changed} audio-only methods.");
}
static void Require(bool pass,string why) { if(!pass) throw new Exception(why); }
static string Hash(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> input) { foreach(var t in input) { yield return t; foreach(var n in Types(t.NestedTypes)) yield return n; } }
static string Attrs(IEnumerable<CustomAttribute> attrs,bool maskVersion)=>string.Join("\n",attrs.Select(a=>a.Constructor.FullName+"|"+string.Join(",",a.ConstructorArguments.Select((v,i)=>maskVersion && a.AttributeType.FullName=="BepInEx.BepInPlugin" && i==2?"<version>":v.Type.FullName+":"+v.Value))+"|"+string.Join(",",a.Fields.Concat(a.Properties).Select(n=>n.Name+":"+n.Argument.Value))));
static string TypeSig(TypeDefinition t)=>t.FullName+"|"+t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+Attrs(t.CustomAttributes,true)+"|"+string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+f.Constant+":"+Convert.ToHexString(f.InitialValue??Array.Empty<byte>())+":"+Attrs(f.CustomAttributes,false)))+"|"+string.Join("\n",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+string.Join("\n",t.Properties.Select(p=>p.FullName+":"+p.Attributes+":"+p.GetMethod+":"+p.SetMethod))+"|"+string.Join("\n",t.Events.Select(e=>e.FullName+":"+e.Attributes+":"+e.AddMethod+":"+e.RemoveMethod));
static string MethodSig(MethodDefinition m)=>m.FullName+"|"+m.Attributes+"|"+m.ImplAttributes+"|"+Attrs(m.CustomAttributes,false)+"|"+string.Join(",",m.Parameters.Select(p=>p.Name+":"+p.Attributes+":"+p.Constant))+"|"+string.Join(",",m.GenericParameters.Select(p=>p.Name+":"+p.Attributes));
static string Resource(Resource r)=>r.Name+":"+r.Attributes+":"+(r is EmbeddedResource e?Convert.ToHexString(SHA256.HashData(e.GetResourceData())):r.ToString());
static string Body(MethodDefinition m)
{
    if(!m.HasBody)return "none";
    var positions=m.Body.Instructions.Select((i,n)=>(i,n)).ToDictionary(p=>p.i,p=>p.n);
    string Pos(Instruction i)=>i==null?"end":positions[i].ToString();
    string Operand(object o)=>o switch { null=>"",Instruction i=>"@"+Pos(i),Instruction[] a=>string.Join(",",a.Select(Pos)),VariableDefinition v=>"V"+v.Index,ParameterDefinition p=>"P"+p.Index,MemberReference r=>r.FullName,_=>o.GetType().Name+":"+Convert.ToString(o,System.Globalization.CultureInfo.InvariantCulture)};
    return m.Body.InitLocals+"|"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Operand(i.Operand)))+"|"+string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+Pos(e.TryStart)+":"+Pos(e.TryEnd)+":"+Pos(e.HandlerStart)+":"+Pos(e.HandlerEnd)+":"+Pos(e.FilterStart)));
}
MethodDefinition CloneQuiet(ModuleDefinition target,ModuleDefinition source)
{
    var donor=Types(source.Types).Single(t=>t.FullName=="ByzantineAudioQuarantine.QuietPageTransition");
    Require(donor.Fields.Count==0 && donor.Methods.Count==1,"Unexpected helper state/calls.");
    var dm=donor.Methods.Single();
    Require(!dm.Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.FullName.Contains("Sound")||m.Name=="playSFX"),"Helper includes sound output.");
    var type=new TypeDefinition(donor.Namespace,donor.Name,donor.Attributes,target.ImportReference(donor.BaseType));target.Types.Add(type);
    var method=new MethodDefinition(dm.Name,dm.Attributes,target.ImportReference(dm.ReturnType));type.Methods.Add(method);
    foreach(var p in dm.Parameters)method.Parameters.Add(new ParameterDefinition(p.Name,p.Attributes,target.ImportReference(p.ParameterType)));
    dm.Body.SimplifyMacros();method.Body=new MethodBody(method){InitLocals=dm.Body.InitLocals};
    foreach(var v in dm.Body.Variables)method.Body.Variables.Add(new VariableDefinition(target.ImportReference(v.VariableType)));
    var map=dm.Body.Instructions.ToDictionary(i=>i,i=>Instruction.Create(OpCodes.Nop));
    foreach(var i in dm.Body.Instructions)
    {
        var copy=map[i];copy.OpCode=i.OpCode;
        copy.Operand=i.Operand switch{MethodReference m=>target.ImportReference(m),FieldReference f=>target.ImportReference(f),TypeReference t=>target.ImportReference(t),Instruction branch=>map[branch],Instruction[] branches=>branches.Select(b=>map[b]).ToArray(),VariableDefinition v=>method.Body.Variables[v.Index],ParameterDefinition p=>method.Parameters[p.Index],_=>i.Operand};
        method.Body.Instructions.Add(copy);
    }
    Require(dm.Body.ExceptionHandlers.Count==0,"Unexpected helper EH contract.");
    return method;
}
sealed record Recipe(string BeforeSHA256,string BeforeVersion,string AfterVersion,Edit[] Edits,bool QuietUI=false,string ManagedUISHA256=null);
sealed record Edit(string Type,string Method,string Kind,string Call,int Count,string Old,string New);
