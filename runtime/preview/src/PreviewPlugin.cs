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
    /// Throwaway in-game preview of the Byzantine mod's animations: rough frames drawn over the stock
    /// carrier units' sprites (every Pikeman appears as the Hoplite, and so on). No game data, saves or
    /// unit behaviour change; only the pictures do. Local builds only.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency(ScriptExtenderGuid)]
    public sealed class PreviewPlugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantinePreview";
        public const string Name = "Byzantine animation preview";
        public const string Version = "0.1.2";
        private const string ScriptExtenderGuid = "000shcdese";

        // The game destroys the plugin's own object during startup (as SkinTest notes), so the log,
        // the settings and the loaded art are held in static fields for the whole process.
        private static ManualLogSource log;
        private static string unitsDirectory;
        private static readonly List<PreviewUnit> enabledUnits = new List<PreviewUnit>();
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
                    $"Draw the {unit.Name} over every {unit.Carrier}. Needs that unit's preview sprites installed; " +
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
                SpriteSwap.Install(logSource, loaded);
                logSource.LogInfo("Preview ready: SetBodySprite hook installed after the stock drawing code.");
            }
            catch (Exception ex)
            {
                logSource.LogError("Preview start-up failed; every unit keeps its stock sprites. " + ex);
            }
        }
    }
}
