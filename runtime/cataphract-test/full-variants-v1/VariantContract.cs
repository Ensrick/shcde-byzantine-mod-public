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
        Console.WriteLine("PASS "+count+" additional actual-metadata appearance-enrollment contracts/negatives. Managed-hook activation, callback order, Unity rendering and persistence require native tests.");
    }
}
