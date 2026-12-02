using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Runtime.ExceptionServices;
using System.Threading;

namespace ByzantineCataphractVariants
{
    // Only validated managed pixels are shared. Each creator runs its own
    // reader callback; no file reader or Unity object crosses worker ownership.
    internal sealed class NativeLayerCache : IDisposable
    {
        internal const long DefaultCapacity=192L*1024*1024,MaximumLayerBytes=24L*1024*1024;
        private const long MaximumEncodedBytes=64L*1024*1024;
        internal const long ShadowCapacityBytes=2L*1024*1024;
        private const int MaximumEntries=4096,LayersPerReader=3;
        internal sealed class Entry
        {
            internal string Key;internal long Epoch,Used;internal bool Loading=true,Invalidated;
            internal int Users,Waiters,Creator;internal NativeLayer Layer;internal ExceptionDispatchInfo Error;
            internal int ShadowWidth,ShadowHeight;
            internal byte[] Shadow;
            internal bool IsShadow=>ShadowWidth!=0;
            internal long ResidentBytes=>Layer!=null?Layer.Bytes:Shadow?.LongLength??0;
            internal long ReadReservation,EncodedBytes,DecodeScratch,DecodedReservation;
        }
        internal sealed class Lease : IDisposable
        {
            private readonly NativeLayerCache owner;private readonly Entry entry;private readonly int reader;
            private int closed;
            internal Lease(NativeLayerCache owner,Entry entry,int reader){this.owner=owner;this.entry=entry;this.reader=reader;}
            internal NativeLayer Layer
            {
                get{if(Volatile.Read(ref closed)!=0)throw new ObjectDisposedException(nameof(Lease));return owner.GetLayer(entry);}
            }
            internal byte[] Shadow
            {
                get{if(Volatile.Read(ref closed)!=0)throw new ObjectDisposedException(nameof(Lease));return owner.GetShadow(entry);}
            }
            internal void AssertCurrent(){if(entry.IsShadow){var ignored=Shadow;}else{var ignored=Layer;}}
            public void Dispose(){if(Interlocked.Exchange(ref closed,1)==0)owner.Release(entry,reader);}
        }
        internal sealed class Statistics
        {
            internal long CapacityBytes,DecodedBytes,ReservedDecodedBytes,ReadingReservedBytes,EncodedInFlightBytes,
                DecodeScratchReservedBytes,RetiredDecodedBytes,Hits,Misses,Loads,Waits,Evictions,Failures,
                PeakDecodedAndReservedBytes,PeakTrackedPayloadBytes,Epoch;
            internal long ShadowDecodedBytes,ShadowReservedBytes,ShadowLoads;
            internal int LeaseCount,PendingLoads,Entries,ActiveReaders,ShadowEntries;
            internal bool Disposed,Faulted;
        }
        private readonly object gate=new object();private readonly long capacity,maxLayerBytes;private readonly int readerLimit;
        private readonly Dictionary<string,Entry> entries=new Dictionary<string,Entry>(StringComparer.Ordinal);
        private struct ReaderUse{internal int Layers;internal bool Shadow;}
        private readonly HashSet<Entry> live=new HashSet<Entry>();private readonly Dictionary<int,ReaderUse> readerSlots=new Dictionary<int,ReaderUse>();
        private readonly HashSet<int> loadingReaders=new HashSet<int>();
        private string bankRoot,bankHash;private bool disposed;private long epoch,clock,decoded,reserved,reading,encoded,scratch,
            hits,misses,loads,waits,evictions,failures,peakDecoded,peakPayload,shadowDecoded,shadowReserved,shadowLoads;
        private ExceptionDispatchInfo fault;
        internal NativeLayerCache(long capacityBytes=DefaultCapacity,long maxLayerBytes=MaximumLayerBytes,int readerLimit=2)
        {
            if(readerLimit<1||readerLimit>2||maxLayerBytes<24||maxLayerBytes>MaximumLayerBytes||
                capacityBytes<readerLimit*LayersPerReader*maxLayerBytes||capacityBytes>DefaultCapacity)
                throw new ArgumentOutOfRangeException(nameof(capacityBytes),"Budget must cover three maximum layers per bounded reader.");
            capacity=capacityBytes;this.maxLayerBytes=maxLayerBytes;this.readerLimit=readerLimit;
        }
        internal void Bind(string root,string catalogSha)
        {
            if(string.IsNullOrEmpty(root)||catalogSha==null||catalogSha.Length!=64||catalogSha.Any(c=>!((c>='0'&&c<='9')||(c>='a'&&c<='f'))))
                throw new InvalidDataException("Exact immutable bank identity required.");
            root=Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
            lock(gate)
            {
                Check();
                if(bankRoot==null){bankRoot=root;bankHash=catalogSha;}
                else if(!string.Equals(root,bankRoot,StringComparison.OrdinalIgnoreCase)||catalogSha!=bankHash)
                    throw new InvalidDataException("A shared layer cache cannot mix immutable banks.");
            }
        }
        private void Check()
        {
            if(disposed)throw new ObjectDisposedException(nameof(NativeLayerCache));
            if(fault!=null)fault.Throw();
        }
        private void Check(Entry entry)
        {
            Check();
            if(entry.Invalidated||entry.Epoch!=epoch)throw new InvalidOperationException("Native layer cache epoch was cleared.");
            if(entry.Error!=null)entry.Error.Throw();
        }
        private void EnterReader(int reader,bool shadow)
        {
            if(!readerSlots.TryGetValue(reader,out var use)&&readerSlots.Count>=readerLimit)
                throw new InvalidOperationException("Native layer cache reader limit reached.");
            if(shadow)
            {
                if(use.Shadow)throw new InvalidOperationException("Release the current shadow lease before acquiring another.");
                use.Shadow=true;
            }
            else
            {
                if(use.Layers>=LayersPerReader)throw new InvalidOperationException("Release the current three layer leases before acquiring another frame.");
                use.Layers++;
            }
            readerSlots[reader]=use;
        }
        private void ExitReader(int reader,bool shadow)
        {
            var use=readerSlots[reader];
            if(shadow)use.Shadow=false;else use.Layers--;
            if(use.Layers==0&&!use.Shadow)readerSlots.Remove(reader);else readerSlots[reader]=use;
        }
        private bool IsCurrent(Entry entry)=>entries.TryGetValue(entry.Key,out var value)&&ReferenceEquals(value,entry);
        private void DropUnused(Entry entry)
        {
            if(entry.Loading||entry.Users!=0||entry.Waiters!=0)return;
            if(!disposed&&!entry.Invalidated&&entry.Error==null&&IsCurrent(entry))return;
            if(IsCurrent(entry))entries.Remove(entry.Key);
            decoded-=entry.ResidentBytes;
            if(entry.Shadow!=null)shadowDecoded-=entry.Shadow.LongLength;
            entry.Layer=null;entry.Shadow=null;
            live.Remove(entry);
        }
        private bool EvictOne(bool shadowOnly=false)
        {
            Entry oldest=null;
            foreach(var value in entries.Values)
            {
                if(value.Loading||value.Users!=0||value.Waiters!=0||value.ResidentBytes==0||shadowOnly&&!value.IsShadow)
                    continue;
                if(oldest==null||(value.IsShadow==oldest.IsShadow?value.Used<oldest.Used:value.IsShadow))oldest=value;
            }
            if(oldest==null)return false;
            entries.Remove(oldest.Key);oldest.Invalidated=true;evictions++;DropUnused(oldest);return true;
        }
        private void MakeRoom(long bytes)
        {
            while(decoded+reserved+bytes>capacity)
                if(!EvictOne())throw new InvalidOperationException("Active native layer leases exceed the decoded budget contract.");
        }
        // Optional shadows never displace an idle colour layer. A real layer
        // acquisition can reclaim unleased shadows before its normal layer LRU.
        private bool TryReserveShadow(long bytes)
        {
            if(bytes>ShadowCapacityBytes||bytes>capacity)return false;
            while(shadowDecoded+shadowReserved+bytes>ShadowCapacityBytes||decoded+reserved+bytes>capacity||entries.Count>=MaximumEntries)
                if(!EvictOne(true))return false;
            reserved+=bytes;shadowReserved+=bytes;
            return true;
        }
        private void Peaks()
        {
            if(decoded+reserved>capacity||shadowDecoded+shadowReserved>ShadowCapacityBytes)
                throw new InvalidOperationException("Native decoded memory budget exceeded.");
            peakDecoded=Math.Max(peakDecoded,decoded+reserved);
            // Payload reservations include both encoded arrays and the decoder's
            // temporary 12-byte pixel body. CLR/index metadata is measured by RSS.
            peakPayload=Math.Max(peakPayload,decoded+reserved+reading+encoded+scratch);
        }
        private void ReleaseReservations(Entry entry)
        {
            reading-=entry.ReadReservation;encoded-=entry.EncodedBytes;scratch-=entry.DecodeScratch;reserved-=entry.DecodedReservation;
            if(entry.IsShadow)shadowReserved-=entry.DecodedReservation;
            entry.ReadReservation=entry.EncodedBytes=entry.DecodeScratch=entry.DecodedReservation=0;
        }
        private long DeclaredBytes(byte[] bytes)
        {
            if(bytes==null||bytes.Length<16||bytes.Length>MaximumEncodedBytes)throw new InvalidDataException("Invalid encoded native layer extent.");
            int w=bytes[4]|bytes[5]<<8,h=bytes[6]|bytes[7]<<8;
            if(w<1||h<1||w>2048||h>2048||w*h>1048576)throw new InvalidDataException("Invalid native layer reservation dimensions.");
            long result=(long)w*h*24;
            if(result>maxLayerBytes)throw new InvalidDataException("Native layer exceeds its configured decoded bound.");
            return result;
        }
        internal Lease Acquire(string key,Func<byte[]> readEncoded)=>AcquireCore(key,readEncoded,0,0);

        // Null means the optional decoded reservation was unavailable. The
        // worker keeps its original uncached validation and decode path.
        internal Lease TryAcquireShadow(string key,Func<byte[]> readEncoded,int width,int height)
        {
            if(width<1||height<1||width>2048||height>2048)throw new ArgumentOutOfRangeException(nameof(width));
            return AcquireCore(key,readEncoded,width,height);
        }

        private Lease AcquireCore(string key,Func<byte[]> readEncoded,int shadowWidth,int shadowHeight)
        {
            if(string.IsNullOrEmpty(key)||key.Length>256||readEncoded==null)throw new ArgumentException("Explicit bounded layer key and reader required.");
            bool isShadow=shadowWidth!=0;
            long shadowBytes=(long)shadowWidth*shadowHeight;
            int reader=Thread.CurrentThread.ManagedThreadId;Entry entry=null;bool ownsEntry=false;
            lock(gate)
            {
                Check();if(bankRoot==null)throw new InvalidOperationException("Bind an immutable bank before reading layers.");
                if(loadingReaders.Contains(reader))throw new InvalidOperationException("A native layer reader callback cannot re-enter the cache.");
                EnterReader(reader,isShadow);
                try
                {
                    if(entries.TryGetValue(key,out entry))
                    {
                        if(entry.ShadowWidth!=shadowWidth||entry.ShadowHeight!=shadowHeight)
                            throw new InvalidOperationException("Native cache key has a different payload contract.");
                        hits++;
                        if(entry.Loading)
                        {
                            if(entry.Creator==reader)throw new InvalidOperationException("A reader cannot recursively wait for its own pending layer.");
                            waits++;entry.Waiters++;
                            try{while(entry.Loading&&!entry.Invalidated&&!disposed&&fault==null)Monitor.Wait(gate);}
                            finally{entry.Waiters--;}
                        }
                        Check(entry);
                        if(entry.ResidentBytes==0)throw new InvalidOperationException("Ready native payload is absent.");
                        var lease=new Lease(this,entry,reader);entry.Users++;entry.Used=++clock;return lease;
                    }
                    entry=new Entry{Key=key,Epoch=epoch,Used=++clock,Creator=reader,ShadowWidth=shadowWidth,ShadowHeight=shadowHeight};
                    if(isShadow)
                    {
                        if(!TryReserveShadow(shadowBytes)){ExitReader(reader,true);return null;}
                        entry.DecodedReservation=shadowBytes;
                    }
                    else while(entries.Count>=MaximumEntries)if(!EvictOne())throw new InvalidOperationException("Native layer metadata budget exhausted.");
                    ownsEntry=true;
                    entries.Add(key,entry);live.Add(entry);loadingReaders.Add(reader);reading+=MaximumEncodedBytes;entry.ReadReservation=MaximumEncodedBytes;misses++;Peaks();
                }
                catch
                {
                    ExitReader(reader,isShadow);
                    if(entry!=null)
                    {
                        if(ownsEntry){loadingReaders.Remove(reader);ReleaseReservations(entry);entry.Loading=false;entry.Invalidated=true;if(IsCurrent(entry))entries.Remove(entry.Key);}
                        DropUnused(entry);
                    }
                    throw;
                }
            }
            byte[] bytes=null,shadow=null;NativeLayer layer=null;
            try
            {
                // Only the creator gets here. Its callback uses that worker's
                // catalog/index reader, with no cache lock held during file IO.
                bytes=readEncoded();long declared=isShadow?shadowBytes:DeclaredBytes(bytes);
                lock(gate)
                {
                    Check(entry);
                    if(!isShadow)
                    {
                        MakeRoom(declared);
                        entry.DecodeScratch=bytes.LongLength+declared/2;scratch+=entry.DecodeScratch;
                        entry.DecodedReservation=declared;reserved+=declared;
                    }
                    reading-=entry.ReadReservation;entry.ReadReservation=0;
                    entry.EncodedBytes=bytes?.LongLength??0;encoded+=entry.EncodedBytes;Peaks();
                }
                if(isShadow)
                {
                    shadow=NativeShadow.Read(bytes,shadowWidth,shadowHeight);
                    if(shadow.LongLength!=declared)throw new InvalidDataException("Decoded native shadow differs from its reservation.");
                }
                else
                {
                    using(var input=new MemoryStream(bytes,false))layer=NativeLayer.Read(input,bytes.Length);
                    if(layer.Bytes!=declared)throw new InvalidDataException("Decoded native layer differs from its reservation.");
                }
                bytes=null;
                var lease=new Lease(this,entry,reader);
                lock(gate)
                {
                    Check(entry);entry.Layer=layer;entry.Shadow=shadow;decoded+=entry.ResidentBytes;
                    if(isShadow){shadowDecoded+=shadow.LongLength;shadowLoads++;}
                    ReleaseReservations(entry);
                    entry.Loading=false;entry.Users=1;entry.Used=++clock;loads++;Peaks();loadingReaders.Remove(reader);Monitor.PulseAll(gate);return lease;
                }
            }
            catch(Exception error)
            {
                bytes=null;layer=null;shadow=null;
                lock(gate)
                {
                    loadingReaders.Remove(reader);ReleaseReservations(entry);entry.Loading=false;entry.Error=ExceptionDispatchInfo.Capture(error);failures++;
                    if(IsCurrent(entry))entries.Remove(entry.Key);
                    // Shadow decoding previously faulted only the requesting
                    // composition. Waiters receive that same error; other keys may retry.
                    if(!isShadow&&!disposed&&!entry.Invalidated&&entry.Epoch==epoch&&fault==null)fault=entry.Error;
                    ExitReader(reader,isShadow);DropUnused(entry);Monitor.PulseAll(gate);
                }
                throw;
            }
        }
        private NativeLayer GetLayer(Entry entry)
        {lock(gate){Check(entry);if(!live.Contains(entry)||entry.Layer==null||entry.Users<=0)throw new ObjectDisposedException(nameof(Lease));return entry.Layer;}}
        private byte[] GetShadow(Entry entry)
        {lock(gate){Check(entry);if(!live.Contains(entry)||entry.Shadow==null||entry.Users<=0)throw new ObjectDisposedException(nameof(Lease));return entry.Shadow;}}
        private void Release(Entry entry,int reader)
        {
            lock(gate)
            {
                if(!live.Contains(entry)||entry.Users<=0)throw new InvalidOperationException("Native layer lease accounting underflow.");
                entry.Users--;ExitReader(reader,entry.IsShadow);DropUnused(entry);Monitor.PulseAll(gate);
            }
        }
        private void Invalidate()
        {
            epoch++;entries.Clear();
            foreach(var entry in live.ToArray()){entry.Invalidated=true;DropUnused(entry);}
            Monitor.PulseAll(gate);
        }
        internal void Clear()
        {lock(gate){if(disposed)throw new ObjectDisposedException(nameof(NativeLayerCache));fault=null;Invalidate();}}
        public void Dispose(){lock(gate){if(disposed)return;disposed=true;Invalidate();}}
        internal Statistics Snapshot()
        {
            lock(gate)
            {
                return new Statistics{CapacityBytes=capacity,DecodedBytes=decoded,ReservedDecodedBytes=reserved,
                    ReadingReservedBytes=reading,EncodedInFlightBytes=encoded,DecodeScratchReservedBytes=scratch,
                    RetiredDecodedBytes=live.Where(e=>!IsCurrent(e)).Sum(e=>e.ResidentBytes),
                    ShadowDecodedBytes=shadowDecoded,ShadowReservedBytes=shadowReserved,ShadowLoads=shadowLoads,
                    ShadowEntries=entries.Values.Count(e=>e.IsShadow),
                    LeaseCount=live.Sum(e=>e.Users),PendingLoads=live.Count(e=>e.Loading),Entries=entries.Count,ActiveReaders=readerSlots.Count,
                    Hits=hits,Misses=misses,Loads=loads,Waits=waits,Evictions=evictions,Failures=failures,
                    PeakDecodedAndReservedBytes=peakDecoded,PeakTrackedPayloadBytes=peakPayload,Epoch=epoch,Disposed=disposed,Faulted=fault!=null};
            }
        }
    }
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
        private readonly string root;
        private readonly Dictionary<string,ActionInfo> actions=new Dictionary<string,ActionInfo>();
        private readonly Dictionary<string,Bank> banks=new Dictionary<string,Bank>();
        private readonly NativeLayerCache layers;private readonly bool ownsLayers;private readonly int readerThread;
        private long counter;private bool disposed;
        private static int I(string s)=>int.Parse(s,CultureInfo.InvariantCulture);
        private static long L(string s)=>long.Parse(s,CultureInfo.InvariantCulture);
        internal static string Hash(byte[] data){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
        private static void Digest(string value){if(value.Length!=64||value.Any(c=>!((c>='0'&&c<='9')||(c>='a'&&c<='f'))))throw new InvalidDataException("Malformed native asset digest.");}
        private static bool Name(string s)=>s.Length>0&&s.Length<100&&s.All(c=>c=='_'||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9'));
        internal NativeAssets(string directory):this(directory,null){}
        internal NativeAssets(string directory,NativeLayerCache shared)
        {
            root=Path.GetFullPath(directory);
            layers=shared??new NativeLayerCache();ownsLayers=shared==null;readerThread=Thread.CurrentThread.ManagedThreadId;
            try{LoadCatalog();}catch{if(ownsLayers)layers.Dispose();throw;}
        }
        private void LoadCatalog()
        {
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
            layers.Bind(root,expected);
        }
        private void AssertReader()
        {
            if(disposed)throw new ObjectDisposedException(nameof(NativeAssets));
            if(Thread.CurrentThread.ManagedThreadId!=readerThread)throw new InvalidOperationException("Native bank readers belong to their creating worker.");
        }
        internal ActionInfo Action(string name){AssertReader();return actions.TryGetValue(name,out var a)?a:throw new InvalidDataException("Unknown native action.");}
        private byte[] Read(string action,string key,int slot)
        {
            ActionInfo a=Action(action);if(slot<0||slot>=a.Phases*8)throw new InvalidDataException("Native phase outside track.");
            Bank bank=banks[action+"/"+key];bank.Used=++counter;
            return ReadPacket(bank,slot);
        }
        private byte[] ReadPacket(Bank bank,int slot)
        {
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
        private NativeLayerCache.Lease Layer(string action,string key,int slot)
        {
            string cacheKey=action+"/"+key+"/"+slot;
            var lease=layers.Acquire(cacheKey,()=>Read(action,key,slot));counter++;return lease;
        }
        internal ComposedFrame Compose(string action,int slot,Appearance look,int palette)
        {
            look.Validate();ActionInfo a=Action(action);string style=look.Armor==Armor.Scale?"scale":"lamellar",finish=look.Finish==Finish.FireGilded?"fire_gilded":"steel";
            if(slot<0||slot>=a.Phases*8)throw new InvalidDataException("Native phase outside track.");
            string shield="shield_"+look.Shield.ToString("D2",CultureInfo.InvariantCulture);
            if(palette==6)shield+="_black";else if(palette==4&&banks.ContainsKey(action+"/"+shield+"_yellow"))shield+="_yellow";
            string shape=look.Shield<9?"almond_kite":look.Shield<16?"sentinel_round":"long_kite";
            using(var core=Layer(action,"core_"+style+"_"+finish+(palette==6?"_black":""),slot))
            using(var horse=Layer(action,"horse_"+look.Coat,slot))
            using(var selectedShield=Layer(action,shield,slot))
            {
                var selected=new[]{core.Layer,horse.Layer,selectedShield.Layer};
                string shadowKey="shadow_"+style+"_"+shape;
                Bank shadowBank=banks[action+"/"+shadowKey];shadowBank.Used=++counter;
                using(var shadow=layers.TryAcquireShadow(action+"/"+shadowKey+"/"+slot,()=>ReadPacket(shadowBank,slot),a.Width,a.Height))
                {
                    byte[] alpha=shadow==null?NativeShadow.Read(ReadPacket(shadowBank,slot),a.Width,a.Height):shadow.Shadow;
                    var frame=NativeComposer.Compose(selected,alpha,a.Width,a.Height,a.GroundY);
                    core.AssertCurrent();horse.AssertCurrent();selectedShield.AssertCurrent();shadow?.AssertCurrent();
                    // Only indices for recently used tracks remain resident. They
                    // stay local to this reader, unlike the immutable decoded data.
                    foreach(var bank in banks.Values.Where(b=>b.Index!=null&&counter-b.Used>4096))bank.Index=null;
                    return frame;
                }
            }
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
        public void Dispose(){if(disposed)return;AssertReader();disposed=true;foreach(var bank in banks.Values)bank.Index=null;if(ownsLayers)layers.Dispose();}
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
