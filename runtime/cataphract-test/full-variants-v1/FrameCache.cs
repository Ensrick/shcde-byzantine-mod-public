using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using ByzantineCataphractVariants;
using UnityEngine;
namespace ByzantineCataphractTest
{
    // Only the two bounded workers read/decode/compose. Unity resources are
    // created, assigned, trimmed and destroyed on the calling Unity thread.
    internal sealed class FrameCache : IDisposable
    {
        internal sealed class Request
        {
            internal string Key,Action;internal int Slot,Palette;internal Appearance Look;
            internal Request(string action,int slot,Appearance look,int palette)
            {Action=action;Slot=slot;Look=look;Palette=palette==4?4:palette==6?6:0;Key=action+"/"+slot+"/"+(int)look.Coat+"/"+(int)look.Armor+"/"+(int)look.Finish+"/"+look.Shield+"/"+Palette;}
        }
        internal sealed class Frame
        {
            internal Sprite Sprite;internal Material[] Materials;internal Texture2D Colour,Mask;internal long Bytes,Used;
            internal void Drop(){if(Sprite!=null)UnityEngine.Object.Destroy(Sprite);if(Colour!=null)UnityEngine.Object.Destroy(Colour);if(Mask!=null)UnityEngine.Object.Destroy(Mask);if(Materials!=null)foreach(var m in Materials)if(m!=null)UnityEngine.Object.Destroy(m);}
        }
        private sealed class Ready{internal Request Request;internal ComposedFrame Pixels;internal int PivotX,GroundY;}
        private readonly object gate=new object();private readonly string root;
        private readonly Queue<Request> queue=new Queue<Request>();private readonly Queue<Ready> ready=new Queue<Ready>();
        private readonly HashSet<string> pending=new HashSet<string>();private readonly Dictionary<string,Frame> frames=new Dictionary<string,Frame>();
        private readonly Thread[] workers;private readonly AutoResetEvent wake=new AutoResetEvent(false);
        private readonly NativeLayerCache sharedLayers=new NativeLayerCache();private int remainingWorkers;
        private volatile bool running=true;private Exception failure;private long gpuBytes,readyBytes,clock,composed,cacheHits,refused;private double maxComposeMs;
        private const long SoftGPU=256L*1024*1024,HardGPU=384L*1024*1024,MaxReady=32L*1024*1024;
        internal FrameCache(string root):this(root,worker=>worker.Start()){}
        internal FrameCache(string root,Action<Thread> startWorker)
        {
            if(startWorker==null)throw new ArgumentNullException(nameof(startWorker));
            this.root=root;workers=new Thread[2];remainingWorkers=workers.Length;
            try
            {
                for(int i=0;i<workers.Length;i++)
                {
                    workers[i]=new Thread(Work){IsBackground=true,Priority=System.Threading.ThreadPriority.BelowNormal,Name="Cataphract native parts "+i};
                    startWorker(workers[i]);
                    if(!WasStarted(workers[i]))throw new InvalidOperationException("Worker starter did not start the owned thread.");
                }
            }
            catch
            {
                running=false;wake.Set();
                int unstarted=workers.Count(worker=>!WasStarted(worker));
                if(Interlocked.Add(ref remainingWorkers,-unstarted)==0)sharedLayers.Dispose();
                foreach(var worker in workers)if(WasStarted(worker))worker.Join(200);
                throw;
            }
        }
        private static bool WasStarted(Thread worker)=>worker!=null&&(worker.ThreadState&System.Threading.ThreadState.Unstarted)==0;
        private void Work()
        {
            NativeAssets assets=null;
            try
            {
                assets=new NativeAssets(root,sharedLayers);
                while(running)
                {
                    Request request=null;
                    lock(gate)if(queue.Count>0&&readyBytes<MaxReady)request=queue.Dequeue();
                    if(request==null){wake.WaitOne(25);continue;}
                    var timer=Stopwatch.StartNew();var pixels=assets.Compose(request.Action,request.Slot,request.Look,request.Palette);timer.Stop();var info=assets.Action(request.Action);
                    lock(gate)
                    {
                        if(!running)break;
                        ready.Enqueue(new Ready{Request=request,Pixels=pixels,PivotX=info.PivotX,GroundY=info.GroundY});readyBytes+=pixels.Bytes;composed++;maxComposeMs=Math.Max(maxComposeMs,timer.Elapsed.TotalMilliseconds);
                    }
                }
            }
            catch(Exception error){lock(gate){if(failure==null)failure=error;running=false;}}
            finally{try{assets?.Dispose();}finally{if(Interlocked.Decrement(ref remainingWorkers)==0)sharedLayers.Dispose();}}
        }
        internal bool Get(Request request,out Frame frame)
        {
            if(frames.TryGetValue(request.Key,out frame)){frame.Used=++clock;cacheHits++;return true;}
            lock(gate)
            {
                if(!running)return false;
                if(pending.Contains(request.Key))return false;
                if(pending.Count>=256){refused++;return false;}
                pending.Add(request.Key);queue.Enqueue(request);wake.Set();return false;
            }
        }
        internal bool TryCached(string key,out Frame frame)
        {if(frames.TryGetValue(key,out frame)){frame.Used=++clock;return true;}return false;}
        private static void Flip(byte[] data,int width,int height)
        {
            int stride=width*4;var row=new byte[stride];
            for(int y=0;y<height/2;y++){int a=y*stride,b=(height-1-y)*stride;Buffer.BlockCopy(data,a,row,0,stride);Buffer.BlockCopy(data,b,data,a,stride);Buffer.BlockCopy(row,0,data,b,stride);}
        }
        private static Texture2D Texture(byte[] data,int width,int height)
        {
            Flip(data,width,height);var texture=new Texture2D(width,height,TextureFormat.RGBA32,false){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.HideAndDontSave};
            try{texture.LoadRawTextureData(data);texture.Apply(false,true);return texture;}catch{UnityEngine.Object.Destroy(texture);throw;}
        }
        private static Frame Upload(Ready item)
        {
            var p=item.Pixels;var frame=new Frame{Bytes=p.Bytes,Materials=new Material[7]};
            try
            {
                frame.Colour=Texture(p.Colour,p.Width,p.Height);frame.Mask=Texture(p.Mask,p.Width,p.Height);Shader shader=Shader.Find("Unlit/TeamColour");if(shader==null)throw new InvalidOperationException("Native team shader unavailable.");
                for(int tier=0;tier<7;tier++){var material=new Material(shader){hideFlags=HideFlags.HideAndDontSave};frame.Materials[tier]=material;material.SetTexture("_TeamMask",frame.Mask);material.SetFloat("_SpriteCutoff",tier==0?0:(tier+4f)/20);}
                var pivot=new Vector2((item.PivotX-p.Left)/(float)p.Width,(p.Top+p.Height-item.GroundY)/(float)p.Height);
                frame.Sprite=Sprite.Create(frame.Colour,new Rect(0,0,p.Width,p.Height),pivot,64,0,SpriteMeshType.FullRect);frame.Sprite.name="CAT_VARIANTS_"+item.Request.Key;frame.Sprite.hideFlags=HideFlags.HideAndDontSave;return frame;
            }
            catch{frame.Drop();throw;}
        }
        internal void Pump(HashSet<string> pinned)
        {
            lock(gate)if(failure!=null)throw new InvalidOperationException("Cataphract native-parts worker failed.",failure);
            var timer=Stopwatch.StartNew();
            while(timer.Elapsed.TotalMilliseconds<3)
            {
                Ready item;lock(gate){if(ready.Count==0)break;item=ready.Peek();}
                Trim(pinned,SoftGPU-item.Pixels.Bytes);
                if(gpuBytes+item.Pixels.Bytes>HardGPU)break;
                lock(gate){ready.Dequeue();readyBytes-=item.Pixels.Bytes;pending.Remove(item.Request.Key);}
                if(frames.ContainsKey(item.Request.Key))continue;
                Frame frame=Upload(item);frame.Used=++clock;frames.Add(item.Request.Key,frame);gpuBytes+=frame.Bytes;
            }
            wake.Set();Trim(pinned,SoftGPU);
        }
        private void Trim(HashSet<string> pinned,long target)
        {
            if(gpuBytes<=target)return;
            // The captured predicate belongs only to an over-budget trim.
            TrimInactive(pinned,target);
        }
        private void TrimInactive(HashSet<string> pinned,long target)
        {
            foreach(string key in frames.OrderBy(p=>p.Value.Used).Where(p=>!pinned.Contains(p.Key)).Select(p=>p.Key).ToArray())
            {if(gpuBytes<=target)break;var frame=frames[key];gpuBytes-=frame.Bytes;frame.Drop();frames.Remove(key);}
        }
        internal string Counters()
        {
            lock(gate)
            {
                var data=sharedLayers.Snapshot();
                return "composed="+composed+" hits="+cacheHits+" pending="+pending.Count+" queued="+queue.Count+" readyBytes="+readyBytes+" gpuBytes="+gpuBytes+" admissionRefused="+refused+" maxComposeMs="+maxComposeMs.ToString("F2",System.Globalization.CultureInfo.InvariantCulture)+
                    " sharedLayerBytes="+data.DecodedBytes+" sharedReservedBytes="+data.ReservedDecodedBytes+" sharedRetiredBytes="+data.RetiredDecodedBytes+
                    " sharedPeakDecodedBytes="+data.PeakDecodedAndReservedBytes+" sharedPeakPayloadReserve="+data.PeakTrackedPayloadBytes+
                    " sharedHits="+data.Hits+" sharedLoads="+data.Loads+" sharedWaits="+data.Waits+" sharedEvictions="+data.Evictions;
            }
        }
        public void Dispose()
        {
            StopWorkers();
            foreach(var frame in frames.Values)frame.Drop();frames.Clear();gpuBytes=0;
            lock(gate){queue.Clear();ready.Clear();pending.Clear();readyBytes=0;}
            // Readers remain owned by their workers. The last worker releases
            // the shared managed cache, including after partial startup failure.
            // Never abort a read/decoder thread or touch Unity there.
        }
        internal void StopWorkers()
        {
            running=false;wake.Set();
            foreach(var worker in workers)if(WasStarted(worker))worker.Join(200);
        }
    }
}
