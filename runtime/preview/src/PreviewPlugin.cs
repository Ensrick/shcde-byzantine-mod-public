using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.Collections.Generic;
using System.IO;
using ByzantineSharedIdentity;
using UnityEngine;
using ExtenderGM = SHCDESE.Interop.GM;

namespace ByzantinePreview
{
    /// <summary>
    /// In-game preview of Byzantine animations. Editor-placed Hoplites have a saved, exact unit
    /// identity so ordinary Pikemen keep stock art and speech. Other preview carriers are held
    /// back until they have their own exact identities. Local builds only.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency(ScriptExtenderGuid)]
    // RangerPrototype owns the same three native speech entry points when present. Let it
    // initialize first; the Hoplite guard then leaves its voice hooks untouched.
    [BepInDependency("RangerPrototype", BepInDependency.DependencyFlags.SoftDependency)]
    [BepInDependency("StrongholdStaticPreview", BepInDependency.DependencyFlags.SoftDependency)]
    // 0.1.18.1: APIShared's unit-voice broker owns the native speech entries when present; register after it.
    [BepInDependency("APIShared_Serp", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class PreviewPlugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantinePreview";
        public const string Name = "Byzantine animation preview";
        public const string Version = "0.1.18.11";
        private const string ScriptExtenderGuid = "000shcdese";

        // The game destroys the plugin's own object during startup (as SkinTest notes), so the log,
        // the settings and the loaded art are held in static fields for the whole process.
        private static ManualLogSource log;
        private static string unitsDirectory;
        private static readonly List<PreviewUnit> enabledUnits = new List<PreviewUnit>();
        private static HoplitePlacement hoplites;
        private static BorderRiderPlacement borderRiders;
        private static GarrisonReceiptBridge garrisonReceipts;
        private static HopliteAudioRuntime voices;
        private static HopliteMovementTrace movementTrace;
        private static HopliteLadderRoute ladderRoute;
        private static HopliteCombatRuntime combatRoute;
        private static HopliteAppearanceArt hopliteAppearances;
        private static SpearImpactAudioRuntime spearAudio;
        private static LordAppearanceRoute lordRoute;
        private static LordOptionsSelector lordOptions;
        private static ConfigEntry<bool> lordPrivateEnabled;
        private static ConfigEntry<bool> firstUseArtBudget;
        private static bool editorMenuWasActive;
        private static bool editorWasOpen; // 0.1.18.8
        private static ConfigEntry<bool> playerLordChoice;
        private static ConfigEntry<bool> hopliteMovementTraceEnabled;
        private static ConfigEntry<string> hopliteLadderMode;
        private static ConfigEntry<bool> broadEditorCheerEnabled;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            ApiSharedUnitIdentities.CaptureUnityThread(); // 0.1.18.3: Unity thread for APIShared registration
            ByzantineTroopDds.ArtScopeGuard.BootstrapOwner(this, false);
            unitsDirectory = Path.Combine(Path.GetDirectoryName(Info.Location), "units");
            ConfigEntry<bool> master = Config.Bind("General", "Enabled", true,
                "Master switch. false = every unit keeps its stock sprites. Takes effect at the next game start.");
            firstUseArtBudget = Config.Bind("Performance", "FirstUseArtBudget", true,
                "PERF-02b: a Hoplite, Border Rider, Lord or editor cursor that has not shown preview art yet keeps its stock frame for the few " +
                "frames its art page needs (read in the background, uploaded one texture per frame) instead of stalling the game. false = load " +
                "the whole page inside the first draw, as before 0.1.18.4. Takes effect at the next game start.");
            lordPrivateEnabled = Config.Bind("Lord", "PrivateAppearance", true,
                "Use a complete private Byzantine Lord atlas for exact tagged Lords only. Takes effect at the next game start.");
            playerLordChoice = Config.Bind("Lord", "PlayerByzantineAppearance", false,
                "The player's ninth Lord appearance choice. Native LordType remains 0-7; multiplayer player choice remains stock.");
            hopliteMovementTraceEnabled = Config.Bind("Hoplite", "MovementTrace", false,
                "Read-only 180-second TSV trace of exact Hoplites and stock Pikemen, Archers and Crossbowmen. No jog or speed change. Off by default.");
            hopliteLadderMode = Config.Bind("Hoplite", "LadderMode", "Off",
                "Off (default), Trace (native callbacks forward unchanged), or Enabled (experimental single-player exact-Hoplite ladder climb; requires the complete private climb atlas). Takes effect next game start.");
            broadEditorCheerEnabled = Config.Bind("Editor", "BroadCheer", false,
                "Enable the native Byzantine menu's additional stock/Byzantine Cheer callback. Off preserves that menu's Hoplite/Pikeman-only action; the existing small developer Cheer button is unchanged. Takes effect next game start.");
            foreach (PreviewUnit unit in PreviewCatalog.Units)
            {
                bool exactHoplite = unit.Name == "Hoplite";
                bool exactBorderRider = unit.Name == "BorderRider";
                ConfigEntry<bool> entry = Config.Bind("Units", unit.Name, exactHoplite || exactBorderRider,
                    exactHoplite
                        ? "Draw only editor-tagged Hoplites; ordinary Pikemen keep their original sprites."
                        : exactBorderRider
                        ? "Draw only exact-tagged Garrison-bought or editor-placed Border Riders; ordinary Horse Archers keep stock art."
                        : "Withheld until a separate exact-unit identity route exists; this setting cannot enable a carrier-wide swap.");
                if (entry.Value && (exactHoplite || exactBorderRider)) enabledUnits.Add(unit);
                else if (entry.Value) log.LogWarning(unit.Name +
                    " preview withheld: its carrier-wide art route would overwrite existing units.");
            }
            if (!master.Value)
            {
                log.LogInfo("Preview switched off in the config; every unit keeps its stock sprites.");
                return;
            }
            if (subscribed) return;
            subscribed = true;
            CrusaderLibrary.Instance.LibraryLoaded += context => Start(log, context.ModuleHandle, context.Memory);
            log.LogInfo($"{Name} {Version} waiting for the Script Extender; units switched on: {string.Join(", ", enabledUnits.ConvertAll(u => u.Name))}.");
        }

        private static void Start(ManualLogSource logSource, IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
            try
            {
                Shader shader = Shader.Find("Unlit/TeamColour");
                if (shader == null)
                {
                    logSource.LogError("The game's Unlit/TeamColour shader was not found; the preview stays off.");
                    return;
                }
                var loaded = new List<FileArt>();
                foreach (PreviewUnit unit in enabledUnits)
                {
                    if (unit.Name == "BorderRider") continue; // Both layers must pass one atomic preflight below.
                    foreach (CarrierFile file in unit.Files)
                    {
                        string directory = Path.Combine(Path.Combine(unitsDirectory, unit.Name), file.Name);
                        if (!Directory.Exists(directory)) continue;
                        // Enum.IsDefined needs the enum's own underlying type (GM is a ushort enum);
                        // passing the catalogue's int threw and switched the whole preview off.
                        object gmValue = Convert.ChangeType(file.Gm, Enum.GetUnderlyingType(typeof(ExtenderGM)));
                        if (!Enum.IsDefined(typeof(ExtenderGM), gmValue) || ((ExtenderGM)file.Gm).ToString() != file.GmName)
                        {
                            logSource.LogError($"{unit.Name}: GM {file.Gm} is not {file.GmName} in this Script Extender; skipped.");
                            continue;
                        }
                        try
                        {
                            FileArt art = PreviewArtLoader.Load(directory, unit, file, shader);
                            loaded.Add(art);
                            logSource.LogInfo($"{unit.Name}: {art.NormalCount} frames and {art.AlternateCount} in-between frames loaded for {file.Name}.");
                        }
                        catch (Exception ex)
                        {
                            logSource.LogError($"{unit.Name}: could not load {directory}; the stock sprites stay. {ex.Message}");
                        }
                    }
                }
                PreviewUnit borderUnit = enabledUnits.Find(unit => unit.Name == "BorderRider");
                FileArt[] borderHorseCoats = null;
                if (borderUnit != null)
                {
                    CarrierFile horseFile = borderUnit.Files[0], riderFile = borderUnit.Files[1];
                    string horseDirectory = Path.Combine(Path.Combine(unitsDirectory, borderUnit.Name), horseFile.Name);
                    string riderDirectory = Path.Combine(Path.Combine(unitsDirectory, borderUnit.Name), riderFile.Name);
                    if (Directory.Exists(horseDirectory) && Directory.Exists(riderDirectory))
                    {
                        try
                        {
                            foreach (CarrierFile file in borderUnit.Files)
                            {
                                object gmValue = Convert.ChangeType(file.Gm, Enum.GetUnderlyingType(typeof(ExtenderGM)));
                                if (!Enum.IsDefined(typeof(ExtenderGM), gmValue) ||
                                    ((ExtenderGM)file.Gm).ToString() != file.GmName)
                                    throw new InvalidDataException("Border Rider GM does not match this Script Extender: " + file.Name);
                            }
                            PreviewArtLoader.PreflightCompleteBorderRider(horseDirectory, horseFile.MaxSlot, horse: true);
                            PreviewArtLoader.PreflightCompleteBorderRider(riderDirectory, riderFile.MaxSlot, horse: false);
                            borderRiders = new BorderRiderPlacement(logSource);
                            borderRiders.Install();
                            FileArt horse = PreviewArtLoader.Load(horseDirectory, borderUnit, horseFile, shader,
                                requireCompleteBorderHorse: true);
                            FileArt rider = PreviewArtLoader.Load(riderDirectory, borderUnit, riderFile, shader,
                                requireCompleteBorderRider: true);
                            // Publish the two-layer carrier only after both file loads succeed.
                            loaded.Add(horse);
                            loaded.Add(rider);
                            logSource.LogInfo("Border Rider: both complete sparse private layers loaded for exact paid identities only.");
                            string coatRoot = Path.Combine(unitsDirectory, borderUnit.Name, "coats");
                            string[] coatNames = { "Bay", "Black", "IronGrey", "Chestnut" };
                            bool allCoatsPresent = true;
                            foreach (string name in coatNames)
                                if (!Directory.Exists(Path.Combine(coatRoot, name, horseFile.Name))) allCoatsPresent = false;
                            if (allCoatsPresent)
                            {
                                try
                                {
                                    var candidate = new FileArt[coatNames.Length];
                                    for (int i = 0; i < coatNames.Length; i++)
                                    {
                                        string path = Path.Combine(coatRoot, coatNames[i], horseFile.Name);
                                        PreviewArtLoader.PreflightCompleteBorderRider(path, horseFile.MaxSlot, horse: true);
                                        candidate[i] = PreviewArtLoader.Load(path, borderUnit, horseFile, shader,
                                            requireCompleteBorderHorse: true);
                                        if (candidate[i].NormalCount != horse.NormalCount ||
                                            candidate[i].AlternateCount != horse.AlternateCount)
                                            throw new InvalidDataException("Border Rider " + coatNames[i] + " horse atlas is incomplete.");
                                    }
                                    borderHorseCoats = candidate;
                                    logSource.LogInfo("Border Rider: four exact-ID horse coats loaded; saved four-card bags choose each once before reshuffling.");
                                }
                                catch (Exception ex)
                                {
                                    logSource.LogError("Border Rider coat atlases rejected; original coat retained. " + ex.Message);
                                }
                            }
                            else logSource.LogInfo("Border Rider: four-coat art set is incomplete; original coat retained.");
                        }
                        catch (Exception ex)
                        {
                            borderRiders?.Dispose();
                            borderRiders = null;
                            logSource.LogError("Border Rider two-layer atlas unavailable; ordinary Horse Archers stay native. " + ex);
                        }
                    }
                    else logSource.LogInfo("Border Rider requires both private horse and rider atlases; stock Horse Archers stay native.");
                }
                FileArt lordArt = null;
                if (lordPrivateEnabled.Value)
                {
                    PreviewUnit lord = Array.Find(PreviewCatalog.Units, unit => unit.Name == "Lord");
                    CarrierFile file = lord?.Files[0];
                    string directory = Path.Combine(Path.Combine(unitsDirectory, "Lord"), "body_lord");
                    if (file != null && Directory.Exists(directory))
                    {
                        try
                        {
                            foreach ((int gm, string enumName) in LordAppearanceData.NativeGMContract)
                            {
                                object gmValue = Convert.ChangeType(gm, Enum.GetUnderlyingType(typeof(ExtenderGM)));
                                if (!Enum.IsDefined(typeof(ExtenderGM), gmValue) ||
                                    ((ExtenderGM)gm).ToString() != enumName)
                                    throw new InvalidDataException($"Lord GM {gm} is not {enumName} in this Script Extender.");
                            }
                            PreviewArtLoader.PreflightCompleteLord(directory, file.MaxSlot);
                            lordRoute = new LordAppearanceRoute(logSource, playerLordChoice);
                            lordRoute.Install();
                            lordArt = PreviewArtLoader.Load(directory, lord, file, shader,
                                requireCompleteLord: true);
                            logSource.LogInfo("Lord: complete 1,936-frame private atlas and exact-identity route loaded.");
                        }
                        catch (Exception ex)
                        {
                            lordRoute?.Dispose();
                            lordRoute = null;
                            lordArt = null;
                            logSource.LogError("Byzantine Lord appearance unavailable; stock Lords stay native. " + ex);
                        }
                    }
                }
                if (loaded.Count == 0 && lordArt == null)
                {
                    logSource.LogInfo("No preview sprites are installed for the units switched on; nothing to draw.");
                    return;
                }
                if (loaded.Exists(art => art.Unit.Name == "Hoplite"))
                {
                    try { hoplites = new HoplitePlacement(logSource); hoplites.Install(); }
                    catch (Exception ex)
                    {
                        hoplites = null; // Fail closed: no Hoplite art can apply without exact IDs.
                        logSource.LogError("Hoplite editor identity route unavailable; Pikemen keep stock art. " + ex);
                    }
                }
                if (hoplites != null || borderRiders != null)
                {
                    try
                    {
                        garrisonReceipts = new GarrisonReceiptBridge(logSource, hoplites, borderRiders);
                        if (!garrisonReceipts.Install())
                            logSource.LogInfo("Imperial Garrison add-on is absent; paid Byzantine unit tagging is unavailable.");
                    }
                    catch (Exception ex)
                    {
                        garrisonReceipts?.Dispose();
                        garrisonReceipts = null;
                        logSource.LogError("Byzantine Garrison receipt bridge unavailable; paid native purchases stay native. " + ex);
                    }
                }
                FileArt alert = null;
                FileArt rest = null;
                FileArt dig = null;
                FileArt ladder = null;
                if (hoplites != null)
                {
                    PreviewUnit hoplite = loaded.Find(art => art.Unit.Name == "Hoplite").Unit;
                    // The B4 glance is optional and lives outside the Pikeman's stock GM slots.
                    // An incomplete or unreadable private atlas leaves the B3 idle in place.
                    string directory = Path.Combine(Path.Combine(unitsDirectory, "Hoplite"),
                        PreviewCatalog.HopliteAlertFile.Name);
                    if (Directory.Exists(directory))
                    {
                        try
                        {
                            PreviewArtLoader.PreflightCompleteAlert(directory,
                                PreviewCatalog.HopliteAlertFile.MaxSlot);
                            alert = PreviewArtLoader.Load(directory, hoplite, PreviewCatalog.HopliteAlertFile,
                                shader, requireCompleteAlert: true);
                            logSource.LogInfo("Hoplite: complete 240-frame private alert atlas loaded; exact tags only.");
                        }
                        catch (Exception ex)
                        {
                            alert = null;
                            logSource.LogError("Hoplite B4 alert atlas unavailable; the existing B3 idle stays: " + ex.Message);
                        }
                    }
                    // The B4 shield-clearance rest uses the native sit phases, but its atlas is
                    // private so an incomplete export cannot replace the installed B3 rest.
                    directory = Path.Combine(Path.Combine(unitsDirectory, "Hoplite"),
                        PreviewCatalog.HopliteRestFile.Name);
                    if (Directory.Exists(directory))
                    {
                        try
                        {
                            PreviewArtLoader.PreflightCompleteRest(directory,
                                PreviewCatalog.HopliteRestFile.MaxSlot);
                            rest = PreviewArtLoader.Load(directory, hoplite, PreviewCatalog.HopliteRestFile,
                                shader, requireCompleteRest: true);
                            logSource.LogInfo("Hoplite: complete 256-frame eight-facing private rest atlas loaded; exact tags only.");
                        }
                        catch (Exception ex)
                        {
                            rest = null;
                            logSource.LogError("Hoplite B4 rest atlas unavailable; the existing B3 rest stays: " + ex.Message);
                        }
                    }
                    // Dig and fill share the native 482â€“601 slot block. This private file
                    // is absent in the default install and is loaded only for an explicit
                    // one-track QA package. Failure leaves the checked B3 dig in place.
                    directory = Path.Combine(Path.Combine(unitsDirectory, "Hoplite"),
                        PreviewCatalog.HopliteDigFile.Name);
                    if (Directory.Exists(directory))
                    {
                        try
                        {
                            PreviewArtLoader.PreflightCompleteDig(directory,
                                PreviewCatalog.HopliteDigFile.MaxSlot);
                            dig = PreviewArtLoader.Load(directory, hoplite, PreviewCatalog.HopliteDigFile,
                                shader, requireCompleteDig: true);
                            logSource.LogInfo("Hoplite: complete 120-frame private dig atlas loaded; exact tags only.");
                        }
                        catch (Exception ex)
                        {
                            dig = null;
                            logSource.LogError("Hoplite B4 dig atlas unavailable; the existing B3 dig stays: " + ex.Message);
                        }
                    }
                    directory = Path.Combine(Path.Combine(unitsDirectory, "Hoplite"),
                        PreviewCatalog.HopliteLadderFile.Name);
                    if (Directory.Exists(directory))
                    {
                        try
                        {
                            PreviewArtLoader.PreflightCompleteLadder(directory,
                                PreviewCatalog.HopliteLadderFile.MaxSlot);
                            ladder = PreviewArtLoader.Load(directory, hoplite,
                                PreviewCatalog.HopliteLadderFile, shader, requireCompleteLadder: true);
                            logSource.LogInfo("Hoplite: complete 96-frame private ladder atlas loaded; exact tags only.");
                        }
                        catch (Exception ex)
                        {
                            ladder = null;
                            logSource.LogError("Hoplite B4 ladder atlas unavailable; native Pikeman routing stays: " + ex.Message);
                        }
                    }
                    ladderRoute = new HopliteLadderRoute(logSource, hoplites);
                }
                if (hoplites != null)
                {
                    try
                    {
                        PreviewUnit unit = loaded.Find(art => art.Unit.Name == "Hoplite").Unit;
                        hopliteAppearances = HopliteAppearanceArt.Load(Path.Combine(unitsDirectory, "Hoplite"), unit, shader);
                        if (hopliteAppearances != null)
                            logSource.LogInfo("Hoplite: fourteen complete shield/beard appearances loaded, with stable saved-ID selection and private run art.");
                    }
                    catch (Exception ex)
                    {
                        hopliteAppearances = null;
                        logSource.LogError("Hoplite appearance package unavailable; default art retained. " + ex);
                    }
                }
                ByzantineStartupArt.DeferredArt.FirstUseEnabled = firstUseArtBudget?.Value ?? true; // PERF-02b
                SpriteSwap.Install(logSource, loaded, hoplites, alert, rest, dig, ladder, ladderRoute, lordRoute, lordArt,
                    borderRiders, borderHorseCoats, hopliteAppearances);
                if (hoplites != null && hopliteAppearances?.Default.Combat != null)
                {
                    try
                    {
                        combatRoute = new HopliteCombatRuntime(logSource, hoplites);
                        combatRoute.VisualOverheadContact += (id, global) => spearAudio?.QueueHopliteVisualImpact(id, global);
                        combatRoute.Install(libraryHandle, originalImage, true);
                        SpriteSwap.CombatRoute = combatRoute;
                    }
                    catch (Exception ex)
                    {
                        combatRoute?.Dispose(); combatRoute = null; SpriteSwap.CombatRoute = null;
                        logSource.LogError("Hoplite combat R6 unavailable; prior attack route retained. " + ex);
                    }
                }
                // 0.1.18.3 U-06: additive APIShared identities for the exact Hoplite and Border Rider tags; on APIShared
                // 0.73.4 the binding refuses and both placements keep their private tags only.
                if (hoplites != null || borderRiders != null)
                {
                    try
                    {
                        var shared = new List<KeyValuePair<string, int>>();
                        if (hoplites != null) shared.Add(new KeyValuePair<string, int>(HoplitePlacement.SharedVariantId, (int)SHCDESE.Interop.eChimps.CHIMP_TYPE_PIKEMAN));
                        if (borderRiders != null) shared.Add(new KeyValuePair<string, int>(BorderRiderPlacement.SharedVariantId, (int)SHCDESE.Interop.eChimps.CHIMP_TYPE_ARAB_HORSEMAN));
                        ApiSharedUnitIdentities identityRoute = ApiSharedUnitIdentities.TryBind(ApiSharedUnitIdentities.FindLoaded(), Guid,
                            shared, message => logSource.LogInfo("Preview: " + message), out string identityReason);
                        if (identityRoute == null)
                            logSource.LogInfo("Preview: APIShared exact unit identities unavailable (" + identityReason + "); private exact tags only.");
                        else
                        {
                            hoplites?.AttachSharedIdentities(identityRoute);
                            borderRiders?.AttachSharedIdentities(identityRoute);
                            identityRoute.Start();
                        }
                    }
                    catch (Exception ex) { logSource.LogWarning("Preview: APIShared identity route unavailable; private exact tags only. " + ex.Message); }
                }
                logSource.LogInfo("Preview ready: SetBodySprite hook installed after the stock drawing code.");
                if (ladderRoute != null)
                {
                    if (!Enum.TryParse(hopliteLadderMode.Value, true, out HopliteLadderRoute.RouteMode mode) ||
                        !Enum.IsDefined(typeof(HopliteLadderRoute.RouteMode), mode))
                    {
                        logSource.LogWarning("Hoplite LadderMode is not Off, Trace or Enabled; ladder route stays off.");
                        mode = HopliteLadderRoute.RouteMode.Off;
                    }
                    if (mode != HopliteLadderRoute.RouteMode.Off)
                    {
                        try { ladderRoute.Install(libraryHandle, originalImage, mode, ladder != null); }
                        catch (Exception ex)
                        {
                            ladderRoute.Dispose();
                            logSource.LogError("Hoplite ladder candidate unavailable; ordinary Pikeman behavior kept. " + ex);
                        }
                    }
                }
                if (lordRoute != null)
                {
                    try
                    {
                        string portrait = Path.Combine(Path.Combine(unitsDirectory, "Lord"), "portrait.png");
                        lordOptions = new LordOptionsSelector(logSource, lordRoute, portrait);
                        lordOptions.Install();
                    }
                    catch (Exception ex)
                    {
                        lordOptions?.Dispose();
                        lordOptions = null;
                        logSource.LogError("Byzantine Lord Options tile unavailable; exact AI art still works. " + ex);
                    }
                }
                if (hoplites != null)
                {
                    try
                    {
                        string datPath = Path.Combine(Path.Combine(Path.GetDirectoryName(unitsDirectory),
                            "HopliteAudio"), "HopliteVoices.dat");
                        voices = new HopliteAudioRuntime(logSource, hoplites, datPath);
                        voices.Install(libraryHandle, originalImage);
                    }
                    catch (Exception ex)
                    {
                        voices?.Dispose();
                        voices = null;
                        logSource.LogError("Hoplite voice unavailable; Pikeman speech stays native. " + ex);
                    }
                }
                try
                {
                    string datPath = Path.Combine(Path.GetDirectoryName(unitsDirectory),
                        "SpearAudio", "SpearImpacts.dat");
                    spearAudio = new SpearImpactAudioRuntime(logSource, borderRiders, hoplites, datPath);
                    spearAudio.Install(libraryHandle, originalImage);
                }
                catch (Exception ex)
                {
                    spearAudio?.Dispose();
                    spearAudio = null;
                    logSource.LogWarning("Optional spear impacts unavailable; native combat sounds remain. " + ex.Message);
                }
                if (hoplites != null && hopliteMovementTraceEnabled != null &&
                    hopliteMovementTraceEnabled.Value && !SHCDESE.API.GameNetworkAPI.IsMultiplayerGame())
                {
                    try { movementTrace = new HopliteMovementTrace(logSource, hoplites); }
                    catch (Exception ex)
                    {
                        movementTrace?.Dispose();
                        movementTrace = null;
                        logSource.LogWarning("Optional Hoplite movement trace unavailable; native movement is unchanged. " + ex.Message);
                    }
                }
            }
            catch (Exception ex)
            {
                hopliteAppearances?.Dispose();
                hopliteAppearances = null;
                // If the sprite hook failed after the identity route started, remove its save
                // handler and editor detours too. A failed startup must not leave partial hooks.
                ladderRoute?.Dispose();
                ladderRoute = null;
                combatRoute?.Dispose(); combatRoute = null; SpriteSwap.CombatRoute = null;
                hoplites?.Dispose();
                hoplites = null;
                borderRiders?.Dispose();
                borderRiders = null;
                spearAudio?.Dispose();
                spearAudio = null;
                movementTrace?.Dispose();
                movementTrace = null;
                garrisonReceipts?.Dispose();
                garrisonReceipts = null;
                lordOptions?.Dispose();
                lordOptions = null;
                lordRoute?.Dispose();
                lordRoute = null;
                logSource.LogError("Preview start-up failed; every unit keeps its stock sprites. " + ex);
                return;
            }
            StartEditorButtons(logSource);
        }

        /// <summary>
        /// Map Editor buttons for every unit whose preview art loaded. Separate from the sprite preview:
        /// a failure here only logs, and the preview keeps drawing.
        /// </summary>
        private static void StartEditorButtons(ManualLogSource logSource)
        {
            try
            {
                var entries = new List<EditorButtons.Entry>();
                foreach (PreviewUnit unit in enabledUnits)
                {
                    if (unit.Name == "BorderRider") continue; // Its exact action lives on the unified Byzantine troop strip.
                    if (unit.EditorMapper == null || !SpriteSwap.Covers(unit) ||
                        (unit.Name == "Hoplite" && hoplites == null)) continue;
                    global::Enums.eMappers mapper;
                    try { mapper = (global::Enums.eMappers)Enum.Parse(typeof(global::Enums.eMappers), unit.EditorMapper); }
                    catch (ArgumentException)
                    {
                        logSource.LogError($"{unit.Name}: the game has no editor tool {unit.EditorMapper}; no button.");
                        continue;
                    }
                    if ((int)mapper != unit.EditorMapperValue)
                    {
                        logSource.LogError($"{unit.Name}: {unit.EditorMapper} is {(int)mapper} in this game, not {unit.EditorMapperValue}; no button.");
                        continue;
                    }
                    entries.Add(new EditorButtons.Entry(unit.Name, unit.Carrier, mapper,
                        Path.Combine(Path.Combine(unitsDirectory, unit.Name), "button.png")));
                }
                bool broadCheer = broadEditorCheerEnabled?.Value == true;
                EditorButtons buttons = new EditorButtons(logSource, entries, hoplites);
                var menu = new EditorMenuBridge(logSource, hoplites, borderRiders, unitsDirectory, broadCheer);
                ByzantineStartupArt.FramePhases.Install(logSource, "ByzantinePreview", observeGc: false); // PERF-02c (Units observes GC)
                ByzantineTroopDds.DdsTexture.ReadDelayMs = ByzantineStartupArt.FramePhases.ConfigureReadDelay(logSource, "ByzantinePreview"); // 0.1.18.10
                PreviewDriver.Run(() =>
                {
                    // PERF-02c: a row for each driver phase that takes 2 ms or more.
                    ByzantineStartupArt.FramePhases.FrameBegin();
                    long phase = ByzantineStartupArt.FramePhases.Start();
                    menu.TryRegister();
                    // 0.1.18.8: map-editor mode just opened; read the Hoplite and Border Rider ghost page files in the background.
                    bool editorOpen = EditorMenuBridge.EditorOpen;
                    if (editorOpen && !editorWasOpen) SpriteSwap.WarmEditorFiles();
                    editorWasOpen = editorOpen;
                    bool unifiedMenuAvailable = menu.Registered && menu.IsAvailable;
                    buttons.Update(unifiedMenuAvailable);
                    if (unifiedMenuAvailable)
                    {
                        bool active = menu.IsActive;
                        // PERF-02d: the editor menu just opened; realize the Hoplite and Border Rider ghost pages ahead.
                        if (active && !editorMenuWasActive) { SpriteSwap.PrefetchHoplite(0); SpriteSwap.PrefetchBorderRider(0); }
                        editorMenuWasActive = active;
                        hoplites?.Sync(active);
                        borderRiders?.Sync(active);
                    }
                    else borderRiders?.Sync(false);
                    lordOptions?.Update();
                    lordRoute?.Tick();
                    ByzantineStartupArt.FramePhases.End("driver-menu", phase);
                    phase = ByzantineStartupArt.FramePhases.Start();
                    SpriteSwap.Refresh();
                    ByzantineStartupArt.FramePhases.End("driver-refresh", phase);
                    phase = ByzantineStartupArt.FramePhases.Start();
                    voices?.Tick();
                    spearAudio?.Tick();
                    ByzantineStartupArt.FramePhases.End("driver-ticks", phase);
                });
                if (entries.Count == 0) return;
                logSource.LogInfo($"Map Editor buttons prepared for {string.Join(", ", entries.ConvertAll(e => e.Label))}; " +
                    "they show on the editor's troop tabs.");
            }
            catch (Exception ex)
            {
                logSource.LogError("Map Editor buttons could not start; the sprite preview keeps working. " + ex);
            }
        }
    }
}
