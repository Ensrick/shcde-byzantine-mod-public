using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using ByzantineTroopDds;
using UnityEngine;

namespace ByzantineTeamHeraldry
{
    // Temporary author-selected standing color test. Exact declared source-page hash,
    // loader folder, sprite file and idle-slot interval are required. No native reads or writes.
    public static class StandingPreview
    {
        private sealed class Rule { internal string Hash, Prefix, Page, Context; internal int First, Last; }
        private sealed class Source { internal string Hash, Context; }
        [ThreadStatic] private static string loadingContext;
        private sealed class Page
        {
            internal string ColourPath, ColourHash, MaskPath, MaskHash;
            internal Texture2D Colour, Mask;
            internal readonly Dictionary<int, Entry> Entries = new Dictionary<int, Entry>();
        }
        private sealed class Entry { internal Rect Rect; internal Vector2 Pivot; }
        private sealed class Frame { internal Sprite Original, Preview; internal Page Page; }
        private static readonly string root = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        private static List<Rule> rules;
        private static Dictionary<string, Page> pages;
        private static readonly Dictionary<Texture2D, Source> sources = new Dictionary<Texture2D, Source>();
        private static readonly Dictionary<Sprite, Frame> frames = new Dictionary<Sprite, Frame>();
        private static readonly Dictionary<Material, Dictionary<Page, Material>> materials = new Dictionary<Material, Dictionary<Page, Material>>();
        private static readonly Dictionary<Material, Material> originalMaterials = new Dictionary<Material, Material>();
        private static Exception failure;
        private static int notices;
        private static string Hash(byte[] b) { using (var sha=ByzantineStartupHash.FastHash.Create()) return BitConverter.ToString(sha.ComputeHash(b)).Replace("-", "").ToLowerInvariant(); }
        private static string Safe(string name)
        {
            string p=Path.GetFullPath(Path.Combine(root,name));
            if (!p.StartsWith(Path.GetFullPath(root)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Standing page outside package");
            return p;
        }
        private static int Int(string s) { return int.Parse(s,CultureInfo.InvariantCulture); }
        private static float Float(string s) { return float.Parse(s,CultureInfo.InvariantCulture); }
        private static void Load()
        {
            if (rules!=null || failure!=null) return;
            // Absence of this optional test registry leaves the complete-atlas mode alone.
            if (!File.Exists(Path.Combine(root,"standing-rules.tsv"))) { rules=new List<Rule>(); pages=new Dictionary<string,Page>();return; }
            var rs=new List<Rule>();var ps=new Dictionary<string,Page>(StringComparer.Ordinal);
            foreach (string line in File.ReadAllLines(Path.Combine(root,"standing-pages.tsv")))
            {
                if (line.Length==0 || line[0]=='#') continue;string[] f=line.Split('\t');
                if (f.Length!=5 || f[2].Length!=64 || f[4].Length!=64) throw new InvalidDataException("Invalid standing page");
                ps.Add(f[0],new Page {ColourPath=Safe(f[1]),ColourHash=f[2],MaskPath=Safe(f[3]),MaskHash=f[4]});
            }
            foreach (string line in File.ReadAllLines(Path.Combine(root,"standing-frames.tsv")))
            {
                if (line.Length==0 || line[0]=='#') continue;string[] f=line.Split('\t');
                if (f.Length!=8) throw new InvalidDataException("Invalid standing frame");
                int face=Int(f[1]);if(face<0 || face>7)throw new InvalidDataException("Invalid facing");
                ps[f[0]].Entries.Add(face,new Entry {Rect=new Rect(Int(f[2]),Int(f[3]),Int(f[4]),Int(f[5])),Pivot=new Vector2(Float(f[6]),Float(f[7]))});
            }
            foreach (var p in ps.Values) if(p.Entries.Count!=8) throw new InvalidDataException("Incomplete standing facings");
            foreach (string line in File.ReadAllLines(Path.Combine(root,"standing-rules.tsv")))
            {
                if (line.Length==0 || line[0]=='#') continue;string[] f=line.Split('\t');
                if(f.Length!=6 || f[0].Length!=64 || !ps.ContainsKey(f[4]) || !f[5].StartsWith("units/",StringComparison.Ordinal))throw new InvalidDataException("Invalid standing binding");
                var r=new Rule {Hash=f[0],Prefix=f[1],First=Int(f[2]),Last=Int(f[3]),Page=f[4],Context=f[5]};
                if(r.First<0 || r.Last<r.First)throw new InvalidDataException("Invalid standing interval");
                foreach(var old in rs)if(old.Hash==r.Hash && old.Context==r.Context && old.Prefix==r.Prefix && old.First<=r.Last && r.First<=old.Last && old.Page!=r.Page)throw new InvalidDataException("Ambiguous standing binding");
                rs.Add(r);
            }
            if(rs.Count==0)throw new InvalidDataException("Empty standing test");
            pages=ps;rules=rs;
            StartWarm();
            Console.WriteLine("standing-color-r4|registry="+ps.Count+"|rules="+rs.Count+"|scope=idle-only|author_verdict=pending");
        }
        // 0.1.7.2 (PERF-02c): S1 showed the Unity thread's first header read of each standing DDS file costing 5 to 10 ms
        // (73.6 ms in one frame of run-20261127-144633), while the verified read of the same file right after took 0.3 ms:
        // the cost is the file's first open. One below-normal background thread reads every DDS file of this package once,
        // right after the registry loads, and keeps nothing: the Unity thread's later reads are unchanged (same header
        // read, same verified read and hash), they just find the file already opened and cached by the system.
        internal static int WarmedFiles, WarmFailures;
        internal static long WarmedBytes;
        internal static double WarmMilliseconds;
        private static int warmStarted;
        private static void StartWarm()
        {
            if(Interlocked.Exchange(ref warmStarted,1)!=0)return;
            string[] files;
            try{files=Directory.GetFiles(root,"*.dds",SearchOption.TopDirectoryOnly);Array.Sort(files,StringComparer.OrdinalIgnoreCase);}
            catch(Exception){return;}
            var thread=new Thread(()=>Warm(files)){IsBackground=true,Name="Byzantine heraldry warm"};
            try{thread.Priority=System.Threading.ThreadPriority.BelowNormal;}catch(Exception){}
            thread.Start();
        }
        internal static void Warm(string[] files)
        {
            var clock=System.Diagnostics.Stopwatch.StartNew();
            byte[] buffer=new byte[65536];
            foreach(string path in files)
            {
                try
                {
                    using(var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,4096,FileOptions.SequentialScan))
                    {
                        int read;
                        while((read=stream.Read(buffer,0,buffer.Length))>0)Interlocked.Add(ref WarmedBytes,read);
                    }
                    Interlocked.Increment(ref WarmedFiles);
                }
                catch(Exception){Interlocked.Increment(ref WarmFailures);}
            }
            WarmMilliseconds=clock.Elapsed.TotalMilliseconds;
            try{Console.WriteLine("standing-color-r4|warm|files="+WarmedFiles+"|bytes="+Interlocked.Read(ref WarmedBytes)+"|failures="+WarmFailures+"|ms="+WarmMilliseconds.ToString("0",CultureInfo.InvariantCulture)+"|thread=background");}
            catch(Exception){}
        }
        private static void Failed(Exception error)
        {
            if(failure==null)Console.WriteLine("standing-color-r4|FAILED|"+error.GetType().Name+"|"+error.Message+"|original_route_preserved=true");
            failure=error;
        }
        public static void Capture(Texture2D texture, byte[] png)
        {
            CaptureIdentity(texture, png, null);
        }
        // The optional callback shares one call-local digest with CaptureBytes.
        // Load/failure handling must precede it; no supplied buffer or digest is cached.
        internal static string CaptureIdentity(Texture2D texture, byte[] png, Func<byte[], string> identityHash)
        {
            try
            {
                Load();if(failure!=null)return null;
                string h=identityHash==null?Hash(png):identityHash(png);
                foreach(var r in rules)if(r.Hash==h && r.Context==loadingContext){sources[texture]=new Source {Hash=h,Context=loadingContext};break;}
                return h;
            }
            catch(Exception e){Failed(e);return null;}
        }
        // Internal to Heraldry; the public ordinary-byte route still hashes.
        // Load/failure and capture-time context semantics match CaptureIdentity.
        internal static void CaptureVerifiedIdentity(Texture2D texture, string identity)
        {
            try
            {
                Load();if(failure!=null)return;
                foreach(var r in rules)if(r.Hash==identity && r.Context==loadingContext){sources[texture]=new Source {Hash=identity,Context=loadingContext};break;}
            }
            catch(Exception e){Failed(e);}
        }
        public static void SetContext(string directory)
        {
            // Exact loader directory distinguishes deliberately shared Vanguard
            // legacy pages. Names/hashes alone cannot identify their appearance.
            if(directory==null){loadingContext=null;return;}
            string path=directory.Replace('\\','/').TrimEnd('/');int start=path.LastIndexOf("/units/",StringComparison.OrdinalIgnoreCase);int marker=7;
            if(start<0){start=path.LastIndexOf("/identity_units/",StringComparison.OrdinalIgnoreCase);marker=16;}
            loadingContext=start<0?null:"units/"+path.Substring(start+marker);
        }
        private static Texture2D Texture(string path,string hash)
        {
            byte[] verifiedBytes;
            return TextureWithVerifiedBytes(path,hash,out verifiedBytes);
        }
        private static Texture2D TextureWithVerifiedBytes(string path,string hash,out byte[] verifiedBytes)
        {
            ArtScopeGuard.Bootstrap(false);
            var size=DdsHeader.Size(ArtScopeGuard.ReadPrefix(path),path);
            return DdsTexture.LoadWithVerifiedBytes(path,hash,size.Item1,size.Item2,"ByzantineStanding_R4_"+Path.GetFileName(path),out verifiedBytes);
        }
        private static void Ready(Page p)
        {
            if(p.Colour!=null)return;
            ArtScopeGuard.Bootstrap(false);
            ArtOperation pair=ArtScopeGuard.BeginOriginalContext("texture-pair","StandingPreview.Ready");
            Texture2D c=null,m=null;
            try
            {
                byte[] captureBytes;
                c=TextureWithVerifiedBytes(p.ColourPath,p.ColourHash,out captureBytes);m=Texture(p.MaskPath,p.MaskHash);
                if(c.width!=m.width || c.height!=m.height)throw new InvalidDataException("Standing mask dimensions differ");
                foreach(var f in p.Entries.Values)if(f.Rect.width<=0 || f.Rect.height<=0 || f.Rect.x<0 || f.Rect.y<0 || f.Rect.x+f.Rect.width>c.width || f.Rect.y+f.Rect.height>c.height)throw new InvalidDataException("Standing frame outside page");
                ArtOperation capture=ArtScopeGuard.Begin("capture","StandingPreview.Ready");
                try {SpriteArtwork.CaptureBytes(c,captureBytes);ArtScopeGuard.Complete(capture,0,0);}
                catch(Exception error){ArtScopeGuard.Fail(capture,error);throw;}
                finally{ArtScopeGuard.Dispose(capture);}
                p.Colour=c;p.Mask=m;
                ArtScopeGuard.Complete(pair,0,0);
            }
            catch(Exception error){ArtScopeGuard.Fail(pair,error);UnityEngine.Object.Destroy(c);UnityEngine.Object.Destroy(m);throw;}
            finally{ArtScopeGuard.Dispose(pair);}
        }
        public static Sprite Normal(Sprite sprite)
        {
            Frame f;return sprite!=null && frames.TryGetValue(sprite,out f)?f.Original:sprite;
        }
        // Generated slot names need no tail strings. Preserve the original order:
        // strip the optional scale suffix once, then the optional alternate x once.
        // Legacy invariant parsing still handles unusual accepted suffix text (for
        // example trailing NULs); this is not a retained per-Sprite miss cache.
        private static bool TryRuleSlot(string name,int prefixLength,out int slot)
        {
            int end=name.Length;
            const string scaleSuffix="-icon-95pct";
            if(end-prefixLength>=scaleSuffix.Length && name.EndsWith(scaleSuffix,StringComparison.Ordinal))end-=scaleSuffix.Length;
            if(end>prefixLength && name[end-1]=='x')end--;
            if(end>prefixLength)
            {
                int value=0;
                for(int index=prefixLength;index<end;index++)
                {
                    int digit=name[index]-'0';
                    if(digit<0 || digit>9 || value>(int.MaxValue-digit)/10)goto Legacy;
                    value=value*10+digit;
                }
                slot=value;return true;
            }
        Legacy:
            return int.TryParse(name.Substring(prefixLength,end-prefixLength),NumberStyles.None,CultureInfo.InvariantCulture,out slot);
        }
        public static void Apply(SpriteRenderer renderer)
        {
            if(renderer==null || renderer.sprite==null || renderer.sharedMaterial==null || failure!=null)return;
            ArtScopeGuard.Bootstrap(false);
            ArtOperation realization=null;
            try
            {
                Sprite original=Normal(SpriteArtwork.Normal(renderer.sprite));Frame frame;
                if(!frames.TryGetValue(original,out frame))
                {
                    Source source;if(!sources.TryGetValue(original.texture,out source))return;
                    Rule selected=null;int slot=0;
                    string name=original.name;
                    foreach(var r in rules)
                    {
                        if(r.Hash!=source.Hash || r.Context!=source.Context || !name.StartsWith(r.Prefix,StringComparison.Ordinal))continue;
                        if(TryRuleSlot(name,r.Prefix.Length,out slot) && slot>=r.First && slot<=r.Last){selected=r;break;}
                    }
                    if(selected==null)return;
                    realization=ArtScopeGuard.BeginOriginalContext("standing-realization","StandingPreview.Apply");
                    Page p=pages[selected.Page];Ready(p);Entry e=p.Entries[slot&7];
                    Sprite s;
                    ArtOperation creation=ArtScopeGuard.BeginOriginalContext("sprite-create","StandingPreview.Apply");
                    try
                    {
                        s=Sprite.Create(p.Colour,e.Rect,e.Pivot,original.pixelsPerUnit,0,SpriteMeshType.FullRect,original.border);
                        ArtScopeGuard.Complete(creation,0,0);
                    }
                    catch(Exception error){ArtScopeGuard.Fail(creation,error);throw;}
                    finally{ArtScopeGuard.Dispose(creation);}
                    s.name=original.name;s.hideFlags=HideFlags.HideAndDontSave;UnityEngine.Object.DontDestroyOnLoad(s);
                    frame=new Frame {Original=original,Preview=s,Page=p};frames.Add(original,frame);frames.Add(s,frame);
                }
                Material current=renderer.sharedMaterial, baseMaterial;Dictionary<Page,Material> map;
                if(originalMaterials.TryGetValue(current,out baseMaterial))current=baseMaterial;
                if(!materials.TryGetValue(current,out map)){map=new Dictionary<Page,Material>();materials.Add(current,map);}
                Material mat;if(!map.TryGetValue(frame.Page,out mat))
                {
                    ArtOperation material=ArtScopeGuard.BeginOriginalContext("standing-material","StandingPreview.Apply");
                    try
                    {
                        ArtOperation creation=ArtScopeGuard.BeginOriginalContext("material-create","StandingPreview.Apply");
                        try {mat=new Material(current);ArtScopeGuard.Complete(creation,0,0);}
                        catch(Exception error){ArtScopeGuard.Fail(creation,error);throw;}
                        finally{ArtScopeGuard.Dispose(creation);}
                        mat.name=current.name+"_standing_R4";mat.SetTexture("_TeamMask",frame.Page.Mask);mat.hideFlags=HideFlags.HideAndDontSave;UnityEngine.Object.DontDestroyOnLoad(mat);map.Add(frame.Page,mat);originalMaterials.Add(mat,current);
                        ArtScopeGuard.Complete(material,0,0);
                    }
                    catch(Exception error){ArtScopeGuard.Fail(material,error);throw;}
                    finally{ArtScopeGuard.Dispose(material);}
                }
                Sprite result=SpriteArtwork.Resolve(renderer.color,frame.Preview);
                renderer.sprite=result;renderer.sharedMaterial=mat;
                if(notices++<8)Console.WriteLine("standing-color-r4|assigned=true|art="+original.name+"|yellow="+TeamArtworkPolicy.IsDisplayedYellow(renderer.color.r,renderer.color.g,renderer.color.b)+"|pixels_observed=false");
                ArtScopeGuard.Complete(realization,0,0);
            }
            catch(Exception e){ArtScopeGuard.Fail(realization,e);Failed(e);}
            finally{ArtScopeGuard.Dispose(realization);}
        }
        public static void Prune()
        {
            var dead=new List<Sprite>();foreach(var f in frames)if(f.Value.Original==null || f.Value.Original.texture==null)dead.Add(f.Key);
            foreach(var key in dead){UnityEngine.Object.Destroy(frames[key].Preview);frames.Remove(key);}
            var dt=new List<Texture2D>();foreach(var s in sources)if(s.Key==null)dt.Add(s.Key);foreach(var t in dt)sources.Remove(t);
            var dm=new List<Material>();foreach(var m in materials)if(m.Key==null)dm.Add(m.Key);foreach(var key in dm){foreach(var m in materials[key].Values){UnityEngine.Object.Destroy(m);originalMaterials.Remove(m);}materials.Remove(key);}
            // Pages are shared across original atlases; release only when all providers
            // have disposed their declared textures, including delayed Unity destruction.
            if(sources.Count==0 && pages!=null)foreach(var p in pages.Values){UnityEngine.Object.Destroy(p.Colour);UnityEngine.Object.Destroy(p.Mask);p.Colour=null;p.Mask=null;}
        }
    }
}
