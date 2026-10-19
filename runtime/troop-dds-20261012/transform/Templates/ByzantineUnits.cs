extern alias provider;
using System;
using System.IO;
using ByzantineTroopDds;
using UnityEngine;
using provider::ByzantineUnits;
using provider::ByzantineStartupArt;
using ByzantineTeamHeraldry;
namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static ValueTuple<int,int> AtlasSize(byte[] data,string label)
        {var info=DdsHeader.Validate(data,data==null?0:data.LongLength,label);return new ValueTuple<int,int>(info.Width,info.Height);}
        public static Texture2D AtlasTexture(byte[] data,string name,ManifestPage info)
        {
            Texture2D texture=null;
            try
            {
                texture=DdsTexture.Upload(data,info.Width,info.Height,name);
                Texture2D kept;
                ArtOperation keep=ArtScopeGuard.Begin("keep",name);
                try { kept=UnitArtLoader.Keep(texture); ArtScopeGuard.Complete(keep,0,0); }
                catch(Exception error){ArtScopeGuard.Fail(keep,error);throw;}
                finally{ArtScopeGuard.Dispose(keep);}
                Texture2D captured;
                ArtOperation capture=ArtScopeGuard.Begin("capture",name);
                try { captured=SpriteArtwork.CaptureBytes(kept,data); ArtScopeGuard.Complete(capture,data.LongLength,0); }
                catch(Exception error){ArtScopeGuard.Fail(capture,error);throw;}
                finally{ArtScopeGuard.Dispose(capture);}
                return captured;
            }
            catch { UnityEngine.Object.Destroy(texture);throw; }
        }
        public static Texture2D DeferredTexture(DeferredArt.Page page,string path,string hash,string name)
        {
            DeferredArt.totals.FileReads++;
            byte[] data=DdsTexture.ReadVerified(path,hash,page.Width,page.Height);
            Texture2D texture=null;
            try
            {
                DeferredArt.totals.DecodeAttempts++;
                texture=DdsTexture.Upload(data,page.Width,page.Height,name);
                DeferredArt.totals.TextureAllocations++;
                ArtOperation keep=ArtScopeGuard.Begin("keep",name);
                try { DeferredArt.Keep(texture); ArtScopeGuard.Complete(keep,0,0); }
                catch(Exception error){ArtScopeGuard.Fail(keep,error);throw;}
                finally{ArtScopeGuard.Dispose(keep);}
                ArtOperation context=ArtScopeGuard.Begin("context",path);
                try { StandingPreview.SetContext(Path.GetDirectoryName(path)); ArtScopeGuard.Complete(context,0,0); }
                catch(Exception error){ArtScopeGuard.Fail(context,error);throw;}
                finally{ArtScopeGuard.Dispose(context);}
                ArtOperation capture=ArtScopeGuard.Begin("capture",path);
                try { SpriteArtwork.CaptureBytes(texture,data); ArtScopeGuard.Complete(capture,data.LongLength,0); }
                catch(Exception error){ArtScopeGuard.Fail(capture,error);throw;}
                finally{ArtScopeGuard.Dispose(capture);}
                return texture;
            }
            catch { DeferredArt.Destroy(texture);throw; }
        }
        public static void ReadPage(string path,string name,string expectedHash,out int width,out int height,out long length)
        {
            if(!File.Exists(path))throw new FileNotFoundException("Missing "+name+".",path);
            if(expectedHash==null||expectedHash.Length!=64)
                throw new InvalidDataException(name+" has an invalid manifest hash.");
            foreach(char value in expectedHash)
                if(!((value>='0'&&value<='9')||(value>='a'&&value<='f')||(value>='A'&&value<='F')))
                    throw new InvalidDataException(name+" has an invalid manifest hash.");
            // The manifest hash remains in PageSpec. DeferredTexture verifies the
            // complete current file before first upload; metadata reads only its header.
            ArtOperation operation=ArtScopeGuard.Begin("header-read",path);
            try
            {
                using(var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read))
                {
                    byte[] prefix=DdsHeader.ReadPrefix(stream);
                    DdsInfo info=DdsHeader.Validate(prefix,stream.Length,name);
                    width=info.Width;height=info.Height;length=stream.Length;
                    ArtScopeGuard.Complete(operation,prefix.LongLength,0);
                }
            }
            catch(Exception error){ArtScopeGuard.Fail(operation,error);throw;}
            finally{ArtScopeGuard.Dispose(operation);}
        }
        public static void DeferredReadyNotice(DeferredArt.Page page,long elapsed)
        {
            // This summary is after publication. The realization scope owns elapsed time.
            ArtScopeGuard.Summary("page-published/"+page.Label+"/"+page.Context);
        }
        public static void DeferredFailureNotice(string label,string stage,Exception error)
        {
            ArtOperation operation=ArtScopeGuard.Begin("failure-notice/"+stage,label);
            try { ArtScopeGuard.Fail(operation,error); }
            finally { ArtScopeGuard.Dispose(operation); }
        }
    }
}

namespace ByzantineTroopDds
{
    // Diagnostics cannot escape into an original art transaction or cleanup path.
    // The five compiled copies are assembly-local and do not share parent IDs.
    internal static class ArtScopeGuard
    {
        private static long faults;
        private static long unreported;
        public static long GuardFaults { get { return System.Threading.Interlocked.Read(ref faults); } }
        public static long GuardUnreported { get { return System.Threading.Interlocked.Read(ref unreported); } }
        private static void RecordFault(string stage,Exception error)
        {
            System.Threading.Interlocked.Increment(ref faults);
            try
            {
                ArtOperation operation=ArtEvidence.Begin("diagnostic-guard-fault",stage);
                try { operation.Fail(error); }
                finally { operation.Dispose(); }
                if(!ArtEvidence.GetStatistics().Bound)System.Threading.Interlocked.Increment(ref unreported);
            }
            catch(Exception) { System.Threading.Interlocked.Increment(ref unreported); }
        }
        public static ArtOperation Begin(string stage,string asset)
        { try { return ArtEvidence.Begin(stage,asset); } catch(Exception error) { RecordFault("begin",error);return null; } }
        public static ArtOperation BeginOriginalContext(string stage,string asset)
        { try { ArtEvidence.ObserveOriginalArtContext(); return ArtEvidence.Begin(stage,asset); } catch(Exception error) { RecordFault("begin-original-context",error);return null; } }
        public static void Complete(ArtOperation operation,long bytes,long payloadBytes)
        { try { if(operation!=null)operation.Complete(bytes,payloadBytes); } catch(Exception error) { RecordFault("complete",error); } }
        public static void Fail(ArtOperation operation,Exception error)
        { try { if(operation!=null)operation.Fail(error); } catch(Exception failure) { RecordFault("fail",failure); } }
        public static void Dispose(ArtOperation operation)
        { try { if(operation!=null)operation.Dispose(); } catch(Exception error) { RecordFault("dispose",error); } }
        public static void Summary(string context)
        {
            try
            {
                string suffix=";guard_faults="+GuardFaults.ToString(System.Globalization.CultureInfo.InvariantCulture)+
                    ";guard_unreported="+GuardUnreported.ToString(System.Globalization.CultureInfo.InvariantCulture);
                ArtEvidence.Summary(context+suffix);
            }
            catch(Exception error) { RecordFault("summary",error); }
        }
        public static void BootstrapOwner(BepInEx.BaseUnityPlugin owner,bool ready)
        { try { ArtEvidence.BootstrapOwner(owner,ready); } catch(Exception error) { RecordFault("bootstrap-owner",error); } }
        public static void Bootstrap(bool ready)
        { try { ArtEvidence.Bootstrap(ready); } catch(Exception error) { RecordFault("bootstrap",error); } }
        public static long Bytes(byte[] data)
        {try{return data==null?0:data.LongLength;}catch(Exception error){RecordFault("bytes",error);return 0;}}
        public static long StreamBytes(Stream stream)
        {try{return stream==null?0:Math.Max(0,stream.Length-stream.Position);}catch(Exception error){RecordFault("stream-bytes",error);return 0;}}
        // Completion metadata only. Cache ownership/budgets use strict DdsTexture.PayloadBytes.
        public static long DiagnosticPayloadBytes(Texture2D texture)
        {try{return DdsTexture.PayloadBytes(texture);}catch(Exception error){RecordFault("diagnostic-payload-bytes",error);return 0;}}
        public static byte[] ReadAll(string path)
        {
            ArtOperation operation=Begin("read",path);
            try { byte[] data=File.ReadAllBytes(path);Complete(operation,data.LongLength,0);return data; }
            catch(Exception error){Fail(operation,error);throw;}
            finally{Dispose(operation);}
        }
        public static byte[] ReadPrefix(string path)
        {
            ArtOperation operation=Begin("header-read",path);
            try { byte[] data=DdsHeader.ReadPrefix(path);Complete(operation,data.LongLength,0);return data; }
            catch(Exception error){Fail(operation,error);throw;}
            finally{Dispose(operation);}
        }
        public static string HashStream(Stream stream,string asset,long length)
        {
            ArtOperation operation=Begin("hash",asset);
            try
            {
                string result;
                using(System.Security.Cryptography.SHA256 sha=ByzantineStartupHash.FastHash.Create())
                    result=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
                Complete(operation,length,0);return result;
            }
            catch(Exception error){Fail(operation,error);throw;}
            finally{Dispose(operation);}
        }
    }
}
