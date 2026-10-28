using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;

namespace ByzantineCataphractVariants
{
    // The offline sealed catalog pins each index and complete chunk. Runtime
    // reads verify individual packet hashes against the authenticated index,
    // rather than scanning tens of GB synchronously during game startup.
    internal sealed class NativeAssets : IDisposable
    {
        internal sealed class ActionInfo
        {
            internal string Name; internal int Phases,Width,Height,PivotX,GroundY;
        }
        private sealed class Bank
        {
            internal string File,Hash,IndexHash; internal long Length;
            internal int Count; internal byte[] Index; internal long Used;
        }
        private sealed class Cached
        {
            internal NativeLayer Layer; internal long Used;
        }
        private readonly string root;
        private readonly Dictionary<string,ActionInfo> actions=new Dictionary<string,ActionInfo>();
        private readonly Dictionary<string,Bank> banks=new Dictionary<string,Bank>();
        private readonly Dictionary<string,Cached> cached=new Dictionary<string,Cached>();
        private long counter,bytes;
        private const long MaxDecoded=192L*1024*1024;
        private static int I(string s)=>int.Parse(s,CultureInfo.InvariantCulture);
        private static long L(string s)=>long.Parse(s,CultureInfo.InvariantCulture);
        internal static string Hash(byte[] data){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
        private static void Digest(string value){if(value.Length!=64||value.Any(c=>!((c>='0'&&c<='9')||(c>='a'&&c<='f'))))throw new InvalidDataException("Malformed native asset digest.");}
        private static bool Name(string s)=>s.Length>0&&s.Length<100&&s.All(c=>c=='_'||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9'));
        internal NativeAssets(string directory)
        {
            root=Path.GetFullPath(directory);
            byte[] manifest=File.ReadAllBytes(Path.Combine(root,"catalog.tsv"));
            string expected=File.ReadAllText(Path.Combine(root,"catalog.sha256")).Trim();Digest(expected);
            if(Hash(manifest)!=expected)throw new InvalidDataException("Native catalog changed after sealing.");
            string[] lines=System.Text.Encoding.UTF8.GetString(manifest).Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries);
            if(lines.Length<2||lines[0].TrimEnd('\r')!="CATV1")throw new InvalidDataException("Unknown native part catalog.");
            foreach(string line in lines.Skip(1))
            {
                string[] p=line.TrimEnd('\r').Split('\t');
                if(p[0]=="A")
                {
                    if(p.Length!=8||!Name(p[1])||actions.ContainsKey(p[1]))throw new InvalidDataException("Invalid native action row.");
                    var a=new ActionInfo{Name=p[1],Phases=I(p[2]),Width=I(p[4]),Height=I(p[5]),PivotX=I(p[6]),GroundY=I(p[7])};
                    int phases=a.Name.Contains("walk")||a.Name.Contains("canter")?128:a.Name.Contains("rest")?72:a.Name.Contains("death")?97:a.Name.Contains("cheer")?90:a.Name=="mace_melee"?36:50;
                    double seconds=(a.Name.Contains("death")?phases-1:phases)/(a.Name.Contains("walk")||a.Name.Contains("canter")?40.0:20.0);
                    if(a.Phases!=phases||Math.Abs(double.Parse(p[3],CultureInfo.InvariantCulture)-seconds)>1e-5||a.Width<32||a.Height<32||a.Width>2048||a.Height>2048||a.PivotX<=0||a.PivotX>=a.Width||a.GroundY<=0||a.GroundY>=a.Height)throw new InvalidDataException("Native sampling/pivot changed.");
                    actions.Add(a.Name,a);
                }
                else if(p[0]=="B")
                {
                    if(p.Length!=7||!actions.TryGetValue(p[1],out var a)||!Name(p[2]))throw new InvalidDataException("Invalid native bank row.");
                    string key=p[1]+"/"+p[2];if(banks.ContainsKey(key))throw new InvalidDataException("Duplicate native bank.");Digest(p[4]);Digest(p[6]);
                    long length=L(p[3]);if(length<8||length>2L*1024*1024*1024||I(p[5])!=8+a.Phases*8*44)throw new InvalidDataException("Invalid native chunk/index extent.");
                    string path=Path.Combine(root,p[1],p[2]+".bin");if(new FileInfo(path).Length!=length||new FileInfo(path+".idx").Length!=I(p[5]))throw new InvalidDataException("Incomplete native chunk.");
                    banks.Add(key,new Bank{File=path,Hash=p[4],Length=length,Count=a.Phases*8,IndexHash=p[6]});
                }
                else throw new InvalidDataException("Unexpected native catalog row.");
            }
            string[] required={"mace_walk","lance_walk","mace_canter","lance_canter","mace_rest","lance_rest","mace_rare_rest","lance_rare_rest","medium_lance","downward_lance","mace_melee","mace_cheer","lance_cheer","mace_death","mace_arrow_death","lance_death","lance_arrow_death"};
            if(actions.Count!=17||required.Any(k=>!actions.ContainsKey(k)))throw new InvalidDataException("All17 native tracks required.");
            var bankKeys=new HashSet<string>();
            foreach(string style in new[]{"lamellar","scale"})foreach(string finish in new[]{"steel","fire_gilded"})foreach(string owner in new[]{"","_black"})bankKeys.Add("core_"+style+"_"+finish+owner);
            foreach(string coat in new[]{"Bay","Black","IronGrey","Chestnut","Palomino","White"})bankKeys.Add("horse_"+coat);
            // Frozen23-design order; fourteen explicit fixed-gold Yellow overrides.
            int[] yellow={1,3,4,5,6,9,12,13,14,17,19,20,21,22};
            for(int shield=0;shield<23;shield++)
            {string key="shield_"+shield.ToString("D2",CultureInfo.InvariantCulture);bankKeys.Add(key);bankKeys.Add(key+"_black");if(yellow.Contains(shield))bankKeys.Add(key+"_yellow");}
            foreach(string style in new[]{"lamellar","scale"})foreach(string shape in new[]{"almond_kite","sentinel_round","long_kite"})bankKeys.Add("shadow_"+style+"_"+shape);
            if(bankKeys.Count!=80||banks.Count!=17*80||actions.Keys.Any(a=>!new HashSet<string>(banks.Keys.Where(k=>k.StartsWith(a+"/",StringComparison.Ordinal)).Select(k=>k.Substring(a.Length+1))).SetEquals(bankKeys)))throw new InvalidDataException("Full approved native part coverage required.");
        }
        internal ActionInfo Action(string name)=>actions.TryGetValue(name,out var a)?a:throw new InvalidDataException("Unknown native action.");
        private byte[] Read(string action,string key,int slot)
        {
            ActionInfo a=Action(action);if(slot<0||slot>=a.Phases*8)throw new InvalidDataException("Native phase outside track.");
            Bank bank=banks[action+"/"+key];bank.Used=++counter;
            if(bank.Index==null)
            {
                byte[] index=File.ReadAllBytes(bank.File+".idx");if(Hash(index)!=bank.IndexHash||BitConverter.ToUInt32(index,0)!=0x31584943||BitConverter.ToInt32(index,4)!=bank.Count)throw new InvalidDataException("Changed native packet index.");
                long end=0;
                for(int i=0;i<bank.Count;i++)
                {int at=8+i*44;long offset=BitConverter.ToInt64(index,at);int length=BitConverter.ToInt32(index,at+8);if(offset!=end||length<8||length>64*1024*1024||length>bank.Length-end)throw new InvalidDataException("Invalid native packet index range.");end+=length;}
                if(end!=bank.Length)throw new InvalidDataException("Unindexed native chunk tail.");bank.Index=index;
            }
            int p=8+slot*44;long start=BitConverter.ToInt64(bank.Index,p);int count=BitConverter.ToInt32(bank.Index,p+8);byte[] packet=new byte[count];
            using(var stream=new FileStream(bank.File,FileMode.Open,FileAccess.Read,FileShare.Read,64*1024,FileOptions.RandomAccess))
            {stream.Position=start;int read=0;while(read<count){int n=stream.Read(packet,read,count-read);if(n==0)throw new InvalidDataException("Truncated native part.");read+=n;}}
            string expected=BitConverter.ToString(bank.Index,p+12,32).Replace("-","").ToLowerInvariant();if(Hash(packet)!=expected)throw new InvalidDataException("Native packet checksum mismatch.");return packet;
        }
        private NativeLayer Layer(string action,string key,int slot)
        {
            string cacheKey=action+"/"+key+"/"+slot;
            if(!cached.TryGetValue(cacheKey,out var value))
            {byte[] packet=Read(action,key,slot);NativeLayer layer;using(var stream=new MemoryStream(packet,false))layer=NativeLayer.Read(stream,packet.Length);value=new Cached{Layer=layer};cached.Add(cacheKey,value);bytes+=layer.Bytes;}
            value.Used=++counter;return value.Layer;
        }
        internal ComposedFrame Compose(string action,int slot,Appearance look,int palette)
        {
            look.Validate();ActionInfo a=Action(action);string style=look.Armor==Armor.Scale?"scale":"lamellar",finish=look.Finish==Finish.FireGilded?"fire_gilded":"steel";
            string shield="shield_"+look.Shield.ToString("D2",CultureInfo.InvariantCulture);
            if(palette==6)shield+="_black";else if(palette==4&&banks.ContainsKey(action+"/"+shield+"_yellow"))shield+="_yellow";
            string shape=look.Shield<9?"almond_kite":look.Shield<16?"sentinel_round":"long_kite";
            var layers=new[]{Layer(action,"core_"+style+"_"+finish+(palette==6?"_black":""),slot),Layer(action,"horse_"+look.Coat,slot),Layer(action,shield,slot)};
            byte[] shadow=NativeShadow.Read(Read(action,"shadow_"+style+"_"+shape,slot),a.Width,a.Height);
            var frame=NativeComposer.Compose(layers,shadow,a.Width,a.Height,a.GroundY);
            foreach(string key in cached.OrderBy(p=>p.Value.Used).Select(p=>p.Key).ToArray())
            {if(bytes<=MaxDecoded)break;bytes-=cached[key].Layer.Bytes;cached.Remove(key);}
            // Only indices for recently used tracks remain resident.
            foreach(var bank in banks.Values.Where(b=>b.Index!=null&&counter-b.Used>4096))bank.Index=null;
            return frame;
        }
        internal string VerifyComplete()
        {
            long packets=0,encoded=0;int compositions=0;
            foreach(var action in actions.Values.OrderBy(v=>v.Name,StringComparer.Ordinal))
            {
                string[] keys=banks.Keys.Where(k=>k.StartsWith(action.Name+"/",StringComparison.Ordinal)).Select(k=>k.Substring(action.Name.Length+1)).ToArray();
                for(int slot=0;slot<action.Phases*8;slot++)foreach(string key in keys)
                {
                    byte[] packet=Read(action.Name,key,slot);encoded+=packet.Length;packets++;
                    if(key.StartsWith("shadow_",StringComparison.Ordinal))NativeShadow.Read(packet,action.Width,action.Height);
                    else using(var stream=new MemoryStream(packet,false))
                    {var layer=NativeLayer.Read(stream,packet.Length);if(layer.X+layer.Width>action.Width*2||layer.Y+layer.Height>action.Height*2)throw new InvalidDataException("Native part exceeds its action canvas.");}
                }
                foreach(int phase in new[]{0,action.Phases/2,action.Phases-1}.Distinct())for(int face=0;face<8;face++)
                    foreach(Armor armor in new[]{Armor.Lamellar,Armor.Scale})foreach(Finish finish in new[]{Finish.Steel,Finish.FireGilded})foreach(byte shield in new byte[]{0,10,16})
                    {Compose(action.Name,phase*8+face,new Appearance(Coat.Black,Weapon.Mace,armor,finish,shield),1);compositions++;}
                foreach(var bank in banks.Values)bank.Index=null;
            }
            return "PASS "+packets+" complete actual native packet checksums/decodes, "+compositions+" source-phase/facing/style/finish/shield-envelope compositions; "+encoded+" bytes. Unity/cache/native save/hook/launch and author acceptance remain separate.";
        }
        public void Dispose(){cached.Clear();foreach(var bank in banks.Values)bank.Index=null;bytes=0;}
    }
    internal static class NativeShadow
    {
        internal static byte[] Read(byte[] packet,int width,int height)
        {
            if(packet==null||packet.Length<8||packet.Length>8*1024*1024)throw new InvalidDataException("Invalid native shadow extent.");
            using(var stream=new MemoryStream(packet,false))using(var reader=new BinaryReader(stream))
            {
                if(reader.ReadUInt32()!=0x31485343||reader.ReadUInt16()!=width||reader.ReadUInt16()!=height)throw new InvalidDataException("Native shadow dimensions/format changed.");
                var alpha=new byte[checked(width*height)];using(var zip=new DeflateStream(stream,CompressionMode.Decompress,true))
                {int at=0;while(at<alpha.Length){int n=zip.Read(alpha,at,alpha.Length-at);if(n==0)throw new InvalidDataException("Truncated native shadow.");at+=n;}if(zip.ReadByte()!=-1||alpha.Any(v=>v>149))throw new InvalidDataException("Invalid native shadow payload.");}
                return alpha;
            }
        }
    }
}
