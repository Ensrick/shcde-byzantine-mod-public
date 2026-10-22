using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;

namespace ByzantineStats
{
    [BepInPlugin("ByzantineRosterBalance", "Byzantine roster balance", "0.1.7")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantinePreview")]
    [BepInDependency("ByzantineUnits")]
    [BepInDependency("ByzantineHopliteBalance", "0.2.0")]
    public sealed unsafe class RosterBalancePlugin : BaseUnityPlugin
    {
        // SHCDE destroys startup Unity components after Chainloader completes.
        // Native event/save handlers must live independently of that component.
        private static readonly List<IDisposable> runtimes = new List<IDisposable>();
        private static ManualLogSource retainedLog;
        private static ConfigEntry<bool> balanceEnabled, health, movement, melee, defence, shooting;
        private static RosterIdentity identity;
        private static ExactUnitStatsRuntime combat;
        private static ExactAttackerProjectileRuntime arrows;
        private static bool started;
        // Published only after the complete owner startup succeeds, independent of its Unity shell.
        private static ExactUnitStatsRuntime vanguardIntent;

        /// <summary>Configured exact Vanguard pace, not transient native update fields.
        /// False/(-1,-1) means unknown: keep native mapped art. No stats or native state is written.</summary>
        public static bool TryGetVanguardMovementIntent(int slot, int expectedGlobal,
            out int desiredDelay, out int crossbowDelay)
        {
            desiredDelay = crossbowDelay = -1;
            try
            {
                ExactUnitStatsRuntime owner = Volatile.Read(ref vanguardIntent);
                if (owner == null || balanceEnabled?.Value != true || health?.Value != true || movement?.Value != true ||
                    !owner.TryReadVanguardMovementIntent(slot, expectedGlobal, out int desired, out int reference) ||
                    !ReferenceEquals(Volatile.Read(ref vanguardIntent), owner) ||
                    balanceEnabled?.Value != true || health?.Value != true || movement?.Value != true) return false;
                desiredDelay = desired; crossbowDelay = reference; return true;
            }
            catch { return false; }
        }

        private void Awake()
        {
            retainedLog = Logger;
            balanceEnabled = Config.Bind("General", "Enabled", true, "Approved exact Byzantine combat profiles; singleplayer only, next game start.");
            health = Config.Bind("Profile", "Health", true, "Tier-based HP; preserve wounds and migrate the previous Hoplite/Vanguard save records once.");
            movement = Config.Bind("Profile", "Movement", true, "Crossbowman pace for infantry, native cavalry pace. Hoplite keeps its separate live Spearman movement route.");
            melee = Config.Bind("Profile", "Melee", true, "One combined outgoing/incoming matrix calculation for exact attackers and defenders.");
            defence = Config.Bind("Profile", "ArrowBoltResistance", true, "Approved exact defender arrow/bolt values; stock carriers unchanged.");
            shooting = Config.Bind("Profile", "RangedAttack", true, "75% bow-damage fallback for Sentinel/Rider, specific Sentinel counters, 120% Vanguard javelins. Native cadence/ammunition retained.");
            CrusaderLibrary.Instance.LibraryLoaded += context => StartBalance(context.ModuleHandle, context.Memory);
        }
        private static Type PluginType(string guid)
        {
            if (!Chainloader.PluginInfos.TryGetValue(guid, out PluginInfo info) || info?.Instance == null)
                throw new InvalidOperationException("Missing loaded plugin: " + guid);
            return info.Instance.GetType();
        }
        private static void RequireNoOldCombat(string guid, string fieldName)
        {
            if (!Chainloader.PluginInfos.ContainsKey(guid)) return;
            FieldInfo field = PluginType(guid).GetField(fieldName, BindingFlags.Static | BindingFlags.NonPublic);
            if (field == null || field.GetValue(null) != null)
                throw new InvalidOperationException("Disable legacy combat owner before starting roster balance: " + guid);
            if (guid == "ByzantineVanguardBalance" &&
                PluginType(guid).GetField("balanceEnabled", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                    is ConfigEntry<bool> legacyEnabled && legacyEnabled.Value)
                throw new InvalidOperationException("Legacy Vanguard combat is configured to start; disable it first.");
        }
        private static void StartBalance(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (started || !balanceEnabled.Value) return;
            started = true;
            try
            {
                string native = Path.Combine(Paths.GameRootPath, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
                using (var sha = SHA256.Create())
                using (var stream = File.OpenRead(native))
                    if (BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant() !=
                        "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2")
                        throw new InvalidOperationException("Unsupported native game build.");
                RequireNoOldCombat("ByzantineHopliteBalance", "combat");
                RequireNoOldCombat("ByzantineVanguardBalance", "runtime");
                identity = new RosterIdentity(PluginType("ByzantinePreview"), PluginType("ByzantineUnits"));
                ExactUnitStatsRuntime preparedVanguardIntent = null;
                if (health.Value)
                {
                    // Retain the original save keys, so existing wounded troops can migrate.
                    AddStats("ByzantineHopliteBalance.ExactStats", k => k == "byzantine:hoplite", false);
                    preparedVanguardIntent = AddStats("ByzantineVanguardBalance.ExactStats", k => k == "byzantine:vanguard", movement.Value);
                    AddStats("ByzantineRosterBalance.ExactStats", k => k != "byzantine:hoplite" && k != "byzantine:vanguard", movement.Value);
                }
                combat = new ExactUnitStatsRuntime(retainedLog, Resolve, () => identity.Ready,
                    "ByzantineRosterBalance.Combat", false, false, melee.Value, defence.Value);
                combat.Install(); runtimes.Add(combat);
                if (shooting.Value)
                {
                    // Finite ammunition/depot is a separate feature. This changes damage only.
                    arrows = new ExactAttackerProjectileRuntime(retainedLog, ResolveShot, () => identity.Ready,
                        requireVanguardAmmoReceipt: false);
                    arrows.Install(); runtimes.Add(arrows);
                }
                if (health.Value && movement.Value)
                {
                    var vanguardMovement = new VanguardMovementRuntime(retainedLog, Resolve,
                        () => identity != null && identity.Ready);
                    runtimes.Add(vanguardMovement); // retain before any native installation
                    vanguardMovement.Install(module, image, native);
                }
                GameTimeManagerAPI.Instance.OnTick += Diagnostics;
                retainedLog.LogInfo("Byzantine roster combat installed: approved HP and combined matrices for eight exact unit identities / ten kits. " +
                    "Sentinel/Rider use the approved lower-damage bow fallback. Recruitment, ammunition/depot, armour economy and final fire attack remain separate routes.");
                Volatile.Write(ref vanguardIntent, preparedVanguardIntent);
            }
            catch (Exception ex)
            {
                try { DisposeRuntimes(); }
                catch (Exception cleanup)
                {
                    retainedLog.LogError("Byzantine roster startup failed; rollback incomplete. Failed runtime owners retained=" +
                        runtimes.Count + ". Startup error: " + ex + " Cleanup error: " + cleanup);
                    return;
                }
                retainedLog.LogError("Byzantine roster balance inactive; owned runtimes released; native carrier tables were not changed: " + ex);
            }
        }
        private static ExactUnitStatsRuntime AddStats(string saveKey, Func<string, bool> accepts, bool speed)
        {
            string Select(int slot) { string key = Resolve(slot); return key != null && accepts(key) ? key : null; }
            var runtime = new ExactUnitStatsRuntime(retainedLog, Select, () => identity.Ready,
                saveKey, true, speed, false, false);
            runtime.Install(); runtimes.Add(runtime);
            return runtime;
        }
        private static string Resolve(int slot)
        {
            if (identity == null || !identity.Ready || !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* unit) ||
                unit == null || unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId == 0) return null;
            string key = identity.Resolve(slot, unit->r_GlobalId);
            return StatProfile.TryGet(key, out StatProfile profile) && profile.Carrier == unit->r_UnitChimp ? key : null;
        }
        private static string ResolveShot(int slot, uint global)
        {
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* unit) || unit == null || unit->r_GlobalId != global)
                return null;
            return Resolve(slot);
        }
        private static void Diagnostics(int tick)
        {
            if (tick % 400 != 0 || combat == null ||
                combat.DefaultMeleeAdjustments + combat.ArrowResistanceHits + combat.BoltResistanceHits == 0) return;
            retainedLog.LogInfo($"Roster balance hits: melee={combat.DefaultMeleeAdjustments}, arrows={combat.ArrowResistanceHits}, " +
                $"bolts={combat.BoltResistanceHits}, outgoing projectiles={arrows?.AdjustedHits ?? 0}.");
        }
        private static void DisposeRuntimes()
        {
            Volatile.Write(ref vanguardIntent, null); // Refuse before any cleanup, including failed rollback.
            var failures = new List<Exception>();
            try { GameTimeManagerAPI.Instance.OnTick -= Diagnostics; }
            catch (Exception ex) { failures.Add(ex); }
            for (int i = runtimes.Count - 1; i >= 0; i--)
            {
                try { runtimes[i].Dispose(); runtimes.RemoveAt(i); }
                catch (Exception ex) { failures.Add(ex); }
            }
            // Failed owners remain strongly rooted; release every other owner
            // even when one native detach fails. Keep identity until all release.
            if (runtimes.Count == 0) { combat = null; arrows = null; identity = null; }
            if (failures.Count != 0)
                throw new AggregateException("Roster cleanup incomplete; failed owners retained.", failures);
        }
    }
}
