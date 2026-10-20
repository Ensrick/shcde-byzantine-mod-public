using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace ByzantineUnits
{
    /// <summary>Engine-thread 2D flame strip. No Unity physics, moving grenades or manual HP writes.</summary>
    internal sealed unsafe class FireSiphonerCombat : IDisposable
    {
        internal const int HeightRva = 0x6B990, IgniteRva = 0x9C120;
        internal const int FiringSequenceRva = 0x330820;
        internal const string FiringSequenceSha256 = "47841a69b9ec737f8ac0137806d18d0c5f8956f1a53ef1417b7f54e35df89fb5";
        internal const string HeightSha256 = "4dab018861b7db0a0a377818891f92d84c87498f0a01d3f52915bc80c9d4fe61";
        internal const string IgniteSha256 = "b0d5ce2cfbb6b28207df6095d79ed989af8904896671600426bb52ae982a9891";
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int HeightDelegate(IntPtr manager, int tile, int includeBuildings);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int IgniteDelegate(int player, int x, int y, int height, int spread, int half);
        private readonly HeightDelegate collisionHeight;
        private readonly IgniteDelegate ignite;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly FireDamageHook burns;
        private readonly FireSiphonerFlames flames;
        private readonly Dictionary<int, Burst> bursts = new Dictionary<int, Burst>();
        private readonly List<int> stale = new List<int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly Action<int> tickHandler;
        private readonly FireSiphonerRange range;
        private UnitTakeDamageByProjectileEventArgs hitFrame;
        private bool disposed, warned;
        private volatile bool clearRequested;
        private long releases, hits, fires, damageApplied, noDamage, targetChecks, targetMisses, targetHits, targetHp;
        private int contactNotes, targetNotes;
        private volatile RenderStop[] renderStops = Array.Empty<RenderStop>();

        internal FireSiphonerCombat(ManualLogSource log, UnitPlacement placement, FireDamageHook burns,
            FireSiphonerFlames flames, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log; this.placement = placement; this.burns = burns; this.flames = flames;
            NativeGuard.RequirePinnedDll(imageBase);
            NativeGuard.RequireImageBytes(image, HeightRva, 64, HeightSha256, "tile collision height");
            NativeGuard.RequireImageBytes(image, IgniteRva, 64, IgniteSha256, "ground fire creation");
            NativeGuard.RequireImageBytes(image, FiringSequenceRva, 33, FiringSequenceSha256, "native firing hold/recovery sequence");
            collisionHeight = Marshal.GetDelegateForFunctionPointer<HeightDelegate>(IntPtr.Add(imageBase, HeightRva));
            ignite = Marshal.GetDelegateForFunctionPointer<IgniteDelegate>(IntPtr.Add(imageBase, IgniteRva));
            tickHandler = OnTick;
            try
            {
                range = new FireSiphonerRange(log, placement, imageBase, image);
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(OnRelease));
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Subscribe(a => hitFrame = a.Phase == EventHookPhase.Pre ? a : null));
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnFireHit));
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnStartMap.Observable.Subscribe(_ => clearRequested = true));
                GameTimeManagerAPI.Instance.OnTick += tickHandler;
            }
            catch { Dispose(); throw; }
            log.LogInfo("Fire Siphoner combat ready: exact-tag grenades suppressed; 7-tile flame strip, native burning deaths, " +
                "eight-facing gun-aligned AoE, 834 damage per 4-tick contact pulse (0.1s; 8340/s), half the original ground-fire windows, 90% fire resistance. Singleplayer.");
        }

        private bool Enabled => !disposed && placement.IsReady && !GameNetworkAPI.IsMultiplayerGame();
        private void Clear()
        {
            bursts.Clear(); hitFrame = null; renderStops = Array.Empty<RenderStop>();
            contactNotes = targetNotes = 0;
            releases = hits = fires = damageApplied = noDamage = targetChecks = targetMisses = targetHits = targetHp = 0;
            notedContacts.Clear();
        }
        internal bool TryGetAim(int unit, int global, long started, out double dx, out double dy, out double slope, out double distance)
        {
            foreach (RenderStop item in renderStops)
                if (item.Unit == unit && item.Global == global && item.Start == started)
                { dx = item.Dx; dy = item.Dy; slope = item.Slope; distance = item.Distance; return true; }
            dx = dy = slope = distance = 0; return false;
        }
        internal bool TryGetStop(int unit, int global, long started, out double stop)
        {
            foreach (RenderStop item in renderStops)
                if (item.Unit == unit && item.Global == global && item.Start == started) { stop = item.Stop; return true; }
            stop = 0; return false;
        }
        internal bool TryGetEmission(int unit, int global, long started, out int emittedTicks)
        {
            foreach (RenderStop item in renderStops)
                if (item.Unit == unit && item.Global == global && item.Start == started)
                { emittedTicks = item.EmittedTicks; return true; }
            emittedTicks = FireStreamRule.EmitTicks; return false;
        }
        private void OnRelease(ProjectileSpawnEventArgs args)
        {
            try
            {
                if (args == null || args.Phase != EventHookPhase.Pre || args.SkipOriginalFunction || clearRequested || !Enabled ||
                    ((int)args.ProjectileType != 0x22 && (int)args.ProjectileType != 0x24) ||
                    !placement.TryReadTag(args.SourceUnitId, out int global, out UnitVariant variant, out _, out _) ||
                    variant.Key != FireSiphonerFlames.Key || !placement.IsLiveFireSiphoner(args.SourceUnitId, global, out _) ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(args.SourceUnitId, out GameUnit* source) || source == null) return;
                if (bursts.Count >= 64 && !bursts.ContainsKey(args.SourceUnitId)) return;
                if (bursts.TryGetValue(args.SourceUnitId, out Burst existing) && existing.Global == global && existing.Active)
                { args.SkipOriginalFunction = true; args.ReturnValue = 0; return; }
                double x = source->r_CurrentWorldPositionX, y = source->r_CurrentWorldPositionY;
                double dx = args.TargetWorldTileX - x, dy = args.TargetWorldTileY - y;
                double length = Math.Sqrt(dx * dx + dy * dy);
                if (length < 1 || Math.Abs(args.SourceWorldTileX - x) > 16 || Math.Abs(args.SourceWorldTileY - y) > 16) return;
                double height = source->r_HeightElevation + source->N0000006A + 30;
                long tick = UnitSprites.SimulationTick;
                var burst = new Burst(global, source->r_ControllableForPlayerId, tick,
                    x, y, height, dx / length, dy / length, (args.TargetElevation - height) / length);
                SetGunAim(args.SourceUnitId, burst, (int)source->r_Direction);
                burst.Target = source->r_RangedAttackTargetUnitId;
                burst.Distance = Math.Min(length, FireStreamRule.RangeFine);
                if (burst.Target > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(burst.Target, out GameUnit* target) && target != null)
                    burst.TargetGlobal = target->r_GlobalId;
                burst.Stop = Trace(burst);
                if (!flames.CaptureRelease(args.SourceUnitId, global, tick)) return;
                bursts[args.SourceUnitId] = burst;
                args.SkipOriginalFunction = true; args.ReturnValue = 0;
                if (++releases <= 3) log.LogInfo("Fire Siphoner: grenade replaced by stream for global " + global + ", unobstructed reach " + burst.Stop.ToString("F1") + " fine units.");
            }
            catch (Exception ex) { Warn("Release replacement failed; this shot retains the native attack.", ex); }
        }

        private double Trace(Burst b) => TraceRay(b.X, b.Y, b.Height, b.Dx, b.Dy, b.Slope, FireStreamRule.RangeFine);

        private double TraceRay(double sx, double sy, double sh, double dx, double dy, double slope, double limit)
        {
            var api = GameTileManagerAPI.Instance;
            // One-fine-unit steps cannot jump over an 8-unit cell or a thin wall row.
            for (int distance = 4; distance <= Math.Ceiling(limit); distance++)
            {
                int x = (int)Math.Floor((sx + dx * distance) / 8), y = (int)Math.Floor((sy + dy * distance) / 8);
                if (x < 0 || y < 0 || x >= 800 || y >= 800) return distance - 1;
                int tile = api.GetTileId(x, y);
                if (!api.IsValidTileId(tile) || sh + slope * distance <= collisionHeight(api.GetTileManager(), tile, 1))
                    return distance - 1;
            }
            return limit;
        }

        private void OnTick(int ignored)
        {
            try
            {
                if (clearRequested) { Clear(); clearRequested = false; }
                if (!Enabled) { Clear(); return; }
                long tick = UnitSprites.SimulationTick;
                stale.Clear();
                foreach (var pair in bursts)
                {
                    Burst b = pair.Value;
                    long elapsed = tick - b.Start;
                    if (FireStreamRule.Finished(elapsed, b.EmittedTicks) ||
                        !placement.IsLiveFireSiphoner(pair.Key, b.Global, out int state) ||
                        !(state == 0 || state == 4 || state == 5 || state == 6 || state == 8 || state == 11))
                    { stale.Add(pair.Key); continue; }
                    int age = (int)elapsed;
                    if (b.Active)
                    {
                        string stopReason = "state_changed";
                        if (state != 6 || !KeepFiring(pair.Key, b, out stopReason))
                        {
                            if (targetNotes < 8)
                            {
                                targetNotes++;
                                log.LogInfo("fire_stream_stop source_global=" + b.Global + " target=" + b.Target +
                                    " target_global=" + b.TargetGlobal + " age=" + age + " state=" + state + " reason=" + stopReason);
                            }
                            b.Active = false; b.EmittedTicks = age;
                            ReleaseHold(pair.Key, b);
                        }
                    }
                    if (age / FireStreamRule.PulseTicks == b.LastPulse) continue;
                    b.LastPulse = age / FireStreamRule.PulseTicks;
                    b.Stop = Trace(b); // update aim/collision while holding; obstruction still blocks the tail
                    Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    for (int i = 0; i < units.Length; i++)
                    {
                        ref GameUnit unit = ref units[i];
                        int id = i + 1;
                        if (id == pair.Key || unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0 || unit.r_GlobalId > int.MaxValue) continue;
                        bool intended = id == b.Target && unit.r_GlobalId == b.TargetGlobal;
                        if (intended) targetChecks++;
                        if (!FireStreamRule.Hits(unit.r_CurrentWorldPositionX, unit.r_CurrentWorldPositionY,
                            unit.r_HeightElevation + unit.N0000006A, b.X, b.Y, b.Height, b.Dx, b.Dy, b.Slope, b.Stop, age, b.EmittedTicks))
                        {
                            if (intended) NoteMiss(id, b, age, "geometry/front/range/height");
                            continue;
                        }
                        double vx = unit.r_CurrentWorldPositionX - b.X, vy = unit.r_CurrentWorldPositionY - b.Y;
                        double distance = Math.Sqrt(vx * vx + vy * vy), along = vx * b.Dx + vy * b.Dy;
                        // The stream has width: an off-centre victim still needs an unobstructed
                        // ray, so the edge cannot burn through a wall beside the centreline.
                        if (distance < 1 || TraceRay(b.X, b.Y, b.Height, vx / distance, vy / distance,
                            b.Slope * along / distance, distance) < distance)
                        {
                            if (intended) NoteMiss(id, b, age, "victim-line-of-sight");
                            continue;
                        }
                        uint before = unit.r_CurrentHealth;
                        int applied = burns.ApplyStreamBurn(id, (int)unit.r_GlobalId, b.Player, FireStreamRule.DamagePerPulse);
                        if (applied > 0) { hits++; damageApplied += applied; }
                        else noDamage++;
                        if (intended && applied > 0) { targetHits++; targetHp += applied; }
                        // One sample per source/recipient identity, capped to 16 per map.
                        // No per-pulse audio, disk writes, or unbounded diagnostic history.
                        long identity = ((long)b.Global << 32) | unit.r_GlobalId;
                        if (contactNotes < 16 && notedContacts.Add(identity))
                        {
                            contactNotes++;
                            string key = placement.TryReadTag(id, out _, out UnitVariant tagged, out _, out _) ? tagged.Key : "native";
                            log.LogInfo("fire_contact source_global=" + b.Global + " source_player=" + (b.Player & 255) +
                                " target=" + b.Target + " target_global=" + b.TargetGlobal + " victim=" + id +
                                " victim_global=" + unit.r_GlobalId + " victim_key=" + key +
                                " victim_type=" + (int)unit.r_UnitChimp + " victim_player=" + unit.r_ControllableForPlayerId +
                                " intended=" + intended + " hp_before=" + before + " hp_after=" + unit.r_CurrentHealth +
                                " requested=" + FireStreamRule.DamagePerPulse + " hp_removed=" + applied +
                                " burn_route=" + burns.LastStreamRoute + " applied_amount=" + burns.LastStreamAmount +
                                " flags=" + ((ushort)unit.r_IsKilledByProjectile));
                        }
                    }
                    IgniteReachedGround(b, age);
                }
                foreach (int id in stale) bursts.Remove(id);
                var stops = bursts.Count == 0 ? Array.Empty<RenderStop>() : new RenderStop[bursts.Count]; int at = 0;
                foreach (var pair in bursts) stops[at++] = new RenderStop(pair.Key, pair.Value);
                renderStops = stops;
                if (tick % 1200 == 0 && releases > 0)
                    log.LogInfo("Fire Siphoner totals: streams=" + releases + ", verified damaging contacts=" + hits +
                        ", HP removed=" + damageApplied + ", contacts without HP loss=" + noDamage +
                        ", successful ground-fire calls=" + fires + ", intended checks=" + targetChecks +
                        ", intended misses=" + targetMisses + ", intended hits=" + targetHits + ", intended HP=" + targetHp + ".");
            }
            catch (Exception ex) { Clear(); Warn("Stream tick failed; active bursts cleared.", ex); }
        }

        private readonly HashSet<long> notedContacts = new HashSet<long>();
        private void NoteMiss(int id, Burst b, int age, string reason)
        {
            targetMisses++;
            if (targetNotes >= 8 || !b.Active || age < FireStreamRule.TravelTicks || b.MissNoted) return;
            targetNotes++; b.MissNoted = true;
            string details = "";
            if (GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* target) && target != null && target->r_GlobalId == b.TargetGlobal)
            {
                double vx = target->r_CurrentWorldPositionX - b.X, vy = target->r_CurrentWorldPositionY - b.Y;
                double along = vx * b.Dx + vy * b.Dy;
                details = " along=" + along.ToString("F2", System.Globalization.CultureInfo.InvariantCulture) +
                    " across=" + Math.Abs(vx * b.Dy - vy * b.Dx).ToString("F2", System.Globalization.CultureInfo.InvariantCulture) +
                    " ray_height=" + (b.Height + b.Slope * along).ToString("F2", System.Globalization.CultureInfo.InvariantCulture) +
                    " victim_bottom=" + (target->r_HeightElevation + target->N0000006A) + " victim_hp=" + target->r_CurrentHealth;
            }
            log.LogInfo("fire_target_miss source_global=" + b.Global + " target=" + id +
                " target_global=" + b.TargetGlobal + " age=" + age + " stop=" + b.Stop.ToString("F2", System.Globalization.CultureInfo.InvariantCulture) +
                " reason=" + reason + details);
        }

        private bool KeepFiring(int id, Burst b, out string reason)
        {
            reason = "identity/order/position_changed";
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* source) || source == null ||
                source->r_RangedAttackTargetUnitId != b.Target ||
                (source->r_ControllableForPlayerId) != b.Player ||
                Math.Abs(source->r_CurrentWorldPositionX - b.X) > 2 || Math.Abs(source->r_CurrentWorldPositionY - b.Y) > 2) return false;
            double tx = source->r_LookAtWorldPositionX, ty = source->r_LookAtWorldPositionY, th = source->r_LookAtHeight + 30;
            if (b.Target > 0)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(b.Target, out GameUnit* target) || target == null ||
                    target->r_GlobalId != b.TargetGlobal || target->r_AliveState != AliveState.IsAlive) return false;
                tx = target->r_CurrentWorldPositionX; ty = target->r_CurrentWorldPositionY;
                th = target->r_HeightElevation + target->N0000006A + 26;
            }
            else if (b.Target != -1) return false;
            double dx = tx - b.X, dy = ty - b.Y, distance = Math.Sqrt(dx * dx + dy * dy);
            if (distance < 1 || distance > FireStreamRule.RangeFine) { reason = "target_out_of_range"; return false; }
            SetGunAim(id, b, (int)source->r_Direction);
            b.Distance = distance;
            // Validate acquisition LOS separately; the damage fan itself follows
            // the gun's fixed facing, not a continuously steered target vector.
            if (TraceRay(b.X, b.Y, b.Height, dx / distance, dy / distance,
                (th - b.Height) / distance, distance) + 1 < distance) { reason = "target_obstructed"; return false; }
            // Counter 2/3 produces native phases 20/21: safely past the one-shot
            // release at phase 19, still inside the approved aim-held art.
            source->r_AnimationTimer = FireStreamRule.HoldCounter;
            source->r_CurrentSpriteAnimationFrame = 20;
            source->r_AnimationFrame = (uint)(0x179 + 20 * 8 + ((int)source->r_Direction & 7));
            return true;
        }

        private void SetGunAim(int id, Burst b, int facing)
        {
            FireAimRule.Facing(facing, out b.Dx, out b.Dy);
            placement.TryReadFireMotion(id, b.Global, out _, out int band);
            b.Slope = FireAimRule.Pitch(band);
        }

        private void ReleaseHold(int id, Burst b)
        {
            if (placement.IsLiveFireSiphoner(id, b.Global, out int state) && state == 6 &&
                GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* source) && source != null)
                source->r_AnimationTimer = FireStreamRule.RecoveryCounter;
            // Orders/death changed the state themselves; never overwrite those.
        }

        private void IgniteReachedGround(Burst b, int age)
        {
            if (!b.Active) return;
            long window = age / FireStreamRule.IgnitionWindowTicks;
            if (b.GroundWindow != window) { b.GroundWindow = window; b.GroundChecked.Clear(); b.Fires = 0; }
            if (!FireStreamRule.IgnitionWindowEnabled(b.Global, window)) return;
            if (b.Fires >= FireStreamRule.MaxIgnitions) return;
            var api = GameTileManagerAPI.Instance;
            double end = Math.Min(b.Stop, FireStreamRule.Front(age));
            for (double d = Math.Max(8, FireStreamRule.Tail(age, b.EmittedTicks)); d <= end && b.Fires < FireStreamRule.MaxIgnitions; d += 4)
            {
                int x = (int)Math.Round(b.X + b.Dx * d), y = (int)Math.Round(b.Y + b.Dy * d);
                int tile = api.GetTileId(x / 8, y / 8);
                if (!api.IsValidTileId(tile) || !b.GroundChecked.Add(tile)) continue;
                int ground = api.GetTileHeight(tile), obstruction = collisionHeight(api.GetTileManager(), tile, 1);
                double gap = b.Height + b.Slope * d - ground;
                // Burning droplets can land on nearby ground, never underneath a tower/cliff shot.
                if (obstruction > ground || gap < 0 || gap > 35 ||
                    !FireStreamRule.Ignites(b.Global, b.Start + window * FireStreamRule.IgnitionWindowTicks, tile)) continue;
                if (ignite(b.Player, x, y, ground, 1, 0) != 0) { b.Fires++; fires++; }
            }
        }

        private void OnFireHit(UnitTakeDamageByProjectileExEventArgs args)
        {
            try
            {
                var frame = hitFrame;
                if (args == null || args.Phase != EventHookPhase.Pre || frame == null || args.Damage <= 0 || !Enabled ||
                    !placement.TryReadTag(frame.AttackedUnitId, out int global, out UnitVariant variant, out _, out _) ||
                    variant.Key != FireSiphonerFlames.Key || !placement.IsLiveFireSiphoner(frame.AttackedUnitId, global, out _) ||
                    !GameProjectileManagerAPI.Instance.TryGetProjectileById(frame.ProjectileId, out GameProjectile* projectile) || projectile == null) return;
                if (AuraRule.Classify((int)projectile->r_ProjectileType, (ushort)projectile->N0000545F) == AuraHit.Fire)
                    args.Damage = AuraRule.Scale(args.Damage, FireStreamRule.DamageTakenPercent);
            }
            catch (Exception ex) { Warn("Fire projectile resistance could not be applied to this hit.", ex); }
        }

        private void Warn(string message, Exception ex)
        {
            if (warned) return; warned = true;
            try { log.LogWarning("Fire Siphoner: " + message + " " + ex); } catch { }
        }
        public void Dispose()
        {
            disposed = true;
            GameTimeManagerAPI.Instance.OnTick -= tickHandler;
            foreach (var subscription in subscriptions) subscription.Dispose();
            subscriptions.Clear(); Clear();
            range?.Dispose();
        }
        private sealed class Burst
        {
            internal readonly int Global, Player;
            internal readonly long Start;
            internal readonly double X, Y, Height;
            internal double Dx, Dy, Slope, Distance;
            internal double Stop;
            internal int LastPulse = -1, Fires;
            internal int Target, EmittedTicks = int.MaxValue;
            internal uint TargetGlobal;
            internal bool Active = true, MissNoted;
            internal long GroundWindow = -1;
            internal readonly HashSet<int> GroundChecked = new HashSet<int>();
            internal Burst(int global, int player, long start, double x, double y, double height, double dx, double dy, double slope)
            { Global = global; Player = player; Start = start; X = x; Y = y; Height = height; Dx = dx; Dy = dy; Slope = slope; }
        }
        private readonly struct RenderStop
        {
            internal readonly int Unit, Global;
            internal readonly long Start;
            internal readonly double Stop, Dx, Dy, Slope, Distance;
            internal readonly int EmittedTicks;
            internal RenderStop(int unit, Burst b)
            { Unit = unit; Global = b.Global; Start = b.Start; Stop = b.Stop; EmittedTicks = b.EmittedTicks; Dx = b.Dx; Dy = b.Dy; Slope = b.Slope; Distance = b.Distance; }
        }
    }
}
