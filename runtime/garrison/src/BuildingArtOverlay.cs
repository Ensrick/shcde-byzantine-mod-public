using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace StrongholdStaticPreview
{
    internal delegate bool TryRuinIdentity(int globalId, out int variant);
    internal sealed class BuildingArtOverlay
    {
        private const ushort RuinMarkerBase = 0xB100;
        private const ushort GarrisonMarker = 0xB200;
        private sealed class Visual
        {
            internal GameObject Object;
            internal SpriteRenderer Renderer;
            internal ushort Marker;
        }

        private readonly ManualLogSource log;
        private readonly Func<int, bool> isGarrison;
        private readonly TryRuinIdentity tryRuin;
        private readonly Func<bool> sourceReady;
        private readonly Action<int, int> adoptLegacy;
        private readonly Color ruinsTint;
        private readonly Sprite[] ruins;
        private readonly Sprite garrison;
        private readonly Dictionary<int, Visual> visuals = new Dictionary<int, Visual>();
        private readonly List<int> ids = new List<int>();
        private readonly HashSet<int> liveIds = new HashSet<int>();
        private float nextScan;
        private bool loggedError;
        private bool hasFlattenState, lastFlattened;

        internal int VisibleCount => visuals.Count;

        internal BuildingArtOverlay(ManualLogSource logger, string directory,
            GarrisonIdentityStore garrisonStore, RuinsIdentityStore ruinsStore, Color ruinColor)
            : this(logger, directory, garrisonStore.IsBuilding, ruinsStore.TryGet,
                () => true, ruinsStore.Add, ruinColor) { }

        // This view consumes only the coordinator's completed paired publication.
        // It cannot infer or adopt identities from native sprite marker fields.
        internal BuildingArtOverlay(ManualLogSource logger, string directory,
            Func<int, bool> isGarrison, TryRuinIdentity tryRuin, Func<bool> sourceReady, Color ruinColor)
            : this(logger, directory, isGarrison, tryRuin, sourceReady, null, ruinColor) { }

        private BuildingArtOverlay(ManualLogSource logger, string directory,
            Func<int, bool> isGarrison, TryRuinIdentity tryRuin, Func<bool> sourceReady,
            Action<int, int> adoptLegacy, Color ruinColor)
        {
            log = logger;
            this.isGarrison = isGarrison ?? throw new ArgumentNullException(nameof(isGarrison));
            this.tryRuin = tryRuin ?? throw new ArgumentNullException(nameof(tryRuin));
            this.sourceReady = sourceReady ?? throw new ArgumentNullException(nameof(sourceReady));
            this.adoptLegacy = adoptLegacy;
            ruinsTint = ruinColor;
            ruins = new Sprite[BuildingPreviewCatalog.Entries.Length];
            for (int i = 0; i < ruins.Length; i++)
                ruins[i] = LoadSprite(Path.Combine(directory, "assets", BuildingPreviewCatalog.Entries[i].File),
                    "Byzantine_" + BuildingPreviewCatalog.Entries[i].Key,
                    BuildingPreviewCatalog.Entries[i].PixelsPerUnit);
            garrison = LoadSprite(Path.Combine(directory, "assets", "imperial_garrison.png"),
                "Imperial_Garrison", 88f);
        }

        internal unsafe void Update()
        {
            if (!sourceReady()) { Clear(); return; }
            bool flattened = EngineInterface.FlattenedLandscape;
            // Respond to an absolute mode change even while paused or between
            // scans. Flipping a local flag would put newly placed visuals out of sync.
            if (hasFlattenState && flattened == lastFlattened && Time.realtimeSinceStartup < nextScan) return;
            hasFlattenState = true;
            lastFlattened = flattened;
            nextScan = Time.realtimeSinceStartup + 0.2f;
            try { Scan(); }
            catch (Exception ex)
            {
                if (loggedError) return;
                loggedError = true;
                log.LogError("Building art preview could not sync: " + ex);
            }
        }

        private unsafe void Scan()
        {
            if (GameMap.instance == null || Director.instance == null || !Director.instance.SimRunning ||
                GameBuildingManagerAPI.Instance == null)
            {
                Clear();
                return;
            }
            GameBuildingManagerAPI buildings = GameBuildingManagerAPI.Instance;
            RuinSpriteSwap.ClearCarrierTiles();
            ids.Clear();
            buildings.ExecuteQuery(ids, GameBuildingManagerAPI.BuildingPredicates.IsAlive, null, null);
            liveIds.Clear();
            foreach (int id in ids)
            {
                liveIds.Add(id);
                if (!buildings.TryGetBuildingById(id, out GameBuilding* building)) continue;
                ushort marker = building->r_ProductionQuotaId;
                if (building->r_GlobalId <= int.MaxValue &&
                    isGarrison((int)building->r_GlobalId))
                    SyncVisual(id, building, GarrisonMarker, garrison);
                else if (building->r_GlobalId <= int.MaxValue &&
                    tryRuin((int)building->r_GlobalId, out int index))
                    SyncVisual(id, building, (ushort)(RuinMarkerBase + index), ruins[index]);
                else if (adoptLegacy != null && TryGetSprite(marker, out Sprite sprite))
                {
                    int legacyIndex = marker - RuinMarkerBase;
                    if ((uint)legacyIndex < ruins.Length &&
                        building->r_BuildingType == eStructs.STRUCT_RUINS &&
                        building->r_GlobalId > 0 && building->r_GlobalId <= int.MaxValue)
                        adoptLegacy((int)building->r_GlobalId, legacyIndex);
                    SyncVisual(id, building, marker, sprite);
                }
                else RemoveVisual(id);
            }
            var expired = new List<int>();
            foreach (int id in visuals.Keys) if (!liveIds.Contains(id)) expired.Add(id);
            foreach (int id in expired) RemoveVisual(id);
        }

        private bool TryGetSprite(ushort marker, out Sprite sprite)
        {
            if (marker == GarrisonMarker) { sprite = garrison; return true; }
            int index = marker - RuinMarkerBase;
            if ((uint)index < ruins.Length) { sprite = ruins[index]; return true; }
            sprite = null;
            return false;
        }

        private unsafe void SyncVisual(int id, GameBuilding* building, ushort marker, Sprite sprite)
        {
            if (!visuals.TryGetValue(id, out Visual visual) || visual.Marker != marker || visual.Object == null)
            {
                RemoveVisual(id);
                var go = new GameObject("StaticPreview_" + id);
                var renderer = go.AddComponent<SpriteRenderer>();
                renderer.sprite = sprite;
                renderer.color = marker == GarrisonMarker ? Color.white : ruinsTint;
                visual = new Visual { Object = go, Renderer = renderer, Marker = marker };
                visuals[id] = visual;
                log.LogInfo("Preview art visible for building " + id + ": " + sprite.name);
            }
            int size = (int)building->r_OccupyTileGridSize;
            int gameX = building->r_TilePositionXBegin + size / 2;
            int gameY = building->r_TilePositionYBegin + size / 2;
            if (marker == GarrisonMarker) gameX++;
            GameMap.instance.mapGameTileToTilemapCoord(gameX, gameY, out int tx, out int ty);
            Vector3 position = GameMap.instance.getSpritePosVector(tx, ty, 0, 0, id);
            // The cutout's ground contact belongs at the footprint's front edge.
            position.y -= size / 4f;
            // getSpritePosVector gives the tile's base projection only. Native
            // terrain is raised by raw elevation / 32; use the saved foundation
            // rather than the render tile (which can still be flat during a toggle).
            position.y += building->r_HeightElevation / 32f;
            visual.Object.transform.position = position;
            int frontRow = GameMap.instance.getRow(tx, ty);
            for (int y = building->r_TilePositionYBegin; y < building->r_TilePositionYBegin + size; y++)
                for (int x = building->r_TilePositionXBegin; x < building->r_TilePositionXBegin + size; x++)
                {
                    GameMap.instance.mapGameTileToTilemapCoord(x, y, out int tileX, out int tileY);
                    frontRow = Math.Max(frontRow, GameMap.instance.getRow(tileX, tileY));
                }
            visual.Renderer.sortingOrder =
                -20000 + frontRow * 49 + 48;
            bool flattened = marker == GarrisonMarker && EngineInterface.FlattenedLandscape;
            visual.Renderer.enabled = !flattened;
            // Let the native Stone Barracks carrier draw its own flat footprint.
            // The full-height cutout returns when the global mode is switched off.
            if (!flattened) SuppressCarrierTiles(building, marker == GarrisonMarker);
        }

        private static unsafe void SuppressCarrierTiles(GameBuilding* building, bool followsFlattenMode)
        {
            if (TilemapManager.instance == null) return;
            int size = (int)building->r_OccupyTileGridSize;
            int left = building->r_TilePositionXBegin, top = building->r_TilePositionYBegin;
            var ground = new List<Sprite>();
            for (int y = top - 2; y < top + size + 2 && ground.Count < 32; y++)
                for (int x = left - 2; x < left + size + 2 && ground.Count < 32; x++)
                {
                    if (x >= left && x < left + size && y >= top && y < top + size) continue;
                    GameMapTile tile = MapTile(x, y);
                    if (tile?.tileImage?.name?.StartsWith("tile_land_macros", StringComparison.OrdinalIgnoreCase) == true)
                        ground.Add(tile.tileImage);
                }
            if (ground.Count == 0) return;
            for (int y = top; y < top + size; y++)
                for (int x = left; x < left + size; x++)
                {
                    GameMapTile tile = MapTile(x, y);
                    string name = tile?.tileImage?.name;
                    Sprite replacement = ground[((x * 31 + y * 17) & int.MaxValue) % ground.Count];
                    RuinSpriteSwap.HideCarrierTile(x, y, replacement, followsFlattenMode);
                    if (name == null || name.StartsWith("tile_land_macros", StringComparison.OrdinalIgnoreCase))
                        continue;
                    tile.tileImage = replacement;
                    GameMap.instance.mapGameTileToTilemapCoord(x, y, out int tx, out int ty);
                    TilemapManager.instance.triggerTMTileRefresh(new Vector2Int(tx, ty), tile.row, tile.column);
                }
        }

        private static GameMapTile MapTile(int gameX, int gameY)
        {
            if (!GameTileManagerAPI.Instance.IsTileInsideMapBounds(gameX, gameY)) return null;
            GameMap.instance.mapGameTileToTilemapCoord(gameX, gameY, out int tx, out int ty);
            return GameMap.instance.getMapTile(tx, ty);
        }

        private void RemoveVisual(int id)
        {
            if (!visuals.TryGetValue(id, out Visual visual)) return;
            if (visual.Object != null) UnityEngine.Object.Destroy(visual.Object);
            visuals.Remove(id);
        }

        private void Clear()
        {
            foreach (Visual visual in visuals.Values)
                if (visual.Object != null) UnityEngine.Object.Destroy(visual.Object);
            visuals.Clear();
            RuinSpriteSwap.ClearCarrierTiles();
        }

        private static Sprite LoadSprite(string path, string name, float pixelsPerUnit)
        {
            if (!File.Exists(path)) throw new FileNotFoundException("Missing building preview art", path);
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false)
            {
                name = name, filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp,
                hideFlags = HideFlags.HideAndDontSave
            };
            if (!texture.LoadImage(File.ReadAllBytes(path), true) || texture.width != 512 || texture.height != 512)
                throw new InvalidDataException("Building sprite must be 512x512 RGBA: " + path);
            UnityEngine.Object.DontDestroyOnLoad(texture);
            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, 512, 512),
                new Vector2(0.5f, 0.125f), pixelsPerUnit, 0, SpriteMeshType.FullRect);
            sprite.name = name;
            sprite.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(sprite);
            return sprite;
        }
    }
}
