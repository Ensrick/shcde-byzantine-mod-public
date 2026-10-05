using System;
using System.Threading.Tasks;
using ByzantineUnits;
using HospitallerTest;

static class VoiceBridgeTests
{
    static int assertions, oldLoads, ownLoads;
    static void Check(bool result,string why) { assertions++; if(!result) throw new Exception(why); }
    static void Main()
    {
        Check(ByzantineVoiceApi.RegisterFamily("Sword_","offline-original",
            (id,file)=>id==2?"Varangian_s1.wav":null,name=>{oldLoads++;return null;}),"original family registered");
        Func<int,string,string> resolve=ByzantineVoiceApi.Resolve;
        Func<string,bool> handles=ByzantineVoiceApi.Handles;
        Func<string,UnityEngine.AudioClip> load=ByzantineVoiceApi.LoadClip;
        Check(resolve(1,"Sword_s1.wav")==null,"before bridge native stock line");
        using(var bridge=new VoiceBridge(typeof(ByzantineVoiceApi),
            (id,file)=>id==1 && VoicePolicy.TryMap(file,out string name)?VoicePolicy.TokenPrefix+name:null,
            token=>{ownLoads++;return null;}))
        {
            Check(handles("fx\\speech\\sword_s1.wav"),"existing reflected delegate reaches bridge");
            Check(resolve(1,"Sword_s1.wav")=="HospTest|Knight_s1.wav","exact Hospitaller route");
            Check(resolve(2,"Sword_s1.wav")=="Sword_|Varangian_s1.wav","original Varangian route wins");
            Check(resolve(3,"Sword_s1.wav")==null && resolve(0,"Sword_s1.wav")==null,"ordinary carrier/invalid speaker native");
            Check(resolve(1,"Knight_m1.wav")==null && !handles("Knight_m1.wav"),"mounted native family untouched");
            load("Sword_|Varangian_s1.wav"); load("HospTest|Knight_s1.wav");
            Check(oldLoads==1 && ownLoads==1,"distinct loader ownership");
            Parallel.For(0,1000,i=>
            {
                if(resolve(1,"Sword_m1.wav")!="HospTest|Knight_Foot_m1.wav" || resolve(2,"Sword_s1.wav")!="Sword_|Varangian_s1.wav")
                    throw new Exception("Concurrent resolver result differs");
            });
            Check(true,"1000 concurrent exact/original resolution pairs");
        }
        Check(resolve(1,"Sword_s1.wav")==null && resolve(2,"Sword_s1.wav")=="Sword_|Varangian_s1.wav","dispose restores original delegates");
        load("HospTest|Knight_s1.wav"); load("Sword_|Varangian_s1.wav");
        Check(ownLoads==1 && oldLoads==2,"dispose restores original loader");
        Console.WriteLine($"PASS {assertions} managed detour integration checks on the installed ByzantineVoiceApi; no Unity/game launch or audio playback.");
    }
}
