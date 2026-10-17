// Metadata-only checks. Neither the helper nor captured game assemblies are invoked.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class ArtEvidenceApiChecks
{
    private static int checks;
    private static void Check(bool value,string label){checks++;if(!value)throw new InvalidDataException(label);}
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots){foreach(var type in roots){yield return type;foreach(var nested in Types(type.NestedTypes))yield return nested;}}
    public static void Main(string[] args)
    {
        bool owning=args.Length==5&&args[3]=="--owner-module";
        if(args.Length!=3&&!owning)throw new ArgumentException("Expected helper, frozen stack, time contract, optionally --owner-module owningQAmanifest.");
        JsonElement ownerRow=default;
        if(owning)
        {
            using var inputs=JsonDocument.Parse(File.ReadAllText(args[4]));
            Check(inputs.RootElement.GetProperty("schema").GetString()=="current5_owning_source_qa_inputs/1","owning QA manifest schema");
            string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(args[0]))).ToLowerInvariant();
            var timeRef=inputs.RootElement.GetProperty("timeContract");
            Check(Path.GetFullPath(args[2])==Path.GetFullPath(timeRef.GetProperty("path").GetString()),"exact current time contract path");
            byte[] contractBytes=File.ReadAllBytes(args[2]);
            Check(contractBytes.LongLength==timeRef.GetProperty("bytes").GetInt64()&&Convert.ToHexString(SHA256.HashData(contractBytes)).ToLowerInvariant()==timeRef.GetProperty("sha256").GetString(),"exact current time contract raw pin");
            ownerRow=inputs.RootElement.GetProperty("providers").EnumerateArray().Single(r=>r.GetProperty("candidate").GetProperty("sha256").GetString()==hash).Clone();
        }
        var resolver=new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/core"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"BepInEx/plugins/000shcdese"));
        resolver.AddSearchDirectory(Path.Combine(args[1],"Stronghold Crusader Definitive Edition_Data/Managed"));
        using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver,InMemory=true});
        var references=module.AssemblyReferences.Select(r=>r.Name).ToArray();
        var allowed=new[]{"mscorlib","System","System.Core","UnityEngine.CoreModule","BepInEx","SHCDESE"};
        if(owning)
        {
            allowed=ownerRow.GetProperty("assemblyReferences").EnumerateArray().Select(v=>v.GetString()).ToArray();
            Check(allowed.Length==allowed.Distinct().Count()&&references.OrderBy(v=>v).SequenceEqual(allowed.OrderBy(v=>v)),"exact frozen owning assembly reference set");
        }
        Check(references.All(allowed.Contains),"unapproved managed dependency; Unity facade must be compile-only");
        Check(references.Contains("BepInEx")&&references.Contains("SHCDESE"),"actual BepInEx and SE references linked");
        string[] timeNames={"ByzantineTroopDds.IArtTimeMetadata","ByzantineTroopDds.ArtTimeCapability","ByzantineTroopDds.ArtTimeCapability/<>c__DisplayClass4_0","ByzantineTroopDds.RuntimeArtTimeMetadata"};
        var all=Types(module.Types).ToArray();
        if(owning)timeNames=all.Where(t=>t.FullName=="ByzantineTroopDds.IArtTimeMetadata"||t.FullName=="ByzantineTroopDds.ArtTimeCapability"||t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata"||t.FullName.StartsWith("ByzantineTroopDds.ArtTimeCapability/",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.RuntimeArtTimeMetadata/",StringComparison.Ordinal)).Select(t=>t.FullName).ToArray();
        Check(timeNames.Length==4&&timeNames.All(name=>all.Count(t=>t.FullName==name)==1),"exact four reviewed production time types linked");
        var art=all.Where(t=>t.Namespace=="ByzantineTroopDds"&&!t.Name.StartsWith("Dds",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.ArtEvidence/",StringComparison.Ordinal)||timeNames.Contains(t.FullName)).ToArray();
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
        foreach(var type in art.Where(t=>t.FullName!="ByzantineTroopDds.RuntimeArtTimeMetadata"))
            Check(!type.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.Name=="GetField"||m.Name=="GetProperty"||m.Name=="GetMethod"),"private metadata reflection limited to reviewed time adapter: "+type.FullName);
        Check(!calls.Any(m=>m.Name=="Invoke"&&m.DeclaringType.Namespace=="System.Reflection"||m.DeclaringType.FullName=="System.Activator"||m.DeclaringType.Namespace.StartsWith("System.Threading.Tasks",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Threading.Thread"||m.DeclaringType.FullName=="System.Threading.Timer"),"no reflection invocation/worker/timer/fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&new[]{"get_Instance","IsLibraryLoaded","InitializeSubscribers","GetFrameProvider","GetElapsedMapTicks"}.Contains(m.Name)),"no creating or loaded-as-readiness SE calls");
        var evidence=all.Single(t=>t.FullName=="ByzantineTroopDds.ArtEvidence");
        var bind=evidence.Methods.Single(m=>m.Name=="BindTick");
        Check(bind.Body.Instructions.Any(i=>i.Operand is MethodReference m&&m.FullName.StartsWith("System.Boolean ByzantineTroopDds.ArtTimeCapability::TryBind(",StringComparison.Ordinal)),"actual consumer uses reviewed noncreating adapter");
        var begin=evidence.Methods.Single(m=>m.Name=="Begin");
        Check(!begin.Body.Instructions.Any(i=>i.Operand is MethodReference m&&(m.Name=="BindTick"||m.Name=="ObserveOriginalArtContext")),"generic Begin never grants time context");
        var contextCallers=all.SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.Operand is MethodReference mr&&mr.DeclaringType.FullName==evidence.FullName&&mr.Name=="ObserveOriginalArtContext")).Select(m=>m.FullName).ToArray();
        Check(contextCallers.Length==(owning?3:2)&&contextCallers.All(s=>s.StartsWith("UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Load(",StringComparison.Ordinal)||s.StartsWith("UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Upload(",StringComparison.Ordinal)||owning&&s.StartsWith("ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::BeginOriginalContext(",StringComparison.Ordinal)),"only exact DDS factories and source-owner guard observe original context");
        var runtime=all.Single(t=>t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata");
        var strings=runtime.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Where(i=>i.OpCode.Code==Code.Ldstr).Select(i=>(string)i.Operand).ToArray();
        using var contract=JsonDocument.Parse(File.ReadAllText(args[2]));
        foreach(string group in new[]{"SE","corelib"})
        {
            Check(strings.Contains(contract.RootElement.GetProperty(group).GetProperty("sha256").GetString()),"production time image pin present: "+group);
            foreach(var body in contract.RootElement.GetProperty(group).GetProperty("methods").EnumerateArray())
                Check(strings.Contains(body.GetProperty("rawILSHA256").GetString()),"production named time raw body guard linked");
        }
        Check(strings.Contains("_lazy")&&strings.Contains("_initialized"),"two reviewed private field names only");
        var kernel=all.Single(t=>t.FullName=="ByzantineTroopDds.ArtTimeCapability").Methods.Single(m=>m.Name=="TryBindCore");
        var instructions=kernel.Body.Instructions.ToList();int created=instructions.FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_IsValueCreated"),value=instructions.FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_Value");
        Check(created>=0&&value>created&&instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.FlowControl==FlowControl.Cond_Branch),"reviewed noncreating Lazy predicate precedes Value");
        Console.WriteLine(JsonSerializer.Serialize(new{schema=owning?"troop_owning_source_art_api_checks/1":"troop_art_api_checks/1",passed=true,checks,references,publicApiCalls=publicCalls.Select(m=>m.FullName).Distinct().ToArray(),metadataOnly=true,nativeExecution=false}));
    }
}
