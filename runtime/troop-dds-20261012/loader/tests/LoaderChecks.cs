// Actual new helper source + existing DeferredArt source with the proposed factory
// seam replacement. This is a source adapter fixture, not installed Cecil coverage.
// Unity/SE/Heraldry are declared managed boundaries in BoundaryStubs.cs.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Threading.Tasks;
using ByzantineStartupArt;
using ByzantineTroopDds;
using UnityEngine;
#if UNIT_LOADER
using FrameArt=ByzantineUnits.FrameArt;
#else
using FrameArt=ByzantinePreview.FrameArt;
#endif

internal static class LoaderChecks
{
    private static int checks,serial;
    private static string root;
    private static readonly List<FrameArt> all=new List<FrameArt>();
    private static void Check(bool condition,string label)
    { checks++;if(!condition)throw new InvalidOperationException("CHECK FAILED: "+label); }
    private static Exception Error(Action action)
    { try { action(); } catch(Exception error) { return error; } throw new InvalidOperationException("Expected failure was absent."); }
    private static string Hash(byte[] bytes)
    { using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-",""); }
    private static void U32(byte[] bytes,int offset,uint value)
    { for(int i=0;i<4;i++)bytes[offset+i]=(byte)(value>>(i*8)); }
    private static byte[] Dds(int width=8,int height=12,uint fourCC=0x30315844,uint dxgi=98)
    {
        bool dx10=fourCC==0x30315844;
        int block=fourCC==0x31545844||dx10&&dxgi==71?8:16;
        int header=dx10?148:128,payload=width/4*(height/4)*block;
        var bytes=new byte[header+payload];
        U32(bytes,0,0x20534444);U32(bytes,4,124);U32(bytes,8,0x81007);
        U32(bytes,12,(uint)height);U32(bytes,16,(uint)width);U32(bytes,20,(uint)payload);
        U32(bytes,24,1);U32(bytes,28,1);U32(bytes,76,32);U32(bytes,80,4);U32(bytes,84,fourCC);U32(bytes,108,0x1000);
        if(dx10) { U32(bytes,128,dxgi);U32(bytes,132,3);U32(bytes,140,1);U32(bytes,144,1); }
        // Asymmetric bottom/top block rows and fractional alpha endpoints. These are
        // structural fixture blocks; no GPU pixel decode is claimed by the stubs.
        for(int i=header;i<bytes.Length;i++)bytes[i]=(byte)(i*37+19);
        if(block==16) { bytes[header]=240;bytes[header+1]=16; }
        return bytes;
    }
    private static PageSpec Page(string label)
    {
        string dir=Path.Combine(root,(serial++)+"-"+label);Directory.CreateDirectory(dir);
        byte[] colour=Dds(),mask=Dds(fourCC:0x35545844);
        string cp=Path.Combine(dir,"page0.dds"),mp=Path.Combine(dir,"page0_m.dds");
        File.WriteAllBytes(cp,colour);File.WriteAllBytes(mp,mask);
        return new PageSpec {ColourPath=cp,MaskPath=mp,ColourHash=Hash(colour),MaskHash=Hash(mask),
            Width=8,Height=12,Shader=new Shader(),Label=label,Context="units/test"};
    }
    private static FrameArt Frame(PageSpec page,string name)
    {
        FrameArt frame=DeferredArt.Create(page,new FrameSpec {Name=name,X=1,Y=2,Width=4,Height=6,
            PivotX=0.25f,PivotY=0.75f,PixelsPerUnit=22.5f});all.Add(frame);return frame;
    }

    public static void Main(string[] args)
    {
        root=args[0];Directory.CreateDirectory(root);
        HappyPage();HeaderChecks();PayloadAccounting();HashAndPrefixChecks();UploadFailures();PageFailures();
        ThreadAndLifetime();DeferredArt.ReleaseFrames(all);
        ArtStatistics final=DeferredArt.GetStatistics();
        Check(final.ResidentPages==0&&final.ResidentSprites==0,"all actual owned pages and sprites released");
        foreach(Type type in typeof(DeferredArt).GetNestedTypes(System.Reflection.BindingFlags.NonPublic))
            Check(!type.GetFields(System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.Instance)
                .Any(field=>field.FieldType==typeof(byte[])),"descriptor retains no DDS array: "+type.Name);
        Console.WriteLine("LOADER CHECKS PASS: "+checks+"; actual helper compiled; source adapter fixture; native boundaries declared; visual acceptance pending");
    }

    private static void HappyPage()
    {
        PageSpec page=Page("happy");int before=UnityEngine.Object.NativeCalls;
        FrameArt first=Frame(page,"happy-0"),second=Frame(page,"happy-1");
        var alias=new[]{first,first};
        Check(UnityEngine.Object.NativeCalls==before,"metadata performs no Unity work");
        int uploads=SHCDESE.Extensions.TextureExtensions.Calls;
        Sprite sprite=DeferredArt.GetSprite(first,null);Material[] materials=DeferredArt.GetMaterials(first,null);
        Check(SHCDESE.Extensions.TextureExtensions.Calls==uploads+2,"first getter exactly two compressed uploads");
        Check(ReferenceEquals(alias[0],alias[1])&&ReferenceEquals(alias[0],first),"wrapper aliases unchanged");
        Check(sprite.texture.format==TextureFormat.BC7&&sprite.texture.mipmapCount==1&&!sprite.texture.isReadable,"BC7 nonreadable single-mip colour");
        Check(sprite.texture.name=="happy"&&sprite.texture.Kept&&sprite.texture.hideFlags==HideFlags.HideAndDontSave&&
            sprite.texture.filterMode==FilterMode.Point&&sprite.texture.wrapMode==TextureWrapMode.Clamp,"texture original name/filter/wrap/persistence");
        Check(sprite.rect.x==1&&sprite.rect.y==2&&sprite.rect.width==4&&sprite.rect.height==6,"original logical frame rectangle unchanged by top/right padding");
        Check(sprite.pivot.x==0.25f&&sprite.pivot.y==0.75f&&sprite.pixelsPerUnit==22.5f&&sprite.mesh==SpriteMeshType.FullRect&&sprite.extrude==0,"original pivot scale mesh extrusion");
        Texture2D mask=(Texture2D)materials[0].GetTexture("_TeamMask");
        Check(mask.format==TextureFormat.DXT5&&!mask.isReadable&&mask.mipmapCount==1,"BC3 alpha mask preserved");
        Check(DdsTexture.PayloadBytes(sprite.texture)+DdsTexture.PayloadBytes(mask)==192,"cache accounts separate compressed colour and mask payloads");
        Check(materials.Length==7,"sprite first access publishes all seven materials");
        for(int level=0;level<7;level++)
        {
            Check(ReferenceEquals(materials[level].GetTexture("_TeamMask"),mask),"mask binding "+level);
            Check(materials[level].GetFloat("_SpriteCutoff")== (level==0?0f:(level+4f)/20f),"cutoff "+level);
            Check(materials[level].name=="happy_chop"+level&&materials[level].Kept,"material name/lifetime "+level);
        }
        var calls=ByzantineTeamHeraldry.StandingPreview.Calls;string directory=Path.GetDirectoryName(page.ColourPath);
        Check(calls[calls.Count-4]=="context:"+directory&&calls[calls.Count-3]=="capture:happy"&&
            calls[calls.Count-2]=="context:"+directory&&calls[calls.Count-1]=="capture:happy_m","each DDS capture follows its own context immediately");
        var digests=ByzantineTeamHeraldry.SpriteArtwork.Digests;
        Check(digests[digests.Count-2]==page.ColourHash&&digests[digests.Count-1]==page.MaskHash,"heraldry receives migrated DDS byte identities");
        long reads=DdsTexture.GetStatistics().FileReads;
        Sprite sibling=DeferredArt.GetSprite(second,null);
        Check(ReferenceEquals(sibling.texture,sprite.texture)&&DdsTexture.GetStatistics().FileReads==reads,"sibling demand does not reread/reupload page");
        DeferredArt.ReleaseFrames(new[]{first,first});
        Check(!sprite.texture.Destroyed&&!mask.Destroyed&&!sibling.Destroyed,"alias release retains page for sibling owner");
        DeferredArt.ReleaseFrames(new[]{second});
        Check(sprite.texture.Destroyed&&mask.Destroyed&&materials.All(value=>value.Destroyed)&&sibling.Destroyed,"last descriptor destroys all owned native objects");
        int destroys=UnityEngine.Object.DestroyCalls;DeferredArt.ReleaseFrames(new[]{first,second});
        Check(UnityEngine.Object.DestroyCalls==destroys&&DeferredArt.IsDeferred(first)&&!DeferredArt.IsUsable(first),"released tombstones prevent resurrection and repeated destruction");
    }

    private static void HeaderChecks()
    {
        foreach(uint format in new uint[]{71,77,98})
        {
            byte[] bytes=Dds(dxgi:format);DdsInfo info=DdsHeader.Validate(bytes,bytes.Length,"valid");
            Check(info.Width==8&&info.Height==12&&info.HeaderBytes==148,"DX10 supported UNORM header "+format);
        }
        foreach(uint code in new uint[]{0x31545844,0x35545844})
        { byte[] bytes=Dds(fourCC:code);Check(DdsHeader.Validate(bytes,bytes.Length,"legacy").HeaderBytes==128,"legacy supported header "+code); }
        var cases=new Dictionary<int,uint> {
            {0,0},{4,123},{8,0x1007},{12,0},{16,7},{20,1},{24,2},{28,2},{32,1},{76,31},
            {80,0x40},{84,0x33545844},{88,32},{92,255},{108,0x401008},{112,0x200},{116,1},
            {120,1},{124,1},{128,99},{132,4},{136,4},{140,2},{144,2}
        };
        foreach(var item in cases)
        {
            byte[] bytes=Dds();U32(bytes,item.Key,item.Value);
            Check(Error(()=>DdsHeader.Validate(bytes,bytes.Length,"bad")) is InvalidDataException,"reject header mutation offset "+item.Key);
        }
        foreach(uint depth in new uint[]{0,1})
        {
            byte[] bytes=Dds();U32(bytes,24,depth);
            Check(DdsHeader.Validate(bytes,bytes.Length,"2D depth").Width==8,"unused 2D depth accepted: "+depth);
            foreach(var forbidden in new[]{new KeyValuePair<int,uint>(8,0x881007),new KeyValuePair<int,uint>(112,0x200000)})
            {
                byte[] invalid=(byte[])bytes.Clone();U32(invalid,forbidden.Key,forbidden.Value);
                Check(Error(()=>DdsHeader.Validate(invalid,invalid.Length,"3D layout")) is InvalidDataException,
                    "2D depth never permits depth flag or volume caps: "+depth+"/"+forbidden.Key);
            }
        }
        byte[] good=Dds();
        Check(Error(()=>DdsHeader.Validate(null,0,"null")) is InvalidDataException,"null DDS refused");
        Check(Error(()=>DdsHeader.Validate(new byte[127],127,"short")) is InvalidDataException,"base header truncation refused");
        Check(Error(()=>DdsHeader.Validate(good.Take(147).ToArray(),good.Length,"dx10 short")) is InvalidDataException,"DX10 header truncation refused");
        Check(Error(()=>DdsHeader.Validate(good,good.Length-1,"short payload")) is InvalidDataException,"payload truncation refused");
        Check(Error(()=>DdsHeader.Validate(good,good.Length+1,"trailing")) is InvalidDataException,"payload trailer refused");
        var tuple=DdsHeader.Size(good.Take(148).ToArray(),"prefix");
        Check(tuple.Item1==8&&tuple.Item2==12,"Size prefix ABI physical dimensions");
        using(var stream=new ShortReads(good,3))
            Check(DdsHeader.ReadPrefix(stream).SequenceEqual(good.Take(148)),"header reader handles short stream reads");
    }

    private static void HashAndPrefixChecks()
    {
        PageSpec page=Page("verify");byte[] original=File.ReadAllBytes(page.ColourPath);
        byte[] prefix=DdsHeader.ReadPrefix(page.ColourPath);
        Check(prefix.Length==148&&prefix.SequenceEqual(original.Take(148)),"ReadPrefix returns header only and preserves bytes");
        byte[] verified=DdsTexture.ReadVerified(page.ColourPath,page.ColourHash.ToLowerInvariant(),8,12);
        Check(verified.SequenceEqual(original),"FastHash verification accepts exact DDS bytes case insensitively");
        byte[] originalCopy=(byte[])verified.Clone();Texture2D texture=DdsTexture.Upload(verified,8,12,"direct");
        Check(ReferenceEquals(SHCDESE.Extensions.TextureExtensions.LastInput,verified)&&verified.SequenceEqual(originalCopy),"same compressed buffer uploaded without row/alpha changes");
        Check(verified[148]==240&&verified[149]==16&&verified[148+32]!=verified[148],"asymmetric row/fractional-alpha fixture unchanged at upload boundary");
        UnityEngine.Object.Destroy(texture);
        int calls=SHCDESE.Extensions.TextureExtensions.Calls;original[original.Length-1]^=1;File.WriteAllBytes(page.ColourPath,original);
        Check(Error(()=>DdsTexture.ReadVerified(page.ColourPath,page.ColourHash,8,12)) is InvalidDataException,"changed DDS payload hash refused");
        Check(SHCDESE.Extensions.TextureExtensions.Calls==calls,"failed integrity does no upload");
        Check(Error(()=>DdsTexture.ReadVerified(page.ColourPath,"broken",8,12)) is InvalidDataException,"malformed declared hash refused");
        Check(Error(()=>DdsTexture.ReadVerified(page.MaskPath,page.MaskHash,4,12)) is InvalidDataException,"expected dimensions mismatch refused before allocation/upload");
        File.WriteAllBytes(page.ColourPath,original.Take(original.Length-1).ToArray());
        Check(Error(()=>DdsHeader.ReadPrefix(page.ColourPath)) is InvalidDataException,"preflight reads header but rejects truncated file length");
    }

    private static void PayloadAccounting()
    {
        foreach(TextureFormat format in new[]{TextureFormat.DXT1,TextureFormat.DXT5,TextureFormat.BC7})
        {
            long expected=format==TextureFormat.DXT1?48:96;
            Check(DdsHeader.PayloadBytes(format,8,12)==expected,"physical single-mip payload formula: "+format);
            var texture=new Texture2D(8,12,format,false);
            Check(DdsTexture.PayloadBytes(texture)==expected,"actual texture payload accounting: "+format);
            UnityEngine.Object.Destroy(texture);
        }
        Check(DdsHeader.PayloadBytes(TextureFormat.BC7,4096,4096)+DdsHeader.PayloadBytes(TextureFormat.DXT5,4096,4096)==32L*1024*1024,
            "4096 colour and fractional-alpha BC3 mask use32MiB, independent of unchanged cache budget");
        Check(DdsHeader.PayloadBytes(TextureFormat.BC7,8,12)+DdsHeader.PayloadBytes(TextureFormat.DXT1,8,12)==144,
            "mixed colour and BC1 mask payloads never hardcode equal sizes");
        Check(Error(()=>DdsHeader.PayloadBytes(TextureFormat.RGBA32,8,12)) is InvalidDataException,"uncompressed format cannot enter DDS cache accounting");
        Check(Error(()=>DdsHeader.PayloadBytes(TextureFormat.BC7,7,12)) is InvalidDataException,"nonaligned dimensions cannot enter DDS cache accounting");
        Check(Error(()=>DdsHeader.PayloadBytes(TextureFormat.BC7,0,12)) is InvalidDataException,"zero dimensions cannot enter DDS cache accounting");
        Check(Error(()=>DdsTexture.PayloadBytes(null)) is ArgumentNullException,"null texture cannot enter DDS cache accounting");
        var mip=new Texture2D(8,12,TextureFormat.BC7,true);
        Check(Error(()=>DdsTexture.PayloadBytes(mip)) is InvalidDataException,"unexpected mip chain cannot undercount cache payload");
        UnityEngine.Object.Destroy(mip);
    }

    private static void UploadFailures()
    {
        byte[] bytes=Dds();
        foreach(string mode in new[]{"null","throw","dimensions","format","mips","readable"})
        {
            SHCDESE.Extensions.TextureExtensions.Mode=mode;
            int allocated=UnityEngine.Object.Allocated.Count;
            Error(()=>DdsTexture.Upload(bytes,8,12,"failure-"+mode));
            Check(UnityEngine.Object.Allocated.Skip(allocated).All(value=>value.Destroyed),"factory rolls back returned native resources: "+mode);
        }
        SHCDESE.Extensions.TextureExtensions.Mode=null;int uploads=SHCDESE.Extensions.TextureExtensions.Calls;
        SystemInfo.Supported=false;
        Check(Error(()=>DdsTexture.Upload(bytes,8,12,"unsupported")) is NotSupportedException,"unsupported compressed GPU format refuses");
        Check(SHCDESE.Extensions.TextureExtensions.Calls==uploads,"unsupported format makes no uploader call");SystemInfo.Supported=true;
        SystemInfo.maxTextureSize=4;Error(()=>DdsTexture.Upload(bytes,8,12,"limit"));
        Check(SHCDESE.Extensions.TextureExtensions.Calls==uploads,"hardware dimensions refused before uploader");SystemInfo.maxTextureSize=16384;
        int start=UnityEngine.Object.Allocated.Count;Faults.KeepName="keep-failure";
        Error(()=>DdsTexture.Upload(bytes,8,12,"keep-failure"));Faults.Clear();
        Check(UnityEngine.Object.Allocated.Skip(start).All(value=>value.Destroyed),"post-upload persistence failure destroys texture");
    }

    private static void PageFailures()
    {
        foreach(string fault in new[]{"missing-mask","invalid-mask","hash-mask","capture","material","sprite","keep"})
        {
            PageSpec page=Page(fault);FrameArt frame=Frame(page,fault+"-frame");
            if(fault=="missing-mask")File.Move(page.MaskPath,page.MaskPath+".absent");
            if(fault=="invalid-mask") { var bytes=File.ReadAllBytes(page.MaskPath);U32(bytes,112,0x200);File.WriteAllBytes(page.MaskPath,bytes);page.MaskHash=Hash(bytes); }
            if(fault=="hash-mask") { var bytes=File.ReadAllBytes(page.MaskPath);bytes[bytes.Length-1]^=1;File.WriteAllBytes(page.MaskPath,bytes); }
            if(fault=="capture")Faults.CaptureName=page.Label+"_m";
            if(fault=="material")Faults.MaterialLevel=3;
            if(fault=="sprite")Faults.Sprite=true;
            if(fault=="keep")Faults.KeepName=page.Label+"_m";
            int start=UnityEngine.Object.Allocated.Count;Exception first=Error(()=>DeferredArt.GetSprite(frame,null));
            Faults.Clear();DdsStatistics stats=DdsTexture.GetStatistics();int uploads=SHCDESE.Extensions.TextureExtensions.Calls;
            Check(UnityEngine.Object.Allocated.Skip(start).All(value=>value.Destroyed),"page rolls back all partial resources: "+fault);
            Check(!DeferredArt.IsUsable(frame),"terminal page guard suppresses renderer retries: "+fault);
            Check(ReferenceEquals(first,Error(()=>DeferredArt.GetSprite(frame,null)))&&ReferenceEquals(first,Error(()=>DeferredArt.GetMaterials(frame,null))),"memoized failure from both getters: "+fault);
            Check(DdsTexture.GetStatistics().FileReads==stats.FileReads&&SHCDESE.Extensions.TextureExtensions.Calls==uploads,"failed page does no repeated read/upload: "+fault);
            DeferredArt.ReleaseFrames(new[]{frame});
        }
    }

    private static void ThreadAndLifetime()
    {
        PageSpec page=Page("thread");FrameArt frame=Frame(page,"thread-frame");long reads=DdsTexture.GetStatistics().FileReads;
        Exception wrong=Task.Run(()=>Error(()=>DeferredArt.GetSprite(frame,null))).Result;
        Check(wrong is InvalidOperationException&&DdsTexture.GetStatistics().FileReads==reads,"wrong-thread access refuses before file/native work");
        Sprite sprite=DeferredArt.GetSprite(frame,null);Material[] materials=DeferredArt.GetMaterials(frame,null);
        Material original=materials[0],foreign=new Material(page.Shader);materials[0]=foreign;
        Error(()=>DeferredArt.GetSprite(frame,null));
        Check(original.Destroyed&&!foreign.Destroyed&&sprite.Destroyed,"array substitution destroys only owned originals");
        DeferredArt.ReleaseFrames(new[]{frame});UnityEngine.Object.Destroy(foreign);
        page=Page("untouched");frame=Frame(page,"untouched-frame");reads=DdsTexture.GetStatistics().FileReads;
        int calls=UnityEngine.Object.NativeCalls;DeferredArt.ReleaseFrames(new[]{frame});
        Check(DdsTexture.GetStatistics().FileReads==reads&&UnityEngine.Object.NativeCalls==calls,"untouched release never realizes DDS");
        Check(DeferredArt.GetSprite(new FrameArt(null,null),null)==null,"legacy unknown wrapper remains unchanged");
    }

    private sealed class ShortReads : MemoryStream
    {
        private readonly int maximum;
        public ShortReads(byte[] bytes,int max):base(bytes) { maximum=max; }
        public override int Read(byte[] bytes,int offset,int count) { return base.Read(bytes,offset,Math.Min(count,maximum)); }
    }
}
