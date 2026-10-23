using MamelukVoiceTest;
using System;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

int checks=0;
void Check(bool ok){if(!ok)throw new Exception("Check "+checks+" failed");checks++;}
foreach(string suffix in VoicePolicy.Suffixes)
{
    string name="MamelukRider_"+suffix+".wav",file="Ahorse_"+suffix+".wav";
    Check(VoicePolicy.Map(file)==name);Check(VoicePolicy.Map("C:\\Speech\\"+file.ToUpperInvariant())==name);
    Check(VoicePolicy.Route(null,file,74,true)==VoicePolicy.Prefix+name);
    Check(VoicePolicy.Route("BorderRider|existing",file,74,true)=="BorderRider|existing");
    Check(VoicePolicy.Route(null,file,74,false)==null);Check(VoicePolicy.Route(null,file,27,true)==null);
    Check((VoicePolicy.Prefix+name).Length<=48);
}
foreach(string name in new[]{null,"","Ahorse_S7.wav","Ahorse_Recruit1.wav","Ahorse_S1.wav.extra","Archer_S1.wav"})Check(VoicePolicy.Map(name)==null);
for(int mask=0;mask<256;mask++)
{
    Check(VoicePolicy.Speaker((mask&1)==0,(mask&2)!=0,(uint)((mask&4)!=0?42:0),(mask&8)!=0?74:27,(mask&16)!=0?2:0,(mask&32)!=0?1:2,1,(mask&64)==0)==((mask&127)==127));
}
var ids=new Identities();Check(!ids.Add(0));Check(ids.Add(42));Check(!ids.Add(42));Check(ids.Has(42,74));Check(!ids.Has(42,27));Check(!ids.Has(43,74));
byte[] saved=ids.Save();ids.Clear();Check(ids.Count==0);ids.Load(saved);Check(ids.Has(42,74));ids.Remove(42);Check(!ids.Has(42,74));
foreach(byte[] bad in new[]{new byte[1],new byte[8],new byte[]{49,76,77,77,1,0,0,0,0,0,0,0},new byte[]{49,76,77,77,2,0,0,0,42,0,0,0,42,0,0,0}})
{ids.Add(42);try{ids.Load(bad);throw new Exception("Accepted invalid identity");}catch(InvalidDataException){checks++;}Check(ids.Count==0);}
Check(VoicePolicy.Active(true,true,1,51,20));Check(!VoicePolicy.Active(false,true,1,51,20));Check(!VoicePolicy.Active(true,true,1,1,1));
byte[] bank=File.ReadAllBytes(args[0]);var pack=VoicePack.Parse(bank);Check(pack.Count==20);
foreach(byte[] bad in new[]{bank[..^1],new byte[10],new byte[bank.Length+1]})
{try{VoicePack.Parse(bad);throw new Exception("Accepted invalid bank");}catch(InvalidDataException){checks++;}}
var decoded=new System.Collections.Generic.Dictionary<string,string>();
foreach(string name in pack.Names){byte[] pcm=pack.DecodePcm(name);Check(pcm.Length==pack.Get(name).Samples*2);decoded[name]=Convert.ToHexString(SHA256.HashData(pcm)).ToLowerInvariant();}
Console.WriteLine(JsonSerializer.Serialize(new{passed=true,checks,decoded}));
