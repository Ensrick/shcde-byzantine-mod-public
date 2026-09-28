using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Diagnostics;

namespace ByzantineUnits
{
    /// <summary>
    /// The Icon Bearer's aura (AuraRule): every unit of a tagged Icon Bearer's owner within 11 tiles
    /// of him takes 30% less damage from arrows and from fire. Singleplayer only; his healing is
    /// unchanged. Everything here runs on the game's engine thread ("Stronghold1Engine", inside
    /// EngineInterface.run's lock): the tick event (the Script Extender raises it from its hook in
    /// the native tick, BulkTimeDetours) and both projectile damage events (raised inside the native
    /// projectile damage function), so the per-tick list of Icon Bearers needs no lock of its own.
    ///
    /// Projectile hits. The Script Extender detours FUN_180192750 (c_game_unit_takedamage_projectile):
    /// OnUnitTakeProjectileDamage Pre, then the native function, inside which the context hook at
    /// RVA 0x19307E raises OnUnitTakeProjectileDamageEx with the final damage and writes its Damage
    /// back before the HP subtraction, then Post (BulkUnitDetours.cs:98-112 and 1532-1554). Ex reads
    /// its unit and projectile IDs from stack slots that hold registers of the Script Extender's own
    /// entry detour [unverified], so the IDs come from the plain Pre event's arguments, which are what
    /// the native function received; how often Ex's own IDs differ is counted and logged. Every
    /// subscriber shares one args object, so this scaling multiplies with the Vanguard balance
    /// plugin's in either order.
    ///
    /// Burns from standing in fire go through FUN_180192400, where no event names the victim;
    /// FireDamageHook calls TryScaleBurn from its own hook there.
    /// </summary>
    internal sealed unsafe class IconBearerAura : IDisposable
    {
        private const long LogEveryMs = 30000;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly List<AuraSource> scan = new List<AuraSource>();
        private readonly Stopwatch clock = Stopwatch.StartNew();
        private readonly Action<int> tickHandler;
        // Replaced whole each tick, so a map event on another thread can empty it safely.
        private volatile AuraSource[] sources = Array.Empty<AuraSource>();
        private volatile UnitTakeDamageByProjectileEventArgs frame; // the plain Pre args of the hit in progress
        private long arrowHits, boltHits, fireHits, burnHits, hitEvents, idMismatches, unframedHits;
        private long burnsChecked, burnsRejected;
        private long lastLogMs;
        private string lastCounts = "";
        private bool disposed, warnedTick, warnedHit, warnedBurn;

        internal IconBearerAura(ManualLogSource log, UnitPlacement placement)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            tickHandler = OnTick;
            try
            {
                GameTimeManagerAPI.Instance.OnTick += tickHandler;
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Subscribe(OnHitFrame));
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnHitDamage));
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(args => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(args => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(args => Reset()));
                subscriptions.Add(MapLoaderR3EventHooks.OnStartMap.Observable.Subscribe(args => Reset()));
            }
            catch { Dispose(); throw; }
        }

        /// <summary>Tagged Icon Bearers on the map at the last tick.</summary>
        internal int Bearers => sources.Length;

        /// <summary>Whether any tagged Icon Bearer was on the map at the last tick: the one check a
        /// burn costs while there is none.</summary>
        internal bool HasSources => sources.Length != 0;

        /// <summary>FireDamageHook: a burn reached the unit check (engine thread).</summary>
        internal void CountBurnChecked() => burnsChecked++;

        /// <summary>FireDamageHook: a burn whose unit did not resolve to the hooked record.</summary>
        internal void CountBurnRejected() => burnsRejected++;

        private bool Enabled
        {
            get
            {
                if (disposed || !placement.IsReady) return false;
                try { return !GameNetworkAPI.IsMultiplayerGame(); }
                catch { return false; }
            }
        }

        private void Reset()
        {
            sources = Array.Empty<AuraSource>();
            frame = null;
        }

        private void OnTick(int tick)
        {
            try
            {
                if (Enabled) placement.CollectIconBearers(scan);
                else scan.Clear();
                sources = scan.Count == 0 ? Array.Empty<AuraSource>() : scan.ToArray();
                LogCounts();
            }
            catch (Exception ex)
            {
                sources = Array.Empty<AuraSource>();
                WarnOnce(ref warnedTick, "Icon Bearer aura: the tick scan failed; the aura rests until the next tick.", ex);
            }
        }

        private void OnHitFrame(UnitTakeDamageByProjectileEventArgs args)
        {
            if (args == null) return;
            frame = args.Phase == EventHookPhase.Pre ? args : null;
        }

        private void OnHitDamage(UnitTakeDamageByProjectileExEventArgs args)
        {
            // Inside the native damage function: never throw back into it.
            try
            {
                if (args == null || args.Phase != EventHookPhase.Pre) return;
                hitEvents++;
                UnitTakeDamageByProjectileEventArgs current = frame;
                if (current == null) { unframedHits++; return; }
                int victim = current.AttackedUnitId, projectileId = current.ProjectileId;
                if (args.AttackedUnitId != victim || args.ProjectileId != projectileId) idMismatches++;
                if (args.Damage <= 0 || sources.Length == 0 || !Enabled ||
                    !GameProjectileManagerAPI.Instance.IsValidId(projectileId) ||
                    !GameProjectileManagerAPI.Instance.TryGetProjectileById(projectileId, out GameProjectile* projectile) ||
                    projectile == null) return;
                AuraHit hit = AuraRule.Classify((int)projectile->r_ProjectileType, (ushort)projectile->N0000545F);
                int percent = AuraRule.PercentFor(hit);
                if (percent >= 100 || !InAura(victim)) return;
                args.Damage = AuraRule.Scale(args.Damage, percent);
                if (hit == AuraHit.Arrow) arrowHits++;
                else if (hit == AuraHit.Bolt) boltHits++;
                else fireHits++;
            }
            catch (Exception ex)
            {
                WarnOnce(ref warnedHit, "Icon Bearer aura: a projectile hit could not be checked; that hit keeps its damage.", ex);
            }
        }

        /// <summary>
        /// One burn from standing in fire, from FireDamageHook inside FUN_180192400: the final amount
        /// the native routine is about to subtract. Engine thread. Returns true and the lowered
        /// amount when the unit is inside an aura.
        /// </summary>
        internal bool TryScaleBurn(int unitId, ref int amount)
        {
            try
            {
                if (amount <= 0 || sources.Length == 0 || !Enabled || !InAura(unitId)) return false;
                amount = AuraRule.Scale(amount, AuraRule.FireDamagePercent);
                burnHits++;
                return true;
            }
            catch (Exception ex)
            {
                WarnOnce(ref warnedBurn, "Icon Bearer aura: a burn could not be checked; that burn keeps its damage.", ex);
                return false;
            }
        }

        /// <summary>Logs a failure once; the logging itself can never throw back into native code.</summary>
        private void WarnOnce(ref bool warned, string message, Exception ex)
        {
            if (warned) return;
            warned = true;
            try { log.LogWarning(message + " " + ex); }
            catch { /* Nothing may reach the native caller. */ }
        }

        /// <summary>A live unit of an Icon Bearer's owner within the radius of one of his Icon Bearers.</summary>
        private bool InAura(int unitId)
        {
            if (unitId < GameUnitManager.FirstLiveUnitId || unitId > GameUnitManager.LastLiveUnitId ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive) return false;
            return AuraRule.Covers(sources, unit->r_ControllableForPlayerId | (unit->N00000569 << 8),
                unit->r_CurrentWorldPositionX, unit->r_CurrentWorldPositionY);
        }

        private void LogCounts()
        {
            long now = clock.ElapsedMilliseconds;
            if (now - lastLogMs < LogEveryMs) return;
            lastLogMs = now;
            string counts = $"{arrowHits}/{boltHits}/{fireHits}/{burnHits}/{idMismatches}/{unframedHits}/{burnsChecked}/{burnsRejected}";
            if (counts == lastCounts) return;
            lastCounts = counts;
            log.LogInfo($"Icon Bearer aura so far: {arrowHits} arrow hits, {fireHits} fire-weapon hits and {burnHits} burns " +
                $"lowered{(AuraRule.CrossbowBolts ? $", {boltHits} crossbow bolts" : "")}; {sources.Length} tagged Icon Bearer(s) on the map. " +
                $"Burns checked while an Icon Bearer was on the map: {burnsChecked} ({burnsRejected} failed the unit check). " +
                $"Projectile hits seen: {hitEvents}; the SE's Ex event named other IDs on {idMismatches}, {unframedHits} had no Pre frame.");
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            try { GameTimeManagerAPI.Instance.OnTick -= tickHandler; } catch { /* best effort at shutdown */ }
            foreach (IDisposable subscription in subscriptions) subscription?.Dispose();
            subscriptions.Clear();
            sources = Array.Empty<AuraSource>();
            frame = null;
        }
    }
}
