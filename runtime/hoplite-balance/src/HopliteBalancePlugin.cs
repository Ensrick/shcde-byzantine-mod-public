using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace ByzantineStats
{
    [BepInPlugin("ByzantineHopliteBalance", "Byzantine Hoplite balance", "0.3.1.1")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantinePreview")]
    public sealed class HopliteBalancePlugin : BaseUnityPlugin
    {
        private static ManualLogSource log;
        private static ExactUnitStatsRuntime combat;
        private static HopliteMovementRuntime movement;
        private static HopliteIdentityReader identity;
        private static ConfigEntry<bool> balanceEnabled, hp, melee, projectiles, speed;
        private static bool started;

        private void Awake()
        {
            log = Logger;
            balanceEnabled = Config.Bind("General", "Enabled", true, "Exact Hoplite balance only. Singleplayer. Takes effect next game start.");
            hp = Config.Bind("Profile", "Health", false, "Standalone 12,500 HP profile. Leave false when ByzantineRosterBalance owns combat and HP.");
            melee = Config.Bind("Profile", "Melee", false, "Standalone melee. Leave false when ByzantineRosterBalance owns the combined damage matrix.");
            projectiles = Config.Bind("Profile", "ArrowBoltResistance", false, "Standalone arrow 500 / bolt 1,000. Leave false when ByzantineRosterBalance owns projectile resistance.");
            speed = Config.Bind("Profile", "Movement", true, "Use the live Spearman base movement delay for exact Hoplites. Native terrain, formation and run/pause modifiers remain; ladder and other action states are not written. Takes effect next game start.");
            CrusaderLibrary.Instance.LibraryLoaded += _ => Start();
        }

        private static void Start()
        {
            if (started || !balanceEnabled.Value) return;
            started = true;
            try
            {
                VerifyBuild();
                if (!Chainloader.PluginInfos.TryGetValue("ByzantinePreview", out PluginInfo preview) || preview?.Instance == null)
                    throw new InvalidOperationException("ByzantinePreview is not loaded.");
                identity = HopliteIdentityReader.Bind(preview.Instance.GetType());
                if (hp.Value || melee.Value || projectiles.Value)
                {
                    combat = new ExactUnitStatsRuntime(log, Resolve, () => identity != null && identity.Ready,
                        "ByzantineHopliteBalance.ExactStats", hp.Value, speed: false, melee.Value, projectiles.Value);
                    combat.Install();
                }
                if (speed.Value) movement = new HopliteMovementRuntime(log, Resolve);
                GameTimeManagerAPI.Instance.OnTick += Diagnostics;
                log.LogInfo($"Hoplite route armed: standalone HP={hp.Value}, melee={melee.Value}, projectiles={projectiles.Value}; " +
                    "live Spearman movement=" + speed.Value + ". Stock Pikemen, other Byzantines and ladder route unchanged.");
                if (speed.Value) log.LogInfo("Hoplite Spearman-speed ready: carrier delay=" +
                    GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_PIKEMAN) + ", target delay=" +
                    GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_SPEARMAN) + "; displacement-based gait retained.");
            }
            catch (Exception ex)
            {
                movement?.Dispose(); movement = null;
                combat?.Dispose(); combat = null;
                identity = null;
                log.LogError("Hoplite balance unavailable; carrier stats retained: " + ex);
            }
        }

        private static unsafe string Resolve(int slot)
        {
            if (identity == null || !identity.Ready ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN) return null;
            return identity.Resolve(slot);
        }

        private static void Diagnostics(int tick)
        {
            if (tick % 400 != 0 || (combat == null && movement == null)) return;
            log.LogInfo($"Hoplite balance counters: HP={combat?.HealthApplications ?? 0}, melee row substitutions={combat?.DefaultMeleeAdjustments ?? 0}, " +
                $"arrows={combat?.ArrowResistanceHits ?? 0}, bolts={combat?.BoltResistanceHits ?? 0}, Spearman-speed applications={movement?.SpeedApplications ?? 0}; combat-present={combat != null}, movement-present={movement != null}.");
        }

        private static void VerifyBuild()
        {
            string native = Path.Combine(Paths.GameRootPath, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(native))
                if (BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant() !=
                    "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2")
                    throw new InvalidOperationException("Unsupported native game build.");
            if (Marshal.SizeOf(typeof(GameUnit)) != 0x490 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentSpeed2)).ToInt32() != 0x346 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentSpeed)).ToInt32() != 0x348 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AliveTicks1)).ToInt32() != 0x34C)
                throw new InvalidOperationException("Unexpected extender unit layout.");
        }
    }
}
