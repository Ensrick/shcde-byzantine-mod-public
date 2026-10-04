using BepInEx.Logging;
using ByzantineFlamePrototype;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Threading;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// First installed VFX test. Native projectile release triggers a separate 2D stream.
    /// Native firepot flight, impact, damage, ignition and ownership are retained unchanged.
    /// This deliberately does not install the uncalibrated experimental WorldStream controller.
    /// </summary>
    internal sealed class FireSiphonerFlames : IDisposable
    {
        internal const string Key = "byzantine:fire_siphoner";
        internal const string AtlasHash = "A33678A6903D0365542024B742CA048A933A5D1D30F05A20C55CC2368803174F";
        private const int FireGm = 118, MaxEmitters = 64;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly FlameProfile profile = new FlameProfile();
        private readonly Dictionary<int, Socket> sockets = new Dictionary<int, Socket>();
        private readonly Dictionary<int, Emitter> emitters = new Dictionary<int, Emitter>();
        private readonly List<int> removed = new List<int>();
        private readonly Queue<Release> pending = new Queue<Release>();
        private readonly object pendingGate = new object();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private int generation, paintedGeneration;
        private volatile bool disposed, failed;
        private bool firstDraw;
        private long releases;

        internal FireSiphonerFlames(ManualLogSource log, UnitPlacement placement, string unitsDirectory)
        {
            this.log = log; this.placement = placement;
            string manifest = Path.Combine(unitsDirectory, "FireSiphoner", "body_arab_grenadier", "manifest.json");
            if (AtlasManifest.Sha256(File.ReadAllBytes(manifest)) != AtlasHash)
                throw new InvalidDataException("Fire Siphoner atlas differs from the nozzle socket source; refusing mismatched effect placement.");
            ReadSockets();
            try
            {
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(OnRelease));
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnStartMap.Observable.Subscribe(_ => Reset()));
            }
            catch { Dispose(); throw; }
            log.LogInfo("Fire Siphoner flame preview armed: native projectile release -> separate body_fire sprites at the displayed nozzle. " +
                "Native Fire Thrower projectile/damage/ignition retained; continuous stream hits NOT enabled.");
        }

        private void ReadSockets()
        {
            using (Stream stream = typeof(FireSiphonerFlames).Assembly.GetManifestResourceStream("ByzantineUnits.FireSockets"))
            {
                if (stream == null) throw new InvalidDataException("Embedded nozzle sockets missing.");
                using (var reader = new StreamReader(stream))
                {
                    string line;
                    while ((line = reader.ReadLine()) != null)
                    {
                        if (line.Length == 0 || line[0] == '#') continue;
                        string[] f = line.Split('\t');
                        if (f.Length != 7) throw new InvalidDataException("Malformed nozzle socket.");
                        int slot = int.Parse(f[0], CultureInfo.InvariantCulture), alt = int.Parse(f[1], CultureInfo.InvariantCulture);
                        var socket = new Socket(float.Parse(f[2], CultureInfo.InvariantCulture), float.Parse(f[3], CultureInfo.InvariantCulture),
                            float.Parse(f[4], CultureInfo.InvariantCulture), float.Parse(f[5], CultureInfo.InvariantCulture), f[6] == "1");
                        if (slot < 0 || slot > FireSiphonerAnimation.MaxSlot || alt < 0 || alt > 1 ||
                            !Finite(socket.Offset.x) || !Finite(socket.Offset.y) || !Finite(socket.Axis.x) || !Finite(socket.Axis.y))
                            throw new InvalidDataException("Invalid nozzle socket.");
                        sockets.Add(slot * 2 + alt, socket);
                    }
                }
            }
            if (sockets.Count < 768) throw new InvalidDataException("Incomplete firing socket bank.");
        }

        // Engine thread: copy IDs only. No Unity access, projectile mutation or native damage calls.
        private void OnRelease(ProjectileSpawnEventArgs args)
        {
            try
            {
                if (disposed || failed || args == null || args.Phase != EventHookPhase.Post ||
                    args.ProjectileType != ProjectileType.ArabGrenadierOrBedouinAmbusherOrDiseaseCloud ||
                    !placement.TryReadTag(args.SourceUnitId, out int global, out UnitVariant variant, out _, out _) ||
                    variant.Key != Key || !placement.IsLiveFireSiphoner(args.SourceUnitId, global, out _)) return;
                lock (pendingGate)
                {
                    if (pending.Count >= 128) return;
                    pending.Enqueue(new Release(args.SourceUnitId, global, UnitSprites.SimulationTick, generation));
                }
                long count = Interlocked.Increment(ref releases);
                if (count <= 3) log.LogInfo("Fire Siphoner flame: native release captured for exact global " + global + ", count " + count + ".");
            }
            catch (Exception ex) { log.LogWarning("Fire Siphoner release observation failed; native attack remains intact. " + ex.Message); }
        }

        private void Reset()
        {
            lock (pendingGate) { Interlocked.Increment(ref generation); pending.Clear(); }
        }

        /// <summary>Unity LateUpdate, after the game moves and paints its units.</summary>
        internal void LateTick()
        {
            if (disposed || failed) return;
            try { Draw(); }
            catch (Exception ex)
            {
                failed = true; ClearEmitters();
                log.LogError("Fire Siphoner flame preview stopped for this session; native combat retained. " + ex);
            }
        }

        private void Draw()
        {
            int epoch = Volatile.Read(ref generation);
            if (paintedGeneration != epoch) { ClearEmitters(); paintedGeneration = epoch; }
            long tick = UnitSprites.SimulationTick;
            Release[] queued;
            lock (pendingGate)
            {
                queued = pending.ToArray(); pending.Clear();
            }
            // Do not hold pendingGate while taking the engine lock: the release callback
            // runs inside that engine lock and acquires pendingGate in the opposite order.
            foreach (Release release in queued)
            {
                if (release.Generation != epoch || tick < release.Tick || tick - release.Tick >= profile.BurstTicks ||
                    !placement.IsLiveFireSiphoner(release.Unit, release.Global, out _)) continue;
                if (!emitters.TryGetValue(release.Unit, out Emitter emitter))
                {
                    if (emitters.Count >= MaxEmitters) continue;
                    emitters.Add(release.Unit, emitter = new Emitter());
                }
                emitter.Global = release.Global; emitter.Started = release.Tick; emitter.Captured = false;
                emitter.Profile.BurstTicks = profile.BurstTicks;
            }
            removed.Clear();
            foreach (var pair in emitters)
            {
                Emitter emitter = pair.Value;
                long elapsed = tick - emitter.Started;
                if (elapsed < 0 || elapsed >= emitter.Profile.BurstTicks + profile.LifetimeTicks ||
                    !placement.IsLiveFireSiphoner(pair.Key, emitter.Global, out int state) ||
                    !(state == 0 || state == 4 || state == 5 || state == 6 || state == 8 || state == 11) ||
                    !UnitSprites.TryGetFireVisual(pair.Key, emitter.Global, out SpriteRenderer body, out int slot, out bool alternate))
                { removed.Add(pair.Key); continue; }
                bool hasSocket = sockets.TryGetValue(slot * 2 + (alternate ? 1 : 0), out Socket socket) ||
                    sockets.TryGetValue(slot * 2, out socket);
                // End emission when the weapon lowers, but let already emitted flames travel/fade
                // from their captured origin. Never attach the tail to the returning hands.
                if (!hasSocket || !socket.Held || state == 8 || state == 11)
                {
                    if (!emitter.Captured || elapsed <= 0) { removed.Add(pair.Key); continue; }
                    emitter.Profile.BurstTicks = (int)Math.Min(emitter.Profile.BurstTicks, elapsed);
                }
                if (!emitter.Captured)
                {
                    emitter.Nozzle = body.transform.TransformPoint(socket.Offset);
                    Vector3 axis = body.transform.TransformVector(socket.Axis);
                    emitter.Axis = new Vector2(axis.x, axis.y); emitter.Captured = true;
                }
                if (!body.enabled || !body.gameObject.activeInHierarchy || body.color.a <= 0 || GameMap.instance == null)
                { emitter.Hide(); continue; }
                if (emitter.Pool == null) emitter.Create();
                FlamePlan.Sample(emitter.Profile, elapsed, emitter.Axis.x, emitter.Axis.y, emitter.Samples);
                Vector2 normal = emitter.Axis.normalized;
                Quaternion rotation = Quaternion.Euler(0, 0, Mathf.Atan2(normal.y, normal.x) * Mathf.Rad2Deg - 90);
                for (int i = 0; i < emitter.Pool.Length; i++)
                {
                    SpriteRenderer renderer = emitter.Pool[i];
                    if (i >= emitter.Samples.Count) { renderer.enabled = false; continue; }
                    FlameParticle p = emitter.Samples[i];
                    // Use the game's sprite AND material route, including its texture selection/fog shader.
                    SpriteMapping.SetBodySprite(renderer, FireGm, p.Sprite + 1, 0, false, 0, 0);
                    Sprite sprite = renderer.sprite;
                    if (sprite == null || sprite.bounds.size.x <= 0 || sprite.bounds.size.y <= 0)
                        throw new InvalidDataException("Native body_fire sprite is unavailable.");
                    float sx = (float)(p.Width / profile.PixelsPerUnit) / sprite.bounds.size.x;
                    float sy = (float)(p.Length / profile.PixelsPerUnit) / sprite.bounds.size.y;
                    Vector3 center = Vector3.Scale(sprite.bounds.center, new Vector3(sx, sy, 1));
                    renderer.transform.position = emitter.Nozzle + new Vector3((float)p.X, (float)p.Y, 0) +
                        (Vector3)normal * (float)(p.Length * .3 / profile.PixelsPerUnit) - rotation * center;
                    renderer.transform.rotation = rotation; renderer.transform.localScale = new Vector3(sx, sy, 1);
                    renderer.gameObject.layer = body.gameObject.layer;
                    renderer.sortingLayerID = body.sortingLayerID; renderer.sortingOrder = body.sortingOrder + 1;
                    Color colour = renderer.color;
                    colour.a *= body.color.a * (float)p.Alpha;
                    renderer.color = colour; renderer.enabled = true;
                }
                if (!firstDraw)
                {
                    firstDraw = true;
                    log.LogInfo("Fire Siphoner flame: first native 2D stream drawn, displayed art slot " + slot +
                        ", global " + emitter.Global + ". Wall occlusion/timing require author QA; native impact still handles combat.");
                }
            }
            foreach (int id in removed) { emitters[id].Dispose(); emitters.Remove(id); }
        }

        private static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
        private void ClearEmitters() { foreach (var emitter in emitters.Values) emitter.Dispose(); emitters.Clear(); }
        public void Dispose()
        {
            disposed = true;
            foreach (IDisposable sub in subscriptions) sub.Dispose();
            subscriptions.Clear(); Reset(); ClearEmitters();
        }

        private readonly struct Socket
        {
            internal readonly Vector3 Offset, Axis;
            internal readonly bool Held;
            internal Socket(float x, float y, float ax, float ay, bool held)
            { Offset = new Vector3(x, y, 0); Axis = new Vector3(ax, ay, 0); Held = held; }
        }
        private readonly struct Release
        {
            internal readonly int Unit, Global, Generation;
            internal readonly long Tick;
            internal Release(int unit, int global, long tick, int generation)
            { Unit = unit; Global = global; Tick = tick; Generation = generation; }
        }
        private sealed class Emitter : IDisposable
        {
            internal int Global;
            internal long Started;
            internal bool Captured;
            internal Vector3 Nozzle;
            internal Vector2 Axis;
            internal SpriteRenderer[] Pool;
            internal readonly FlameProfile Profile = new FlameProfile();
            internal readonly List<FlameParticle> Samples = new List<FlameParticle>(40);
            private GameObject root;
            internal void Create()
            {
                root = new GameObject("Byzantine.FireSiphoner.2DStream") { hideFlags = HideFlags.HideAndDontSave };
                Pool = new SpriteRenderer[40];
                for (int i = 0; i < Pool.Length; i++)
                {
                    var go = new GameObject("flame-" + i); go.transform.SetParent(root.transform, false);
                    Pool[i] = go.AddComponent<SpriteRenderer>(); Pool[i].enabled = false;
                }
            }
            internal void Hide() { if (Pool != null) foreach (SpriteRenderer renderer in Pool) if (renderer != null) renderer.enabled = false; }
            public void Dispose() { Hide(); if (root != null) UnityEngine.Object.Destroy(root); Pool = null; root = null; }
        }
    }
}
