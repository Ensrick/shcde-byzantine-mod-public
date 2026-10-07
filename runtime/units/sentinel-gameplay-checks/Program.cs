using ByzantineUnits;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System.Runtime.InteropServices;

unsafe class Program
{
    static int checks; static void Check(bool c,string why){checks++;if(!c)throw new Exception(why);}
    static void Main(string[] args)
    {
        NativeGuard.Binary=args[0];var raw=File.ReadAllBytes(args[0]);int pe=BitConverter.ToInt32(raw,0x3C), n=BitConverter.ToUInt16(raw,pe+6), opt=BitConverter.ToUInt16(raw,pe+20);
        var image=new byte[0x141DA0];
        for(int i=0;i<n;i++){int at=pe+24+opt+i*40;int rva=BitConverter.ToInt32(raw,at+12),size=BitConverter.ToInt32(raw,at+16),offset=BitConverter.ToInt32(raw,at+20);if(rva>=image.Length)continue;Array.Copy(raw,offset,image,rva,Math.Min(size,image.Length-rva));}
        IntPtr module=Marshal.AllocHGlobal(0xB00000),buffer=Marshal.AllocHGlobal(42*100);var units=(GameUnit*)Marshal.AllocHGlobal(4*0x490);
        new Span<byte>((void*)module,0xB00000).Clear();new Span<GameUnit>(units,4).Clear();Marshal.Copy(image,0,module,image.Length);
        var api=GameUnitManagerAPI.Instance;api.Units=units;var placement=new UnitPlacement();
        placement.Tags[1]=(101,"byzantine:sentinel");units[1]=new GameUnit{r_GlobalId=101,r_UnitChimp=eChimps.CHIMP_TYPE_ARCHER,r_AliveState=AliveState.IsAlive,r_AIState=101,r_CurrentSpeed=1,r_CurrentSpeed2=7};
        Marshal.WriteInt32(module,0x9302C4,1);Marshal.WriteIntPtr(module,0xA98820,buffer);Marshal.WriteInt32(module,0xA98828,0);
        int calls=0;bool walkSeen=false;FixtureHook.Native=()=>{calls++;walkSeen=*((byte*)(units+1)+0x408)!=0;};
        var log=new BepInEx.Logging.ManualLogSource();using var runtime=new SentinelGameplay(log,placement,module,image,true);
        void Run()=>FixtureHook.Callback.DynamicInvoke();
        foreach(int state in Enumerable.Range(0,150))
        {
            units[1].r_AIState=(ushort)state;units[1].r_CurrentSpeed=1;*((byte*)(units+1)+0x408)=0;Run();
            bool travel=SentinelGameplayRule.TravelState(state);Check(walkSeen==travel,"native gait selection");Check(units[1].r_CurrentSpeed==(travel?2:1),"exact base pace");Check(*((byte*)(units+1)+0x408)==0,"temporary walk flag restored");Check(units[1].r_CurrentSpeed2==7,"formation/terrain speed untouched");
        }
        api.CrossbowSpeed=3;units[1].r_AIState=101;Run();Check(units[1].r_CurrentSpeed==3,"uses live Crossbowman speed, not a hardcoded tier");
        GameNetworkAPI.Multiplayer=true;units[1].r_CurrentSpeed=1;Run();Check(!walkSeen&&units[1].r_CurrentSpeed==1,"multiplayer retains native");GameNetworkAPI.Multiplayer=false;
        units[1].r_GlobalId=102;Run();Check(!walkSeen&&units[1].r_CurrentSpeed==1,"reused ID never inherits movement");units[1].r_GlobalId=101;
        placement.Tags[1]=(101,"byzantine:vanguard");Run();Check(!walkSeen&&units[1].r_CurrentSpeed==1,"other exact identities retain movement");placement.Tags[1]=(101,"byzantine:sentinel");
        for(short v=0;v<3;v++)for(uint c=0;c<=6;c++)for(int f=0;f<8;f++)
        {
            units[1].r_AIState=106;units[1].r_AnimationTimer=c;units[1].r_Direction=(Dircs)f;*(short*)((byte*)(units+1)+0x37C)=v;
            FixtureHook.Native=()=>{}; // Existing trampoline invokes its captured native delegate; set body before each call.
            units[1].Image=793+f;Run();int wanted=v==1&&c<6?841+(int)c*8+f:793+f;Check(units[1].Image==wanted,"actual alternate playback and primary isolation");
        }
        units[1].r_AttackingUnitId=2;units[1].r_CurrentTilePositionX=10;units[1].r_CurrentTilePositionY=24;
        units[2]=new GameUnit{r_GlobalId=202,r_CurrentHealth=100,r_CurrentTilePositionX=12,r_CurrentTilePositionY=25};
        foreach(int cue in new[]{118,153,187,219,120})foreach(bool fatal in new[]{false,true})
        {
            units[2].r_CurrentHealth=100;Marshal.WriteInt32(module,0xA98828,0);
            var e=new UnitTakeDamageByMeleeEventArgs{Phase=EventHookPhase.Pre,AttackingUnitId=1,DamagedUnitId=2};UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(e);
            var row=new byte[42];void Put(int at,int x){row[at]=(byte)x;row[at+1]=(byte)(x>>8);}Put(0,16);Put(2,12);Put(4,25);Put(6,cue);Put(0x16,-1);Put(0x18,-1);Put(0x1A,1);
            Marshal.Copy(row,0,buffer,42);Marshal.WriteInt32(module,0xA98828,1);units[2].r_CurrentHealth=fatal?0U:50U;
            e.Phase=EventHookPhase.Post;UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(e);
            Check(Marshal.ReadInt16(buffer,6)==(fatal?SentinelGameplayRule.AxeKill(cue):cue),"actual kill observer changes only fatal weapon cues");Check(Marshal.ReadInt32(module,0xA98828)==1,"no extra sound emitted");
        }
        Check(calls==150+4+3*7*8,"original native update forwarded exactly once");Check(!log.Entries.Any(x=>x.Contains("failed")),"no observer warning");
        Console.WriteLine($"PASS: {checks} actual Sentinel runtime fixture checks; native code fingerprints, 150 state routes, live pace, native formation field preservation, flag restoration, exact/reuse/multiplayer isolation, 168 alternate/primary cases and fatal/nonfatal SFX routing. No game launched.");
        Marshal.FreeHGlobal(module);Marshal.FreeHGlobal(buffer);Marshal.FreeHGlobal((IntPtr)units);
    }
}
