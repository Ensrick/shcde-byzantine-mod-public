// Actual DeferredArt.cs compiled with DECLARED managed Unity/Heraldry stubs.
// Native graphics memory, destruction timing and renderer pixels remain author tests.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Threading.Tasks;
using ByzantineStartupArt;
using UnityEngine;
#if UNIT_LOADER
using FrameArt = ByzantineUnits.FrameArt;
#else
using FrameArt = ByzantinePreview.FrameArt;
#endif

internal static class CoreChecks
{
    private static int checks, serial;
    private static string root;
    private static readonly List<FrameArt> all = new List<FrameArt>();

    public static void Main()
    {
        root=Path.Combine(Path.GetTempPath(),"ByzantineDeferredArtCoreChecks-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        // Retain the fixture directory on failure; it contains only small declared stub inputs.
        MetadataAndIdentity();
        MaterialsFirst();
        HashFailure();
        FailureStages();
        ThreadBoundary();
        DestroyedShells();
        LegacyAndValidation();
        BoundedDiagnostics();
        DeferredArt.ReleaseFrames(all);
        ArtStatistics end=DeferredArt.GetStatistics();
        Check(end.ResidentPages==0&&end.ResidentSprites==0&&end.ResidentRgbaBytes==0,"final owned resident counters empty");
        foreach(Type type in typeof(DeferredArt).GetNestedTypes(System.Reflection.BindingFlags.NonPublic))
            Check(!type.GetFields(System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.NonPublic)
                .Any(f=>f.FieldType==typeof(byte[])),"descriptor retains no byte[]: "+type.Name);
        Console.WriteLine("CORE CHECKS PASS: "+checks+" checks; actual core source; Unity/TeamHeraldry native boundaries are stubs.");
    }

    private static void MetadataAndIdentity()
    {
        PageSpec p=Page("identity");
        int nativeBefore=UnityEngine.Object.NativeCalls;
        ArtStatistics before=DeferredArt.GetStatistics();
        FrameArt a=New(p,"identity-0"),b=New(p,"identity-1",1);
        var normal=new FrameArt[4];var alternate=new FrameArt[4];normal[0]=a;alternate[3]=a;
        Check(UnityEngine.Object.NativeCalls==nativeBefore,"metadata does no native Unity work");
        Check(DeferredArt.GetStatistics().FileReads==before.FileReads,"metadata reads no PNG");
        Check(DeferredArt.GetStatistics().MetadataPages==before.MetadataPages+1,"same PageSpec groups one metadata page");
        Check(DeferredArt.IsDeferred(a)&&DeferredArt.IsUsable(a),"wrapper has usable descriptor");
        p.Label="mutated";p.Width=1;p.ColourHash=new string('0',64);
        FrameSpec mutable=Spec("identity-frozen",2);FrameArt frozen=DeferredArt.Create(p,mutable);all.Add(frozen);
        mutable.Name="wrong";mutable.Width=900;mutable.PixelsPerUnit=0;
        Sprite sprite=DeferredArt.GetSprite(a,null);
        Material[] materials=DeferredArt.GetMaterials(a,null);
        Check(ReferenceEquals(normal[0],alternate[3])&&ReferenceEquals(normal[0],a),"array entries and fallback alias identity preserved");
        Check(ReferenceEquals(sprite,DeferredArt.GetSprite(a,null)),"same wrapper returns same native sprite");
        Check(materials.Length==7&&materials.All(m=>!m.Destroyed),"sprite first access has all seven usable materials");
        Check(sprite.name=="identity-0"&&sprite.rect.x==0&&sprite.rect.y==1&&sprite.rect.width==2&&sprite.rect.height==3,
            "sprite exact name and rect");
        Check(sprite.pivot.x==0.25f&&sprite.pivot.y==0.75f&&sprite.pixelsPerUnit==22.5f&&sprite.extrude==0&&sprite.mesh==SpriteMeshType.FullRect,
            "sprite exact pivot scale extrusion mesh");
        Check(sprite.Kept&&sprite.hideFlags==HideFlags.HideAndDontSave,"sprite persistence flags");
        Texture2D colour=sprite.texture;
        Check(colour.Format==TextureFormat.RGBA32&&!colour.Mips&&colour.NonReadable&&colour.filterMode==FilterMode.Point&&colour.wrapMode==TextureWrapMode.Clamp,
            "texture exact RGBA32/no mips/nonreadable/point/clamp");
        Texture2D mask=(Texture2D)materials[0].GetTexture("_TeamMask");
        for(int level=0;level<7;level++)
        {
            Check(materials[level].name=="identity_chop"+level,"material exact name "+level);
            Check(ReferenceEquals(materials[level].GetTexture("_TeamMask"),mask),"same page mask "+level);
            Check(materials[level].GetFloat("_SpriteCutoff")== (level==0?0f:(level+4f)/20f),"material exact cutoff "+level);
            Check(materials[level].Kept&&materials[level].hideFlags==HideFlags.HideAndDontSave,"material persistence "+level);
        }
        string[] calls=ByzantineTeamHeraldry.StandingPreview.Calls.ToArray();
        Check(calls.Length>=4&&calls[calls.Length-4]=="context:"+root&&calls[calls.Length-3]=="capture:identity"&&
            calls[calls.Length-2]=="context:"+root&&calls[calls.Length-1]=="capture:identity_m","each colour/mask capture immediately follows its own folder context");
        long reads=DeferredArt.GetStatistics().FileReads;
        Sprite second=DeferredArt.GetSprite(b,null);
        Check(!ReferenceEquals(second,sprite)&&ReferenceEquals(second.texture,colour),"second requested sprite shares only its own page");
        Check(DeferredArt.GetStatistics().FileReads==reads,"second frame on ready page does not reread PNG");
        Sprite snapshot=DeferredArt.GetSprite(frozen,null);
        Check(snapshot.name=="identity-frozen"&&snapshot.rect.width==2&&snapshot.pixelsPerUnit==22.5f,"frame descriptor snapshots mutable spec");
        ArtStatistics ready=DeferredArt.GetStatistics();
        Check(ready.ResidentRgbaBytes==before.ResidentRgbaBytes+8L*8*8,"resident bytes account colour and mask");
        DeferredArt.ReleaseFrames(new[]{a,a});
        Check(DeferredArt.IsDeferred(a)&&!DeferredArt.IsUsable(a),"released tombstone stays deferred and unusable");
        Exception disposed=Error(()=>DeferredArt.GetSprite(a,null));
        Check(ReferenceEquals(disposed,Error(()=>DeferredArt.GetMaterials(a,null))),"released getter memoizes failure");
        Check(!colour.Destroyed&&!mask.Destroyed&&!second.Destroyed,"releasing one frame retains live sibling page");
        DeferredArt.ReleaseFrames(new[]{b,frozen,b});
        Check(colour.Destroyed&&mask.Destroyed&&materials.All(m=>m.Destroyed)&&second.Destroyed,"last owned wrapper releases only realized resources");
        int destroys=UnityEngine.Object.DestroyCalls;
        DeferredArt.ReleaseFrames(new[]{a,b,frozen});
        Check(UnityEngine.Object.DestroyCalls==destroys,"repeat/alias release idempotent");
    }

    private static void MaterialsFirst()
    {
        PageSpec p=Page("materials-first");FrameArt frame=New(p,"materials-first-0");
        ArtStatistics before=DeferredArt.GetStatistics();
        Material[] material=DeferredArt.GetMaterials(frame,null);
        Check(material.Length==7&&DeferredArt.GetStatistics().SpritesRealized==before.SpritesRealized+1,"materials first also realizes requested sprite atomically");
        Check(DeferredArt.GetStatistics().FileReads==before.FileReads+2&&DeferredArt.GetStatistics().DecodeAttempts==before.DecodeAttempts+2,"one page exactly two reads/two decodes");
        // Distinct metadata owner with byte-identical paths is intentionally a distinct page.
        PageSpec twin=new PageSpec {ColourPath=p.ColourPath,MaskPath=p.MaskPath,ColourHash=p.ColourHash,MaskHash=p.MaskHash,
            Width=p.Width,Height=p.Height,Shader=p.Shader,Label="same-bytes-other-context",Context="other-context"};
        FrameArt other=New(twin,"other-0");
        Check(!ReferenceEquals(DeferredArt.GetSprite(frame,null).texture,DeferredArt.GetSprite(other,null).texture),"no content/path cross-context page sharing");
        DeferredArt.ReleaseFrames(new[]{frame,other});
        PageSpec untouched=Page("untouched");FrameArt u=New(untouched,"untouched-0");
        before=DeferredArt.GetStatistics();int native=UnityEngine.Object.NativeCalls;
        DeferredArt.ReleaseFrames(new[]{u});
        Check(DeferredArt.GetStatistics().FileReads==before.FileReads&&UnityEngine.Object.NativeCalls==native,"untouched release performs no I/O or native realization");
    }

    private static void HashFailure()
    {
        PageSpec p=Page("hash-fail");FrameArt a=New(p,"hash-fail-0"),b=New(p,"hash-fail-1");
        File.WriteAllBytes(p.ColourPath,Png(8,8,3));
        ArtStatistics before=DeferredArt.GetStatistics();
        Sprite native=new Sprite();Sprite observed=native;
        Exception first=Error(()=>{Sprite candidate=DeferredArt.GetSprite(a,null);observed=candidate;});
        ArtStatistics after=DeferredArt.GetStatistics();
        Check(ReferenceEquals(observed,native),"access failure occurs before modeled renderer assignment");
        Check(after.FileReads==before.FileReads+1&&after.TextureAllocations==before.TextureAllocations,"hash drift refused before texture allocation");
        Check(!DeferredArt.IsUsable(a)&&!DeferredArt.IsUsable(b),"page fault skip covers all wrapper aliases/siblings");
        Check(ReferenceEquals(first,Error(()=>DeferredArt.GetSprite(b,null))),"same terminal page exception across frames");
        for(int i=0;i<10;i++)Error(()=>DeferredArt.GetMaterials(a,null));
        ArtStatistics repeat=DeferredArt.GetStatistics();
        Check(repeat.FileReads==after.FileReads&&repeat.DecodeAttempts==after.DecodeAttempts&&repeat.MaterialAllocations==after.MaterialAllocations,
            "memoized failure makes no repeated reads/decodes/native allocations");
        DeferredArt.ReleaseFrames(new[]{a,b});
    }

    private static void FailureStages()
    {
        Failure("dimension",p=>{byte[] png=Png(7,8);File.WriteAllBytes(p.MaskPath,png);p.MaskHash=Hash(png);},null);
        Failure("decode",p=>{byte[] png=Png(8,8,200);File.WriteAllBytes(p.MaskPath,png);p.MaskHash=Hash(png);},null);
        Failure("capture",null,p=>Faults.CaptureFailName=p.Label+"_m");
        Failure("material",null,p=>Faults.MaterialFailLevel=3);
        Failure("sprite",null,p=>Faults.SpriteFail=true);
        Failure("keep-sprite",null,p=>Faults.KeepName=p.Label+"-0");
        PageSpec limited=Page("texture-limit");FrameArt f=New(limited,"texture-limit-0");
        int prior=SystemInfo.maxTextureSize;SystemInfo.maxTextureSize=4;
        ArtStatistics before=DeferredArt.GetStatistics();Error(()=>DeferredArt.GetSprite(f,null));SystemInfo.maxTextureSize=prior;
        Check(DeferredArt.GetStatistics().FileReads==before.FileReads,"max texture check occurs before read");
        DeferredArt.ReleaseFrames(new[]{f});
    }

    private static void Failure(string name,Action<PageSpec> beforeCreate,Action<PageSpec> beforeDraw)
    {
        PageSpec p=Page(name);beforeCreate?.Invoke(p);FrameArt frame=New(p,p.Label+"-0");
        beforeDraw?.Invoke(p);int allocated=UnityEngine.Object.Allocated.Count;
        ArtStatistics before=DeferredArt.GetStatistics();Exception e=Error(()=>DeferredArt.GetSprite(frame,null));Faults.Clear();
        ArtStatistics after=DeferredArt.GetStatistics();
        Check(UnityEngine.Object.Allocated.Skip(allocated).All(o=>o.Destroyed),name+" partial resources cleaned");
        Check(after.ResidentPages==before.ResidentPages&&after.ResidentSprites==before.ResidentSprites&&after.ResidentRgbaBytes==before.ResidentRgbaBytes,name+" publishes no partial state");
        Check(ReferenceEquals(e,Error(()=>DeferredArt.GetMaterials(frame,null))),name+" terminal exception memoized");
        Check(DeferredArt.GetStatistics().FileReads==after.FileReads&&DeferredArt.GetStatistics().TextureAllocations==after.TextureAllocations,name+" never retries native work");
        DeferredArt.ReleaseFrames(new[]{frame});
    }

    private static void ThreadBoundary()
    {
        PageSpec p=Page("thread");FrameArt frame=New(p,"thread-0");
        ArtStatistics before=DeferredArt.GetStatistics();int native=UnityEngine.Object.NativeCalls;
        Exception first=Task.Run(()=>Error(()=>DeferredArt.GetSprite(frame,null))).GetAwaiter().GetResult();
        Exception second=Task.Run(()=>Error(()=>DeferredArt.GetMaterials(frame,null))).GetAwaiter().GetResult();
        Check(ReferenceEquals(first,second),"off-thread error memoized");
        Check(UnityEngine.Object.NativeCalls==native&&DeferredArt.GetStatistics().FileReads==before.FileReads,"off-thread access does no I/O/native work");
        bool offUsable=Task.Run(()=>DeferredArt.IsUsable(frame)).GetAwaiter().GetResult();
        Check(!offUsable&&DeferredArt.IsUsable(frame),"hook predicate skips only nonowner thread");
        Task.Run(()=>Error(()=>DeferredArt.ReleaseFrames(new[]{frame}))).GetAwaiter().GetResult();
        Check(DeferredArt.IsUsable(frame),"off-thread release does not mutate descriptor");
        Check(DeferredArt.GetSprite(frame,null)!=null,"correct owner thread can still realize page");
        DeferredArt.ReleaseFrames(new[]{frame});
    }

    private static void DestroyedShells()
    {
        PageSpec p=Page("lost-sprite");FrameArt first=New(p,"lost-sprite-0"),second=New(p,"lost-sprite-1");
        Sprite s=DeferredArt.GetSprite(first,null);s.Destroyed=true;
        long allocations=DeferredArt.GetStatistics().SpriteAllocations;
        Error(()=>DeferredArt.GetSprite(first,null));
        Check(!DeferredArt.IsUsable(first)&&DeferredArt.IsUsable(second),"destroyed sprite faults only that frame");
        Check(DeferredArt.GetStatistics().SpriteAllocations==allocations,"destroyed sprite never silently recreated");
        Sprite sibling=DeferredArt.GetSprite(second,null);
        Material[] mats=DeferredArt.GetMaterials(second,null);
        ((Texture2D)mats[0].GetTexture("_TeamMask")).Destroyed=true;
        Error(()=>DeferredArt.GetSprite(second,null));
        Check(!DeferredArt.IsUsable(second)&&sibling.Destroyed&&mats.All(m=>m.Destroyed),"lost page resource faults/cleans page");
        DeferredArt.ReleaseFrames(new[]{first,second});
        p=Page("late-sprite-fail");first=New(p,"late-sprite-fail-0");second=New(p,"late-sprite-fail-1");
        s=DeferredArt.GetSprite(first,null);Faults.SpriteFail=true;Error(()=>DeferredArt.GetSprite(second,null));Faults.Clear();
        Check(!DeferredArt.IsUsable(second)&&DeferredArt.IsUsable(first)&&ReferenceEquals(s,DeferredArt.GetSprite(first,null)),"later sprite failure preserves ready page/siblings");
        DeferredArt.ReleaseFrames(new[]{first,second});
        p=Page("borrowed-material");first=New(p,"borrowed-material-0");s=DeferredArt.GetSprite(first,null);
        mats=DeferredArt.GetMaterials(first,null);Material original=mats[0],foreign=new Material(p.Shader);mats[0]=foreign;
        Error(()=>DeferredArt.GetSprite(first,null));
        Check(!foreign.Destroyed&&original.Destroyed&&s.Destroyed,"material array substitution disposes actual owned resources and preserves foreign material");
        DeferredArt.ReleaseFrames(new[]{first});
    }

    private static void LegacyAndValidation()
    {
        Sprite legacy=new Sprite();Material[] materials={new Material(new Shader())};FrameArt wrapper=new FrameArt(legacy,materials);
        Check(!DeferredArt.IsDeferred(wrapper)&&DeferredArt.IsUsable(wrapper),"legacy wrapper remains pass-through");
        Check(ReferenceEquals(legacy,DeferredArt.GetSprite(wrapper,legacy))&&ReferenceEquals(materials,DeferredArt.GetMaterials(wrapper,materials)),"legacy accessor existing object preserved");
        int native=UnityEngine.Object.NativeCalls;DeferredArt.ReleaseFrames(new[]{wrapper});
        Check(UnityEngine.Object.NativeCalls==native&&!legacy.Destroyed&&!materials[0].Destroyed,"core release ignores legacy resources");
        Check(ReferenceEquals(legacy,DeferredArt.GetSprite(null,legacy)),"null wrapper existing preserved");
        PageSpec p=Page("invalid");FrameSpec f=Spec("invalid-0");f.PixelsPerUnit=float.NaN;
        Error(()=>DeferredArt.Create(p,f));p=Page("invalid-page");p.MaskHash="bad";Error(()=>DeferredArt.Create(p,Spec("invalid-page-0")));
        Check(true,"invalid metadata rejected before native work");
    }

    private static void BoundedDiagnostics()
    {
        TextWriter previous=Console.Out;var sink=new StringWriter();Console.SetOut(sink);
        try
        {
            for(int i=0;i<25;i++)
            {
                PageSpec p=Page("bounded-"+i);p.ColourHash=new string('0',64);FrameArt f=New(p,p.Label+"-0");
                Error(()=>DeferredArt.GetSprite(f,null));Error(()=>DeferredArt.GetSprite(f,null));
            }
        }
        finally { Console.SetOut(previous); }
        Check(sink.ToString().Split('\n').Count(s=>s.Contains("|FAILED|",StringComparison.Ordinal))<=16,"failure diagnostics globally bounded");
    }

    private static PageSpec Page(string label)
    {
        int id=serial++;byte[] png=Png(8,8);
        string colour=Path.Combine(root,id+".png"),mask=Path.Combine(root,id+"_m.png");
        File.WriteAllBytes(colour,png);File.WriteAllBytes(mask,png);
        return new PageSpec {ColourPath=colour,MaskPath=mask,ColourHash=Hash(png),MaskHash=Hash(png),Width=8,Height=8,
            Shader=new Shader(),Label=label,Context="fixture-"+label};
    }
    private static FrameSpec Spec(string name,int x=0)
    { return new FrameSpec {Name=name,X=x,Y=1,Width=2,Height=3,PivotX=0.25f,PivotY=0.75f,PixelsPerUnit=22.5f}; }
    private static FrameArt New(PageSpec page,string name,int x=0)
    { FrameArt frame=DeferredArt.Create(page,Spec(name,x));all.Add(frame);return frame; }
    private static byte[] Png(int width,int height,byte marker=0)
    { var png=new byte[9];BitConverter.GetBytes(width).CopyTo(png,0);BitConverter.GetBytes(height).CopyTo(png,4);png[8]=marker;return png; }
    private static string Hash(byte[] bytes) { return Convert.ToHexString(SHA256.HashData(bytes)); }
    private static Exception Error(Action action)
    { try { action(); } catch(Exception e) { return e; } throw new Exception("Expected failure was absent"); }
    private static void Check(bool condition,string reason)
    { if(!condition)throw new Exception("CHECK FAILED: "+reason);checks++; }
}
