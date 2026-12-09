using System;
using System.Collections.Generic;
using System.IO;
using BepInEx.Logging;
using ByzantineStartupArt;
using UnityEngine;

namespace ByzantineUnits
{
    internal static class VarangianAppearanceArt
    {
        internal static Dictionary<int, VariantArt[]> Load(string units, IEnumerable<VariantArt> baseArt,
            Shader shader, ManualLogSource log)
        {
            var result = new Dictionary<int, VariantArt[]>();
            foreach (VariantArt basis in baseArt)
            {
                UnitVariant variant = basis.Variant;
                if (variant.Key != "byzantine:varangian") continue;
                string root = Path.Combine(units, "Varangian", variant.Loadout, "appearance");
                if (!Directory.Exists(root)) continue;
                var directories = new string[VarangianAppearance.BankCount];
                for (int bank = 0; bank < directories.Length; bank++)
                    directories[bank] = Path.Combine(root, VarangianAppearance.Pattern(bank),
                        VarangianAppearance.Finish(bank), variant.File.Name);
                if (Array.Exists(directories, directory => !File.Exists(Path.Combine(directory, "manifest.json"))))
                {
                    log.LogWarning(variant.DisplayName + ": incomplete shield and finish bank; base art retained.");
                    continue;
                }

                var banks = new VariantArt[directories.Length];
                try
                {
                    for (int bank = 0; bank < banks.Length; bank++)
                    {
                        VariantArt art = UnitArtLoader.Load(directories[bank], variant, shader);
                        banks[bank] = art;
                        foreach (SlotBlock block in variant.File.Blocks)
                            for (int slot = block.First; slot <= block.Last; slot++)
                                if (art.Normal[slot] == null || (slot < 128 && art.Alternate[slot] == null))
                                    throw new InvalidDataException($"Appearance atlas missing carrier slot {slot}.");
                        if (art.TeamColour != "source mask red preserved")
                            throw new InvalidDataException("Appearance atlas needs its original team-color mask.");
                    }
                    result.Add(variant.Index, banks);
                    log.LogInfo(variant.DisplayName + ": five shield designs, with fire-gilded armor on roughly one in seven exact identities.");
                }
                catch (Exception error)
                {
                    foreach (VariantArt art in banks)
                    {
                        if (art == null) continue;
                        DeferredArt.ReleaseFrames(Array.FindAll(art.Normal, frame => frame != null));
                        DeferredArt.ReleaseFrames(Array.FindAll(art.Alternate, frame => frame != null));
                    }
                    log.LogError(variant.DisplayName + ": appearance bank rejected; base art retained. " + error.Message);
                }
            }
            return result;
        }
    }
}
