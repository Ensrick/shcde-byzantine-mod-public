using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace StrongholdStaticPreview
{
    internal static class RuinSpriteSwap
    {
        private delegate void SetTileDelegate(GameMapTile tile, int file, int image, int light);
        private static Sprite[] sprites;
        private static ManualLogSource log;
        private static Hook hook;
        private static SetTileDelegate original;
        private static readonly bool[] logged = new bool[4];
        private readonly struct CarrierGround
        {
            internal readonly Sprite Sprite;
            internal readonly bool FollowsFlattenMode;

            internal CarrierGround(Sprite sprite, bool followsFlattenMode)
            {
                Sprite = sprite;
                FollowsFlattenMode = followsFlattenMode;
            }
        }
        private static readonly Dictionary<int, CarrierGround> carrierGround = new Dictionary<int, CarrierGround>();
        private static bool loggedError;

        internal static void Install(ManualLogSource logger, Sprite[] views)
        {
            if (views == null || views.Length != 4 || Array.Exists(views, view => view == null))
                throw new ArgumentException("Four arch views are required.", nameof(views));
            log = logger;
            sprites = views;
            MethodInfo method = typeof(SpriteMapping).GetMethod("setGenericBuildingTileGraphic",
                BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(GameMapTile), typeof(int), typeof(int), typeof(int) }, null)
                ?? throw new MissingMethodException(nameof(SpriteMapping), "setGenericBuildingTileGraphic");
            hook = new Hook(method, (SetTileDelegate)Draw);
            original = hook.GenerateTrampoline<SetTileDelegate>();
        }

        private static void Draw(GameMapTile tile, int file, int image, int light)
        {
            original(tile, file, image, light);
            // Ruins 1-4 share STRUCT_RUINS; their GM_TILE_RUINS slots are 25-28.
            if (tile == null) return;
            try
            {
                if (file == 149)
                {
                    int index = image - 25;
                    if ((uint)index < 4)
                    {
                        tile.tileImage = sprites[index];
                        if (!logged[index])
                        {
                            logged[index] = true;
                            log.LogInfo($"Stone arch {index}: first native ruin sprite replaced (GM {file}, image {image}).");
                        }
                    }
                }
                if (carrierGround.TryGetValue(tile.gameMapX * 800 + tile.gameMapY, out CarrierGround ground) &&
                    (!ground.FollowsFlattenMode || !EngineInterface.FlattenedLandscape) &&
                    tile.tileImage != null &&
                    !tile.tileImage.name.StartsWith("tile_land_macros", StringComparison.OrdinalIgnoreCase))
                    tile.tileImage = ground.Sprite;
            }
            catch (Exception ex)
            {
                if (loggedError) return;
                loggedError = true;
                log.LogError("Stone arch tile draw failed; the native ruin was kept. " + ex);
            }
        }

        internal static void ClearCarrierTiles() => carrierGround.Clear();

        internal static void HideCarrierTile(int gameX, int gameY, Sprite ground, bool followsFlattenMode = false)
        {
            carrierGround[gameX * 800 + gameY] = new CarrierGround(ground, followsFlattenMode);
        }
    }
}
