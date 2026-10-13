// Metadata-only checks. Neither the helper nor captured game assemblies are invoked.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class ArtEvidenceApiChecks
{
    private static int checks;
    private static void Check(bool value,string label){checks++;if(!value)throw new InvalidDataException(label);}
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots){foreach(var type in roots){yield return type;foreach(var nested in Types(type.NestedTypes))yield return nested;}}
    public static void Main(string[] args)
    {
        var resolver=new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/core"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/plugins/000shcdese"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"Stronghold Crusader Definitive Edition_Data/Managed"));
        using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver,InMemory=true});
        var references=module.AssemblyReferences.Select(r=>r.Name).ToArray();
        var allowed=new[]{"mscorlib","System","System.Core","UnityEngine.CoreModule","BepInEx","SHCDESE"};
        Check(references.All(allowed.Contains),"unapproved managed dependency; Unity facade must be compile-only");
        Check(references.Contains("BepInEx")&&references.Contains("SHCDESE"),"actual BepInEx and SE references linked");
        var art=Types(module.Types).Where(t=>t.Namespace=="ByzantineTroopDds"&&!t.Name.StartsWith("Dds",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.ArtEvidence/",StringComparison.Ordinal)).ToArray();
        Check(art.Length>5,"actual art evidence types present");
        Check(!art.SelectMany(t=>t.Methods).Any(m=>m.Name=="SetChecksSession"),"test seam cannot ship");
        foreach(var field in art.SelectMany(t=>t.Fields))
            Check(!field.FieldType.FullName.Contains("UnityEngine")&&field.FieldType.FullName!="System.Byte[]","no strong native art or atlas buffer field");
        var calls=art.SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().ToArray();
        foreach(var method in art.SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Name==".cctor"))
            Check(!method.Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)||m.DeclaringType.Namespace.StartsWith("BepInEx",StringComparison.Ordinal)),"no static native or logger bootstrap");
        Check(!calls.Any(m=>m.DeclaringType.FullName=="System.Console"),"no Console art fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&m.Name.StartsWith("add_",StringComparison.Ordinal)),"no SE event subscriptions");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("UnityEngine",StringComparison.Ordinal)),"art diagnostics do not call Unity");
        var publicCalls=calls.Where(m=>m.DeclaringType.Scope.Name=="BepInEx"||m.DeclaringType.Scope.Name=="SHCDESE").ToArray();
        foreach(var call in publicCalls)
        {
            var definition=call.Resolve();
            Check(definition!=null&&definition.IsPublic,"captured public API call resolves: "+call.FullName);
        }
        Check(publicCalls.Any(m=>m.Name=="CaptureTimeStamp")&&publicCalls.Any(m=>m.Name=="get_CapturedGameTick"),"named SE simulation tick contract linked");
        Check(publicCalls.Any(m=>m.Name=="LogInfo")&&publicCalls.Any(m=>m.Name=="LogWarning")&&publicCalls.Any(m=>m.Name=="get_Sources"),"public own log channel linked");
        Check(publicCalls.Any(m=>m.Name=="get_Info")&&publicCalls.Any(m=>m.Name=="get_Config")&&publicCalls.Any(m=>m.Name=="get_Location"),"public before-Awake owner context resolves against captured BepInEx");
        Check(!calls.Any(m=>m.Name=="GetField"||m.Name=="GetProperty"||m.Name=="GetMethod"||
            m.Name=="Invoke"&&m.DeclaringType.Namespace=="System.Reflection"),"no private reflection or dynamic method invocation binding");
        Console.WriteLine(JsonSerializer.Serialize(new{schema="troop_art_api_checks/1",passed=true,checks,references,publicApiCalls=publicCalls.Select(m=>m.FullName).Distinct().ToArray(),metadataOnly=true,nativeExecution=false}));
    }
}
