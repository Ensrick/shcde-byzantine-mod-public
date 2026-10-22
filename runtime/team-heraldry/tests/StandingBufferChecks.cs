using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;
using SE=SHCDESE.Extensions.TextureExtensions;

internal static class StandingBufferChecks
{
    private const BindingFlags Private=BindingFlags.Static|BindingFlags.NonPublic;
    private static int checks; private static string root;
    private static byte[] a,b,mask,source,white;
    private static void Check(bool v,string label){checks++;if(!v)throw new InvalidOperationException("CHECK FAILED: "+label);}
    private static string Hash(byte[] data){return Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();}
    private static byte[] Dds(byte seed,int w=8,int h=8)
    {
        int payload=w/4*(h/4)*8;byte[] d=new byte[128+payload];
        void U(int p,uint n){Array.Copy(BitConverter.GetBytes(n),0,d,p,4);}
        U(0,0x20534444);U(4,124);U(8,0x81007);U(12,(uint)h);U(16,(uint)w);U(20,(uint)payload);
        U(24,1);U(28,1);U(76,32);U(80,4);U(84,0x31545844);U(108,0x1000);
        for(int i=128;i<d.Length;i++)d[i]=(byte)(i*37+seed);return d;
    }
    private static string FileName(string n){return Path.Combine(root,n);}
    private static void Setup(string mode)
    {
        root=AppContext.BaseDirectory;a=Dds(1);b=Dds(2);mask=Dds(3);source=Dds(4);white=Dds(5);
        if(mode=="mask-dimensions")mask=Dds(3,12,8);
        File.WriteAllBytes(FileName("colour.dds"),a);File.WriteAllBytes(FileName("mask.dds"),mask);
        File.WriteAllBytes(FileName("white-A.dds"),white);File.WriteAllBytes(FileName("white-B.dds"),Dds(6));
        int pairWidth=mode=="capture-failure"||mode=="gc-failure"?12:8;
        File.WriteAllText(FileName("pairs.tsv"),Hash(a)+"\twhite-A.dds\t"+Hash(white)+"\t"+pairWidth+"\t8\n"+Hash(b)+"\twhite-B.dds\t"+Hash(Dds(6))+"\t8\t8\n");
        File.WriteAllText(FileName("standing-pages.tsv"),"pose\tcolour.dds\t"+Hash(a)+"\tmask.dds\t"+Hash(mask)+"\n");
        File.WriteAllText(FileName("standing-frames.tsv"),string.Concat(Enumerable.Range(0,8).Select(i=>"pose\t"+i+"\t0\t0\t"+(mode=="frame-bounds"?12:4)+"\t4\t0.5\t0.5\n")));
        File.WriteAllText(FileName("standing-rules.tsv"),Hash(source)+"\tstanding-\t0\t7\tpose\tunits/Test/body\n");
        StandingPreview.SetContext("X:/fixture/BepInEx/plugins/Test/units/Test/body");
        var atlas=new Texture2D(8,8,TextureFormat.DXT1,false);
        SpriteArtwork.CaptureBytes(atlas,source); // actual registry/source admission
        if(mode=="colour-hash")File.WriteAllBytes(FileName("colour.dds"),b);
        if(mode=="mask-hash"||mode=="latch")File.WriteAllBytes(FileName("mask.dds"),b);
        if(mode=="mask-upload")SE.FailCall=2;
        if(mode=="mask-contract")SE.InvalidContractCall=2;
        ArtEvidence.Events.Clear();ArtEvidence.ContextObservations=0;
    }
    private static object Page(){return ((IDictionary)typeof(StandingPreview).GetField("pages",Private).GetValue(null))["pose"];}
    private static object Field(object o,string name){return o.GetType().GetField(name,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(o);}
    private static void Ready(object page)
    {
        object[] args={page};
        try{typeof(StandingPreview).GetMethod("Ready",Private).Invoke(null,args);}
        catch(TargetInvocationException e)when(e.InnerException!=null){System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}
        finally{args[0]=null;args=null;}
    }
    private static Exception Error(Action action)
    {try{action();}catch(Exception e){return e;}throw new InvalidOperationException("Expected refusal absent");}
    private static string CapturedPair(Texture2D texture)
    {
        object pair=((IDictionary)typeof(SpriteArtwork).GetField("declared",Private).GetValue(null))[texture];
        return pair==null?null:Path.GetFileName((string)Field(pair,"Path"));
    }
    private static void Success(bool mutate)
    {
        if(mutate)SE.AfterUpload=n=>{if(n==1)File.WriteAllBytes(FileName("colour.dds"),b);};
        object page=Page();Ready(page);SE.ClearReferences();
        var colour=(Texture2D)Field(page,"Colour");var pairedMask=(Texture2D)Field(page,"Mask");
        Check(colour!=null&&pairedMask!=null,"pair published after successful actual capture");
        Check(SE.UploadHashes[0]==Hash(a),"boundary consumed verified A before mutation");
        Console.WriteLine("IDENTITY_JSON="+JsonSerializer.Serialize(new{uploadedHash=SE.UploadHashes[0],verifiedAHash=Hash(a),capturedPair=CapturedPair(colour),fileHash=Hash(File.ReadAllBytes(FileName("colour.dds"))),replacementBHash=Hash(b)}));
        Check(CapturedPair(colour)=="white-A.dds","capture identity equals verified uploaded A even after file replacement");
        Check(DdsTexture.GetStatistics().FileReads==2,"one verified DDS read per colour and mask");
        Check(SE.Calls==2&&colour.Kept&&pairedMask.Kept,"same two validated texture uploads and Keep");
        Check(ArtEvidence.ContextObservations==5,"pair plus two load/upload original context observations");
        int fullReads=ArtEvidence.Events.Count(s=>s.StartsWith("begin:read:",StringComparison.Ordinal));
        Check(fullReads==2||fullReads==3,"finite baseline/candidate read trace");
        // The operator compares unchanged baseline/candidate traces, allowing only
        // the old guarded colour reread triple. Mutation case must always require A.
        Console.WriteLine("TRACE_JSON="+JsonSerializer.Serialize(new{events=ArtEvidence.Events.ToArray(),fullReads,ddsReads=DdsTexture.GetStatistics().FileReads,contexts=ArtEvidence.ContextObservations,pair=CapturedPair(colour)}));
        int reads=ArtEvidence.Events.Count,calls=SE.Calls;Ready(page);
        Check(ArtEvidence.Events.Count==reads&&SE.Calls==calls,"ready page performs no repeated I/O or upload");
    }
    private static void Failure(string mode)
    {
        object page=Page();Exception error=Error(()=>Ready(page));SE.ClearReferences();
        string expectedMessage=mode=="colour-hash"?"Troop DDS does not match its manifest hash: colour.dds":mode=="mask-hash"?"Troop DDS does not match its manifest hash: mask.dds":mode=="mask-dimensions"?"Standing mask dimensions differ":mode=="frame-bounds"?"Standing frame outside page":mode=="capture-failure"?"Heraldry source page dimensions changed":mode=="mask-contract"?"Uploaded troop DDS texture contract changed: ByzantineStanding_R4_mask.dds":"injected-second-upload";
        Check(error.GetType()==(mode=="mask-upload"?typeof(InvalidOperationException):typeof(InvalidDataException))&&error.Message==expectedMessage,"exact intended production refusal stage");
        Check(SE.Calls==(mode=="colour-hash"?0:mode=="mask-hash"?1:2),"exact upload-call boundary for refusal");
        Check(Field(page,"Colour")==null&&Field(page,"Mask")==null,"failed pair is never published");
        var acquired=UnityEngine.Object.Allocated.OfType<Texture2D>().Where(t=>t.name!=null&&t.name.StartsWith("ByzantineStanding_R4_",StringComparison.Ordinal)).ToArray();
        Check(acquired.All(t=>t.Destroyed&&t.DestroyCount==1),"each acquired page texture destroyed once");
        int expected=mode=="colour-hash"?0:mode=="mask-hash"||mode=="mask-upload"||mode=="mask-contract"?1:2;
        Check(acquired.Length==expected,"failure stage has expected acquisition boundary");
        if(mode=="mask-contract")
        {
            var partial=UnityEngine.Object.Allocated.OfType<Texture2D>().Where(t=>t.name==null&&t.width==12).ToArray();
            Check(partial.Length==1&&partial[0].Destroyed&&partial[0].DestroyCount==1,"actual DdsTexture destroys rejected partial mask exactly once");
        }
        bool capture=ArtEvidence.Events.Any(s=>s=="begin:capture:StandingPreview.Ready");
        Check(capture==(mode=="capture-failure"),"capture begins only after all pair validations");
        Console.WriteLine("FAILURE_JSON="+JsonSerializer.Serialize(new{mode,type=error.GetType().Name,message=error.Message,textures=acquired.Length,capture}));
    }
    private static SpriteRenderer Renderer(int face)
    {
        var atlas=UnityEngine.Object.Allocated.OfType<Texture2D>().First(t=>t.name==null&&!t.Destroyed);
        var s=Sprite.Create(atlas,new Rect(0,0,4,4),new Vector2(.5f,.5f),64);s.name="standing-"+face;
        return new SpriteRenderer{sprite=s,sharedMaterial=new Material{cutoff=.3f},color=new Color(1,.823f,.137f,.45f)};
    }
    private static void ApplyParity()
    {
        for(int face=0;face<8;face++)
        {
            var renderer=Renderer(face);Sprite original=renderer.sprite;Material material=renderer.sharedMaterial;
            StandingPreview.Apply(renderer);Check(renderer.sprite!=original,"actual Apply realizes standing face");
            Check(renderer.sprite.pixelsPerUnit==64&&renderer.sprite.rect.width==4&&renderer.sprite.pivot.x==2,"rect pivot PPU retained");
            Check(renderer.sharedMaterial.Mask!=null&&renderer.sharedMaterial.cutoff==.3f&&renderer.color.a==.45f,"mask cutoff alpha retained");
            Check(SpriteArtwork.Normal(renderer.sprite)==original,"actual normalization retains provider source");
            // Yellow companion is warm before comparing repeated-path counters.
            long reads=DdsTexture.GetStatistics().FileReads;int calls=SE.Calls;Sprite warm=renderer.sprite;
            for(int i=0;i<64;i++)StandingPreview.Apply(renderer);
            Check(DdsTexture.GetStatistics().FileReads==reads&&SE.Calls==calls&&renderer.sprite==warm,"warm yellow path has stable I/O upload and identity");
            renderer.color=new Color(.058f,.572f,.831f,.45f);StandingPreview.Apply(renderer);
            Check(renderer.sprite.texture!=warm.texture,"non-yellow resolves normal standing artwork");
            Check(material.Mask==null,"original material unmodified");
        }
    }
    private static void Latch()
    {
        var renderer=Renderer(0);Sprite original=renderer.sprite;Material material=renderer.sharedMaterial;
        StandingPreview.Apply(renderer);Check(renderer.sprite==original&&renderer.sharedMaterial==material,"failure preserves original renderer");
        var failure=(Exception)typeof(StandingPreview).GetField("failure",Private).GetValue(null);
        Check(failure is InvalidDataException&&failure.Message=="Troop DDS does not match its manifest hash: mask.dds","public Apply exact mask-hash failure latch set");
        long reads=DdsTexture.GetStatistics().FileReads;File.WriteAllBytes(FileName("mask.dds"),mask);StandingPreview.Apply(renderer);
        Check(DdsTexture.GetStatistics().FileReads==reads&&renderer.sprite==original,"latched failure does not retry or publish");
    }
    private static void Factory()
    {
        MethodInfo seam=typeof(DdsTexture).GetMethod("LoadWithVerifiedBytes",BindingFlags.Static|BindingFlags.NonPublic);
        Check(seam!=null&&seam.IsAssembly,"unique internal seam exists");SE.KeepInput=true;
        object[] args={FileName("colour.dds"),Hash(a),8,8,"factory",null};
        var texture=(Texture2D)seam.Invoke(null,args);byte[] bytes=(byte[])args[5];
        Check(ReferenceEquals(bytes,SE.LastInput)&&Hash(bytes)==Hash(a),"out buffer is exact verified upload argument");
        Check(texture.width==8&&texture.height==8&&texture.format==TextureFormat.DXT1&&texture.Kept,"factory contract preserved");
        args[5]=null;args=null;bytes=null;texture=null;SE.ClearReferences();
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference[] RealizeAndRelease(bool fail)
    {
        object page=Page();if(fail){Exception e=Error(()=>Ready(page));Check(e is InvalidDataException&&e.Message=="Heraldry source page dimensions changed","GC failure path is actual capture dimension refusal");}else Ready(page);
        SE.ClearReferences();page=null;
        WeakReference[] weak=SE.Inputs.ToArray();SE.Inputs.Clear();return weak;
    }
    private static void Lifetime(bool fail)
    {
        WeakReference[] weak=RealizeAndRelease(fail);
        for(int i=0;i<3;i++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
        Check(weak.Length==2&&weak.All(w=>!w.IsAlive),"verified upload arrays collectible beyond returned actual-class frame");
        foreach(Type t in new[]{typeof(StandingPreview),typeof(SpriteArtwork)}.SelectMany(t=>t.GetNestedTypes(BindingFlags.NonPublic)))
            Check(!t.GetFields(BindingFlags.Instance|BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public).Any(f=>f.FieldType==typeof(byte[])),"no added page/source/cache buffer field");
    }
    public static int Main(string[] args)
    {
        if(args.Length!=1)return 3;string mode=args[0];
        try
        {
            Setup(mode);
            if(mode=="mutation")Success(true);else if(mode=="parity")Success(false);else if(mode=="apply")ApplyParity();
            else if(mode=="latch")Latch();else if(mode=="factory")Factory();else if(mode=="gc-success"||mode=="gc-failure")Lifetime(mode=="gc-failure");
            else if(new[]{"colour-hash","mask-hash","mask-dimensions","frame-bounds","capture-failure","mask-upload","mask-contract"}.Contains(mode))Failure(mode);
            else throw new ArgumentException("unknown fixture");
            Console.WriteLine("FIXTURE_JSON="+JsonSerializer.Serialize(new{mode,checks,result="PASS",freshProcess=true,actualReadyExercised=mode!="factory",actualCaptureBytesSourceAdmission=true,pairCaptureReached=ArtEvidence.Events.Any(s=>s=="begin:capture:StandingPreview.Ready"),simulatedUnitySeAndDiagnostics=true}));return 0;
        }
        catch(Exception e){Console.Error.WriteLine(e);Console.WriteLine("FIXTURE_JSON="+JsonSerializer.Serialize(new{mode,checks,result="FAIL",message=e.Message}));return 2;}
        finally{SE.ClearReferences();}
    }
}
