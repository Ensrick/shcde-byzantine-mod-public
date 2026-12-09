using MamelukVoiceTest;
using System;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 1) throw new ArgumentException("Pass the MamelukRiderVoices.dat bank to test.");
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
Check(VoicePolicy.NewEditorIdentity(42,74,1));
Check(VoicePolicy.NewEditorIdentity(42,74,2));
Check(!VoicePolicy.NewEditorIdentity(42,74,0) && !VoicePolicy.NewEditorIdentity(42,74,3));
Check(!VoicePolicy.NewEditorIdentity(0,74,1) && !VoicePolicy.NewEditorIdentity(42,27,1));
Check(!VoicePolicy.Speaker(false,true,42,74,1,1,1,false));
for(int mask=0;mask<256;mask++)
{
    Check(VoicePolicy.Speaker((mask&1)==0,(mask&2)!=0,(uint)((mask&4)!=0?42:0),(mask&8)!=0?74:27,(mask&16)!=0?2:0,(mask&32)!=0?1:2,1,(mask&64)==0)==((mask&127)==127));
}
var ids=new Identities();Check(!ids.Add(0));Check(ids.Add(42));Check(!ids.Add(42));Check(ids.Has(42,74));Check(!ids.Has(42,27));Check(!ids.Has(43,74));
byte[] saved=ids.Save();ids.Clear();Check(ids.Count==0);ids.Load(saved);Check(ids.Has(42,74));ids.Remove(42);Check(!ids.Has(42,74));
foreach(byte[] bad in new[]{new byte[1],new byte[8],new byte[]{49,76,77,77,1,0,0,0,0,0,0,0},new byte[]{49,76,77,77,2,0,0,0,42,0,0,0,42,0,0,0}})
{ids.Add(42);try{ids.Load(bad);throw new Exception("Accepted invalid identity");}catch(InvalidDataException){checks++;}Check(ids.Count==0);}
ids.Load(new byte[]{49,76,77,77,1,0,0,0,42,0,0,0});
Check(ids.Has(42,74) && ids.Get(42,74,out _));
int[] rolls = {1,0,0,0};
int nextRoll = 0;
var shuffled = new Identities(() => rolls[nextRoll++]);
Check(shuffled.Add(1) && shuffled.Get(1,74,out var first) && first.Lance && !first.Lamellar);
Check(!shuffled.Add(1) && nextRoll == 2);
shuffled.Load(shuffled.Save());
Check(shuffled.Get(1,74,out var same) && same.Lance && !same.Lamellar);
Check(shuffled.Add(2) && shuffled.Get(2,74,out var second) && !second.Lance && second.Lamellar && nextRoll == 2);
Check(shuffled.Add(3) && shuffled.Get(3,74,out var third) && !third.Lance && !third.Lamellar);
Check(shuffled.Add(4) && shuffled.Get(4,74,out var fourth) && fourth.Lance && fourth.Lamellar && nextRoll == 4);
byte[] corruptLoadout = shuffled.Save(); corruptLoadout[^1] = 7;
try { shuffled.Load(corruptLoadout); throw new Exception("Accepted invalid loadout."); }
catch (InvalidDataException) { Check(shuffled.Count == 0); }
Check(VoicePolicy.Active(true,true,1,51,20));Check(!VoicePolicy.Active(false,true,1,51,20));Check(!VoicePolicy.Active(true,true,1,1,1));
for (int horse = 0; horse < 8; horse++)
for (int target = 0; target < 8; target++)
{
    int expected = (horse - target + 8) % 8;
    var stopped = SpriteRoute.Resolve(945 + horse, 273 + 21 * 8 + target, false, true, false);
    var moving = SpriteRoute.Resolve(273 + horse, 273 + 21 * 8 + target, true, false, true);
    Check(stopped.Action == "saber_standing_" + expected + "_upper" && stopped.Index(32) == 21 * 8 + horse);
    Check(moving.Action == "lance_riding_" + expected + "_upper" && moving.Index(32) == 21 * 8 + horse);
    Check(stopped.LowerAction == "saber_standing_0_lower" && stopped.LowerPhase == 0);
    Check(moving.LowerAction == "lance_riding_0_lower" && moving.LowerPhase == 1);
    int releaseImage = 273 + 21 * 8 + target;
    Check(SpriteRoute.InReleaseSlot(945 + horse, releaseImage) && SpriteRoute.InReleaseSlot(273 + horse, releaseImage));
    Check(!SpriteRoute.InReleaseSlot(1201 + horse, releaseImage) && !SpriteRoute.InReleaseSlot(273 + horse, releaseImage + 8));
    var nocked = SpriteRoute.Resolve(273 + horse, releaseImage, true, false, true, releaseAge: 1);
    Check(nocked.Index(32) == 20 * 8 + horse && nocked.LowerPhase == moving.LowerPhase);
    var continuing = SpriteRoute.Resolve(273 + 7 * 8 + horse, 273 + 21 * 8 + target, false, false, true);
    Check(continuing.Index(32) == moving.Index(32) && continuing.LowerPhase == 14);
    var releasing = SpriteRoute.Resolve(273 + 7 * 8 + horse, 273 + 22 * 8 + target, false, false, true);
    Check(releasing.LowerPhase == continuing.LowerPhase && releasing.Index(32) == continuing.Index(32) + 8);
    var standingChange = SpriteRoute.Resolve(945 + 31 * 8 + horse, 273 + 21 * 8 + target, false, true, false);
    Check(standingChange.Index(32) == stopped.Index(32) && standingChange.LowerPhase == 31);
}
Check(SpriteRoute.Resolve(128, 128, true, true, false).Index(32) == 255);
Check(SpriteRoute.Resolve(128, 128, false, false, true).Action == "lance_gallop");
Check(SpriteRoute.Resolve(272, 272, false, false, true).Index(18) == 143);
Check(SpriteRoute.Resolve(752, 752, false, false, false).Index(24) == 191);
Check(SpriteRoute.Resolve(753, 753, false, false, false).Action == "saber_arrow_death");
Check(SpriteRoute.Resolve(1201, 1201, false, false, false).Action == "saber_idle");
Check(SpriteRoute.Resolve(1201, 0, false, false, false).Action == "saber_idle");
Check(SpriteRoute.Resolve(561, 0, false, false, true).Action == "lance_death");
Check(SpriteRoute.Resolve(273, 0, false, false, true).Action == null);
Check(SpriteRoute.Resolve(1201, 1201, false, false, true, true, 63).Index(32) == 248);
Check(SpriteRoute.Resolve(529, 529, false, false, false).Action == null);
byte[] bank=File.ReadAllBytes(args[0]);var pack=VoicePack.Parse(bank);Check(pack.Count==20);
foreach(byte[] bad in new[]{bank[..^1],new byte[10],new byte[bank.Length+1]})
{try{VoicePack.Parse(bad);throw new Exception("Accepted invalid bank");}catch(InvalidDataException){checks++;}}
var decoded=new System.Collections.Generic.Dictionary<string,string>();
foreach(string name in pack.Names){byte[] pcm=pack.DecodePcm(name);Check(pcm.Length==pack.Get(name).Samples*2);decoded[name]=Convert.ToHexString(SHA256.HashData(pcm)).ToLowerInvariant();}
Console.WriteLine(JsonSerializer.Serialize(new{passed=true,checks,decoded}));
