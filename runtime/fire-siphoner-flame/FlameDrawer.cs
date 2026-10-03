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
        public const string Identity="byzantine:fire_siphoner";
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
        private void Hide() { foreach (SpriteRenderer renderer in pool) if (renderer!=null) renderer.enabled=false; }
        public void Clear() { active=false;globalId=0;samples.Clear();Hide(); }
        public void Dispose() { Clear();if(root!=null) UnityEngine.Object.Destroy(root); }
    }
}
