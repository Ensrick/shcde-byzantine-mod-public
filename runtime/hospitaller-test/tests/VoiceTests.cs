using System;
using System.IO;
using HospitallerTest;

static class VoiceTests
{
    internal static void Run(Action<bool,string> check,string manifest)
    {
        check(VoicePolicy.Required.Length==17,"seventeen foot/shared recordings");
        foreach(string name in VoicePolicy.Required)
        {
            check(!name.Contains("Mounted"),"mounted excluded");
            check(VoicePolicy.FromToken(VoicePolicy.TokenPrefix+name)==name,"speech token round trip");
            check(("byzvoice:"+VoicePolicy.TokenPrefix+name).Length<64,"native filename buffer bound");
        }
        for(int i=1;i<=6;i++)
            check(VoicePolicy.TryMap("fx\\speech\\sword_s"+i+".wav",out string name) && name=="Knight_s"+i+".wav","selection slots");
        for(int i=1;i<=5;i++)
            check(VoicePolicy.TryMap("FX/Speech/SWORD_M"+i+".WAV",out string name) && name=="Knight_Foot_m"+i+".wav","foot movement slots");
        for(int i=1;i<=4;i++)
            check(VoicePolicy.TryMap("sword_atkw"+i+".wav",out string name) && name=="Knight_Foot_ATKW"+Math.Max(2,i)+".wav","foot attack slots including missing-take fallback");
        for(int i=1;i<=3;i++)
            check(VoicePolicy.TryMap("Sword_Moat"+i+".wav",out string name) && name=="Knight_Moat1.wav","dig refusal slots");
        check(VoicePolicy.TryMap("Sword_Disband1.wav",out string disband) && disband=="Knight_Disband1.wav","dismissal slot");
        foreach(string bad in new[]{null,"","Knight_m1.wav","Sword_ATKS1.wav","Sword_s7.wav","xSword_s1.wav","Knight_Mounted_ATKW1.wav","Sword_s1.wav.exe"})
            check(!VoicePolicy.TryMap(bad,out _),"unrelated native lines unchanged");
        foreach(string bad in new[]{null,"","Sword_|Knight_s1.wav","HospTest|../Knight_s1.wav","HospTest|Knight_Mounted_m1.wav","HospTest|Knight_s1.wav/trailing"})
            check(VoicePolicy.FromToken(bad)==null,"foreign/malformed clip tokens rejected");
        for(int mask=0;mask<128;mask++)
            check(VoicePolicy.IsSpeaker((mask&1)==0,(mask&2)!=0,(mask&4)!=0?42u:0u,(mask&8)!=0?27:26,
                (mask&16)!=0?2:1,(mask&32)!=0?1:2,(mask&64)!=0?1:0)==(mask==127),"local alive exact carrier/tag speech eligibility");
        byte[] Wave()
        {
            using(var stream=new MemoryStream()) using(var w=new BinaryWriter(stream))
            {
                w.Write(System.Text.Encoding.ASCII.GetBytes("RIFF")); w.Write(40); w.Write(System.Text.Encoding.ASCII.GetBytes("WAVEfmt "));
                w.Write(16); w.Write((ushort)1); w.Write((ushort)1); w.Write(44100); w.Write(88200); w.Write((ushort)2); w.Write((ushort)16);
                w.Write(System.Text.Encoding.ASCII.GetBytes("data")); w.Write(4); w.Write(short.MinValue); w.Write(short.MaxValue);
                return stream.ToArray();
            }
        }
        byte[] valid=Wave();
        var recording=VoicePack.ParseWave(valid); float[] samples=recording.Decode();
        check(recording.Rate==44100 && recording.Samples==2 && samples[0]==-1 && samples[1]==32767f/32768,"PCM decoded without gain changes");
        for(int cut=0;cut<valid.Length;cut++)
        {
            var truncated=new byte[cut]; Array.Copy(valid,truncated,cut);
            bool rejects=false; try { VoicePack.ParseWave(truncated); } catch(InvalidDataException) { rejects=true; }
            check(rejects,"every truncated WAV rejected");
        }
        foreach(int offset in new[]{0,4,8,20,22,24,28,32,34,40})
        {
            var corrupt=(byte[])valid.Clone(); corrupt[offset]^=3;
            bool rejects=false; try { VoicePack.ParseWave(corrupt); } catch(InvalidDataException) { rejects=true; }
            check(rejects,"bad WAV metadata rejected");
        }
        if(manifest==null) return;
        VoicePack pack=VoicePack.Load(manifest);
        check(pack.Count==17,"real packaged/installed foot voice set validated");
        foreach(string name in VoicePolicy.Required)
        {
            recording=pack.Get(name); samples=recording.Decode(); float peak=0;
            foreach(float sample in samples) peak=Math.Max(peak,Math.Abs(sample));
            check(recording.Rate==44100 && recording.Samples>1000 && samples.Length==recording.Samples && peak>.01 && peak<=1,"real non-silent PCM and sample bounds");
        }
    }
}
