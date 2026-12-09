using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class VariantContract
{
    private static int count;
    private static void Yes(bool good,string message){count++;if(!good)throw new Exception(message);}
    private static TypeDefinition Type(AssemblyDefinition a,string name)=>a.MainModule.GetType(name)??throw new Exception("Missing "+name);
    private static void Contract(AssemblyDefinition a)
    {
        var placement=Type(a,"ByzantineUnits.UnitPlacement");
        Yes(placement.Fields.Any(f=>f.Name=="identities"&&!f.IsStatic&&f.IsInitOnly&&f.FieldType.FullName=="ByzantineUnits.UnitIdentities"),"Exact private current-placement identity field");
        var ids=Type(a,"ByzantineUnits.UnitIdentities");
        foreach(var signature in new[]{new[]{"Add","System.Boolean","System.Int32","ByzantineUnits.UnitVariant"},new[]{"Remove","System.Boolean","System.Int32"},new[]{"Clear","System.Void"},new[]{"Load","System.Void","System.Byte[]"}})
            Yes(ids.Methods.Any(m=>m.Name==signature[0]&&m.IsPublic&&!m.IsStatic&&m.ReturnType.FullName==signature[1]&&m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(signature.Skip(2))),"Managed identity signature "+signature[0]);
        var visited=new HashSet<MethodDefinition>();var todo=new Stack<MethodDefinition>();todo.Push(ids.Methods.Single(m=>m.Name=="Load"));
        while(todo.Count>0)
        {
            var method=todo.Pop();if(!visited.Add(method)||!method.HasBody)continue;
            foreach(var instruction in method.Body.Instructions)
                if(instruction.Operand is MethodReference called&&called.DeclaringType.FullName==ids.FullName)
                {Yes(called.Name!="Add","Legacy Load must not trigger new-recruit Add, including same-type helper calls");var target=ids.Methods.SingleOrDefault(m=>m.FullName==called.FullName);if(target!=null)todo.Push(target);}
        }
    }
    // Inspect the actual compiled entrypoint without loading it or invoking Unity.
    // These deliberately narrow IL contracts guard our qualified Release wiring;
    // the separate DDS fixture owns root-selection, page IO and cleanup behavior.
    private const string Cat="ByzantineCataphractTest.";
    private static void DdsYes(bool good,string message)=>Yes(good,"DDS wiring: "+message);
    private static TypeDefinition DdsType(AssemblyDefinition a,string name)
    {var t=a.MainModule.GetType(name);DdsYes(t!=null,"compiled type "+name);return t;}
    private static MethodDefinition DdsMethod(TypeDefinition t,string name)
    {var m=t.Methods.Where(v=>v.Name==name).ToArray();DdsYes(m.Length==1,"unique "+t.FullName+"::"+name);DdsYes(m[0].HasBody,"body "+name);return m[0];}
    private static Instruction[] Code(MethodDefinition m)=>m.Body.Instructions.Where(i=>i.OpCode!=OpCodes.Nop).ToArray();
    private static bool Called(Instruction i,string type,string name)=>
        (i.OpCode==OpCodes.Call||i.OpCode==OpCodes.Callvirt||i.OpCode==OpCodes.Newobj)&&i.Operand is MethodReference m&&m.DeclaringType.FullName==type&&m.Name==name;
    private static int CallIndex(Instruction[] code,string type,string name)
    {var hits=Enumerable.Range(0,code.Length).Where(i=>Called(code[i],type,name)).ToArray();DdsYes(hits.Length==1,"unique call "+type+"::"+name);return hits[0];}
    private static bool Field(Instruction i,OpCode op,string type,string name)=>i.OpCode==op&&i.Operand is FieldReference f&&f.DeclaringType.FullName==type&&f.Name==name;
    private static int Local(Instruction i,bool store)
    {
        var op=i.OpCode.Code;
        if(store){if(op>=Mono.Cecil.Cil.Code.Stloc_0&&op<=Mono.Cecil.Cil.Code.Stloc_3)return op-Mono.Cecil.Cil.Code.Stloc_0;
            if(op==Mono.Cecil.Cil.Code.Stloc||op==Mono.Cecil.Cil.Code.Stloc_S)return ((VariableDefinition)i.Operand).Index;}
        else{if(op>=Mono.Cecil.Cil.Code.Ldloc_0&&op<=Mono.Cecil.Cil.Code.Ldloc_3)return op-Mono.Cecil.Cil.Code.Ldloc_0;
            if(op==Mono.Cecil.Cil.Code.Ldloc||op==Mono.Cecil.Cil.Code.Ldloc_S)return ((VariableDefinition)i.Operand).Index;}
        return -1;
    }
    private static bool Arg(Instruction i,int index)=>index==0&&i.OpCode==OpCodes.Ldarg_0||index==1&&i.OpCode==OpCodes.Ldarg_1||index==2&&i.OpCode==OpCodes.Ldarg_2||
        index==3&&i.OpCode==OpCodes.Ldarg_3||(i.OpCode==OpCodes.Ldarg||i.OpCode==OpCodes.Ldarg_S)&&((ParameterDefinition)i.Operand).Index==index;
    private static bool BranchTo(Instruction i,Instruction target)
    {var t=i.Operand as Instruction;while(t!=null&&t.OpCode==OpCodes.Nop)t=t.Next;return t==target;}
    private static void DdsContract(AssemblyDefinition a)
    {
        foreach(string name in new[]{Cat+"CatDdsBank",Cat+"CatDdsBank/IPageIo","ByzantineTroopDds.DdsHeader","ByzantineTroopDds.DdsTexture","ByzantineTroopDds.ArtEvidence","ByzantineTroopDds.ArtTimeCapability","ByzantineStartupHash.FastHash"})DdsType(a,name);
        var selection=DdsType(a,Cat+"ArtBank/RootSelection");
        foreach(var field in new[]{new[]{"Root","System.String"},new[]{"IsDds","System.Boolean"}})
            DdsYes(selection.Fields.Count(f=>f.Name==field[0]&&f.FieldType.FullName==field[1]&&f.IsInitOnly&&!f.IsStatic)==1,"immutable selected "+field[0]);
        var runtime=DdsType(a,Cat+"Runtime");
        DdsYes(runtime.Fields.Count(f=>f.Name=="selectedArt"&&f.IsStatic&&f.FieldType.FullName==selection.FullName)==1,"typed retained selectedArt");
        var awake=Code(DdsMethod(DdsType(a,Cat+"Plugin"),"Awake"));
        int resolve=CallIndex(awake,Cat+"ArtBank","ResolveRoot"),begin=CallIndex(awake,Cat+"Runtime","Begin"),bootstrap=CallIndex(awake,"ByzantineTroopDds.ArtEvidence","BootstrapOwner");
        DdsYes(resolve>0&&resolve+1<awake.Length&&begin>=2&&Local(awake[resolve-1],false)>=0&&Local(awake[resolve+1],true)>=0,"root selection stored in local");
        int folder=Local(awake[resolve-1],false),selected=Local(awake[resolve+1],true);
        var beginCall=(MethodReference)awake[begin].Operand;
        DdsYes(beginCall.Parameters.Count==3&&beginCall.Parameters[2].ParameterType.FullName==selection.FullName&&Local(awake[begin-1],false)==selected&&Local(awake[begin-2],false)==folder,"same resolved local and folder passed to Begin");
        DdsYes(bootstrap>=2&&resolve<bootstrap&&bootstrap<begin&&Arg(awake[bootstrap-2],0)&&awake[bootstrap-1].OpCode==OpCodes.Ldc_I4_0,"BootstrapOwner(this,false) before Begin");
        int selectedGuards=0,markerGuards=0;
        for(int i=2;i<bootstrap;i++)if((awake[i].OpCode==OpCodes.Brfalse||awake[i].OpCode==OpCodes.Brfalse_S)&&awake[i].Operand is Instruction target&&target.Offset>awake[bootstrap].Offset)
        {
            if(Field(awake[i-1],OpCodes.Ldfld,selection.FullName,"IsDds")&&Local(awake[i-2],false)==selected)selectedGuards++;
            if(Called(awake[i-1],"System.IO.File","Exists"))markerGuards++;
        }
        DdsYes(selectedGuards==1&&markerGuards==1,"bootstrap guarded by selected DDS and marker existence");

        var beginMethod=DdsMethod(runtime,"Begin");var b=Code(beginMethod);
        DdsYes(beginMethod.IsStatic&&beginMethod.Parameters.Count==3&&beginMethod.Parameters[2].ParameterType.FullName==selection.FullName,"Begin accepts selected format");
        int store=Array.FindIndex(b,i=>Field(i,OpCodes.Stsfld,runtime.FullName,"selectedArt"));
        DdsYes(store>=9&&b.Count(i=>Field(i,OpCodes.Stsfld,runtime.FullName,"selectedArt"))==1,"single selectedArt assignment");
        // C# null-coalescing: selectedRoot ?? new RootSelection(Combine(folder,"art"),false).
        DdsYes(Arg(b[store-9],2)&&b[store-8].OpCode==OpCodes.Dup&&(b[store-7].OpCode==OpCodes.Brtrue||b[store-7].OpCode==OpCodes.Brtrue_S)&&BranchTo(b[store-7],b[store])&&
            b[store-6].OpCode==OpCodes.Pop&&Arg(b[store-5],1)&&b[store-4].OpCode==OpCodes.Ldstr&&(string)b[store-4].Operand=="art"&&Called(b[store-3],"System.IO.Path","Combine")&&
            b[store-2].OpCode==OpCodes.Ldc_I4_0,"selectedRoot coalescing input");
        // The constructor immediately precedes the store; keep its exact typed signature.
        DdsYes(Called(b[store-1],selection.FullName,".ctor"),"fallback RootSelection constructor");
        var fallback=(MethodReference)b[store-1].Operand;
        DdsYes(fallback.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"System.String","System.Boolean"}),"fallback constructor signature");
        DdsYes(store+3<b.Length&&Field(b[store+1],OpCodes.Ldsfld,runtime.FullName,"selectedArt")&&Field(b[store+2],OpCodes.Ldfld,selection.FullName,"Root")&&Field(b[store+3],OpCodes.Stsfld,runtime.FullName,"root")&&
            b.Count(i=>Field(i,OpCodes.Stsfld,runtime.FullName,"root"))==1,"retained selected root used once");
        int units=CallIndex(b,Cat+"UnitsBridge",".ctor");
        DdsYes(units>=5&&Arg(b[units-5],1)&&b[units-4].OpCode==OpCodes.Ldstr&&
            (string)b[units-4].Operand=="variant-units.sha256"&&Called(b[units-3],"System.IO.Path","Combine")&&
            Called(b[units-2],"System.IO.File","ReadAllText")&&Called(b[units-1],"System.String","Trim"),
            "current Units binding is read from the package before creating the full-variant bridge");

        var tick=Code(DdsMethod(runtime,"Tick"));int open=CallIndex(tick,Cat+"ArtBank",".ctor");var ctor=(MethodReference)tick[open].Operand;
        DdsYes(ctor.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"System.String",Cat+"CatDdsBank/IPageIo","System.Nullable`1<System.Boolean>"}),"exact format-pinned ArtBank constructor");
        DdsYes(open>=5&&open+1<tick.Length&&Field(tick[open-5],OpCodes.Ldsfld,runtime.FullName,"root")&&tick[open-4].OpCode==OpCodes.Ldnull&&
            Field(tick[open-3],OpCodes.Ldsfld,runtime.FullName,"selectedArt")&&Field(tick[open-2],OpCodes.Ldfld,selection.FullName,"IsDds")&&
            Called(tick[open-1],"System.Nullable`1<System.Boolean>",".ctor")&&Field(tick[open+1],OpCodes.Stsfld,runtime.FullName,"bank"),"selected root and IsDds feed actual bank construction");
        CallIndex(Code(DdsMethod(runtime,"Counters")),Cat+"ArtBank","DdsCounters");
    }
    private static void DdsNegatives(string path)
    {
        foreach(string mutation in new[]{"helper","resolve","selected-local","bootstrap","begin-root","units-binding","format","constructor","counters"})using(var a=AssemblyDefinition.ReadAssembly(path))
        {
            var runtime=DdsType(a,Cat+"Runtime");
            if(mutation=="helper")a.MainModule.Types.Remove(DdsType(a,"ByzantineTroopDds.DdsHeader"));
            else if(mutation=="begin-root")
            {var code=Code(DdsMethod(runtime,"Begin"));int store=Array.FindIndex(code,i=>Field(i,OpCodes.Stsfld,runtime.FullName,"selectedArt"));code[store-9].OpCode=OpCodes.Ldnull;code[store-9].Operand=null;}
            else if(mutation=="units-binding")
            {var code=Code(DdsMethod(runtime,"Begin"));int units=CallIndex(code,Cat+"UnitsBridge",".ctor");code[units-4].Operand="units.sha256";}
            else if(mutation=="format"||mutation=="constructor")
            {
                var code=Code(DdsMethod(runtime,"Tick"));int open=CallIndex(code,Cat+"ArtBank",".ctor");
                if(mutation=="format"){code[open-3].OpCode=OpCodes.Nop;code[open-3].Operand=null;code[open-2].OpCode=OpCodes.Ldc_I4_0;code[open-2].Operand=null;}
                else code[open].Operand=DdsType(a,Cat+"ArtBank").Methods.Single(m=>m.IsConstructor&&m.Parameters.Count==1);
            }
            else
            {
                var code=Code(DdsMethod(mutation=="counters"?runtime:DdsType(a,Cat+"Plugin"),mutation=="counters"?"Counters":"Awake"));
                if(mutation=="selected-local"){int i=CallIndex(code,runtime.FullName,"Begin");code[i-1].OpCode=OpCodes.Ldnull;code[i-1].Operand=null;}
                else if(mutation=="bootstrap"){int i=CallIndex(code,"ByzantineTroopDds.ArtEvidence","BootstrapOwner");code[i-1].OpCode=OpCodes.Ldc_I4_1;}
                else{int i=CallIndex(code,Cat+"ArtBank",mutation=="counters"?"DdsCounters":"ResolveRoot");code[i].OpCode=OpCodes.Nop;code[i].Operand=null;}
            }
            bool refused=false;try{DdsContract(a);}catch(Exception e)when(e.Message.StartsWith("DDS wiring: ",StringComparison.Ordinal)){refused=true;}
            Yes(refused,"Actual compiled DDS wiring mutation refused "+mutation);
        }
    }
    private static void Main(string[] args)
    {
        string game=args.Length>0?args[0]:@"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string units=Path.Combine(game,"BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll");
        typeof(Program).GetMethod("Main",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{new[]{units}});
        using(var a=AssemblyDefinition.ReadAssembly(units))Contract(a);
        foreach(string mutation in new[]{"field","signature","load"})using(var a=AssemblyDefinition.ReadAssembly(units))
        {
            var ids=Type(a,"ByzantineUnits.UnitIdentities");
            if(mutation=="field")Type(a,"ByzantineUnits.UnitPlacement").Fields.Single(f=>f.Name=="identities").Name+="_changed";
            else if(mutation=="signature")ids.Methods.Single(m=>m.Name=="Remove").ReturnType=a.MainModule.TypeSystem.Void;
            else ids.Methods.Single(m=>m.Name=="Load").Body.Instructions.Insert(0,Instruction.Create(OpCodes.Call,ids.Methods.Single(m=>m.Name=="Add")));
            bool refused=false;try{Contract(a);}catch{refused=true;}Yes(refused,"Actual metadata mutation refused "+mutation);
        }
        using(var a=AssemblyDefinition.ReadAssembly(Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll")))
        {var api=Type(a,"SHCDESE.API.GameUnitManagerAPI");Yes(api.Methods.Any(m=>m.Name=="GetByGlobalId"&&m.IsPublic&&m.ReturnType.FullName=="System.Int32"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="System.Int32"),"Installed named global-ID API");}
        if(args.Length>1){using(var a=AssemblyDefinition.ReadAssembly(args[1]))DdsContract(a);DdsNegatives(args[1]);}
        Console.WriteLine("PASS "+count+" additional actual-metadata appearance-enrollment"+(args.Length>1?" and DDS entrypoint":"")+" contracts/negatives. Managed-hook activation, callback order, Unity rendering and persistence require native tests.");
    }
}
