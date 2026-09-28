using BepInEx.Logging;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// While an Icon Bearer is selected, a thin, faint ring in his team colour traces his aura on
    /// the ground: one ring per selected tagged Icon Bearer, following him as he moves. Unity thread,
    /// after the game's own Update has moved the units (UnitsDriver's LateUpdate).
    ///
    /// Layering. The game draws the world row by row: every tile row r has a terrain tilemap at
    /// sortingOrder -20000 + 49r (TilemapManager.cs:209) and unit bodies at that base + 8
    /// (GameMap.cs:1863, 2564), all in the one "Default" sorting layer. A single ring could not sit
    /// above every row's ground and below every row's units, so the ring is cut where it crosses a
    /// tile edge (RingGeometry) and each piece goes into its tile row's mesh at base + 1: over that
    /// row's ground, under every unit. Pieces follow each tile's height and skip building tiles.
    ///
    /// Geometry. The circle is AuraRule.RadiusTiles around the Icon Bearer's feet in cell
    /// coordinates, so on screen it is the ellipse the isometric grid makes of it. His feet are
    /// Chimp.position minus the body's pivot offset (GameMap.getPivotOffset) and yOffset1 / 32, as
    /// GameMap.addUpdateChimp placed him (GameMap.cs:2496); his tile's height is taken off for the
    /// centre (the tile is lifted by GameMapTile.height, gameTile.cs:119-164).
    ///
    /// Selection. GameData.Instance.lastGameState is copied inside the engine lock once per tick and
    /// published on this thread (EngineInterface.cs:2744-2754, 5721-5734); a new object means a new
    /// tick, so the selected units are read again only then.
    ///
    /// Any failure turns the ring off for the session with one log line; the aura itself is not
    /// affected.
    /// </summary>
    internal sealed class AuraRing : IDisposable
    {
        private const float Alpha = 0.35f;        // subtle: faint over the ground
        private const float LinePixels = 2f;      // screen pixels; 1 world unit = 64 x zoom pixels (PerfectPixelWithZoom)
        private const int ArcSteps = 256;         // samples around the circle before the tile-edge cuts
        private const int RowBase = -20000, RowStride = 49, GroundSlot = 1;
        private static readonly Color Gold = new Color(0.69f, 0.59f, 0.17f); // spriteLoader's default colour 0
        private static readonly Vector2 HealerPivot = new Vector2(0f, 5f / 64f); // getPivotOffset(79), GameMap.cs:1695-1696

        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly FieldInfo chimpsField;
        private readonly MethodInfo pivotMethod;
        private readonly List<int> selected = new List<int>();
        private readonly List<RingGeometry.Piece> pieces = new List<RingGeometry.Piece>();
        private readonly Dictionary<int, Row> rows = new Dictionary<int, Row>();
        private readonly List<Ring> rings = new List<Ring>();
        private readonly List<Ring> lastRings = new List<Ring>();
        private GameObject root;
        private Material material;
        private object lastState;
        private Vector2? pivot;
        private float lastZoom;
        private bool failed, shown, logged;

        internal AuraRing(ManualLogSource log, UnitPlacement placement)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            chimpsField = typeof(GameMap).GetField("chimps", BindingFlags.Instance | BindingFlags.NonPublic)
                ?? throw new MissingFieldException("GameMap.chimps");
            if (!typeof(Dictionary<int, Chimp>).IsAssignableFrom(chimpsField.FieldType))
                throw new MissingFieldException("GameMap.chimps is not a Dictionary<int, Chimp>.");
            pivotMethod = typeof(GameMap).GetMethod("getPivotOffset", BindingFlags.Instance | BindingFlags.NonPublic,
                null, new[] { typeof(int) }, null);
        }

        /// <summary>Unity thread, once a frame after the game's Update.</summary>
        internal void LateTick()
        {
            if (failed) return;
            try { Draw(); }
            catch (Exception ex)
            {
                failed = true;
                HideAll();
                log.LogWarning("Icon Bearer aura circle turned off for this session; the aura itself still works. " + ex);
            }
        }

        private void Draw()
        {
            GameMap map = GameMap.instance;
            GameData data = GameData.Instance;
            EngineInterface.PlayState state = data != null ? data.lastGameState : null;
            PerfectPixelWithZoom zoomer = PerfectPixelWithZoom.instance;
            if (map == null || state == null || zoomer == null) { HideAll(); lastState = null; return; }
            if (!ReferenceEquals(state, lastState))
            {
                lastState = state;
                ReadSelection(state);
            }
            if (selected.Count == 0) { HideAll(); return; }

            var chimps = (Dictionary<int, Chimp>)chimpsField.GetValue(map);
            if (pivot == null) pivot = Pivot(map);
            rings.Clear();
            foreach (int id in selected)
            {
                if (chimps == null || !chimps.TryGetValue(id, out Chimp chimp) || chimp == null) continue;
                // chimp.position is this frame's interpolated body position (GameMap.interpChimp,
                // GameMap.cs:2606-2608): the feet plus the pivot offset and yOffset1 / 32.
                float feetX = chimp.position.x - pivot.Value.x;
                float feetY = chimp.position.y - pivot.Value.y - chimp.yOffset1 / 32f;
                GameMapTile tile = map.getMapTile(chimp.mapX, chimp.mapY);
                float groundY = feetY - (tile != null ? tile.height : 0f);
                Color colour = chimp.sprRenderer != null ? chimp.sprRenderer.color : Gold;
                RingGeometry.ToCell(feetX, groundY, out double u, out double v);
                rings.Add(new Ring(u, v, new Color(colour.r, colour.g, colour.b, Alpha)));
            }
            if (rings.Count == 0) { HideAll(); return; }
            float zoom = Mathf.Max(0.05f, zoomer.getZoom());
            if (shown && zoom == lastZoom && SameRings()) return;
            lastZoom = zoom;
            lastRings.Clear();
            lastRings.AddRange(rings);
            Build(map, LinePixels / (64f * zoom));
            if (!logged)
            {
                logged = true;
                log.LogInfo($"Icon Bearer aura circle drawn for {rings.Count} selected Icon Bearer(s): radius {AuraRule.RadiusTiles} tiles, " +
                    $"{CountShownRows()} tile rows, under the units.");
            }
        }

        private void ReadSelection(EngineInterface.PlayState state)
        {
            selected.Clear();
            int count = Math.Min(state.numSelectedChimps,
                Math.Min(state.selectedChimps?.Length ?? 0, state.selectedChimpTypes?.Length ?? 0));
            UnitVariant bearer = UnitPlacement.IconBearer;
            if (bearer == null) return;
            for (int i = 0; i < count; i++)
            {
                int id = state.selectedChimps[i];
                if (state.selectedChimpTypes[i] != bearer.Chimp || id <= 0) continue;
                if (placement.TryReadTag(id, out _, out UnitVariant variant, out _, out _) && ReferenceEquals(variant, bearer))
                    selected.Add(id);
            }
        }

        private Vector2 Pivot(GameMap map)
        {
            if (pivotMethod == null) return HealerPivot;
            object value = pivotMethod.Invoke(map, new object[] { UnitPlacement.IconBearer.Chimp });
            return value is Vector2 pivot ? pivot : HealerPivot;
        }

        private bool SameRings()
        {
            if (rings.Count != lastRings.Count) return false;
            for (int i = 0; i < rings.Count; i++)
                if (!rings[i].Same(lastRings[i])) return false;
            return true;
        }

        private void Build(GameMap map, float width)
        {
            EnsureRoot();
            foreach (Row row in rows.Values) row.Clear();
            foreach (Ring ring in rings)
            {
                RingGeometry.Build(ring.U, ring.V, AuraRule.RadiusTiles, ArcSteps, pieces);
                foreach (RingGeometry.Piece piece in pieces)
                {
                    GameMapTile tile = map.getMapTile(piece.CellX, piece.CellY);
                    if (tile == null || tile.buildingHeight > 0f) continue;
                    if (!rows.TryGetValue(tile.row, out Row row))
                    {
                        row = new Row(root.transform, material, tile.row, RowBase + RowStride * tile.row + GroundSlot);
                        rows.Add(tile.row, row);
                    }
                    float h = tile.height;
                    var a = new Vector2((float)RingGeometry.WorldX(piece.U0, piece.V0), (float)RingGeometry.WorldY(piece.U0, piece.V0) + h);
                    var b = new Vector2((float)RingGeometry.WorldX(piece.U1, piece.V1), (float)RingGeometry.WorldY(piece.U1, piece.V1) + h);
                    row.AddQuad(a, b, width, ring.Colour);
                }
            }
            foreach (Row row in rows.Values) row.Apply();
            shown = true;
        }

        private int CountShownRows()
        {
            int n = 0;
            foreach (Row row in rows.Values) if (row.Visible) n++;
            return n;
        }

        private void EnsureRoot()
        {
            if (root != null) return;
            root = new GameObject("ByzantineUnits.AuraRing") { hideFlags = HideFlags.HideAndDontSave };
            UnityEngine.Object.DontDestroyOnLoad(root);
            Material ground = spriteLoader.instance != null && spriteLoader.instance.plainMaterials != null
                ? spriteLoader.instance.plainMaterials[0] : null;
            // The game's own terrain material (Universal Render Pipeline/2D/Sprite-Unlit-Default), as a
            // copy with a white texture: the colour comes from the vertex colours.
            material = ground != null ? new Material(ground) : new Material(Shader.Find("Universal Render Pipeline/2D/Sprite-Unlit-Default"));
            material.mainTexture = Texture2D.whiteTexture;
            material.name = "ByzantineUnits.AuraRing";
        }

        private void HideAll()
        {
            if (!shown) return;
            shown = false;
            lastRings.Clear();
            foreach (Row row in rows.Values) row.Hide();
        }

        public void Dispose()
        {
            foreach (Row row in rows.Values) row.Destroy();
            rows.Clear();
            if (root != null) UnityEngine.Object.Destroy(root);
            if (material != null) UnityEngine.Object.Destroy(material);
            root = null;
            material = null;
        }

        private readonly struct Ring
        {
            internal Ring(double u, double v, Color colour) { U = u; V = v; Colour = colour; }
            internal double U { get; }
            internal double V { get; }
            internal Color Colour { get; }
            internal bool Same(Ring other) =>
                Math.Abs(U - other.U) < 1e-4 && Math.Abs(V - other.V) < 1e-4 && Colour == other.Colour;
        }

        /// <summary>One tile row's share of every ring: one mesh at that row's ground slot.</summary>
        private sealed class Row
        {
            private readonly GameObject host;
            private readonly Mesh mesh;
            private readonly MeshRenderer renderer;
            private readonly List<Vector3> vertices = new List<Vector3>();
            private readonly List<Color> colours = new List<Color>();
            private readonly List<Vector2> uvs = new List<Vector2>();
            private readonly List<int> triangles = new List<int>();

            internal Row(Transform parent, Material material, int row, int sortingOrder)
            {
                host = new GameObject("row " + row) { hideFlags = HideFlags.HideAndDontSave };
                host.transform.SetParent(parent, false);
                mesh = new Mesh { name = "ByzantineUnits.AuraRing.row" + row };
                mesh.MarkDynamic();
                host.AddComponent<MeshFilter>().sharedMesh = mesh;
                renderer = host.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.sortingLayerID = SortingLayer.NameToID("Default");
                renderer.sortingOrder = sortingOrder;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.enabled = false;
            }

            internal bool Visible => renderer.enabled;

            internal void Clear()
            {
                vertices.Clear();
                colours.Clear();
                uvs.Clear();
                triangles.Clear();
            }

            /// <summary>A quad of the given width along a..b; z as the game's sprites, 200 + y (GameMap.cs:1679).</summary>
            internal void AddQuad(Vector2 a, Vector2 b, float width, Color colour)
            {
                Vector2 along = b - a;
                if (along.sqrMagnitude < 1e-10f) return;
                Vector2 side = new Vector2(-along.y, along.x).normalized * (width / 2f);
                int first = vertices.Count;
                vertices.Add(new Vector3(a.x - side.x, a.y - side.y, 200f + a.y));
                vertices.Add(new Vector3(a.x + side.x, a.y + side.y, 200f + a.y));
                vertices.Add(new Vector3(b.x + side.x, b.y + side.y, 200f + b.y));
                vertices.Add(new Vector3(b.x - side.x, b.y - side.y, 200f + b.y));
                for (int i = 0; i < 4; i++) { colours.Add(colour); uvs.Add(new Vector2(0.5f, 0.5f)); }
                triangles.Add(first); triangles.Add(first + 1); triangles.Add(first + 2);
                triangles.Add(first); triangles.Add(first + 2); triangles.Add(first + 3);
            }

            internal void Apply()
            {
                mesh.Clear();
                if (vertices.Count == 0) { renderer.enabled = false; return; }
                mesh.SetVertices(vertices);
                mesh.SetColors(colours);
                mesh.SetUVs(0, uvs);
                mesh.SetTriangles(triangles, 0);
                mesh.RecalculateBounds();
                renderer.enabled = true;
            }

            internal void Hide() => renderer.enabled = false;

            internal void Destroy()
            {
                UnityEngine.Object.Destroy(mesh);
                UnityEngine.Object.Destroy(host);
            }
        }
    }
}
