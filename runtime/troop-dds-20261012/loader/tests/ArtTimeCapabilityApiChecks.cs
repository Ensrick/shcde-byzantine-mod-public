// Metadata only: no captured SE or compiled helper method is invoked.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

internal static class ArtTimeCapabilityApiChecks
{
    private static int checks;
    private static void Check(bool value,string name) { checks++;if(!value)throw new InvalidDataException(name); }
    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots)
    { foreach(var t in roots){yield return t;foreach(var n in Types(t.NestedTypes))yield return n;} }
    private static string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static void Contract(JsonElement expected,string path)
    {
        Check(Hash(path)==expected.GetProperty("sha256").GetString(),"captured dependency fullhash");
        using var module=ModuleDefinition.ReadModule(path,new ReaderParameters{InMemory=true});
        Check(module.Mvid.ToString("D")==expected.GetProperty("mvid").GetString(),"captured MVID");
        Check(module.Assembly.Name.FullName==expected.GetProperty("assembly").GetString(),"captured assembly signature");
        var types=Types(module.Types).ToArray();
        if(expected.TryGetProperty("type",out var type))
        {
            var actual=types.Single(t=>t.FullName==type.GetProperty("name").GetString());
            Check((int)actual.Attributes==type.GetProperty("attributeBits").GetInt32(),"captured type flags");
            foreach(var f in expected.GetProperty("fields").EnumerateArray())
            {
                var field=actual.Fields.Single(x=>x.FullName==f.GetProperty("name").GetString());
                Check((int)field.Attributes==f.GetProperty("attributeBits").GetInt32()&&field.MetadataToken.ToInt32()==f.GetProperty("token").GetInt32(),"captured named private field signature/flags/token");
            }
        }
        foreach(var m in expected.GetProperty("methods").EnumerateArray())
        {
            var method=types.SelectMany(t=>t.Methods).Single(x=>x.FullName==m.GetProperty("method").GetString());
            Check(method.MetadataToken.ToInt32()==m.GetProperty("token").GetInt32()&&(int)method.Attributes==m.GetProperty("attributeBits").GetInt32(),"captured method signature/flags/token");
            Check(method.RVA==m.GetProperty("rva").GetInt32()&&method.Body.CodeSize==m.GetProperty("codeSize").GetInt32(),"captured body RVA/length");
        }
    }
    public static void Main(string[] args)
    {
        bool owning=args.Length==5&&args[3]=="--owner-module";
        if(args.Length!=3&&!owning)throw new ArgumentException("Expected helper, time contract, frozen stack, optionally --owner-module owningQAmanifest.");
        if(owning)
        {
            using var inputs=JsonDocument.Parse(File.ReadAllText(args[4]));
            Check(inputs.RootElement.GetProperty("schema").GetString()=="current5_owning_source_qa_inputs/1","owning QA manifest schema");
            var timeRef=inputs.RootElement.GetProperty("timeContract");
            Check(Path.GetFullPath(args[1])==Path.GetFullPath(timeRef.GetProperty("path").GetString())&&new FileInfo(args[1]).Length==timeRef.GetProperty("bytes").GetInt64()&&Hash(args[1])==timeRef.GetProperty("sha256").GetString(),"exact current time contract raw/path pin");
            Check(inputs.RootElement.GetProperty("providers").EnumerateArray().Count(r=>r.GetProperty("candidate").GetProperty("sha256").GetString()==Hash(args[0]))==1,"exact owning candidate image pin");
        }
        using var contract=JsonDocument.Parse(File.ReadAllText(args[1]));
        var data=contract.RootElement;
        Check(data.GetProperty("schema").GetString()=="troop_dds_existing_time_contract/1"&&!data.GetProperty("subscriberCompletionVerified").GetBoolean(),"narrow explicit capability contract");
        Contract(data.GetProperty("SE"),Path.Combine(args[2],"BepInEx/plugins/000shcdese/SHCDESE.dll"));
        Contract(data.GetProperty("corelib"),Path.Combine(args[2],"Stronghold Crusader Definitive Edition_Data/Managed/mscorlib.dll"));
        using var helper=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
        var own=Types(helper.Types).Where(t=>t.Namespace=="ByzantineTroopDds"||t.FullName.StartsWith("ByzantineTroopDds.",StringComparison.Ordinal)).ToArray();
        if(owning)own=own.Where(t=>t.FullName=="ByzantineTroopDds.IArtTimeMetadata"||t.FullName=="ByzantineTroopDds.ArtTimeCapability"||t.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata"||t.FullName.StartsWith("ByzantineTroopDds.ArtTimeCapability/",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.RuntimeArtTimeMetadata/",StringComparison.Ordinal)).ToArray();
        Check(own.Length>=4,"actual production time adapter types compiled");
        Check(!own.SelectMany(t=>t.Methods).Any(m=>m.HasPInvokeInfo),"no native imports in time adapter");
        Check(!own.SelectMany(t=>t.Fields).Any(f=>f.FieldType.FullName.Contains("Unity")||f.FieldType.FullName=="System.Byte[]"),"no art/native buffer retention");
        var calls=own.SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Select(i=>i.Operand).OfType<MethodReference>().ToArray();
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&(m.Name=="get_Instance"||m.Name=="InitializeSubscribers"||m.Name=="GetFrameProvider"||m.Name=="GetElapsedMapTicks"||m.Name.StartsWith("add_",StringComparison.Ordinal))),"no creating/native/init/event fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("SHCDESE",StringComparison.Ordinal)&&m.Name==".ctor"),"no game manager/frame constructor invocation");
        Check(!calls.Any(m=>m.Name=="Invoke"&&m.DeclaringType.Namespace=="System.Reflection"||m.DeclaringType.FullName=="System.Activator"||m.DeclaringType.Namespace.StartsWith("System.Threading.Tasks",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Threading.Thread"),"no reflection invocation/worker/constructor fallback");
        Check(!calls.Any(m=>m.DeclaringType.Namespace.StartsWith("Unity",StringComparison.Ordinal)||m.DeclaringType.FullName=="System.Console"),"no Unity/Console side effects");
        var kernel=own.SelectMany(t=>t.Methods).Single(m=>m.Name=="TryBindCore");
        int created=kernel.Body.Instructions.ToList().FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_IsValueCreated");
        int value=kernel.Body.Instructions.ToList().FindIndex(i=>i.Operand is MethodReference m&&m.Name=="get_Value");
        Check(created>=0&&value>created,"compiled IsValueCreated occurs before Value");
        Check(kernel.Body.Instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.FlowControl==FlowControl.Cond_Branch)&&kernel.Body.Instructions.Skip(created+1).Take(value-created-1).Any(i=>i.OpCode.Code==Code.Leave||i.OpCode.Code==Code.Leave_S),"compiled uncreated branch exits before Value");
        var runtime=own.Single(t=>t.Name=="RuntimeArtTimeMetadata");
        var strings=runtime.Methods.Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions).Where(i=>i.OpCode.Code==Code.Ldstr).Select(i=>(string)i.Operand).ToArray();
        Check(strings.Contains("_lazy")&&strings.Contains("_initialized"),"two exact named private field contracts present");
        Check(strings.Contains(data.GetProperty("SE").GetProperty("sha256").GetString())&&strings.Contains(data.GetProperty("corelib").GetProperty("sha256").GetString()),"actual production source dependency hash pins compiled");
        foreach(var group in new[]{"SE","corelib"})foreach(var method in data.GetProperty(group).GetProperty("methods").EnumerateArray())
            Check(strings.Contains(method.GetProperty("rawILSHA256").GetString()),"all exact raw IL guards compiled");
        Console.WriteLine(JsonSerializer.Serialize(new{schema=owning?"troop_dds_owning_source_time_api_checks/1":"troop_dds_time_api_checks/1",passed=true,checks,metadataOnly=true,actualGameApiExecution=false}));
    }
}
