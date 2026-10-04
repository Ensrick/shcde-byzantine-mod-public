using System;
using System.Collections.Generic;
using UnityEngine;

namespace ByzantineFlamePrototype
{
    /// <summary>
    /// Staged renderer; no plugin registration, native hooks, damage or ignition.
    /// Caller must supply a verified exact identity and the displayed-slot socket.
    /// Scene/fog/sorting integration is pending. Intended for stationary-held bursts.
    /// </summary>
    public sealed class FlameDrawer : IDisposable
    {
        public const string Identity=StreamBurst.Identity;
        private readonly FlameProfile profile;
        private readonly Sprite[] flames;
        private readonly SpriteRenderer[] pool;
        private readonly List<FlameParticle> samples=new List<FlameParticle>(40);
        private readonly GameObject root;
        private long started, lastTick;
        private int globalId;
        private bool active;

        public FlameDrawer(FlameProfile profile, Sprite[] nativeFlames, Material plainFireMaterial)
        {
            this.profile=profile ?? throw new ArgumentNullException(nameof(profile)); profile.Validate();
            if (nativeFlames == null || nativeFlames.Length != profile.SourceFrames || plainFireMaterial == null)
                throw new ArgumentException("Need original native flame sprites and an explicitly selected material.");
            foreach (Sprite flame in nativeFlames) if (flame==null) throw new ArgumentException("Missing native flame sprite.");
            flames=(Sprite[])nativeFlames.Clone();pool=new SpriteRenderer[40];
            root=new GameObject("Byzantine.FireSiphoner.FlamePrototype") { hideFlags=HideFlags.HideAndDontSave };
            for (int i=0;i<pool.Length;i++)
            {
                var go=new GameObject("flame-"+i);go.transform.SetParent(root.transform,false);
                pool[i]=go.AddComponent<SpriteRenderer>();pool[i].sharedMaterial=plainFireMaterial;pool[i].enabled=false;
            }
        }

        // Invoke once on a verified emission-start event, not once per paint.
        public bool Begin(string identity,int exactGlobalId,long tick)
        {
            Clear();
            if (identity!=Identity || exactGlobalId<=0 || tick<0) return false;
            globalId=exactGlobalId;started=lastTick=tick;active=true;return true;
        }

        public void Draw(string identity,int exactGlobalId,long tick,bool alive,bool heldVisible,
            bool attackValid,bool visible,Vector3 nozzleWorld,Vector2 projectedAxis,int layer,int order,Color visibilityColour)
        {
            if (!active || identity!=Identity || exactGlobalId!=globalId || !alive || !heldVisible || !attackValid || tick<lastTick)
            { Clear();return; }
            lastTick=tick;long elapsed=tick-started;
            if (elapsed>=profile.BurstTicks+profile.LifetimeTicks) { Clear();return; }
            // Fog must not expose a hidden unit; time still advances while hidden.
            if (!visible) { Hide();return; }
            FlamePlan.Sample(profile,elapsed,projectedAxis.x,projectedAxis.y,samples);
            float n=projectedAxis.magnitude;
            if (n<1e-6f) { Clear();return; }
            Vector2 axis=projectedAxis/n;
            float angle=Mathf.Atan2(axis.y,axis.x)*Mathf.Rad2Deg-90;
            for (int i=0;i<pool.Length;i++)
            {
                SpriteRenderer renderer=pool[i];
                if (i>=samples.Count) { renderer.enabled=false;continue; }
                FlameParticle p=samples[i];Sprite sprite=flames[p.Sprite];renderer.sprite=sprite;
                // Recenter the native pivot before rotating/scaling the billboard.
                float sx=(float)(p.Width/profile.PixelsPerUnit)/sprite.bounds.size.x;
                float sy=(float)(p.Length/profile.PixelsPerUnit)/sprite.bounds.size.y;
                Quaternion rotation=Quaternion.Euler(0,0,angle);
                Vector3 center=Vector3.Scale(sprite.bounds.center,new Vector3(sx,sy,1));
                Vector3 forward=(Vector3)axis*(float)(p.Length*.3/profile.PixelsPerUnit);
                renderer.transform.position=nozzleWorld+new Vector3((float)p.X,(float)p.Y,0)+forward-rotation*center;
                renderer.transform.rotation=rotation;renderer.transform.localScale=new Vector3(sx,sy,1);
                renderer.sortingLayerID=layer;renderer.sortingOrder=order;
                renderer.color=new Color(visibilityColour.r,visibilityColour.g,visibilityColour.b,visibilityColour.a*(float)p.Alpha);
                renderer.enabled=true;
            }
        }
        /// <summary>
        /// World-path route. The same clipped interval used by hit queries bounds
        /// the visible stream. Projection is supplied by a calibrated game bridge;
        /// there is no soldier-parent transform or guessed elevation conversion.
        /// </summary>
        public void DrawWorld(string identity,int exactGlobalId,long tick,bool alive,bool attackValid,bool visible,
            StreamPulse pulse,Func<WorldPoint,Vector3> projectWorld,int layer,int order,Color visibilityColour)
        {
            if(!active||identity!=Identity||exactGlobalId!=globalId||!alive||!attackValid||tick<lastTick||pulse==null||projectWorld==null)
            { Clear();return; }
            lastTick=tick;long elapsed=tick-started;
            if(elapsed>=profile.BurstTicks+profile.LifetimeTicks) { Clear();return; }
            if(!visible) { Hide();return; }
            // Burst and drawer clocks/profiles must match. This bounds sprite
            // lengths as well as centers. Lateral depth/occlusion needs live QA.
            FlamePlan.Sample(profile,elapsed,1,0,samples);
            Vector3 projectedDirection=projectWorld(pulse.Path.At(1))-projectWorld(pulse.Path.Origin);
            float n=new Vector2(projectedDirection.x,projectedDirection.y).magnitude;
            if(n<1e-6f||float.IsNaN(n)||float.IsInfinity(n)) { Clear();return; }
            Vector3 axis=new Vector3(projectedDirection.x/n,projectedDirection.y/n,0);
            Quaternion rotation=Quaternion.Euler(0,0,Mathf.Atan2(axis.y,axis.x)*Mathf.Rad2Deg-90);
            int drawn=0;
            foreach(FlameParticle part in samples)
            {
                double s=profile.Speed*part.Age/profile.SimulationHz;
                if(s<pulse.ActiveStart||s>=pulse.ActiveEnd)continue;
                float length=Math.Min((float)(part.Length/profile.PixelsPerUnit),(float)((pulse.ActiveEnd-s)*n));
                if(length<=1e-5f)continue;
                Sprite sprite=flames[part.Sprite];var renderer=pool[drawn++];renderer.sprite=sprite;
                float sx=(float)(part.Width/profile.PixelsPerUnit)/sprite.bounds.size.x;
                float sy=length/sprite.bounds.size.y;
                Vector3 center=Vector3.Scale(sprite.bounds.center,new Vector3(sx,sy,1));
                renderer.transform.position=projectWorld(pulse.Path.At(s))+axis*(length*.5f)-rotation*center;
                renderer.transform.rotation=rotation;renderer.transform.localScale=new Vector3(sx,sy,1);
                renderer.sortingLayerID=layer;renderer.sortingOrder=order;
                renderer.color=new Color(visibilityColour.r,visibilityColour.g,visibilityColour.b,visibilityColour.a*(float)part.Alpha);
                renderer.enabled=true;
            }
            for(int i=drawn;i<pool.Length;i++)pool[i].enabled=false;
        }
        private void Hide() { foreach (SpriteRenderer renderer in pool) if (renderer!=null) renderer.enabled=false; }
        public void Clear() { active=false;globalId=0;samples.Clear();Hide(); }
        public void Dispose() { Clear();if(root!=null) UnityEngine.Object.Destroy(root); }
    }
}
