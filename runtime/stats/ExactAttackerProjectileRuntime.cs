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
using System.Reflection;

namespace ByzantineStats
{
    /// <summary>
    /// Source-only candidate for three exact-identity projectile attackers. Nothing here alters
    /// native carrier damage tables, stock arrows, or a projectile's visible flight. The owning
    /// plugin supplies a resolver that checks its saved tag against both the live unit slot and
    /// the expected global ID. In-flight attribution is a spawn-time snapshot, so an arrow keeps
    /// its shooter if the unit dies or its slot is recycled before impact.
    /// </summary>
    internal sealed unsafe class ExactAttackerProjectileRuntime : IDisposable
    {
        private readonly ManualLogSource log;
        private readonly Func<int, uint, string> resolveExact;
        private readonly Func<bool> canMutate;
        // (projectile slot/global, source slot/global, source owner) -> an accepted ammo
        // receipt. Null deliberately leaves Vanguard javelin bonuses disabled.
        private readonly Func<int, uint, int, uint, int, bool> verifyVanguardAmmoReceipt;
        private readonly bool requireVanguardAmmoReceipt;
        private readonly object engineLock;
        private readonly ExactShotTracker shots = new ExactShotTracker();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private bool installed, disposed, warned;
        private UnitTakeDamageByProjectileEventArgs frame;

        internal long SentinelShots { get; private set; }
        internal long BorderRiderShots { get; private set; }
        internal long VanguardShots { get; private set; }
        internal long AdjustedHits { get; private set; }
        internal long UnverifiedDeletes { get; private set; }
        internal int TrackedShots { get { lock (engineLock) return shots.Count; } }

        internal ExactAttackerProjectileRuntime(ManualLogSource log,
            Func<int, uint, string> resolveExact, Func<bool> canMutate,
            Func<int, uint, int, uint, int, bool> verifyVanguardAmmoReceipt = null,
            bool requireVanguardAmmoReceipt = true)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.resolveExact = resolveExact ?? throw new ArgumentNullException(nameof(resolveExact));
            this.canMutate = canMutate ?? throw new ArgumentNullException(nameof(canMutate));
            this.verifyVanguardAmmoReceipt = verifyVanguardAmmoReceipt;
            this.requireVanguardAmmoReceipt = requireVanguardAmmoReceipt;
            engineLock = typeof(global::EngineInterface).GetField("threadLock",
                BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal void Install()
        {
            if (disposed) throw new ObjectDisposedException(nameof(ExactAttackerProjectileRuntime));
            if (installed) throw new InvalidOperationException("Projectile runtime already installed.");
            installed = true;
            try
            {
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(OnSpawn));
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileDelete.Observable.Subscribe(OnDelete));
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Subscribe(args =>
                { frame = args.Phase == EventHookPhase.Pre ? args : null; }));
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnHit));
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnStartMap.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
            }
            catch { Dispose(); throw; }
            log.LogInfo("Exact Byzantine outgoing projectiles armed: Sentinel/Border Rider arrows, " +
                (!requireVanguardAmmoReceipt ? "Vanguard 120% damage; native ammunition behaviour retained" :
                    verifyVanguardAmmoReceipt == null ? "Vanguard bonuses disabled until ammo-ledger gate is supplied" :
                    "Vanguard unit-target javelins gated by accepted ammo receipts") +
                "; no carrier-wide tables changed. In-flight shots " +
                "from a loaded save retain native damage until newly spawned.");
        }

        private bool Enabled
        {
            get
            {
                if (!installed || disposed) return false;
                try { return canMutate() && !GameNetworkAPI.IsMultiplayerGame(); }
                catch { return false; }
            }
        }

        internal void Reset() { lock (engineLock) { shots.Clear(); frame = null; } }

        private static bool TryKind(string key, eChimps carrier, ProjectileType type,
            out ExactShotKind kind)
        {
            kind = default(ExactShotKind);
            bool bow = type == ProjectileType.ArcherArrow || type == ProjectileType.UnkMissile24;
            if (bow && carrier == eChimps.CHIMP_TYPE_ARCHER &&
                string.Equals(key, "byzantine:sentinel", StringComparison.Ordinal))
            { kind = ExactShotKind.SentinelArrow; return true; }
            if (bow && carrier == eChimps.CHIMP_TYPE_ARAB_HORSEMAN &&
                string.Equals(key, "byzantine:border_rider", StringComparison.Ordinal))
            { kind = ExactShotKind.BorderRiderArrow; return true; }
            if (type == ProjectileType.BedouinLance && carrier == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER &&
                string.Equals(key, "byzantine:vanguard", StringComparison.Ordinal))
            { kind = ExactShotKind.VanguardJavelin; return true; }
            return false;
        }

        private static ExactShotTarget Target(eChimps type)
        {
            switch (type)
            {
                case eChimps.CHIMP_TYPE_XBOWMAN: return ExactShotTarget.Crossbowman;
                case eChimps.CHIMP_TYPE_ARAB_HORSEMAN: return ExactShotTarget.HorseArcher;
                case eChimps.CHIMP_TYPE_MACEMAN: return ExactShotTarget.Maceman;
                case eChimps.CHIMP_TYPE_BEDOUIN_CAMEL_LANCER: return ExactShotTarget.CamelLancer;
                case eChimps.CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL: return ExactShotTarget.HeavyCamel;
                case eChimps.CHIMP_TYPE_KNIGHT: return ExactShotTarget.Knight;
                default: return ExactShotTarget.Other;
            }
        }

        private void OnSpawn(ProjectileSpawnEventArgs args)
        {
            if (disposed || args.Phase != EventHookPhase.Post || args.ReturnValue <= 0 ||
                args.ReturnValue > int.MaxValue) return;
            try
            {
                int slot = (int)args.ReturnValue;
                lock (engineLock)
                {
                    // Every successful spawn replaces this slot, even when another mod or an
                    // ordinary unit fired it. This prevents a recycled projectile inheriting us.
                    shots.Forget(slot);
                    if (!Enabled || args.SourceUnitId <= 0) return;
                    var projectiles = GameProjectileManagerAPI.Instance;
                    var units = GameUnitManagerAPI.Instance;
                    if (!projectiles.IsValidId(slot) || !units.IsValidId(args.SourceUnitId) ||
                        !projectiles.TryGetProjectileById(slot, out GameProjectile* projectile) ||
                        projectile == null || projectile->r_GlobalId == 0 ||
                        projectile->r_SourceUnitId != args.SourceUnitId ||
                        projectile->r_ProjectileType != args.ProjectileType ||
                        !units.TryGetUnitById(args.SourceUnitId, out GameUnit* source) ||
                        source == null || source->r_AliveState != AliveState.IsAlive ||
                        source->r_GlobalId == 0 || source->r_GlobalId > int.MaxValue) return;

                    uint sourceGlobal = source->r_GlobalId;
                    string key = resolveExact(args.SourceUnitId, sourceGlobal);
                    if (!TryKind(key, source->r_UnitChimp, projectile->r_ProjectileType,
                        out ExactShotKind kind)) return;
                    if (!shots.Record(new ExactShot(slot, projectile->r_GlobalId,
                        args.SourceUnitId, sourceGlobal, (int)projectile->r_ProjectileType, kind))) return;
                    switch (kind)
                    {
                        case ExactShotKind.SentinelArrow: SentinelShots++; break;
                        case ExactShotKind.BorderRiderArrow: BorderRiderShots++; break;
                        case ExactShotKind.VanguardJavelin: VanguardShots++; break;
                    }
                }
            }
            catch (Exception ex) { Warn("Exact projectile spawn attribution failed: " + ex); }
        }

        private void OnDelete(ProjectileDeleteEventArgs args)
        {
            if (disposed || args.Phase != EventHookPhase.Pre) return;
            try
            {
                lock (engineLock)
                {
                    if (!shots.Contains(args.ProjectileId)) return;
                    uint global = 0;
                    var api = GameProjectileManagerAPI.Instance;
                    if (api.IsValidId(args.ProjectileId) &&
                        api.TryGetProjectileById(args.ProjectileId, out GameProjectile* projectile) &&
                        projectile != null) global = projectile->r_GlobalId;
                    // Native delete retires the slot. A mismatched global means the stored
                    // receipt was stale, and is also removed rather than kept for reuse.
                    if (!shots.Retire(args.ProjectileId, global)) UnverifiedDeletes++;
                }
            }
            catch (Exception ex) { Warn("Exact projectile delete attribution failed: " + ex); }
        }

        private void OnHit(UnitTakeDamageByProjectileExEventArgs args)
        {
            if (!Enabled || args.Phase != EventHookPhase.Pre || args.Damage <= 0 ||
                frame == null) return;
            try
            {
                lock (engineLock)
                {
                    var projectiles = GameProjectileManagerAPI.Instance;
                    var units = GameUnitManagerAPI.Instance;
                    // The plain entry hook supplies the native arguments; Ex's stack-derived
                    // ID fields are not trusted for attribution or selecting the defender.
                    int projectileId = frame.ProjectileId, victimId = frame.AttackedUnitId;
                    if (!projectiles.IsValidId(projectileId) ||
                        !projectiles.TryGetProjectileById(projectileId,
                            out GameProjectile* projectile) || projectile == null ||
                        !shots.TryMatch(projectileId, projectile->r_GlobalId,
                            projectile->r_SourceUnitId, projectile->r_SourceUnitId,
                            (int)projectile->r_ProjectileType, out ExactShot shot) ||
                        !units.IsValidId(victimId) ||
                        !units.TryGetUnitById(victimId, out GameUnit* victim) ||
                        victim == null || victim->r_AliveState != AliveState.IsAlive) return;

                    // If the source still exists as the same global ID, also re-check its exact
                    // tag. If it died or its slot was recycled, the immutable projectile record
                    // remains authoritative; a new occupant cannot acquire this shot.
                    if (units.IsValidId(shot.SourceSlot) &&
                        units.TryGetUnitById(shot.SourceSlot, out GameUnit* source) &&
                        source != null && source->r_AliveState == AliveState.IsAlive &&
                        source->r_GlobalId == shot.SourceGlobal &&
                        (!TryKind(resolveExact(shot.SourceSlot, shot.SourceGlobal),
                            source->r_UnitChimp, projectile->r_ProjectileType,
                            out ExactShotKind liveKind) || liveKind != shot.Kind)) return;

                    // An exact Vanguard tag alone is insufficient: a depleted/held unit could
                    // still emit a native Skirmisher throw through another route. The ammo
                    // ledger must have accepted this same projectile/global source at spawn.
                    if (requireVanguardAmmoReceipt && shot.Kind == ExactShotKind.VanguardJavelin &&
                        (verifyVanguardAmmoReceipt == null ||
                         projectile->r_PlayerSourceId > int.MaxValue ||
                         !verifyVanguardAmmoReceipt(shot.Slot, shot.ProjectileGlobal,
                             shot.SourceSlot, shot.SourceGlobal,
                             (int)projectile->r_PlayerSourceId))) return;

                    ExactShotTarget target = resolveExact(victimId, victim->r_GlobalId) == null
                        ? Target(victim->r_UnitChimp) : ExactShotTarget.Other;
                    if (!ExactProjectileRules.TryFactor(shot.Kind, target,
                        out int numerator, out int denominator)) return;
                    int liveRow = shot.Kind == ExactShotKind.VanguardJavelin
                        ? units.GetRangedJavelinDamageTo(victim->r_UnitChimp)
                        : units.GetRangedArrowDamageTo(victim->r_UnitChimp);
                    if (liveRow <= 0) return;
                    args.Damage = ExactProjectileRules.Scale(args.Damage, numerator, denominator);
                    AdjustedHits++;
                }
            }
            catch (Exception ex) { Warn("Exact projectile hit adjustment failed; native damage kept: " + ex); }
        }

        private void Warn(string message)
        {
            if (warned) return;
            warned = true;
            log.LogError(message);
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            for (int i = subscriptions.Count - 1; i >= 0; i--) subscriptions[i].Dispose();
            subscriptions.Clear();
            lock (engineLock) shots.Clear();
            installed = false;
        }
    }
}
