extern alias provider;
using System;
using System.IO;
using ByzantineTroopDds;
using UnityEngine;
using provider::ByzantineTeamHeraldry;
namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static Texture2D White(Texture2D normal,SpriteArtwork.Pair pair)
        {
            ArtScopeGuard.Bootstrap(false);
            if(pair.Failure!=null)throw pair.Failure;
            Texture2D texture;
            if(SpriteArtwork.whites.TryGetValue(normal,out texture)&&texture!=null)return texture;
            texture=null;
            ArtOperation realization=ArtScopeGuard.Begin("companion-texture",pair.Path);
            try
            {
                byte[] data=DdsTexture.ReadVerified(pair.Path,pair.Hash,pair.Width,pair.Height);
                texture=DdsTexture.Upload(data,pair.Width,pair.Height,normal.name+"_yellow_artwork");
                texture.filterMode=normal.filterMode;texture.wrapMode=normal.wrapMode;
                SpriteArtwork.whites[normal]=texture;
                ArtScopeGuard.Complete(realization,0,ArtScopeGuard.DiagnosticPayloadBytes(texture));return texture;
            }
            catch(Exception failure){ArtScopeGuard.Fail(realization,failure);UnityEngine.Object.Destroy(texture);pair.Failure=failure;throw;}
            finally{ArtScopeGuard.Dispose(realization);}
        }
        public static Texture2D StandingTexture(string path,string hash)
        {
            ArtScopeGuard.Bootstrap(false);
            var size=DdsHeader.Size(ArtScopeGuard.ReadPrefix(path),path);
            return DdsTexture.Load(path,hash,size.Item1,size.Item2,"ByzantineStanding_R4_"+Path.GetFileName(path));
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
