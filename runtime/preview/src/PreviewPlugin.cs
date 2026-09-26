using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using ExtenderGM = SHCDESE.Interop.GM;

namespace ByzantinePreview
{
    /// <summary>
    /// In-game preview of Byzantine animations. Editor-placed Hoplites have a saved, exact unit
    /// identity so ordinary Pikemen keep stock art. Other preview carriers still use the original
    /// file-wide temporary swap. Local builds only.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency(ScriptExtenderGuid)]
    public sealed class PreviewPlugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantinePreview";
        public const string Name = "Byzantine animation preview";
        public const string Version = "0.1.4";
        private const string ScriptExtenderGuid = "000shcdese";

        // The game destroys the plugin's own object during startup (as SkinTest notes), so the log,
        // the settings and the loaded art are held in static fields for the whole process.
        private static ManualLogSource log;
        private static string unitsDirectory;
        private static readonly List<PreviewUnit> enabledUnits = new List<PreviewUnit>();
        private static HoplitePlacement hoplites;
        private static bool subscribed;

        private void Awake()
        {
            log = Logger;
            unitsDirectory = Path.Combine(Path.GetDirectoryName(Info.Location), "units");
            ConfigEntry<bool> master = Config.Bind("General", "Enabled", true,
                "Master switch. false = every unit keeps its stock sprites. Takes effect at the next game start.");
            foreach (PreviewUnit unit in PreviewCatalog.Units)
            {
                ConfigEntry<bool> entry = Config.Bind("Units", unit.Name, true,
                    $"Draw the {unit.Name} preview art. Hoplites require the Hoplite Map Editor button; " +
                    $"other units currently draw over every {unit.Carrier}. Needs that unit's preview sprites installed; " +
                    "without them the stock sprites stay. Takes effect at the next game start.");
                if (entry.Value) enabledUnits.Add(unit);
            }
            if (!master.Value)
            {
                log.LogInfo("Preview switched off in the config; every unit keeps its stock sprites.");
                return;
            }
            if (subscribed) return;
            subscribed = true;
            CrusaderLibrary.Instance.LibraryLoaded += _ => Start(log);
            log.LogInfo($"{Name} {Version} waiting for the Script Extender; units switched on: {string.Join(", ", enabledUnits.ConvertAll(u => u.Name))}.");
        }

        private static void Start(ManualLogSource logSource)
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
                if (loaded.Count == 0)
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
                FileArt alert = null;
                FileArt rest = null;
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
                            logSource.LogInfo("Hoplite: complete 32-frame private rest atlas loaded; exact tags only.");
                        }
                        catch (Exception ex)
                        {
                            rest = null;
                            logSource.LogError("Hoplite B4 rest atlas unavailable; the existing B3 rest stays: " + ex.Message);
                        }
                    }
                }
                SpriteSwap.Install(logSource, loaded, hoplites, alert, rest);
                logSource.LogInfo("Preview ready: SetBodySprite hook installed after the stock drawing code.");
            }
            catch (Exception ex)
            {
                // If the sprite hook failed after the identity route started, remove its save
                // handler and editor detours too. A failed startup must not leave partial hooks.
                hoplites?.Dispose();
                hoplites = null;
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
                EditorButtons buttons = entries.Count > 0 ? new EditorButtons(logSource, entries, hoplites) : null;
                PreviewDriver.Run(() => { buttons?.Update(); SpriteSwap.Refresh(); });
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
