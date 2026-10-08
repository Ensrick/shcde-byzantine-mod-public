// Offline probe of the ACTUAL installed MeleeHurtRoute and native audio function.
// Runs in this process's private memory; no game launch, input, sound playback or writes.
// Only the native positional SFX callee and the private random rolls are controlled.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

internal static class Program
{
    private static readonly Dictionary<string,string> Assemblies = new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    private static readonly BindingFlags Private = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void TargetHit(IntPtr manager, int id);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void PositionalSound(IntPtr manager, int x, int y, int bank);
    [DllImport("kernel32", SetLastError=true)] private static extern IntPtr VirtualAlloc(IntPtr at, UIntPtr size, uint allocation, uint protect);
    [DllImport("kernel32")] private static extern bool VirtualFree(IntPtr at, UIntPtr size, uint free);
    [DllImport("kernel32", CharSet=CharSet.Unicode)] private static extern bool SetDllDirectory(string directory);
    private static int checks, sounds;
    private static int lastBank, lastX, lastY;
    private static PositionalSound observer;
    private static void Check(bool value, string text) { if(!value) throw new Exception(text); checks++; }
    private sealed class Rolls : Random { private int roll; public override int Next(int max) { if(max!=100) throw new Exception("Unexpected RNG contract"); return roll++%100; } }
    private static string Hash(byte[] bytes) { using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant(); }

    private static int Main(string[] args)
    {
        if(args.Length!=2) { Console.Error.WriteLine("HurtChecks <game folder> <output report>"); return 2; }
        string game=Path.GetFullPath(args[0]), output=Path.GetFullPath(args[1]);
        Check(!output.StartsWith(game+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Report outside game");
        string se=Path.Combine(game,"BepInEx/plugins/000shcdese");
        foreach(string folder in new[]{se,Path.Combine(game,"BepInEx/core"),Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed")})
            foreach(string p in Directory.GetFiles(folder,"*.dll",SearchOption.AllDirectories))
                try { string name=AssemblyName.GetAssemblyName(p).Name; if(!Assemblies.ContainsKey(name)) Assemblies.Add(name,p); } catch(BadImageFormatException) { }
        AppDomain.CurrentDomain.AssemblyResolve += (_,e) => Assemblies.TryGetValue(new AssemblyName(e.Name).Name,out string p) ? Assembly.LoadFrom(p) : null;
        SetDllDirectory(se);
        try { Run(game,output); return 0; }
        catch(Exception e) { Console.Error.WriteLine(e); return 1; }
    }
    private static void Run(string game,string output)
    {
        string plugin=Path.Combine(game,"BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll");
        Assembly asm=Assembly.LoadFrom(plugin);
        Type routeType=asm.GetType("ByzantineCombatAudio.MeleeHurtRoute",true), chanceType=asm.GetType("ByzantineCombatAudio.HurtSoundChance",true);
        Assembly bep=Assembly.LoadFrom(Assemblies["BepInEx"]);
        Type paths=bep.GetType("BepInEx.Paths",true);
        MethodInfo setPaths=paths.GetMethods(Private).Single(m=>m.Name=="SetExecutablePath");
        ParameterInfo[] pars=setPaths.GetParameters();
        Check(pars[0].ParameterType==typeof(string),"Named BepInEx Paths.SetExecutablePath contract");
        var pathArgs=new object[pars.Length]; pathArgs[0]=Path.Combine(game,"Stronghold Crusader Definitive Edition.exe");
        for(int i=1;i<pars.Length;i++) pathArgs[i]=pars[i].HasDefaultValue ? pars[i].DefaultValue : null;
        setPaths.Invoke(null,pathArgs);
        Check((string)paths.GetProperty("GameRootPath",Private).GetValue(null)==game,"Actual game-root guard input");
        Type logType=bep.GetType("BepInEx.Logging.ManualLogSource",true);
        object log=Activator.CreateInstance(logType,new object[]{"Offline hurt probe"});
        MethodInfo install=routeType.GetMethod("Install",Private); Type span=install.GetParameters()[1].ParameterType;
        Check(span.FullName.StartsWith("System.ReadOnlySpan`1",StringComparison.Ordinal),"Production Install span contract");
        MethodInfo convert=span.GetMethods(BindingFlags.Public|BindingFlags.Static).Single(m=>m.Name=="op_Implicit" && m.GetParameters().Length==1 && m.GetParameters()[0].ParameterType==typeof(byte[]));
        var bridge=new DynamicMethod("InvokeActualInstalledHurtInstall",typeof(void),new[]{typeof(object),typeof(IntPtr),typeof(byte[])},routeType,true);
        ILGenerator il=bridge.GetILGenerator(); il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Castclass,routeType); il.Emit(OpCodes.Ldarg_1); il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Call,convert); il.Emit(OpCodes.Call,install); il.Emit(OpCodes.Ret);
        var attach=(Action<object,IntPtr,byte[]>)bridge.CreateDelegate(typeof(Action<object,IntPtr,byte[]>));
        ConstructorInfo ctor=routeType.GetConstructor(Private,null,new[]{logType,typeof(int)},null);
        ConstructorInfo chanceCtor=chanceType.GetConstructor(Private,null,new[]{typeof(Random)},null);
        FieldInfo chanceField=routeType.GetField("chance",Private);
        Check(ctor!=null && chanceCtor!=null && chanceField.FieldType==chanceType,"Guarded own-plugin test seams");
        byte[] raw=File.ReadAllBytes(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll"));
        int pe=BitConverter.ToInt32(raw,0x3c), count=BitConverter.ToUInt16(raw,pe+6), opt=BitConverter.ToUInt16(raw,pe+20);
        byte[] image=new byte[0x200000];
        for(int i=0;i<count;i++)
        {
            int row=pe+24+opt+i*40, va=BitConverter.ToInt32(raw,row+12), len=BitConverter.ToInt32(raw,row+16), offset=BitConverter.ToInt32(raw,row+20);
            if(va>=0 && va<image.Length) Array.Copy(raw,offset,image,va,Math.Min(len,image.Length-va));
        }
        const int site=0x196D30, length=0x24D;
        byte[] pristine=image.Skip(site).Take(length).ToArray();
        Check(Hash(pristine)==(string)routeType.GetField("SoundHash",Private).GetRawConstantValue(),"Actual installed native fingerprint");
        IntPtr module=VirtualAlloc(IntPtr.Zero,(UIntPtr)image.Length,0x3000,0x40), manager=Marshal.AllocHGlobal(0x10000);
        Check(module!=IntPtr.Zero,"Private native clone allocation");
        object current=null;
        try
        {
            Marshal.Copy(image,0,module,image.Length);
            observer=(_,x,y,bank)=>{sounds++;lastBank=bank;lastX=x;lastY=y;};
            // The actual native function's only callee queues audio. Substitute a
            // counting thunk in the clone. No Unity/game audio is executed.
            byte[] jump=new byte[12]; jump[0]=0x48;jump[1]=0xB8; Array.Copy(BitConverter.GetBytes(Marshal.GetFunctionPointerForDelegate(observer).ToInt64()),0,jump,2,8); jump[10]=0xFF;jump[11]=0xE0;
            Marshal.Copy(jump,0,IntPtr.Add(module,0x2960),jump.Length);
            TargetHit native=(TargetHit)Marshal.GetDelegateForFunctionPointer(IntPtr.Add(module,site),typeof(TargetHit));
            void Record(short type=25, short hp=100, byte silent=0, short crew=1, int voice=0)
            {
                Marshal.Copy(new byte[0x10000],0,manager,0x10000);
                int unit=0x65C+0x490;
                Marshal.WriteInt16(manager,unit+0x8A,type);Marshal.WriteInt16(manager,unit+0x2D0,hp);Marshal.WriteByte(manager,unit+0x328,silent);
                Marshal.WriteInt16(manager,unit+0x3B0,crew);Marshal.WriteInt32(manager,unit+0x380,voice);
                Marshal.WriteInt16(manager,unit+0xC0,17);Marshal.WriteInt16(manager,unit+0xC2,23);
            }
            byte[] Memory() { var b=new byte[0x10000];Marshal.Copy(manager,b,0,b.Length);return b; }
            Record();sounds=0; for(int i=0;i<100;i++) native(manager,1);
            Check(sounds==100,"RED baseline: 100% native vocal calls");
            foreach(int percent in new[]{10,0,100})
            {
                current=ctor.Invoke(new[]{log,(object)percent}); chanceField.SetValue(current,chanceCtor.Invoke(new object[]{new Rolls()}));
                attach(current,module,image); Record(); byte[] before=Memory(); sounds=0;
                for(int i=0;i<100;i++) native(manager,1);
                Check(sounds==percent,"Actual installed callback keeps exactly "+percent+"/100 controlled rolls");
                Check(Memory().SequenceEqual(before),"No unit state writes at "+percent+"%");
                foreach(short vocal in new short[]{17,21,22,24,26,27,56,63,64,74,78,82})
                { Record(vocal);sounds=0;before=Memory();for(int i=0;i<100;i++)native(manager,1);Check(sounds==percent && Memory().SequenceEqual(before),"Native male/female/carrier vocal rate and unchanged state: "+vocal); }
                foreach(short wood in new short[]{39,40,41,58,59,61,77})
                { Record(wood);sounds=0;for(int i=0;i<10;i++) native(manager,1); Check(sounds==10 && lastBank==164,"Native wood retained: "+wood); }
                foreach(var test in new[]{Tuple.Create((short)25,(short)0,(byte)0,(short)1),Tuple.Create((short)25,(short)10,(byte)0,(short)1),Tuple.Create((short)25,(short)100,(byte)1,(short)1),Tuple.Create((short)60,(short)100,(byte)0,(short)0)})
                { Record(test.Item1,test.Item2,test.Item3,test.Item4);sounds=0;before=Memory();native(manager,1);Check(sounds==0 && Memory().SequenceEqual(before),"Native zero-health/low-health/flag/uncrewed silence preserved"); }
                ((IDisposable)current).Dispose(); current=null;
                byte[] restored=new byte[length];Marshal.Copy(IntPtr.Add(module,site),restored,0,length);Check(restored.SequenceEqual(pristine),"Actual detach restores native function");
                Record(); sounds=0;native(manager,1);Check(sounds==1 && lastBank==120 && lastX==17 && lastY==23,"Native cue/coordinates after detach");
            }
            // An existing mod's patch must make the actual installer refuse.
            Marshal.WriteByte(IntPtr.Add(module,site),0x90);
            current=ctor.Invoke(new[]{log,(object)10}); bool refused=false;
            try { attach(current,module,image); } catch(InvalidOperationException ex) { refused=ex.Message.Contains("already patched"); }
            Check(refused,"Actual live-byte coexistence conflict refuses attachment");((IDisposable)current).Dispose();current=null;
            Check(Marshal.ReadByte(IntPtr.Add(module,site))==0x90,"Conflicting patch not overwritten");
            string result="PASS: "+checks+" actual installed/native hurt checks; RED100/100, GREEN10/100;0/100 and100/100 controls; wood/silent/state/coordinates/detach/conflict preserved.\n"+
                "Plugin SHA256="+Hash(File.ReadAllBytes(plugin))+"\nSE="+AssemblyName.GetAssemblyName(Assemblies["SHCDESE"]).Version+"; SHA256="+Hash(File.ReadAllBytes(Assemblies["SHCDESE"]))+"\n"+
                "Boundaries: private cloned native function; positional sound callee counts only; deterministic test RNG; no game initialization, death-function execution or audible listening.\n";
            Directory.CreateDirectory(Path.GetDirectoryName(output));File.WriteAllText(output,result);Console.WriteLine(result);
        }
        finally { if(current!=null)((IDisposable)current).Dispose();Marshal.FreeHGlobal(manager);VirtualFree(module,UIntPtr.Zero,0x8000);GC.KeepAlive(observer); }
    }
}
