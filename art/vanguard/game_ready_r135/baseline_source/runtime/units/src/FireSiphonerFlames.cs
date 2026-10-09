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
    /// Separate 2D native-fire sprites triggered by the exact unit's release.
    /// FireSiphonerCombat supplies replaced releases; Post observes native fallback shots.
    /// This deliberately does not install the uncalibrated experimental WorldStream controller.
    /// </summary>
    internal sealed class FireSiphonerFlames : IDisposable
    {
        internal const string Key = "byzantine:fire_siphoner";
        internal const string AtlasHash = "A33678A6903D0365542024B742CA048A933A5D1D30F05A20C55CC2368803174F";
        private const int FireGm = 118, MaxEmitters = 64;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly FlameProfile profile = CreateProfile();
        internal FireSiphonerCombat Combat;
        private readonly Dictionary<int, Socket> sockets = new Dictionary<int, Socket>();
        private readonly Dictionary<int, Emitter> emitters = new Dictionary<int, Emitter>();
        private readonly List<int> removed = new List<int>();
        private readonly Queue<Release> pending = new Queue<Release>();
        private readonly object pendingGate = new object();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private int generation, paintedGeneration;
        private volatile bool disposed, failed;
        private bool firstDraw;
        private int aimNotes;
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
            log.LogInfo("Fire Siphoner visual armed: larger separate body_fire stream at the displayed nozzle; combat backend initializes next.");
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
                        var socket = new Socket(float.Parse(f[2], CultureInfo.InvariantCulture) * FireStreamRule.SpriteScale,
                            float.Parse(f[3], CultureInfo.InvariantCulture) * FireStreamRule.SpriteScale,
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

        // Engine thread: observe native fallback shots. Replaced shots call CaptureRelease directly.
        private void OnRelease(ProjectileSpawnEventArgs args)
        {
            try
            {
                if (disposed || failed || args == null || args.Phase != EventHookPhase.Post ||
                    ((int)args.ProjectileType != 0x22 && (int)args.ProjectileType != 0x24) ||
                    !placement.TryReadTag(args.SourceUnitId, out int global, out UnitVariant variant, out _, out _) ||
                    variant.Key != Key || !placement.IsLiveFireSiphoner(args.SourceUnitId, global, out _)) return;
                CaptureRelease(args.SourceUnitId, global, UnitSprites.SimulationTick);
                long count = Interlocked.Increment(ref releases);
                if (count <= 3) log.LogInfo("Fire Siphoner flame: native release captured for exact global " + global + ", count " + count + ".");
            }
            catch (Exception ex) { log.LogWarning("Fire Siphoner release observation failed; native attack remains intact. " + ex.Message); }
        }

        // Called before the native grenade is suppressed; failure leaves that shot native.
        internal bool CaptureRelease(int unit, int global, long tick)
        {
            lock (pendingGate)
            {
                if (disposed || failed || pending.Count >= 128) return false;
                pending.Enqueue(new Release(unit, global, tick, generation));
                return true;
            }
        }

        private static FlameProfile CreateProfile() => new FlameProfile
        {
            BurstTicks = FireStreamRule.EmitTicks, Speed = 40.0 / FireStreamRule.TravelTicks, Rise = 0,
            WidthStartPixels = 12, WidthEndPixels = 48, LengthStartPixels = 28, LengthEndPixels = 64,
        };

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
                log.LogError("Fire Siphoner visual stopped for this session; future releases retain native attacks. " + ex);
            }
        }

        private void Draw()
        {
            int epoch = Volatile.Read(ref generation);
            if (paintedGeneration != epoch) { ClearEmitters(); paintedGeneration = epoch; aimNotes = 0; }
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
                int emittedTicks = profile.BurstTicks;
                Combat?.TryGetEmission(release.Unit, release.Global, release.Tick, out emittedTicks);
                if (release.Generation != epoch || FireStreamRule.Finished(tick - release.Tick, emittedTicks) ||
                    !placement.IsLiveFireSiphoner(release.Unit, release.Global, out _)) continue;
                if (!emitters.TryGetValue(release.Unit, out Emitter emitter))
                {
                    if (emitters.Count >= MaxEmitters) continue;
                    emitters.Add(release.Unit, emitter = new Emitter());
                }
                emitter.Global = release.Global; emitter.Started = release.Tick; emitter.Captured = false;
                emitter.AimNoted = false;
                emitter.Profile.BurstTicks = emittedTicks;
            }
            removed.Clear();
            foreach (var pair in emitters)
            {
                Emitter emitter = pair.Value;
                long elapsed = tick - emitter.Started;
                if (Combat != null && Combat.TryGetEmission(pair.Key, emitter.Global, emitter.Started, out int emittedTicks))
                    emitter.Profile.BurstTicks = emittedTicks;
                bool active = emitter.Profile.BurstTicks == int.MaxValue;
                if (FireStreamRule.Finished(elapsed, emitter.Profile.BurstTicks) ||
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
                if (!emitter.Captured || (active && hasSocket && socket.Held))
                {
                    emitter.Nozzle = body.transform.TransformPoint(socket.Offset);
                    // Direction is the displayed gun's socket, never the exact target.
                    // Combat supplies a matching eight-facing ray and discrete pitch bank.
                    if (Combat != null && Combat.TryGetAim(pair.Key, emitter.Global, emitter.Started,
                        out double dx, out double dy, out double slope, out _) && MainControls.instance != null && GameMap.instance != null)
                    {
                        Vector2 xb = FineBasis(402, 400), yb = FineBasis(400, 402);
                        Vector3 gun = body.transform.TransformVector(socket.Axis);
                        double px = (dx * xb.x + dy * yb.x) * FireStreamRule.RangeFine;
                        double py = (dx * xb.y + dy * yb.y + slope / 32.0) * FireStreamRule.RangeFine;
                        if (!FireAimRule.SocketEndpoint(gun.x, gun.y, px, py, out double ax, out double ay))
                            throw new InvalidDataException("Invalid projected fire ray.");
                        emitter.Axis = new Vector2((float)ax, (float)ay);
                        emitter.Cross = new Vector2((float)(-dy * xb.x + dx * yb.x), (float)(-dy * xb.y + dx * yb.y));
                        emitter.Guided = true;
                    }
                    else
                    {
                        // Native fallback has no replaced combat stream. Keep its socket visual.
                        Vector3 axis = body.transform.TransformVector(socket.Axis);
                        emitter.Axis = new Vector2(axis.x, axis.y) * (float)(9.65 * .75 / profile.Speed);
                        emitter.Guided = false;
                    }
                    emitter.Captured = true;
                }
                if (!body.enabled || !body.gameObject.activeInHierarchy || body.color.a <= 0 || GameMap.instance == null)
                { emitter.Hide(); continue; }
                if (emitter.Pool == null) emitter.Create();
                emitter.Profile.Spread = emitter.Guided ? 0 : profile.Spread;
                FlamePlan.Sample(emitter.Profile, elapsed, emitter.Axis.x, emitter.Axis.y, emitter.Samples);
                double stop = FireStreamRule.RangeFine;
                if (Combat != null && Combat.TryGetStop(pair.Key, emitter.Global, emitter.Started, out double clippedStop))
                    stop = clippedStop;
                Vector2 normal = emitter.Axis.normalized;
                Quaternion rotation = Quaternion.Euler(0, 0, Mathf.Atan2(normal.y, normal.x) * Mathf.Rad2Deg - 90);
                for (int i = 0; i < emitter.Pool.Length; i++)
                {
                    SpriteRenderer renderer = emitter.Pool[i];
                    if (i >= emitter.Samples.Count) { renderer.enabled = false; continue; }
                    FlameParticle p = emitter.Samples[i];
                    if (p.Age * (double)FireStreamRule.RangeFine / FireStreamRule.TravelTicks > stop)
                    { renderer.enabled = false; continue; }
                    // Use the game's sprite AND material route, including its texture selection/fog shader.
                    SpriteMapping.SetBodySprite(renderer, FireGm, p.Sprite + 1, 0, false, 0, 0);
                    Sprite sprite = renderer.sprite;
                    if (sprite == null || sprite.bounds.size.x <= 0 || sprite.bounds.size.y <= 0)
                        throw new InvalidDataException("Native body_fire sprite is unavailable.");
                    // Width expands by physical distance, not target distance or
                    // a separate particle-age setting. Native fallback is unchanged.
                    double along = p.Age * (double)FireStreamRule.RangeFine / FireStreamRule.TravelTicks;
                    double width = emitter.Guided ? FireAimRule.ProjectedWidth(along,
                        emitter.Axis.x, emitter.Axis.y, emitter.Cross.x, emitter.Cross.y) : p.Width / profile.PixelsPerUnit;
                    float sx = (float)Math.Max(1.0 / profile.PixelsPerUnit, width) / sprite.bounds.size.x;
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
                        ", global " + emitter.Global + ". Stream combat/occlusion require author QA.");
                }
                if (emitter.Guided && !emitter.AimNoted && aimNotes < 8)
                {
                    emitter.AimNoted = true; aimNotes++;
                    log.LogInfo("fire_visual source_global=" + emitter.Global + " slot=" + slot +
                        " guided=" + emitter.Guided + " range_fine=" + FireStreamRule.RangeFine +
                        " fixed_gun_axis=true" +
                        " stop_fine=" + stop.ToString("F2", CultureInfo.InvariantCulture) +
                        " ray_x=" + emitter.Axis.x.ToString("F4", CultureInfo.InvariantCulture) +
                        " ray_y=" + emitter.Axis.y.ToString("F4", CultureInfo.InvariantCulture) +
                        " fan_radius_near=" + FireStreamRule.Width(0) + " fan_radius_far=" + FireStreamRule.Width(stop).ToString("F2", CultureInfo.InvariantCulture) +
                        " particles=" + emitter.Samples.Count);
                }
            }
            foreach (int id in removed) { emitters[id].Dispose(); emitters.Remove(id); }
        }

        private static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
        // Two-tile difference avoids odd/even integer stagger in the native cell mapper.
        // mapGameTileToTilemapCoord applies the game's actual currentRotation.
        private static Vector2 FineBasis(int x, int y)
        {
            GameMap.instance.mapGameTileToTilemapCoord(400, 400, out int u0, out int v0);
            GameMap.instance.mapGameTileToTilemapCoord(x, y, out int u1, out int v1);
            Vector3 a = MainControls.instance.getCellCentre(u0, v0);
            Vector3 b = MainControls.instance.getCellCentre(u1, v1);
            return new Vector2((b.x - a.x) / 16f, (b.y - a.y) / 16f);
        }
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
            internal bool Captured, Guided, AimNoted;
            internal Vector3 Nozzle;
            internal Vector2 Axis, Cross;
            internal SpriteRenderer[] Pool;
            internal readonly FlameProfile Profile = CreateProfile();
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
