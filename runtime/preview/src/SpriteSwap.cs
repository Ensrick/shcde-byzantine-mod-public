using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using GameGM = Enums.GM;

namespace ByzantinePreview
{
    /// <summary>
    /// The one hook: after the game's own SpriteMapping.SetBodySprite has drawn a unit, swap in the
    /// preview frame for the same slot. The stock call runs first, so player colour, transparency and
    /// sort order stay the game's. A slot without a preview frame keeps the stock result, and so does
    /// a renderer another mod has already changed. Unity thread only.
    /// </summary>
    internal static class SpriteSwap
    {
        private delegate void SetBodySpriteDelegate(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency);

        private const int MissingSlotLogLimit = 40;

        // Static roots: the hook and its art live for the whole process.
        private static readonly FileArt[] artByFile = new FileArt[1024];
        private static readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private static ManualLogSource log;
        private static Hook hook;
        private static SetBodySpriteDelegate original;
        private static int missingSlotLogs;

        /// <summary>True when preview art for one of the unit's files is installed in the hook.</summary>
        internal static bool Covers(PreviewUnit unit)
        {
            foreach (CarrierFile file in unit.Files)
                if (file.Gm >= 0 && file.Gm < artByFile.Length && artByFile[file.Gm]?.Unit == unit) return true;
            return false;
        }

        internal static void Install(ManualLogSource logSource, IEnumerable<FileArt> files)
        {
            if (hook != null) throw new InvalidOperationException("The preview hook is already installed.");
            log = logSource;
            foreach (FileArt art in files)
            {
                if (art.File.Gm < 0 || art.File.Gm >= artByFile.Length)
                    throw new ArgumentOutOfRangeException(nameof(files), $"GM {art.File.Gm} is outside the hook's table.");
                artByFile[art.File.Gm] = art;
            }
            MethodInfo method = typeof(SpriteMapping).GetMethod(nameof(SpriteMapping.SetBodySprite),
                BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(SpriteRenderer), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(int), typeof(int) }, null)
                ?? throw new MissingMethodException(nameof(SpriteMapping), nameof(SpriteMapping.SetBodySprite));
            hook = new Hook(method, (SetBodySpriteDelegate)SetBodySpriteHook);
            original = hook.GenerateTrampoline<SetBodySpriteDelegate>();
        }

        private static void SetBodySpriteHook(SpriteRenderer renderer, int file, int image, int colour,
            bool alternateFrame, int chopFeet, int transparency)
        {
            original(renderer, file, image, colour, alternateFrame, chopFeet, transparency);
            if ((uint)file >= (uint)artByFile.Length) return;
            FileArt art = artByFile[file];
            if (art == null || renderer == null) return;
            try
            {
                // Every carrier file the preview covers maps image to slot image - 1
                // (SpriteMapping.getBodyImage, the image - 1 branch).
                int slot = image - 1;
                if (slot < 0 || slot >= art.Normal.Length) return;
                FrameArt frame = (alternateFrame ? art.Alternate[slot] : null) ?? art.Normal[slot];
                if (frame == null)
                {
                    if (missingSlotLogs < MissingSlotLogLimit && loggedOnce.Add($"missing:{file}:{slot}"))
                    {
                        missingSlotLogs++;
                        log.LogInfo($"{art.Unit.Name}: no preview frame for {art.File.Name} slot {slot}; the stock frame is shown.");
                    }
                    return;
                }
                if (spriteLoader.instance != null)
                {
                    Sprite stock = spriteLoader.instance.GetGMSprite((GameGM)file, slot, alternateFrame);
                    if (!ReferenceEquals(renderer.sprite, stock))
                    {
                        if (loggedOnce.Add($"conflict:{file}"))
                            log.LogWarning($"{art.Unit.Name}: another mod already changed a {art.File.Name} sprite; that result is left alone.");
                        return;
                    }
                }
                renderer.sprite = frame.Sprite;
                renderer.sharedMaterial = frame.ChopMaterials[chopFeet > 0 ? Math.Min(6, chopFeet / 4) : 0];
                if (loggedOnce.Add($"applied:{file}"))
                    log.LogInfo($"{art.Unit.Name}: first preview frame drawn over the {art.Unit.Carrier} ({art.File.Name} slot {slot}).");
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add($"error:{file}:{ex.GetType().Name}"))
                    log.LogError($"{art.Unit.Name}: preview frame failed, stock frame kept: {ex}");
            }
        }
    }
}
