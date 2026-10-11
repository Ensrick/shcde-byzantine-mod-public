using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using System.Reflection.PortableExecutable;
using System.Buffers.Binary;

string game=args[1];
var resolver=new DefaultAssemblyResolver();
foreach(string d in Directory.GetDirectories(Path.Combine(game,"BepInEx/plugins"),"*",SearchOption.AllDirectories))resolver.AddSearchDirectory(d);
resolver.AddSearchDirectory(Path.Combine(game,"BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"));
ModuleDefinition Read(string p)=>ModuleDefinition.ReadModule(p,new ReaderParameters{AssemblyResolver=resolver,InMemory=true});
IEnumerable<TypeDefinition> Flatten(TypeDefinition t)=>new[]{t}.Concat(t.NestedTypes.SelectMany(Flatten));
IEnumerable<TypeDefinition> Types(ModuleDefinition m)=>m.Types.SelectMany(Flatten);
string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);}
string Body(MethodDefinition m){if(!m.HasBody)return "none";string O(object o)=>o switch{
    Instruction i=>"@"+m.Body.Instructions.IndexOf(i),Instruction[] a=>string.Join(",",a.Select(i=>m.Body.Instructions.IndexOf(i))),null=>"",_=>o.ToString()};
    return m.Body.InitLocals+"|"+string.Join(";",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+
        string.Join(";",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+O(i.Operand)))+"|"+
        string.Join(";",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+O(e.TryStart)+":"+O(e.TryEnd)+":"+O(e.HandlerStart)+":"+O(e.HandlerEnd)+":"+O(e.FilterStart)));}
bool Changed(MethodDefinition m)=>m.DeclaringType.FullName=="ByzantineUnits.UnitSprites" &&
    (m.Name=="SetBodySpriteHook" || m.Name=="RemapChanged");
const string Gait="ByzantineUnits.VanguardGait", Placement="ByzantineUnits.UnitPlacement";

if(args[0]=="references"){
    using var m=Read(args[2]);Console.WriteLine(string.Join("\n",m.AssemblyReferences.Select(r=>r.FullName)));return;
}

// Failure-injection outputs are private fixtures, never deployment candidates.
if(args[0]=="corrupt"){
    using var m=Read(args[2]);
    switch(args[4]){
        case "sentinel":
            var foreign=Types(m).Single(t=>t.Name=="SentinelGameplay").Methods.Single(x=>x.Name=="OnMelee");
            foreign.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));break;
        case "identity_layout":
            m.GetType(Placement).Fields.Single(f=>f.Name=="engineLock").IsInitOnly=false;break;
        case "reader":
            var reader=m.GetType(Placement).Methods.Single(x=>x.Name=="TryReadVanguardMotion");
            reader.Body.Instructions.Insert(0,Instruction.Create(OpCodes.Nop));break;
        case "dependency":
            m.AssemblyReferences.Add(new AssemblyNameReference("RejectedUnknownDependency",new Version(1,0)));break;
        default:throw new ArgumentException("Unknown corruption control");
    }
    m.Write(args[3]);return;
}

if(args[0]=="patch"){
    Check(Sha(args[2])=="eb57a0a55fd6ca439e6d5da5d1b00a1ed98fac2d1422ff390f6a1f35c90f223c","Unexpected failed baseline; rebase required");
    using var b=Read(args[2]);using var donor=Read(args[3]);
    Check(b.GetType(Gait)==null,"Already patched baseline");
    var source=donor.GetType(Gait);Check(source!=null && source.NestedTypes.Count==0,"Unexpected helper type");
    var target=new TypeDefinition(source.Namespace,source.Name,source.Attributes,b.ImportReference(source.BaseType));b.Types.Add(target);
    var local=Types(b).ToDictionary(t=>t.FullName);
    TypeReference T(TypeReference t)=>t switch {
        ByReferenceType r=>new ByReferenceType(T(r.ElementType)), PointerType p=>new PointerType(T(p.ElementType)),
        ArrayType a=>new ArrayType(T(a.ElementType),a.Rank),
        _=>local.TryGetValue(t.FullName,out var found)?found:b.ImportReference(t)};
    MethodDefinition AddSignature(TypeDefinition type,MethodDefinition m){
        Check(m.GenericParameters.Count==0,"Unexpected generic helper");
        var result=new MethodDefinition(m.Name,m.Attributes,T(m.ReturnType)){ImplAttributes=m.ImplAttributes};
        foreach(var p in m.Parameters)result.Parameters.Add(new ParameterDefinition(p.Name,p.Attributes,T(p.ParameterType)));
        type.Methods.Add(result);return result;
    }
    foreach(var f in source.Fields){var copy=new FieldDefinition(f.Name,f.Attributes,T(f.FieldType));if(f.HasConstant)copy.Constant=f.Constant;target.Fields.Add(copy);}
    foreach(var m in source.Methods)AddSignature(target,m);
    var reader=donor.GetType(Placement).Methods.Single(m=>m.Name=="TryReadVanguardMotion");
    AddSignature(b.GetType(Placement),reader);
    MethodReference M(MethodReference m)=>local.TryGetValue(m.DeclaringType.FullName,out var own)
        ?own.Methods.Single(x=>x.FullName==m.FullName):b.ImportReference(m);
    FieldReference F(FieldReference f)=>local.TryGetValue(f.DeclaringType.FullName,out var own)
        ?own.Fields.Single(x=>x.FullName==f.FullName):b.ImportReference(f);
    void Copy(MethodDefinition m,MethodDefinition dm){
        Check(dm.HasBody,"Missing donor body");
        m.Body=new Mono.Cecil.Cil.MethodBody(m){InitLocals=dm.Body.InitLocals,MaxStackSize=dm.Body.MaxStackSize};
        foreach(var v in dm.Body.Variables)m.Body.Variables.Add(new VariableDefinition(T(v.VariableType)));
        var map=dm.Body.Instructions.ToDictionary(i=>i,i=>Instruction.Create(OpCodes.Nop));
        foreach(var i in dm.Body.Instructions){var n=map[i];n.OpCode=i.OpCode;n.Operand=i.Operand switch{
            MethodReference r=>M(r),FieldReference r=>F(r),TypeReference r=>T(r),Instruction x=>map[x],
            Instruction[] x=>x.Select(v=>map[v]).ToArray(),VariableDefinition v=>m.Body.Variables[v.Index],
            ParameterDefinition p=>m.Parameters[p.Index],_=>i.Operand};m.Body.Instructions.Add(n);}
        Instruction I(Instruction i)=>i==null?null:map[i];
        foreach(var e in dm.Body.ExceptionHandlers)m.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType){
            CatchType=e.CatchType==null?null:T(e.CatchType),TryStart=I(e.TryStart),TryEnd=I(e.TryEnd),
            HandlerStart=I(e.HandlerStart),HandlerEnd=I(e.HandlerEnd),FilterStart=I(e.FilterStart)});
    }
    foreach(var m in target.Methods)Copy(m,source.Methods.Single(x=>x.FullName==m.FullName));
    Copy(b.GetType(Placement).Methods.Single(m=>m.Name==reader.Name),reader);
    foreach(var m in Types(b).SelectMany(t=>t.Methods).Where(Changed))
        Copy(m,donor.GetType(m.DeclaringType.FullName).Methods.Single(x=>x.FullName==m.FullName));
    var version=Types(b).SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.FullName=="BepInEx.BepInPlugin");
    Check((string)version.ConstructorArguments[2].Value=="0.1.66","Wrong plugin baseline");
    version.ConstructorArguments[2]=new CustomAttributeArgument(b.TypeSystem.String,"0.1.67");
    // ImportReference on an external generic containing our Binding can create
    // a self assembly reference. Resolve only exact existing local types back
    // to this module, rather than retaining a second copy of our own assembly.
    var self=b.AssemblyReferences.Where(r=>r.Name==b.Assembly.Name.Name).ToArray();
    foreach(var t in b.GetTypeReferences()){
        TypeReference root=t;while(root.DeclaringType!=null)root=root.DeclaringType;
        if(self.Any(r=>ReferenceEquals(root.Scope,r))){
            Check(local.ContainsKey(t.FullName),"Unknown imported self type: "+t.FullName);
            root.Scope=b;
        }
    }
    foreach(var reference in self)b.AssemblyReferences.Remove(reference);
    b.Write(args[4]);Console.WriteLine("PATCHED offline "+Sha(args[4]));return;
}

if(args[0]=="scope"){
    using var b=Read(args[2]);using var a=Read(args[3]);using var donor=Read(args[4]);
    var before=Types(b).ToDictionary(t=>t.FullName);var after=Types(a).ToDictionary(t=>t.FullName);
    Check(after.Keys.Except(before.Keys).SequenceEqual(new[]{Gait}),"Unexpected added types");
    Check(!before.Keys.Except(after.Keys).Any(),"Type removed");
    Check(b.Assembly.Name.FullName==a.Assembly.Name.FullName,"Assembly identity changed");
    Check(b.AssemblyReferences.Select(x=>x.FullName).SequenceEqual(a.AssemblyReferences.Select(x=>x.FullName)),"Dependency change: "+string.Join(";",a.AssemblyReferences.Select(x=>x.FullName)));
    string Resources(ModuleDefinition m)=>string.Join(";",m.Resources.Select(r=>r.Name+":"+Convert.ToHexString(((EmbeddedResource)r).GetResourceData())));
    Check(Resources(b)==Resources(a),"Resource changed");int kept=0,changed=0;
    foreach(var (name,t) in before){var next=after[name];
        Check(TypeSignature(t)==TypeSignature(next),"Existing type metadata changed: "+name);
        foreach(var m in t.Methods){var n=next.Methods.Single(x=>x.FullName==m.FullName);
            Check(MethodSignature(m)==MethodSignature(n),"Method contract changed: "+m);
            if(Changed(m)){Check(Body(m)!=Body(n),"Missing route change: "+m);Check(Body(n)==Body(donor.GetType(name).Methods.Single(x=>x.FullName==m.FullName)),"Donor route differs: "+m);changed++;}
            else{Check(Body(m)==Body(n),"Foreign body changed: "+m);kept++;}}
        var extras=next.Methods.Where(n=>!t.Methods.Any(m=>m.FullName==n.FullName)).ToArray();
        Check(extras.Length==(name==Placement?1:0),"Unexpected new methods: "+name);
        if(extras.Length==1)Check(extras[0].Name=="TryReadVanguardMotion" && Body(extras[0])==Body(donor.GetType(name).Methods.Single(m=>m.Name==extras[0].Name)),"Reader differs");
    }
    Check(TypeSignature(after[Gait])==TypeSignature(donor.GetType(Gait)),"Gait metadata differs");
    foreach(var m in after[Gait].Methods)Check(Body(m)==Body(donor.GetType(Gait).Methods.Single(x=>x.FullName==m.FullName)),"Gait source body differs");
    Check(changed==2,"Wrong route count");
    foreach(string name in new[]{"SetBodySpriteHook","RemapChanged"}){
        var m=after["ByzantineUnits.UnitSprites"].Methods.Single(x=>x.Name==name);
        Check(m.Body.Instructions.Count(i=>i.Operand is MethodReference r && r.DeclaringType.FullName==Gait && r.Name=="Select")==1,"Missing shared gait caller: "+name);
        Check(m.Body.Instructions.Count(i=>i.Operand is MethodReference r && r.DeclaringType.FullName==Placement && r.Name=="TryReadVanguardMotion")==1,"Missing exact motion caller: "+name);
    }
    Write(args[5],new{passed=true,before=Sha(args[2]),candidate=Sha(args[3]),preservedMethods=kept,changedMethods=changed,
        addedMethods="UnitPlacement.TryReadVanguardMotion; VanguardGait",nativeWrites=false,
        scope="Exact compiled two-caller/reader/selector and existing type contracts, resources, dependencies, all other method bodies. No Unity/native activation proven."});
    Console.WriteLine("SCOPE PASS "+kept+" methods preserved / two changed callers");return;
}

if(args[0]=="regression"){
    using var csharp=Read(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"));
    var chimp=Types(csharp).Single(t=>t.Name=="eChimps");
    int id=Convert.ToInt32(chimp.Fields.Single(f=>f.Name=="CHIMP_TYPE_XBOWMAN").Constant);
    using var native=new PEReader(File.OpenRead(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll")));
    int baselineDelay=BinaryPrimitives.ReadUInt16LittleEndian(native.GetSectionData(0x3230C0).GetContent(id*4,4).AsSpan());
    Check(baselineDelay==2,"Pinned Crossbowman movement-delay table changed");
    var alc=new AssemblyLoadContext("gait-regression",true);alc.Resolving+=(c,n)=>{
        var paths=Directory.GetFiles(Path.Combine(game,"BepInEx"),n.Name+".dll",SearchOption.AllDirectories)
            .Concat(Directory.GetFiles(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"),n.Name+".dll"));
        return paths.Any()?c.LoadFromAssemblyPath(paths.First()):null;};
    var asm=alc.LoadFromAssemblyPath(Path.GetFullPath(args[2]));var gait=asm.GetType(Gait);int calls=0,failures=0;
    int Invoke(int slot,int owner,int facing,int delay,bool exact,Func<int,bool> has){calls++;
        if(gait!=null)return (int)gait.GetMethod("Select").Invoke(null,new object[]{slot,slot,owner,facing,delay,baselineDelay,exact,has});
        return (int)asm.GetType("ByzantineUnits.VanguardAnimation").GetMethod("ArtSlot").Invoke(null,
            new object[]{slot,slot,owner,facing,0,-1,has,0L});}
    foreach(int owner in new[]{2,101,105,122,123,124,125})for(int slot=0;slot<512;slot++){
        int facing=slot%8;
        foreach(int delay in new[]{0,1,2,3,4}){
            int want=(delay<baselineDelay?256:0)+((slot/128)&1)*128+((slot%128)/8)*8+facing;
            if(Invoke(slot,owner,facing,delay,true,_=>true)!=want)failures++;
        }
        if(Invoke(slot,owner,facing,2,false,_=>true)!=slot)failures++;
        if(Invoke(slot,owner,facing,2,true,_=>false)!=slot)failures++;
    }
    if(gait!=null){
        foreach(int owner in new[]{4,5,6,7,8,11,12,13,104,106,108,109})
            for(int slot=0;slot<512;slot++)if(Invoke(slot,owner,slot%8,2,true,_=>true)!=slot)failures++;
        foreach(int slot in new[]{-1,512,640,768,888,1496,1752,2364,3552})
            if(Invoke(slot,2,0,2,true,_=>true)!=slot)failures++;
        foreach(int facing in new[]{-1,8})if(Invoke(384,2,facing,2,true,_=>true)!=384)failures++;
        foreach(int delay in new[]{-1,32768})if(Invoke(384,2,0,delay,true,_=>true)!=384)failures++;
    }
    Write(args[3],new{passed=failures==0,calls,failures,source=Sha(args[2]),
        crossbowNativeId=id,crossbowDelay=baselineDelay,
        coverage="Actual compiled selector. Captured native Crossbowman table; all gait phases/eight facings/both kits, faster/standard/slower delays, identity-failure/missing-frame and nonmovement preservation. Entry/Unity/native live boundaries are NOT exercised."});
    Console.WriteLine($"GAIT {calls} calls / {failures} failures; native Crossbowman delay {baselineDelay}");
    alc.Unload();Environment.ExitCode=failures==0?0:2;return;
}
throw new ArgumentException("Unknown mode");

static void Write(string path,object value)=>File.WriteAllText(path,JsonSerializer.Serialize(value,new JsonSerializerOptions{WriteIndented=true})+"\n");
static string Attributes(IEnumerable<CustomAttribute> attrs)=>string.Join(";",attrs.Select(a=>a.Constructor.FullName+"|"+
    string.Join(",",a.ConstructorArguments.Select((v,i)=>a.AttributeType.FullName=="BepInEx.BepInPlugin" && i==2?"<version>":v.Type.FullName+":"+v.Value))+"|"+
    string.Join(",",a.Fields.Concat(a.Properties).Select(n=>n.Name+":"+n.Argument.Value))));
static string TypeSignature(TypeDefinition t)=>t.FullName+"|"+t.Attributes+"|"+t.BaseType+"|"+t.PackingSize+"|"+t.ClassSize+"|"+
    Attributes(t.CustomAttributes)+"|"+string.Join(";",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+f.Constant+":"+Convert.ToHexString(f.InitialValue??Array.Empty<byte>())+":"+Attributes(f.CustomAttributes)))+"|"+
    string.Join(";",t.Interfaces.Select(i=>i.InterfaceType.FullName))+"|"+string.Join(";",t.Properties.Select(p=>p.FullName+":"+p.GetMethod+":"+p.SetMethod))+"|"+
    string.Join(";",t.Events.Select(e=>e.FullName+":"+e.AddMethod+":"+e.RemoveMethod));
static string MethodSignature(MethodDefinition m)=>m.FullName+"|"+m.Attributes+"|"+m.ImplAttributes+"|"+Attributes(m.CustomAttributes)+"|"+
    string.Join(";",m.Parameters.Select(p=>p.Name+":"+p.Attributes+":"+p.Constant))+"|"+string.Join(";",m.GenericParameters.Select(p=>p.Name+":"+p.Attributes));
