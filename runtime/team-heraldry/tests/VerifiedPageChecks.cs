using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Threading;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;
using SE = SHCDESE.Extensions.TextureExtensions;

// Actual receipt, read/upload wrapper, capture, standing, header and hashing sources.
// Only canonical RecordingBoundary substitutes Unity/SE/diagnostic transport.
public static class VerifiedPageChecks
{
    private const BindingFlags SP = BindingFlags.Static | BindingFlags.NonPublic;
    private const BindingFlags IP = BindingFlags.Instance | BindingFlags.NonPublic;
    private static int passed, failed, ordinal, unexpected;
    private static string owned, current, bin, ha, hb;
    private static byte[] a, b;
    private static readonly string[] registries = { "pairs.tsv", "standing-pages.tsv", "standing-frames.tsv", "standing-rules.tsv" };
    private static int Main(string[] args)
    {
        Check(args != null && args.Length == 1, "one fresh owned case-directory argument");
        owned = Path.GetFullPath(args[0]); bin = Path.GetDirectoryName(typeof(VerifiedPageChecks).Assembly.Location);
        Check(Path.IsPathRooted(args[0]) && !Directory.Exists(owned) && !File.Exists(owned) &&
            Directory.Exists(Path.GetDirectoryName(owned)), "fresh case directory with existing parent");
        Check(owned.StartsWith(Path.GetDirectoryName(bin) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase),
            "case directory must be under TestWork containing fixture bin");
        foreach (string name in registries) Check(!File.Exists(Path.Combine(bin, name)), "fresh fixture-bin registry namespace");
        Check(typeof(DdsTexture).Assembly.GetName().Name == "ByzantineTeamHeraldry", "real callback owner assembly");
        Directory.CreateDirectory(owned); a = Dds(17); b = Dds(29); ha = Hash(a); hb = Hash(b);
        Case("public_receipt_no_bytes_digest_or_public_constructor", Api);
        Case("invalid_hash_and_missing_file_refuse_before_later_work", ReadInputs);
        Case("actual_header_and_dimensions_refuse_before_sha", HeaderDimensions);
        Case("actual_complete_sha_mismatch_refuses_before_upload", DigestMismatch);
        Case("null_closure_wrapper_multicast_callbacks_refuse_before_io", CallbackShapes);
        Case("wrong_and_mixed_owner_callbacks_refuse_before_io", CallbackOwners);
        Case("verified_A_replaced_by_B_still_uploads_and_captures_A", Replacement);
        Case("one_read_one_sha_one_upload_zero_capture_sha", Counts);
        Case("old_sequence_two_sha_candidate_one_with_same_contract", BaselineComparison);
        Case("ordinary_capture_bytes_still_computes_sha", OrdinaryCapture);
        Case("capture_before_upload_refuses_without_consuming_state", EarlyCapture);
        Case("upload_and_capture_each_one_shot", Once);
        Case("dispose_before_and_after_upload_keeps_caller_ownership", Disposal);
        Case("owner_thread_required_for_upload_capture_dispose", OwnerThread);
        Case("reentrant_upload_and_capture_refuse_without_corruption", Reentry);
        Case("propagated_reentrant_dispose_refusal_closes_failed_upload", ReentrantDisposeFails);
        Case("caught_reentrant_dispose_refusal_allows_A_capture_once", ReentrantDisposeCaught);
        Case("se_upload_failure_prevents_capture_reuse", UploadFailure);
        Case("actual_upload_contract_failure_destroys_its_partial_once", UploadContractFailure);
        Case("registry_capture_failure_consumes_without_destroying_texture", () => CaptureFailure(true));
        Case("dimension_capture_failure_consumes_without_destroying_texture", () => CaptureFailure(false));
        Case("standing_binding_uses_capture_time_matching_context", MatchingContext);
        Case("standing_binding_does_not_reuse_read_time_context", ChangedContext);
        Case("weak_source_released_after_upload", () => WeakRelease(0));
        Case("weak_source_released_after_capture", () => WeakRelease(1));
        Case("weak_source_released_after_upload_failure", () => WeakRelease(2));
        Case("weak_source_released_after_dispose", () => WeakRelease(3));
        Console.WriteLine("VERIFIED_PAGE_SUMMARY cases=" + (passed + failed) + " passed=" + passed + " failed=" + failed +
            " boundary=actual_transaction_recording_unity_se_diagnostics hash=BCL_fixture_selected");
        return failed == 0 && passed == 27 ? 0 : 1;
    }
    private static void Check(bool value, string label) { if (!value) throw new InvalidOperationException(label); }
    private static Exception Error(Action action)
    { try { action(); } catch (Exception error) { return error; } throw new InvalidOperationException("refusal absent"); }
    private static void Refuse(Action action) { Check(Error(action) is InvalidOperationException, "receipt/callback refusal"); }
    private static string Hash(byte[] data) { return Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant(); }
    private static byte[] Dds(byte seed)
    {
        var d = new byte[160];
        void U(int p, uint n) { Array.Copy(BitConverter.GetBytes(n), 0, d, p, 4); }
        U(0,0x20534444); U(4,124); U(8,0x81007); U(12,8); U(16,8); U(20,32); U(24,1); U(28,1);
        U(76,32); U(80,4); U(84,0x31545844); U(108,0x1000);
        for (int i=128;i<d.Length;i++) d[i]=(byte)(i*37+seed); return d;
    }
    private static FieldInfo SF(Type t,string n) { FieldInfo f=t.GetField(n,SP);Check(f!=null,"private field "+n);return f; }
    private static void Set(Type t,string n,object v) { SF(t,n).SetValue(null,v); }
    private static object Field(object o,string n)
    { Check(o!=null,"private instance missing");FieldInfo f=o.GetType().GetField(n,IP);Check(f!=null,"instance field "+n);return f.GetValue(o); }
    private static IDictionary Map(Type t,string n) { return (IDictionary)SF(t,n).GetValue(null); }
    private static string Input(string name="page.dds") { return Path.Combine(current,name); }
    private static VerifiedDdsPage Read(string path=null,string hash=null,int width=8)
    { return VerifiedDdsPage.Read(path??Input(),hash??ha,width,8,"verified-fixture",DdsTexture.ReadVerified,DdsTexture.Upload); }
    private static string Pair(Texture2D t)
    { IDictionary d=Map(typeof(SpriteArtwork),"declared");return d.Contains(t)?Path.GetFileName((string)Field(d[t],"Path")):null; }
    private static object Source(Texture2D t)
    { IDictionary d=Map(typeof(StandingPreview),"sources");return d.Contains(t)?d[t]:null; }
    private static int CaptureHashes() { return ArtEvidence.Events.Count(e=>e=="begin:hash:SpriteArtwork.Hash"); }
    private static void Empty(VerifiedDdsPage p)
    { Check(Field(p,"bytes")==null&&Field(p,"identity")==null&&Field(p,"upload")==null&&Field(p,"texture")==null&&(int)Field(p,"state")==3,"closed receipt retained state"); }
    private static void NoIo()
    { DdsStatistics s=DdsTexture.GetStatistics();Check(s.FileReads==0&&s.HashAttempts==0&&s.UploadAttempts==0&&SE.Calls==0&&unexpected==0,"callback reached I/O or body"); }
    private static void Case(string name,Action action)
    {
        current=Path.Combine(owned,(++ordinal).ToString("D2")+"-"+name);Directory.CreateDirectory(current);
        try { Reset();action();passed++;Console.WriteLine("VERIFIED_PAGE_CASE name="+name+" result=PASS"); }
        catch(Exception e)
        { failed++;Console.WriteLine("VERIFIED_PAGE_CASE name="+name+" result=FAIL type="+e.GetType().FullName);Console.Error.WriteLine(e.ToString()); }
        finally { SE.ClearReferences();StandingPreview.SetContext(null); }
    }
    private static void Reset()
    {
        // Fixture-only reset; readonly roots/locks and all production source remain unchanged.
        Set(typeof(SpriteArtwork),"pairs",null);
        foreach(string n in new[]{"declared","whites","frames"})Map(typeof(SpriteArtwork),n).Clear();
        Set(typeof(StandingPreview),"rules",null);Set(typeof(StandingPreview),"pages",null);
        Set(typeof(StandingPreview),"failure",null);Set(typeof(StandingPreview),"notices",0);
        foreach(string n in new[]{"sources","frames","materials","originalMaterials"})Map(typeof(StandingPreview),n).Clear();
        StandingPreview.SetContext(null);
        foreach(string n in new[]{"fileReads","fileBytes","hashAttempts","uploadAttempts","texturesCreated","uploadBytes","failures"})Set(typeof(DdsTexture),n,0L);
        // Use FastHash's actual existing BCL fallback; do not construct WindowsCng.
        Set(typeof(ByzantineStartupHash.FastHash),"checkedProvider",true);Set(typeof(ByzantineStartupHash.FastHash),"available",false);
        Set(typeof(ByzantineStartupHash.FastHash),"reason","private-fixture-BCL");Set(typeof(ByzantineStartupHash.FastHash),"notices",1);
        SE.ClearReferences();SE.Calls=SE.FailCall=SE.InvalidContractCall=0;SE.Inputs.Clear();SE.UploadHashes.Clear();
        UnityEngine.Object.Allocated.Clear();ArtEvidence.Events.Clear();ArtEvidence.ContextObservations=0;unexpected=0;
        File.WriteAllBytes(Input(),a);Registry(8,false);StandingPreview.SetContext("X:/fixture/units/Capture/body");
    }
    private static void Registry(int width,bool malformed)
    {
        File.WriteAllText(Path.Combine(bin,"pairs.tsv"),malformed?"invalid\n":
            ha+"\twhite-A.dds\t"+hb+"\t"+width+"\t8\n"+hb+"\twhite-B.dds\t"+ha+"\t8\t8\n");
        File.WriteAllText(Path.Combine(bin,"standing-pages.tsv"),"pose\tunused-colour.dds\t"+ha+"\tunused-mask.dds\t"+hb+"\n");
        File.WriteAllText(Path.Combine(bin,"standing-frames.tsv"),string.Concat(Enumerable.Range(0,8).Select(i=>"pose\t"+i+"\t0\t0\t4\t4\t0.5\t0.5\n")));
        File.WriteAllText(Path.Combine(bin,"standing-rules.tsv"),ha+"\tstanding-\t0\t7\tpose\tunits/Capture/body\n");
    }
    private static void Api()
    {
        Type t=typeof(VerifiedDdsPage);Check(t.IsSealed&&t.GetConstructors().Length==0,"public receipt constructor");
        Check(t.GetFields(BindingFlags.Public|BindingFlags.Instance|BindingFlags.Static|BindingFlags.DeclaredOnly).Length==0,"public receipt fields");
        PropertyInfo[] ps=t.GetProperties(BindingFlags.Public|BindingFlags.Instance|BindingFlags.DeclaredOnly);
        Check(ps.Length==1&&ps[0].Name=="ByteLength"&&ps[0].PropertyType==typeof(long)&&ps[0].GetSetMethod()==null,"public receipt properties");
        foreach(MethodInfo m in t.GetMethods(BindingFlags.Public|BindingFlags.Instance|BindingFlags.Static|BindingFlags.DeclaredOnly))
            Check(m.ReturnType!=typeof(byte[])&&m.ReturnType!=typeof(string)&&!m.GetParameters().Any(p=>p.ParameterType==typeof(byte[]))&&
                new[]{"Read","Upload","Capture","Dispose","get_ByteLength"}.Contains(m.Name),"bytes/digest/arbitrary mint public API");
    }
    private static void ReadInputs()
    {
        Check(Error(()=>Read(Input("missing.dds"),"bad-hash")) is InvalidDataException,"invalid hash syntax");NoIo();
        Check(Error(()=>Read(Input("missing.dds"))) is FileNotFoundException,"missing file");
        DdsStatistics s=DdsTexture.GetStatistics();Check(s.FileReads==1&&s.HashAttempts==0&&SE.Calls==0,"missing-file later work");
    }
    private static void HeaderDimensions()
    {
        byte[] bad=(byte[])a.Clone();bad[0]^=1;File.WriteAllBytes(Input(),bad);
        Check(Error(()=>Read()) is InvalidDataException,"header validation");
        DdsStatistics s=DdsTexture.GetStatistics();Check(s.FileReads==1&&s.FileBytes==0&&s.HashAttempts==0&&SE.Calls==0,"header boundary");
        Reset();Check(Error(()=>Read(width:12)) is InvalidDataException,"dimensions validation");
        s=DdsTexture.GetStatistics();Check(s.FileReads==1&&s.FileBytes==0&&s.HashAttempts==0&&SE.Calls==0,"dimensions boundary");
    }
    private static void DigestMismatch()
    {
        Check(Error(()=>Read(hash:hb)) is InvalidDataException,"full SHA mismatch");
        DdsStatistics s=DdsTexture.GetStatistics();Check(s.FileReads==1&&s.FileBytes==a.Length&&s.HashAttempts==1&&s.UploadAttempts==0&&SE.Calls==0,"SHA reached upload");
    }
    private static void BadCallbacks(Func<string,string,int,int,byte[]> read,Func<byte[],int,int,string,Texture2D> upload)
    { Refuse(()=>VerifiedDdsPage.Read(Input("never-open.dds"),ha,8,8,"bad",read,upload));NoIo(); }
    private static byte[] ReadWrapper(string p,string h,int w,int z) { unexpected++;return DdsTexture.ReadVerified(p,h,w,z); }
    private static Texture2D UploadWrapper(byte[] d,int w,int h,string n) { unexpected++;return DdsTexture.Upload(d,w,h,n); }
    private static void CallbackShapes()
    {
        BadCallbacks(null,DdsTexture.Upload);BadCallbacks(DdsTexture.ReadVerified,null);
        object token=new object();
        Func<string,string,int,int,byte[]> read=(p,h,w,z)=>{GC.KeepAlive(token);unexpected++;return DdsTexture.ReadVerified(p,h,w,z);};
        Func<byte[],int,int,string,Texture2D> upload=(d,w,h,n)=>{GC.KeepAlive(token);unexpected++;return DdsTexture.Upload(d,w,h,n);};
        Check(read.Target!=null&&upload.Target!=null,"closure fixture");BadCallbacks(read,DdsTexture.Upload);BadCallbacks(DdsTexture.ReadVerified,upload);
        BadCallbacks(ReadWrapper,DdsTexture.Upload);BadCallbacks(DdsTexture.ReadVerified,UploadWrapper);
        read=DdsTexture.ReadVerified;read+=DdsTexture.ReadVerified;upload=DdsTexture.Upload;upload+=DdsTexture.Upload;
        BadCallbacks(read,DdsTexture.Upload);BadCallbacks(DdsTexture.ReadVerified,upload);
    }
    public static void UntrustedCallbackInvoked() { unexpected++; }
    private static Type EmitOwner(string name)
    {
        AssemblyBuilder a=AssemblyBuilder.DefineDynamicAssembly(new AssemblyName(name),AssemblyBuilderAccess.Run);
        TypeBuilder t=a.DefineDynamicModule(name).DefineType("ByzantineTroopDds.DdsTexture",TypeAttributes.Public|TypeAttributes.Abstract|TypeAttributes.Sealed);
        Emit("ReadVerified",typeof(byte[]),new[]{typeof(string),typeof(string),typeof(int),typeof(int)});
        Emit("Upload",typeof(Texture2D),new[]{typeof(byte[]),typeof(int),typeof(int),typeof(string)});
        return t.CreateType();
        void Emit(string n,Type r,Type[] ps)
        { ILGenerator il=t.DefineMethod(n,MethodAttributes.Public|MethodAttributes.Static,r,ps).GetILGenerator();il.Emit(OpCodes.Call,typeof(VerifiedPageChecks).GetMethod(nameof(UntrustedCallbackInvoked)));il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ret); }
    }
    private static void CallbackOwners()
    {
        Type wrong=EmitOwner("VerifiedPageChecksWrongOwner");
        var read=(Func<string,string,int,int,byte[]>)wrong.GetMethod("ReadVerified").CreateDelegate(typeof(Func<string,string,int,int,byte[]>));
        BadCallbacks(read,DdsTexture.Upload);
        Type other=EmitOwner("ByzantinePreview");
        var upload=(Func<byte[],int,int,string,Texture2D>)other.GetMethod("Upload").CreateDelegate(typeof(Func<byte[],int,int,string,Texture2D>));
        Check(upload.Method.DeclaringType.Assembly!=typeof(DdsTexture).Assembly,"mixed-owner fixture");
        BadCallbacks(DdsTexture.ReadVerified,upload);
    }
    private static void Replacement()
    {
        using(VerifiedDdsPage p=Read())
        {
            File.WriteAllBytes(Input(),b);Texture2D t=p.Upload();Check(ReferenceEquals(p.Capture(),t),"capture result identity");
            Check(SE.UploadHashes.Single()==ha&&Pair(t)=="white-A.dds"&&Hash(File.ReadAllBytes(Input()))==hb&&
                (string)Field(Source(t),"Hash")==ha,"receipt rebound to replacement B");
        }
    }
    private static void Counts()
    {
        using(VerifiedDdsPage p=Read(hash:ha.ToUpperInvariant()))
        {
            Texture2D t=p.Upload();p.Capture();DdsStatistics s=DdsTexture.GetStatistics();
            Check(p.ByteLength==a.Length&&s.FileReads==1&&s.FileBytes==a.Length&&s.HashAttempts==1&&s.UploadAttempts==1&&
                s.TexturesCreated==1&&SE.Calls==1&&CaptureHashes()==0&&Pair(t)=="white-A.dds","duplicate read/SHA/upload");
        }
    }
    private static string Contract(Texture2D t)
    { return t.width+"/"+t.height+"/"+t.format+"/"+t.mipmapCount+"/"+t.isReadable+"/"+t.filterMode+"/"+t.wrapMode+"/"+t.Kept; }
    private static void BaselineComparison()
    {
        byte[] bytes=DdsTexture.ReadVerified(Input(),ha,8,8);Texture2D old=DdsTexture.Upload(bytes,8,8,"verified-fixture");
        SpriteArtwork.CaptureBytes(old,bytes);string contract=Contract(old),pair=Pair(old),context=(string)Field(Source(old),"Context"),uploaded=SE.UploadHashes.Single();
        Check(DdsTexture.GetStatistics().HashAttempts==1&&CaptureHashes()==1,"old sequence did not perform two production SHAs");
        Reset();
        using(VerifiedDdsPage p=Read())
        {
            Texture2D next=p.Upload();p.Capture();
            Check(DdsTexture.GetStatistics().HashAttempts==1&&CaptureHashes()==0&&Contract(next)==contract&&Pair(next)==pair&&
                (string)Field(Source(next),"Context")==context&&SE.UploadHashes.Single()==uploaded&&uploaded==ha,"candidate changed upload/capture contract");
        }
        Console.WriteLine("VERIFIED_PAGE_COMPARISON baseline_production_sha=2 candidate_production_sha=1 uploaded_hash_equal=true pair_equal=true context_equal=true texture_contract_equal=true boundary=managed_operations_not_live_performance");
    }
    private static void OrdinaryCapture()
    {
        var t=new Texture2D(8,8,TextureFormat.DXT1,false);Check(ReferenceEquals(SpriteArtwork.CaptureBytes(t,a),t)&&CaptureHashes()==1&&
            Pair(t)=="white-A.dds"&&(string)Field(Source(t),"Hash")==ha&&DdsTexture.GetStatistics().HashAttempts==0,"ordinary capture SHA missing");
    }
    private static void EarlyCapture()
    {
        using(VerifiedDdsPage p=Read())
        { Refuse(()=>p.Capture());Check(SE.Calls==0&&(int)Field(p,"state")==0,"early capture consumed state");Texture2D t=p.Upload();Check(ReferenceEquals(p.Capture(),t),"legitimate capture"); }
    }
    private static void Once()
    {
        using(VerifiedDdsPage p=Read())
        {
            Texture2D t=p.Upload();Refuse(()=>p.Upload());p.Capture();int events=ArtEvidence.Events.Count;Refuse(()=>p.Capture());Refuse(()=>p.Upload());Empty(p);
            Check(SE.Calls==1&&ArtEvidence.Events.Count==events&&!t.Destroyed,"one-shot repeated work or destroyed texture");
        }
    }
    private static void Disposal()
    {
        VerifiedDdsPage p=Read();p.Dispose();p.Dispose();Empty(p);Refuse(()=>p.Upload());Refuse(()=>p.Capture());Check(SE.Calls==0,"disposed upload");
        p=Read();Texture2D t=p.Upload();p.Dispose();p.Dispose();Empty(p);Refuse(()=>p.Capture());Check(!t.Destroyed&&t.DestroyCount==0&&Pair(t)==null,"receipt stole texture ownership");
    }
    private static Exception Worker(Action action)
    {
        Exception result=null;var t=new Thread(()=>{try{action();}catch(Exception e){result=e;}}){IsBackground=true};
        t.Start();Check(t.Join(5000),"bounded worker timeout");return result;
    }
    private static void OwnerThread()
    {
        using(VerifiedDdsPage p=Read())
        {
            Check(Worker(()=>p.Upload()) is InvalidOperationException&&Worker(p.Dispose) is InvalidOperationException&&SE.Calls==0&&(int)Field(p,"state")==0,"worker changed verified state");
            Texture2D t=p.Upload();Check(Worker(()=>p.Capture()) is InvalidOperationException&&(int)Field(p,"state")==2,"worker consumed capture");
            Check(ReferenceEquals(p.Capture(),t),"owner capture");
        }
    }
    private static void Reentry()
    {
        using(VerifiedDdsPage p=Read())
        {
            int refused=0;SE.AfterUpload=n=>{Refuse(()=>p.Upload());refused++;Refuse(()=>p.Capture());refused++;};
            Texture2D t=p.Upload();SE.ClearReferences();p.Capture();Check(refused==2&&SE.Calls==1&&!t.Destroyed&&Pair(t)=="white-A.dds","reentry corrupted upload");
        }
    }
    private static void ReentrantDisposeFails()
    {
        using(VerifiedDdsPage p=Read())
        {
            SE.AfterUpload=n=>p.Dispose();Check(Error(()=>p.Upload()) is InvalidOperationException,"Dispose must refuse in-progress upload");
            SE.ClearReferences();Empty(p);Refuse(()=>p.Capture());Refuse(()=>p.Upload());
            Check(SE.Calls==1&&DdsTexture.GetStatistics().Failures==1&&Map(typeof(SpriteArtwork),"declared").Count==0,"failed reentry captured/retried");
        }
    }
    private static void ReentrantDisposeCaught()
    {
        using(VerifiedDdsPage p=Read())
        {
            bool refused=false;SE.AfterUpload=n=>{Refuse(p.Dispose);refused=true;Check((int)Field(p,"state")==1,"refused Dispose mutated uploading state");};
            Texture2D t=p.Upload();SE.ClearReferences();Check(refused&&ReferenceEquals(p.Capture(),t)&&Pair(t)=="white-A.dds"&&!t.Destroyed,"caught refusal broke A capture");
            Refuse(()=>p.Capture());Check(SE.Calls==1,"Dispose reentry repeated upload");
        }
    }
    private static void UploadFailure()
    {
        var caller=new Texture2D(8,8,TextureFormat.DXT1,false);
        using(VerifiedDdsPage p=Read())
        {
            SE.FailCall=1;Check(Error(()=>p.Upload()) is InvalidOperationException,"SE failure");Empty(p);Refuse(()=>p.Capture());Refuse(()=>p.Upload());
            Check(SE.Calls==1&&Map(typeof(SpriteArtwork),"declared").Count==0&&!caller.Destroyed&&caller.DestroyCount==0,"failed upload capture/reuse/ownership");
        }
    }
    private static void UploadContractFailure()
    {
        var caller=new Texture2D(8,8,TextureFormat.DXT1,false);
        using(VerifiedDdsPage p=Read())
        {
            SE.InvalidContractCall=1;Check(Error(()=>p.Upload()) is InvalidDataException,"actual upload contract");
            Texture2D partial=UnityEngine.Object.Allocated.OfType<Texture2D>().Single(t=>t.width==12);Empty(p);p.Dispose();Refuse(()=>p.Capture());
            Check(partial.Destroyed&&partial.DestroyCount==1&&!caller.Destroyed&&SE.Calls==1,"partial destruction ownership");
        }
    }
    private static void CaptureFailure(bool malformed)
    {
        Registry(malformed?8:12,malformed);
        using(VerifiedDdsPage p=Read())
        {
            Texture2D t=p.Upload();Check(Error(()=>p.Capture()) is InvalidDataException,"registry/dimension capture refusal");Empty(p);
            int events=ArtEvidence.Events.Count;Refuse(()=>p.Capture());p.Dispose();
            Check(ArtEvidence.Events.Count==events&&!t.Destroyed&&t.DestroyCount==0&&Pair(t)==null&&SE.Calls==1,"failed capture replay/ownership");
        }
    }
    private static void MatchingContext()
    {
        StandingPreview.SetContext("X:/fixture/units/Read/body");
        using(VerifiedDdsPage p=Read())
        { Texture2D t=p.Upload();StandingPreview.SetContext("X:/fixture/units/Capture/body");p.Capture();Check((string)Field(Source(t),"Context")=="units/Capture/body","capture-time matching context"); }
    }
    private static void ChangedContext()
    {
        using(VerifiedDdsPage p=Read())
        { Texture2D t=p.Upload();StandingPreview.SetContext("X:/fixture/units/Other/body");p.Capture();Check(Source(t)==null&&Pair(t)=="white-A.dds","read-time context reused"); }
    }
    private sealed class Retained { internal VerifiedDdsPage Page;internal Texture2D Texture;internal WeakReference Bytes; }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static Retained ReleaseSource(int mode)
    {
        VerifiedDdsPage p=Read();var result=new Retained{Page=p,Bytes=new WeakReference(Field(p,"bytes"))};
        if(mode==3)p.Dispose();
        else if(mode==2){SE.FailCall=1;Check(Error(()=>p.Upload()) is InvalidOperationException,"weak failure setup");}
        else{result.Texture=p.Upload();if(mode==1)p.Capture();}
        SE.ClearReferences();return result;
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void WeakRelease(int mode)
    {
        Retained r=ReleaseSource(mode);Check(Field(r.Page,"bytes")==null,"receipt byte field retained");
        for(int i=0;i<3;i++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
        Check(!r.Bytes.IsAlive&&SE.LastInput==null,"source buffer rooted after operation frame returned");
        if(r.Texture!=null)Check(!r.Texture.Destroyed,"release destroyed caller texture");
        GC.KeepAlive(r.Page);GC.KeepAlive(r.Texture);r.Page.Dispose();
    }
}
