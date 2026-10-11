using System.Reflection;
using System.Reflection.PortableExecutable;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using RedBird.Core.Memory;
using RedBird.Core.Memory.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

// Execute the candidate's real motion reader, exact saved identities, catalog,
// and installed SE native-array APIs. Only the singleton construction/engine
// allocation are supplied by this process. No running game or Unity calls.
unsafe class Program
{
    const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    static void Set(object host, string name, object value) => host.GetType().GetField(name,F).SetValue(host,value);
    static int Main(string[] args)
    {
        string game=args[0], candidate=Path.GetFullPath(args[1]);
        AssemblyLoadContext.Default.Resolving += (context,name) => {
            var paths=Directory.GetFiles(Path.Combine(game,"BepInEx"),name.Name+".dll",SearchOption.AllDirectories)
                .Concat(Directory.GetFiles(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"),name.Name+".dll"));
            return paths.Any()?context.LoadFromAssemblyPath(paths.First()):null;
        };
        var api=(GameUnitManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameUnitManagerAPI));
        byte* units=(byte*)NativeMemory.AllocZeroed(8,(nuint)sizeof(GameUnit));
        uint* speeds=(uint*)NativeMemory.AllocZeroed(256,4);
        try {
            Set(api,"_unitArray",new SimpleNativeArray<GameUnit>(units,8));
            using var pe=new PEReader(File.OpenRead(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll")));
            var table=pe.GetSectionData(0x3230C0).GetContent(0,256*4).ToArray();
            Marshal.Copy(table,0,(IntPtr)speeds,table.Length);
            Set(api,"_speedDefaultsArray",new ManagedNativeArray<uint>(speeds,256));
            object lazy=typeof(GameUnitManagerAPI).GetField("_lazy",F).GetValue(null);
            lazy.GetType().GetField("_factory",F).SetValue(lazy,(Func<GameUnitManagerAPI>)(()=>api));
            var assembly=AssemblyLoadContext.Default.LoadFromAssemblyPath(candidate);
            var placement=RuntimeHelpers.GetUninitializedObject(assembly.GetType("ByzantineUnits.UnitPlacement",true));
            var ids=Activator.CreateInstance(assembly.GetType("ByzantineUnits.UnitIdentities",true));
            Set(placement,"engineLock",new object()); Set(placement,"identities",ids);
            object Variant(string key) {
                object[] input={key,null,null};
                if(!(bool)assembly.GetType("ByzantineUnits.UnitCatalog",true).GetMethod("TryFind",F).Invoke(null,input)) throw new Exception("Catalog key "+key);
                return input[2];
            }
            object vanguard=Variant("byzantine:vanguard"), sentinel=Variant("byzantine:sentinel");
            int chimp=(int)vanguard.GetType().GetProperty("Chimp",F).GetValue(vanguard);
            var reader=placement.GetType().GetMethod("TryReadVanguardMotion",F) ?? throw new Exception("Missing actual reader");
            var add=ids.GetType().GetMethod("Add",F);var clear=ids.GetType().GetMethod("Clear",F);
            int checks=0; var names=new List<string>();
            void Check(bool pass,string name){checks++;if(!pass)throw new Exception("FAIL "+name);names.Add(name);}
            bool Read(int slot,int global,out int delay,out int standard) {
                object[] values={slot,global,-1,-1}; bool result=(bool)reader.Invoke(placement,values);
                delay=(int)values[2];standard=(int)values[3];return result;
            }
            var u=(GameUnit*)units;u->r_GlobalId=100;u->r_AliveState=AliveState.IsAlive;u->r_UnitChimp=(eChimps)chimp;
            add.Invoke(ids,new[]{(object)100,vanguard});
            foreach(ushort delay in new ushort[]{0,1,2,3,4,32767}) {
                u->r_CurrentSpeed=delay;u->r_CurrentSpeed2=1;
                byte[] before=new ReadOnlySpan<byte>(units,8*sizeof(GameUnit)).ToArray();
                Check(Read(1,100,out int read,out int standard)&&read==delay&&standard==2,"real SE reader delay "+delay);
                Check(before.SequenceEqual(new ReadOnlySpan<byte>(units,8*sizeof(GameUnit)).ToArray()),"read-only bytes "+delay);
            }
            u->r_CurrentSpeed=32768;Check(!Read(1,100,out _,out _),"invalid base delay refused");u->r_CurrentSpeed=2;
            Check(!Read(0,100,out _,out _)&&!Read(-1,100,out _,out _)&&!Read(1,0,out _,out _),"invalid identities refused");
            Check(!Read(1,101,out _,out _),"recycled global refused");
            u->r_AliveState=AliveState.MarkedForDeletion;Check(!Read(1,100,out _,out _),"dead/deleted refused");u->r_AliveState=AliveState.IsAlive;
            u->r_UnitChimp=(eChimps)22;Check(!Read(1,100,out _,out _),"wrong carrier refused");u->r_UnitChimp=(eChimps)chimp;
            clear.Invoke(ids,null);Check(!Read(1,100,out _,out _),"untagged ordinary Skirmisher refused");
            add.Invoke(ids,new[]{(object)100,sentinel});Check(!Read(1,100,out _,out _),"other tagged unit refused");
            clear.Invoke(ids,null);add.Invoke(ids,new[]{(object)100,vanguard});
            Check(Read(1,100,out _,out _),"restored exact identity reads");
            speeds[(int)eChimps.CHIMP_TYPE_XBOWMAN]=4;
            Check(Read(1,100,out _,out int changed)&&changed==4,"live Crossbowman default is read, not constant");
            speeds[(int)eChimps.CHIMP_TYPE_XBOWMAN]=32768;Check(!Read(1,100,out _,out _),"invalid live default refused");
            Set(api,"_unitArray",new SimpleNativeArray<GameUnit>((byte*)null,8));Check(!Read(1,100,out _,out _),"unavailable native array refused");
            clear.Invoke(ids,null);Check(!Read(1,100,out _,out _),"unload clears identity");
            File.WriteAllText(args[2],JsonSerializer.Serialize(new { passed=true,checks,scenarios=names,
                candidateSHA256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(candidate))).ToLowerInvariant(),
                seSHA256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(typeof(GameUnitManagerAPI).Assembly.Location))).ToLowerInvariant(),
                coverage="Compiled candidate TryReadVanguardMotion, exact production identities/catalog and installed SE TryGetUnitById/GetDefaultSpeed. Private memory. No native writes.",
                boundaries="SE singleton factory and UnitPlacement constructor are supplied by fixture; actual plugin Awake/LibraryLoaded, Unity SpriteRenderer and later competing hooks are not executed. Unchanged entry/refresh contracts require the separate compiled scope audit. No live acceptance."
            },new JsonSerializerOptions{WriteIndented=true})+"\n");
            Console.WriteLine("Motion reader PASS "+checks+" actual-adapter checks");return 0;
        } finally { NativeMemory.Free(units);NativeMemory.Free(speeds); }
    }
}
