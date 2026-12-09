using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using UnityEngine;
using ExtenderChimps = SHCDESE.Interop.eChimps;
using ExtenderGM = SHCDESE.Interop.GM;

namespace ByzantineUnits
{
    /// <summary>
    /// Map Editor placement and art for the Vanguard, Sentinel, Fire Siphoner, Varangian (three
    /// loadouts), Cataphract and Icon Bearer. A unit shows our art only when it was placed through
    /// our editor button and its exact global unit ID was tagged; units placed with the stock tiles
    /// keep stock art, even standing next to ours. Gameplay stays the carrier's. Separate from
    /// ByzantinePreview (the Hoplite): disjoint GUID, config, save key, log source and sprite files.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency(ScriptExtenderGuid)]
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
    [BepInDependency("APIShared_Serp", "0.84.0")]
    [BepInDependency("byzantine.sdk", "1.0.0")]
#endif
    // Load after these when present so the order of the chained editor and sprite hooks is fixed.
    [BepInDependency("ByzantinePreview", BepInDependency.DependencyFlags.SoftDependency)]
    [BepInDependency("RangerPrototype", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class UnitsPlugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineUnits";
        public const string Name = "Byzantine units";
        public const string Version = "0.1.77.11";
        private const string ScriptExtenderGuid = "000shcdese";

        // The game destroys the plugin's own object during startup, so the log, the settings and the
        // loaded art are held in static fields for the whole process.
        private static ManualLogSource log;
        private static string unitsDirectory;
        private static readonly HashSet<string> enabledUnits = new HashSet<string>(StringComparer.Ordinal);
        private static UnitPlacement placement;
        private static ArmorOrderAudioRuntime armorOrders;
        private static SentinelGameplay sentinelGameplay;
        private static IconBearerAura aura;
        private static FireDamageHook fireHook;
        private static AuraRing auraRing;
        private static VanguardPitchScoop pitchScoop;
        private static FireSiphonerFlames siphonFlames;
        private static FireSiphonerCombat siphonCombat;
        private static bool flamePreview;
        private static bool firstUseArtBudget = true;
        private static bool auraEnabled, auraBurns, auraCircle, scoopPitch;
        private static EditorPanel panel;
        private static GarrisonReceiptBridge garrisonReceipts;
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
        private static SelectionHudRuntime selectionBar;
#else
        private static bool distinctTroopGroups;
        private static SharedTroopHudStartup sharedHudStartup;
#endif
        private static int garrisonRetryTicks;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            ByzantineSharedIdentity.ApiSharedUnitIdentities.CaptureUnityThread(); // 0.1.77.2: Unity thread for APIShared registration
            ByzantineTroopDds.ArtScopeGuard.BootstrapOwner(this, false);
            unitsDirectory = Path.Combine(Path.GetDirectoryName(Info.Location), "units");
            ConfigEntry<bool> master = Config.Bind("General", "Enabled", true,
                "Master switch. false = no Byzantine editor buttons and every unit keeps its stock sprites. Takes effect at the next game start.");
            foreach (UnitVariant variant in UnitCatalog.Variants)
            {
                if (enabledUnits.Contains(variant.Unit)) continue;
                ConfigEntry<bool> entry = Config.Bind("Units", variant.Unit, true,
                    $"Editor button and art for the {variant.Unit} (carrier: {variant.Carrier}). Only units placed with our button " +
                    "are affected; takes effect at the next game start.");
                if (entry.Value) enabledUnits.Add(variant.Unit);
            }
            auraEnabled = Config.Bind("IconBearer", "Aura", true,
                $"Units of an Icon Bearer's owner within {AuraRule.RadiusTiles} tiles of him take {100 - AuraRule.ArrowDamagePercent}% less " +
                $"damage from arrows and {100 - AuraRule.FireDamagePercent}% less from fire. Singleplayer only. Takes effect at the next game start.").Value;
            auraBurns = Config.Bind("IconBearer", "AuraLowersBurns", FireBurnsDefault,
                "The aura also lowers burns from standing in fire (pitch, burning ground, flames of Fire Throwers and Fire Siphoners), " +
                "through this plugin's own hook in the native fire routine (RVA 0x1924DC). false = only direct hits of fire weapons " +
                "are lowered. Takes effect at the next game start.").Value;
            auraCircle = Config.Bind("IconBearer", "AuraCircle", true,
                "Draw a faint ring on the ground around each selected Icon Bearer, the size of his aura. Takes effect at the next game start.").Value;
            scoopPitch = Config.Bind("Vanguard", "ScoopPitch", true,
                "Vanguards scoop up enemy pitch on the tile they stand on or walk onto, as the Demolisher does, then the next " +
                "ditch tile ahead. Singleplayer only. false = they walk over it; a Vanguard a save left mid-scoop still goes " +
                "back to idle. Takes effect at the next game start.").Value;
            firstUseArtBudget = Config.Bind("Performance", "FirstUseArtBudget", true,
                "PERF-02b: a unit or editor cursor that has not shown Byzantine art yet keeps its stock frame for the few frames " +
                "its art page needs (read in the background, uploaded one texture per frame) instead of stalling the game. " +
                "false = load the whole page inside the first draw, as before 0.1.77.3. Takes effect at the next game start.").Value;
            flamePreview = Config.Bind("FireSiphoner", "FlamePreview", true,
                "Separate native 2D flame stream, line damage, ground ignition and fire resistance on exact-tagged Fire Siphoners. " +
                "Singleplayer only; if native guards fail, the carrier's normal attack remains. " +
                "Takes effect at the next game start.").Value;
            if (!master.Value)
            {
                log.LogInfo("Byzantine units switched off in the config; no buttons, every unit keeps its stock sprites.");
                return;
            }
            if (subscribed) return;
            subscribed = true;
#if !BYZANTINE_EXPERIMENTAL_SELECTION_BAR
            distinctTroopGroups = Config.Bind("Hud", "DistinctTroopGroups", false,
                "Use APIShared to show each authored Byzantine unit group separately in single-player. Takes effect at next game start.").Value;
#endif
            CrusaderLibrary.Instance.LibraryLoaded += context => Start(log, context.ModuleHandle, context.Memory);
            log.LogInfo($"{Name} {Version} waiting for the Script Extender; units switched on: {string.Join(", ", enabledUnits)}.");
        }

        private static void Start(ManualLogSource logSource, IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
            // Retire selectors before replacing their placement/art context on a repeated start.
            try { selectionBar?.Dispose(); }
            catch (Exception ex) { logSource.LogWarning("Previous troop selection HUD retirement failed; replacement remains independently guarded. " + ex); }
            finally { selectionBar = null; }
#endif
            try
            {
                Shader shader = Shader.Find("Unlit/TeamColour");
                if (shader == null)
                {
                    logSource.LogError("The game's Unlit/TeamColour shader was not found; Byzantine units stay off.");
                    return;
                }
                var loaded = new List<VariantArt>();
                var timer = Stopwatch.StartNew();
                foreach (UnitVariant variant in UnitCatalog.Variants)
                {
                    if (!enabledUnits.Contains(variant.Unit) || !MatchesGame(variant, logSource)) continue;
                    string directory = Path.Combine(Path.Combine(unitsDirectory, variant.Folder.Replace('/', Path.DirectorySeparatorChar)),
                        variant.File.Name);
                    if (!Directory.Exists(directory))
                    {
                        logSource.LogInfo($"{variant.DisplayName}: no art installed yet; its button stays disabled.");
                        continue;
                    }
                    try
                    {
                        VariantArt art = UnitArtLoader.Load(directory, variant, shader);
                        loaded.Add(art);
                        logSource.LogInfo($"{variant.DisplayName}: {art.NormalCount} frames and {art.AlternateCount} in-between frames " +
                            $"loaded for {variant.File.Name} (manifest and SHA-256 verified; team colour: {art.TeamColour ?? "not stated"}). " +
                            "Slots without a frame keep the native art.");
                    }
                    catch (Exception ex)
                    {
                        logSource.LogError($"{variant.DisplayName}: art disabled, its button stays disabled and stock art stays. {ex.Message}");
                    }
                }
                logSource.LogInfo($"Byzantine unit art checked and loaded in {timer.ElapsedMilliseconds} ms.");
                if (loaded.Count == 0)
                {
                    logSource.LogInfo("No Byzantine unit art is installed; no editor buttons, nothing to draw.");
                    return;
                }
                VariantArt[] cataphractCoats = null;
                VariantArt[] cataphractGoldCoats = null;
                VariantArt cataphractBase = loaded.Find(a => a.Variant.Key == "byzantine:cataphract");
                if (cataphractBase != null)
                {
                    string root = Path.Combine(unitsDirectory, "Cataphract", "coats");
                    string[] names = { "Bay", "Black", "IronGrey", "Chestnut" };
                    bool allPresent = true;
                    foreach (string name in names)
                        if (!Directory.Exists(Path.Combine(root, name, cataphractBase.Variant.File.Name))) allPresent = false;
                    if (allPresent)
                    {
                        try
                        {
                            var candidate = new VariantArt[names.Length];
                            for (int i = 0; i < names.Length; i++)
                            {
                                candidate[i] = UnitArtLoader.Load(Path.Combine(root, names[i], cataphractBase.Variant.File.Name),
                                    cataphractBase.Variant, shader);
                                if (candidate[i].NormalCount != cataphractBase.NormalCount ||
                                    candidate[i].AlternateCount != cataphractBase.AlternateCount ||
                                    candidate[i].TeamColour != cataphractBase.TeamColour)
                                    throw new InvalidDataException("Cataphract " + names[i] + " art does not match the base atlas.");
                            }
                            cataphractCoats = candidate;
                            logSource.LogInfo("Cataphract: four exact-ID steel horse coats loaded.");
                        }
                        catch (Exception ex)
                        {
                            logSource.LogError("Cataphract coat atlases rejected; original coat retained. " + ex.Message);
                        }
                    }
                    else logSource.LogInfo("Cataphract: four-coat art set is incomplete; original coat retained.");

                    string goldRoot = Path.Combine(unitsDirectory, "Cataphract", "gold", "coats");
                    bool goldPresent = true;
                    foreach (string name in names)
                        if (!Directory.Exists(Path.Combine(goldRoot, name, cataphractBase.Variant.File.Name))) goldPresent = false;
                    if (goldPresent)
                    {
                        try
                        {
                            var candidate = new VariantArt[names.Length];
                            for (int i = 0; i < names.Length; i++)
                            {
                                candidate[i] = UnitArtLoader.Load(Path.Combine(goldRoot, names[i], cataphractBase.Variant.File.Name),
                                    cataphractBase.Variant, shader);
                                if (candidate[i].NormalCount != cataphractBase.NormalCount ||
                                    candidate[i].AlternateCount != cataphractBase.AlternateCount ||
                                    candidate[i].TeamColour != cataphractBase.TeamColour)
                                    throw new InvalidDataException("Cataphract gold " + names[i] + " art does not match the base atlas.");
                            }
                            cataphractGoldCoats = candidate;
                            logSource.LogInfo("Cataphract: four gold lamellar atlases loaded; the saved 56-card cycle assigns one in seven.");
                        }
                        catch (Exception ex)
                        {
                            logSource.LogError("Cataphract gold atlases rejected; steel art retained. " + ex.Message);
                        }
                    }
                    else logSource.LogInfo("Cataphract: gold lamellar art set is incomplete; steel art retained.");
                }
                try { placement = new UnitPlacement(logSource); placement.Install(); }
                catch (Exception ex)
                {
                    placement = null; // Fail closed: no art can apply without exact identities.
                    logSource.LogError("Byzantine editor identity route unavailable; every unit keeps stock art. " + ex);
                    return;
                }
                // 0.1.77.2 U-06: additive APIShared identities; any failure leaves the private tags as the only route.
                try { placement.AttachSharedIdentities(); }
                catch (Exception ex) { logSource.LogWarning("Byzantine units: APIShared identity route unavailable; private exact tags only. " + ex.Message); }
                VariantArt[] vanguardPatterns = null;
                VariantArt vanguardBase = loaded.Find(a => a.Variant.Key == "byzantine:vanguard");
                if (vanguardBase != null)
                {
                    string[] names = { "chevrons_white", "chevrons_gold", "diagonal_white", "diagonal_gold", "cross_bs_gold", "four_discs_gold", "crescent_star", "flower_border", "chi_rho_gold" };
                    try
                    {
                        var candidates = new VariantArt[18];
                        for (int shape = 0; shape < 2; shape++)
                        for (int pattern = 0; pattern < names.Length; pattern++)
                        {
                            int i = shape * names.Length + pattern;
                            string paintDirectory = shape == 0 ? names[pattern] : "triangular/" + names[pattern];
                            candidates[i] = UnitArtLoader.Load(Path.Combine(unitsDirectory, "Vanguard", "shields", paintDirectory, vanguardBase.Variant.File.Name), vanguardBase.Variant, shader);
                            for (int slot = 0; slot < candidates[i].Normal.Length; slot++)
                            {
                                if (candidates[i].Normal[slot] == null) candidates[i].Normal[slot] = vanguardBase.Normal[slot];
                                if (candidates[i].Alternate[slot] == null) candidates[i].Alternate[slot] = vanguardBase.Alternate[slot];
                            }
                        }
                        vanguardPatterns = candidates;
                        logSource.LogInfo("Vanguard: nine paints on two shield shapes loaded; independent saved per-player remaining-pool cycles.");
                    }
                    catch (Exception ex) { logSource.LogError("Vanguard shield bank rejected; base art retained. " + ex.Message); }
                }
                ByzantineStartupArt.DeferredArt.FirstUseEnabled = firstUseArtBudget; // PERF-02b
                var varangianBanks = VarangianAppearanceArt.Load(unitsDirectory, loaded, shader, logSource);
                UnitSprites.Install(logSource, loaded, placement, cataphractCoats, cataphractGoldCoats,
                    vanguardPatterns, varangianBanks);
                bool sentinelLoaded = false;
                foreach (VariantArt art in loaded) if (art.Variant.Key == "byzantine:sentinel") sentinelLoaded = true;
                if (sentinelLoaded)
                {
                    bool ready = File.Exists(Path.Combine(unitsDirectory, "Sentinel", "body_archer", "sentinel_r67.json"));
                    try { sentinelGameplay = new SentinelGameplay(logSource, placement, libraryHandle, originalImage, ready); }
                    catch (Exception ex) { logSource.LogError("Sentinel gameplay route unavailable: " + ex); }
                }
                if (FireSiphonerMelee.HasArt(loaded))
                {
                    try { siphonMelee = new FireSiphonerMelee(logSource, placement, libraryHandle, originalImage); }
                    catch (Exception ex) { logSource.LogError("Fire Siphoner melee adjustment unavailable: " + ex); }
                }
                if (flamePreview && loaded.Exists(a => a.Variant.Key == "byzantine:fire_siphoner"))
                {
                    try { siphonFlames = new FireSiphonerFlames(logSource, placement, unitsDirectory); }
                    catch (Exception ex) { logSource.LogError("Fire Siphoner flame preview unavailable; native attacks retained. " + ex); }
                }
                logSource.LogInfo("Byzantine units ready: SetBodySprite hook installed after the stock drawing code; exact tags only.");
                garrisonReceipts = new GarrisonReceiptBridge(logSource, placement);
                TryAttachGarrisonReceipts();
                // Vanguards dig and fill moats as their Skirmisher carrier does (the author, 2026-09-29,
                // reversing 0.1.24's rule); Varangians refuse natively, since the tribe order gives dig
                // and fill only to its listed types and the Swordsman is not one (DEC:166441-166451).
                // The Icon Bearer's aura (AuraRule); a gameplay rule, so art or no art.
                if (auraEnabled) StartAura(logSource, libraryHandle, originalImage);
                else logSource.LogInfo("Icon Bearer aura switched off in the config; units take stock damage.");
                if (siphonFlames != null)
                {
                    try
                    {
                        if (fireHook == null) fireHook = new FireDamageHook(logSource, auraBurns ? aura : null, placement, libraryHandle, originalImage);
                        siphonCombat = new FireSiphonerCombat(logSource, placement, fireHook, siphonFlames, libraryHandle, originalImage);
                        siphonFlames.Combat = siphonCombat;
                    }
                    catch (Exception ex) { logSource.LogError("Fire Siphoner stream combat unavailable; carrier grenade retained. " + ex); }
                }
                // Vanguards scoop up enemy pitch as the Demolisher does (PitchScoopRule). Always
                // installed: with the switch off it only returns a Vanguard a save left mid-scoop to idle.
                StartPitchScoop(logSource, libraryHandle, originalImage);
                // Last, so a failed start never leaves it registered. Only while a Varangian atlas is
                // live, never in batch mode; ByzantinePreview's speech route plays it.
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:varangian"))
                    VarangianVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:sentinel"))
                    SentinelVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:vanguard"))
                    VanguardVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:icon_bearer"))
                    IconBearerVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:fire_siphoner"))
                    FireSiphonerVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:cataphract"))
                    CataphractVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));
                if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == "byzantine:vanguard" ||
                        art.Variant.Key == "byzantine:varangian"))
                {
                    string pack = Path.Combine(Path.GetDirectoryName(unitsDirectory), ArmorOrderPack.FileName);
                    if (File.Exists(pack))
                    {
                        try { armorOrders = new ArmorOrderAudioRuntime(logSource, placement, pack, libraryHandle, originalImage); }
                        catch (Exception ex) { logSource.LogWarning("Armor order audio unavailable; native order sounds remain. " + ex); }
                    }
                    else logSource.LogInfo("Armor order pack is not installed; native order sounds remain.");
                }
            }
            catch (Exception ex)
            {
                // A failed start must not leave the save handler or the editor detours behind.
                siphonFlames?.Dispose();
                siphonFlames = null;
                siphonCombat?.Dispose();
                siphonCombat = null;
                siphonMelee?.Dispose();
                siphonMelee = null;
                sentinelGameplay?.Dispose();
                sentinelGameplay = null;
                garrisonReceipts?.Dispose();
                garrisonReceipts = null;
                armorOrders?.Dispose();
                armorOrders = null;
                StopAura();
                pitchScoop?.Dispose();
                pitchScoop = null;
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                selectionBar?.Dispose();
                selectionBar = null;
#endif
                placement?.Dispose();
                placement = null;
                logSource.LogError("Byzantine units start-up failed; every unit keeps its stock sprites. " + ex);
                return;
            }
#if BYZANTINE_EXPERIMENTAL_SELECTION_BAR
            // #64: each Byzantine kind gets its own group on the troop selection bar. A failure here
            // keeps native grouping and must not stop the rest of the plugin.
            try { selectionBar = new SelectionHudRuntime(logSource, placement, unitsDirectory); }
            catch (Exception ex)
            {
                selectionBar = null;
                logSource.LogWarning("Troop selection bar split unavailable; Byzantine units stay in their carrier's group. " + ex);
            }
#else
            if (distinctTroopGroups && !Application.isBatchMode)
            {
                sharedHudStartup = new SharedTroopHudStartup(Guid,
                    (global, variant) => placement != null && placement.IsTagged(global, variant) &&
                        UnitSprites.Covers(variant), ReadPreviewTroopHudMatchers);
            }
#endif
            try
            {
                panel = new EditorPanel(logSource, placement, unitsDirectory);
                ByzantineStartupArt.FramePhases.Install(logSource, "ByzantineUnits", observeGc: true); // PERF-02c
                ByzantineTroopDds.DdsTexture.ReadDelayMs = ByzantineStartupArt.FramePhases.ConfigureReadDelay(logSource, "ByzantineUnits"); // 0.1.77.9
                UnitsDriver.Run(() =>
                {
#if !BYZANTINE_EXPERIMENTAL_SELECTION_BAR
                    if (sharedHudStartup != null && sharedHudStartup.CompleteOnUnityThread(
                        ReadSharedTroopHudProvider, ReadSharedTroopHudIcons, Stopwatch.GetTimestamp(), out string reason))
                    {
                        sharedHudStartup = null;
                        if (reason == null) logSource.LogInfo("Shared Byzantine troop groups registered.");
                        else logSource.LogWarning("Shared troop groups unavailable: " + reason);
                    }
#endif
                    // PERF-02c: a row for each driver phase that takes 2 ms or more, plus GC counts between frames.
                    ByzantineStartupArt.FramePhases.FrameBegin();
                    long phase = ByzantineStartupArt.FramePhases.Start();
                    panel?.Update();
                    ByzantineStartupArt.FramePhases.End("driver-panel", phase);
                    phase = ByzantineStartupArt.FramePhases.Start();
                    UnitSprites.Refresh();
                    ByzantineStartupArt.FramePhases.End("driver-refresh", phase);
                    phase = ByzantineStartupArt.FramePhases.Start();
                    armorOrders?.Tick();
                    SentinelVoices.Tick();
                    VanguardVoices.Tick();
                    IconBearerVoices.Tick();
                    VarangianVoices.Tick();
                    FireSiphonerVoices.Tick();
                    CataphractVoices.Tick();
                    // The separate structure add-on is optional and may finish loading after us.
                    // Retry while it is absent; a changed/malformed ABI fails closed for this run.
                    if (garrisonReceipts != null && !garrisonReceipts.IsInstalled && ++garrisonRetryTicks >= 120)
                    {
                        garrisonRetryTicks = 0;
                        TryAttachGarrisonReceipts();
                    }
                    ByzantineStartupArt.FramePhases.End("driver-ticks", phase);
                }, () =>
                {
                    long late = ByzantineStartupArt.FramePhases.Start();
                    auraRing?.LateTick(); siphonFlames?.LateTick();
                    ByzantineStartupArt.FramePhases.End("driver-late", late);
                });
            }
            catch (Exception ex)
            {
                armorOrders?.Dispose();
                armorOrders = null;
                logSource.LogError("Byzantine editor buttons could not start; tagged units keep their art. " + ex);
            }
        }

#if !BYZANTINE_EXPERIMENTAL_SELECTION_BAR
        private static Assembly ReadSharedTroopHudProvider()
        {
            // UnitsDriver.Update runs after the Chainloader has assigned every loaded plugin instance.
            if (!Chainloader.PluginInfos.TryGetValue(SharedTroopHudStartup.ProviderGuid, out PluginInfo provider))
                return null;
            // The game can destroy the BepInEx manager during startup. The retained CLR
            // instance still identifies the loaded assembly without accessing its Unity object.
            return provider.Instance?.GetType().Assembly;
        }

        private static Func<string, Func<uint, bool>> ReadPreviewTroopHudMatchers()
        {
            if (!Chainloader.PluginInfos.TryGetValue("ByzantinePreview", out PluginInfo preview)) return null;
            Type pluginType = preview.Instance?.GetType();
            MethodInfo getMatcher = pluginType?.GetMethod("GetTroopSelectionMatcher",
                BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(string) }, null);
            if (getMatcher?.ReturnType != typeof(Func<uint, bool>)) return null;
            return (Func<string, Func<uint, bool>>)Delegate.CreateDelegate(
                typeof(Func<string, Func<uint, bool>>), getMatcher);
        }

        private static Func<string, Noesis.ImageSource> ReadSharedTroopHudIcons() =>
            EditorPanel.TryGetTroopHudIconLoader(unitsDirectory);
#endif

        /// <summary>
        /// The default of AuraLowersBurns: the aura's own native hook in the fire routine
        /// (FireDamageHook) is on for a new config file (the lead's approval, tracker 655ec78).
        /// </summary>
        private const bool FireBurnsDefault = true;

        private static void StartAura(ManualLogSource logSource, IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
            try
            {
                aura = new IconBearerAura(logSource, placement);
                string burns = "off in the config, so fire-weapon hits only";
                if (auraBurns)
                {
                    try
                    {
                        fireHook = new FireDamageHook(logSource, aura, placement, libraryHandle, originalImage);
                        burns = $"lowered too, through the plugin's hook at 0x{FireDamageHook.SiteRva:X}";
                    }
                    catch (Exception ex) { burns = "stock, the fire hook is unavailable (" + ex.Message + ")"; }
                }
                string circle = "off in the config";
                if (auraCircle && !Application.isBatchMode)
                {
                    try
                    {
                        auraRing = new AuraRing(logSource, placement);
                        circle = "available, drawn while an Icon Bearer is selected";
                    }
                    catch (Exception ex) { circle = "unavailable (" + ex.Message + ")"; }
                }
                logSource.LogInfo($"Icon Bearer aura ready: radius {AuraRule.RadiusTiles} tiles ({AuraRule.RadiusFine} fine units, " +
                    $"the Fire Thrower's attack range); arrows {100 - AuraRule.ArrowDamagePercent}% less" +
                    (AuraRule.CrossbowBolts ? ", crossbow bolts too" : ", crossbow bolts unchanged") +
                    $"; fire {100 - AuraRule.FireDamagePercent}% less from fire-weapon hits; burns {burns}; circle {circle}. " +
                    "Singleplayer only; his healing is unchanged.");
            }
            catch (Exception ex)
            {
                StopAura();
                logSource.LogWarning("Icon Bearer aura unavailable; units take stock damage. " + ex);
            }
        }

        private static void StartPitchScoop(ManualLogSource logSource, IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
            const string sweepOnly = "a Vanguard a save left mid-scoop is returned to idle";
            try
            {
                pitchScoop = new VanguardPitchScoop(logSource, placement, scoopPitch, libraryHandle, originalImage);
                logSource.LogInfo(scoopPitch
                    ? "Vanguard pitch scooping ready: a tagged Vanguard scoops enemy pitch on the tile he stands on or walks " +
                      "onto, as the Demolisher does: 5 passes of his dig animation (about 7.5 s a tile), then the next ditch " +
                      "tile ahead, then on to where he was going; the dig sound once a pass. Singleplayer only."
                    : "Vanguard pitch scooping off in the config; " + sweepOnly + ".");
            }
            catch (Exception ex)
            {
                pitchScoop = null;
                try
                {
                    pitchScoop = new VanguardPitchScoop(logSource, placement, false, libraryHandle, originalImage);
                    logSource.LogWarning("Vanguard pitch scooping unavailable (" + ex.Message + "); Vanguards walk over pitch; " +
                        sweepOnly + ".");
                }
                catch (Exception inner)
                {
                    logSource.LogError("Vanguard pitch scooping unavailable, and so is its idle sweep. " + ex.Message + " / " + inner);
                }
            }
        }

        private static void StopAura()
        {
            fireHook?.Dispose();
            fireHook = null;
            aura?.Dispose();
            aura = null;
            auraRing = null; // Unity objects are made on first draw; none exist before the driver runs.
        }

        private static void TryAttachGarrisonReceipts()
        {
            if (garrisonReceipts == null || garrisonReceipts.IsInstalled) return;
            try { garrisonReceipts.Install(); }
            catch (Exception ex)
            {
                garrisonReceipts.Dispose();
                garrisonReceipts = null;
                log.LogError("Imperial Garrison provider/receipt ABI is unavailable; Garrison recruitment for these six units remains disabled. " + ex);
            }
        }

        /// <summary>
        /// Re-check the catalog against this install: the carrier file against the Script Extender's GM
        /// enum, the carrier type against its eChimps enum, and the editor tool against the game's
        /// Enums.eMappers. A mismatch leaves that variant off.
        /// </summary>
        private static bool MatchesGame(UnitVariant variant, ManualLogSource logSource)
        {
            try
            {
                object gm = Enum.ToObject(typeof(ExtenderGM), variant.File.Gm);
                if (!Enum.IsDefined(typeof(ExtenderGM), gm) || gm.ToString() != variant.File.GmName)
                {
                    logSource.LogError($"{variant.DisplayName}: GM {variant.File.Gm} is not {variant.File.GmName} in this Script Extender; left off.");
                    return false;
                }
                object chimp = Enum.ToObject(typeof(ExtenderChimps), variant.Chimp);
                if (!Enum.IsDefined(typeof(ExtenderChimps), chimp) || chimp.ToString() != variant.ChimpName)
                {
                    logSource.LogError($"{variant.DisplayName}: unit type {variant.Chimp} is not {variant.ChimpName} in this Script Extender; left off.");
                    return false;
                }
                var mapper = (global::Enums.eMappers)Enum.Parse(typeof(global::Enums.eMappers), variant.MapperName);
                if ((int)mapper != variant.Mapper)
                {
                    logSource.LogError($"{variant.DisplayName}: {variant.MapperName} is {(int)mapper} in this game, not {variant.Mapper}; left off.");
                    return false;
                }
                return true;
            }
            catch (Exception ex)
            {
                logSource.LogError($"{variant.DisplayName}: could not check its carrier against the game; left off. {ex.Message}");
                return false;
            }
        }
        private static FireSiphonerMelee siphonMelee;
    }
}
