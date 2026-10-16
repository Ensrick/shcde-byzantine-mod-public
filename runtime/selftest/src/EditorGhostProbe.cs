// runtime/selftest/src/EditorGhostProbe.cs
//
// PURPOSE: S1's placement-preview probe (GitHub #2, S-EDITOR-02): with each Byzantine unit armed through the author's
//          editor tile, does the preview under the mouse before the click show the unit's own art or the donor's
//          stock sprite? Also records WHICH renderer the game draws that preview on, for the fix.
//
// WHY: Units and Preview change the preview only on GameMap.mouseCursorGO/GO2 (the case-5 cursor paint). The
//      author's logs never show that ghost path drawing ("editor cursor idle" in UnitSprites), and the Expansion
//      mod's EDITOR-01 diagnostics (ranger-sprite-prototype output/play-sessions/20260924-020125-bepinex.log :942-981)
//      saw cursorPaints=0 while the armed carrier file was painted at image 1 on unbound pooled simpleSprite objects,
//      which GameMap uses for flies (addUpdateFly), units and cursors alike.
//
// WHAT IT DOES (after S1's readbacks, so the PERF-02 placement windows are unchanged):
//   1. Arms one item per Byzantine kind through the shared editor route (EditorPlacer.ArmOnly), then the stock
//      Skirmisher and Knight tools as controls.
//   2. Hovers: a hook on EditorDirector.preDLLCallActions sets the editor's mouse tile (mouseTileX/Y: the tilemap
//      coordinates of a game tile 6 east of S1's centre, GameMap.mapGameTileToTilemapCoord) and overNoesisUI false
//      for that one call and restores them after it. The call then makes the editor's own hover request
//      (EditorDirector.cs: mouse state 0, action 7 -> PlaceMapperItem(..., constructingOnly true, 0)) and passes the
//      tile to DLL_RunTick (EngineInterface.run). The mouse state stays the engine's own (0 in batch mode: no click);
//      the probe refuses to hover when it is not 0 and FAILs the kind if a unit is created during its hover.
//   3. Observes, through outermost hooks (they run after every plugin's hook): SpriteMapping.SetBodySprite on the
//      two cursor renderers and on any renderer that belongs to no fly or unit entry alive before the hover, and
//      GameMap.addUpdateFly (id, file, image, gameObjectType, info); and GameMap.chimps entries that appear during
//      the hover (no unit is created then, so a new entry is a display-only preview). In LateUpdate it samples what
//      each preview renderer shows against the stock sprite of its last request (SpriteMapping.getBodyImage(file,
//      image, false), the lookup SetBodySprite makes).
//      Census (the 2026-10-15 run drew nothing in 360 hover ticks, stock controls included): the hover's
//      EngineInterface.PlaceMapperItem calls, the draw records GameMap.processTestMap receives by type (case 5 is
//      the cursor), every SetBodySprite call, and the hover tile against the engine's render bounds.
//   4. Verdict per kind: GhostVerdict.Judge (optional checks: a SKIP leaves S1's verdict alone; a FAIL is a FAIL).
//      BZSTAT kind=editor_ghost per kind. All five hooks are removed when the probe ends.
//
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Threading;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed class EditorGhostProbe : IDisposable
    {
        internal const string CheckPrefix = "S1 editor placement preview (#2): ";

        private const int MinSamples = 8;
        private const int MinFrames = 10;
        private const float HoverMaxSeconds = 4f;
        private const float QuietMaxSeconds = 1.5f;
        private const int MaxSamples = 40;
        private const int MaxPainted = 24;
        private const int TileOffsetX = 6;

        private delegate void PreDllOrig(global::EditorDirector self, ref int x, ref int y);
        private delegate void PreDllHook(PreDllOrig orig, global::EditorDirector self, ref int x, ref int y);
        private delegate void PaintOrig(SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int transparency);
        private delegate void PaintHook(PaintOrig orig, SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int transparency);
        private delegate void FlyOrig(global::GameMap self, int id, int x, int y, int tileX, int tileY, float height, int file, int image,
            int colour, int transparency, int layerDelay, int type, int infoType, int infoData);
        private delegate void FlyHook(FlyOrig orig, global::GameMap self, int id, int x, int y, int tileX, int tileY, float height, int file,
            int image, int colour, int transparency, int layerDelay, int type, int infoType, int infoData);
        private delegate void PlaceOrig(int item, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState);
        private delegate void PlaceHook(PlaceOrig orig, int item, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState);
        private delegate void MapOrig(global::GameMap self, short[] map, int count, global::EngineInterface.PlayState state, byte[] radar);
        private delegate void MapHook(MapOrig orig, global::GameMap self, short[] map, int count, global::EngineInterface.PlayState state, byte[] radar);

        private const BindingFlags Inst = BindingFlags.Instance | BindingFlags.NonPublic;
        private static readonly FieldInfo FTileX = typeof(global::EditorDirector).GetField("mouseTileX", Inst);
        private static readonly FieldInfo FTileY = typeof(global::EditorDirector).GetField("mouseTileY", Inst);
        private static readonly FieldInfo FOverUi = typeof(global::EditorDirector).GetField("overNoesisUI", Inst);
        private static readonly FieldInfo FMouseState = typeof(global::EditorDirector).GetField("leftMouseStateForEngine", Inst);
        private static readonly FieldInfo FUpPending = typeof(global::EditorDirector).GetField("upPending", Inst);
        private static readonly FieldInfo FCursor1 = typeof(global::GameMap).GetField("mouseCursorGO", Inst);
        private static readonly FieldInfo FCursor2 = typeof(global::GameMap).GetField("mouseCursorGO2", Inst);
        private static readonly FieldInfo FFlies = typeof(global::GameMap).GetField("flies", Inst);
        private static readonly FieldInfo FChimps = typeof(global::GameMap).GetField("chimps", Inst);
        // Records 8 and 9 (GameMap.addUpdatePixie): an unparented pooled troop sprite. run-20261015-193200 saw the
        // preview painted with the donor's body sheet on such a GeneralPool sprite, with no cursor record (case 5).
        private static readonly FieldInfo FPixies = typeof(global::GameMap).GetField("pixies", Inst);

        // The hooks are static methods (MonoMod Hook); they reach the one live probe through this field.
        private static volatile EditorGhostProbe _live;

        private sealed class Item { public PlanItem Plan; public bool Stock; }

        private sealed class FlyTrack
        {
            public int Id, Type, InfoType, InfoData, File, Image, Calls;
            public bool New;
            public SpriteRenderer Renderer;
        }

        private sealed class PaintTrack
        {
            public int Index, File, Image, Calls;
            public string Name;
            public SpriteRenderer Renderer;
        }

        private enum Step { Start, Arm, Hover, Quiet, Done }

        private readonly SelfTestRun _run;
        private readonly Evidence Ev;
        private readonly InstalledBindings _b;
        private readonly EditorPlacer _placer;
        private readonly List<Item> _items = new List<Item>();
        private readonly int _gx, _gy;
        private int _tx = -1, _ty = -1;
        private Hook _preHook, _paintHook, _flyHook, _placeHook, _mapHook;
        private IDisposable _createSub;
        private Step _step = Step.Start;
        private int _i = -1;

        // per-kind state (hooks write it on the main thread, except the preDLL counters, which may come from the engine thread)
        private volatile bool _hovering, _observing;
        private int _hoverCalls, _tileAccepted, _created;
        private int _cursorPaints;
        private readonly bool[] _cursorReq = new bool[3];
        private readonly int[] _cursorFile = new int[3], _cursorImage = new int[3];
        private readonly Dictionary<int, FlyTrack> _flies = new Dictionary<int, FlyTrack>();
        private HashSet<int> _fliesBefore = new HashSet<int>();
        private HashSet<int> _chimpsBefore = new HashSet<int>();
        private HashSet<int> _pixiesBefore = new HashSet<int>();
        private readonly HashSet<int> _ghostChimps = new HashSet<int>();
        private readonly List<GhostSample> _samples = new List<GhostSample>();
        private Placement _p;
        private float _stepStart;
        private int _frames, _disarmed;
        private long _seq0;
        private int _cacheFrame = -1;
        private SpriteRenderer _c1, _c2;

        // census (hover only): the engine's hover requests, the draw records it returns, every body-sprite paint
        private int _placeHover, _placeClick;
        private volatile string _placeLast = "";
        private readonly int[] _records = new int[OtherRecord + 1]; // record type (GameMap.processTestMap's switch), OtherRecord = out of range
        private const int OtherRecord = 64;
        private int _buffers, _cursorRecords, _cursorRecFile, _cursorRecImage;
        private int _pixieRecords, _pixieRecFile, _pixieRecImage, _pixieRecId;
        private int _paintsTotal, _paintsKnown;
        private HashSet<SpriteRenderer> _known = new HashSet<SpriteRenderer>();
        private readonly Dictionary<SpriteRenderer, PaintTrack> _painted = new Dictionary<SpriteRenderer, PaintTrack>();

        internal EditorGhostProbe(SelfTestRun run, InstalledBindings b, EditorPlacer placer, IEnumerable<PlanItem> plan, int centreX, int centreY)
        {
            _run = run;
            Ev = run.Ev;
            _b = b;
            _placer = placer;
            _gx = centreX + TileOffsetX;
            _gy = centreY;
            var list = plan.ToList();
            foreach (var p in list.Where(p => p.Group != "stock").GroupBy(p => p.Label).Select(g => g.First()))
                _items.Add(new Item { Plan = p, Stock = false });
            // Stock controls last: their native tool leaves the Byzantine tab (EditorPanel), which the Byzantine arms use.
            foreach (string label in new[] { "Skirmisher", "Knight" })
            {
                var s = list.FirstOrDefault(p => p.Group == "stock" && p.Label == label);
                if (s != null) _items.Add(new Item { Plan = s, Stock = true });
            }
        }

        internal string Progress => $"ghost probe {_step} {Math.Max(0, _i)}/{_items.Count}";

        /// <summary>One step per frame; true when every kind has been probed.</summary>
        internal bool Tick(float now)
        {
            switch (_step)
            {
                case Step.Start:
                    if (!Start()) { _step = Step.Done; return Tick(now); }
                    _i = 0;
                    _step = Step.Arm;
                    return false;

                case Step.Arm:
                    if (_i >= _items.Count) { _step = Step.Done; return Tick(now); }
                    BeginItem(now);
                    return false;

                case Step.Hover:
                    _frames++;
                    if (!StillArmed(_items[_i])) _disarmed++;
                    bool enough = _frames >= MinFrames && _samples.Count >= MinSamples;
                    if (!enough && now - _stepStart < HoverMaxSeconds) return false;
                    _hovering = false;
                    FinishItem(now);
                    _stepStart = now;
                    _step = Step.Quiet;
                    return false;

                case Step.Quiet:
                    // Let the engine drop the preview of this kind before the next one arms.
                    var live = Chimps();
                    bool gone = _flies.Values.All(f => !FlyAlive(f.Id)) && _ghostChimps.All(c => live == null || !live.ContainsKey(c)) &&
                        !CursorActive(1) && !CursorActive(2);
                    if (!gone && now - _stepStart < QuietMaxSeconds) return false;
                    _observing = false;
                    _i++;
                    _step = Step.Arm;
                    return false;

                default:
                    try { global::EditorDirector.instance.CancelPlacement(); } catch { }
                    Dispose();
                    return true;
            }
        }

        private bool Start()
        {
            var missing = new List<string>();
            if (FTileX == null) missing.Add("EditorDirector.mouseTileX");
            if (FTileY == null) missing.Add("EditorDirector.mouseTileY");
            if (FOverUi == null) missing.Add("EditorDirector.overNoesisUI");
            if (FMouseState == null) missing.Add("EditorDirector.leftMouseStateForEngine");
            if (FUpPending == null) missing.Add("EditorDirector.upPending");
            if (FCursor1 == null || FCursor2 == null) missing.Add("GameMap.mouseCursorGO/GO2");
            if (FFlies == null) missing.Add("GameMap.flies");
            if (FChimps == null) missing.Add("GameMap.chimps");
            var pre = typeof(global::EditorDirector).GetMethod("preDLLCallActions", BindingFlags.Instance | BindingFlags.Public, null,
                new[] { typeof(int).MakeByRefType(), typeof(int).MakeByRefType() }, null);
            if (pre == null) missing.Add("EditorDirector.preDLLCallActions(ref int, ref int)");
            var paint = typeof(global::SpriteMapping).GetMethod(nameof(global::SpriteMapping.SetBodySprite), BindingFlags.Static | BindingFlags.Public, null,
                new[] { typeof(SpriteRenderer), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(int), typeof(int) }, null);
            if (paint == null) missing.Add("SpriteMapping.SetBodySprite");
            var fly = typeof(global::GameMap).GetMethod(nameof(global::GameMap.addUpdateFly), BindingFlags.Instance | BindingFlags.Public, null,
                new[] { typeof(int), typeof(int), typeof(int), typeof(int), typeof(int), typeof(float), typeof(int), typeof(int), typeof(int),
                        typeof(int), typeof(int), typeof(int), typeof(int), typeof(int) }, null);
            if (fly == null) missing.Add("GameMap.addUpdateFly");
            var place = typeof(global::EngineInterface).GetMethod(nameof(global::EngineInterface.PlaceMapperItem), BindingFlags.Static | BindingFlags.Public, null,
                new[] { typeof(int), typeof(int), typeof(int), typeof(int), typeof(int), typeof(bool), typeof(bool), typeof(int) }, null);
            if (place == null) missing.Add("EngineInterface.PlaceMapperItem");
            var process = typeof(global::GameMap).GetMethod(nameof(global::GameMap.processTestMap), BindingFlags.Instance | BindingFlags.Public, null,
                new[] { typeof(short[]), typeof(int), typeof(global::EngineInterface.PlayState), typeof(byte[]) }, null);
            if (process == null) missing.Add("GameMap.processTestMap");
            if (global::GameMap.instance == null) missing.Add("GameMap.instance");
            if (missing.Count > 0) return SkipAll("game members not found: " + string.Join(", ", missing));
            if (_items.Count == 0) return SkipAll("no Byzantine kind was planned in S1");

            try { global::GameMap.instance.mapGameTileToTilemapCoord(_gx, _gy, out _tx, out _ty); }
            catch (Exception ex) { return SkipAll("GameMap.mapGameTileToTilemapCoord threw " + ex.Message); }
            if (global::GameMap.instance.getMapTile(_tx, _ty) == null)
                return SkipAll($"game tile {_gx},{_gy} maps to tilemap {_tx},{_ty}, which has no GameMapTile");

            try
            {
                _live = this;
                _preHook = new Hook(pre, (PreDllHook)PreDll);
                _paintHook = new Hook(paint, (PaintHook)Paint);
                _flyHook = new Hook(fly, (FlyHook)AddUpdateFly);
                _placeHook = new Hook(place, (PlaceHook)Place);
                _mapHook = new Hook(process, (MapHook)ProcessMap);
                _createSub = UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(OnUnitCreate);
                SelfTestDriver.LateTick = Sample;
            }
            catch (Exception ex)
            {
                Dispose();
                return SkipAll("the probe hooks could not be installed: " + ex.GetType().Name + ": " + ex.Message);
            }
            Ev.Note($"Editor placement-preview probe (#2): {_items.Count} kinds ({string.Join(", ", _items.Select(i => i.Plan.Label + (i.Stock ? " [stock control]" : "")))}); hover game tile {_gx},{_gy} = tilemap {_tx},{_ty}; hooks on EditorDirector.preDLLCallActions, SpriteMapping.SetBodySprite, GameMap.addUpdateFly, EngineInterface.PlaceMapperItem and GameMap.processTestMap while the probe runs");
            return true;
        }

        private bool SkipAll(string reason)
        {
            foreach (var it in _items) Ev.Skip(CheckPrefix + it.Plan.Label, reason, required: false);
            if (_items.Count == 0) Ev.Skip(CheckPrefix + "all kinds", reason, required: false);
            return false;
        }

        private void BeginItem(float now)
        {
            var it = _items[_i];
            _hoverCalls = _tileAccepted = _created = 0;
            _cursorPaints = 0;
            Array.Clear(_cursorReq, 0, 3);
            _flies.Clear();
            _ghostChimps.Clear();
            _samples.Clear();
            _frames = _disarmed = 0;
            _placeHover = _placeClick = 0;
            _placeLast = "";
            Array.Clear(_records, 0, _records.Length);
            _buffers = _cursorRecords = _cursorRecFile = _cursorRecImage = 0;
            _pixieRecords = _pixieRecFile = _pixieRecImage = _pixieRecId = 0;
            _paintsTotal = _paintsKnown = 0;
            _painted.Clear();
            _seq0 = _run.Capture.LastSeq;
            _p = new Placement { Item = it.Plan, StartUtc = Evidence.Utc() };
            bool armed = _placer.ArmOnly(it.Plan, _p);
            if (armed)
            {
                var ed = global::EditorDirector.instance;
                object state = FMouseState.GetValue(ed), up = FUpPending.GetValue(ed);
                if (!(state is int s && s == 0) || !(up is bool u && !u))
                {
                    Record(it, ("SKIP", $"the editor's own mouse state is {state} (upPending {up}), not 0: a hover would act as a click, so it was not hovered"));
                    _i++;
                    return;
                }
                _fliesBefore = new HashSet<int>(Flies()?.Keys ?? Enumerable.Empty<int>());
                _chimpsBefore = new HashSet<int>(Chimps()?.Keys ?? Enumerable.Empty<int>());
                _pixiesBefore = new HashSet<int>(Pixies()?.Keys ?? Enumerable.Empty<int>());
                _known = KnownRenderers();
                _observing = true;
                _hovering = true;
                _stepStart = now;
                _step = Step.Hover;
                return;
            }
            Record(it, GhostVerdict.Judge(it.Stock, false, _p.Error ?? _p.ArmDetail, 0, 0, 0, _samples));
            _i++;
        }

        private void FinishItem(float now)
        {
            var it = _items[_i];
            var verdict = GhostVerdict.Judge(it.Stock, true, _p.ArmDetail, Volatile.Read(ref _created), Volatile.Read(ref _hoverCalls),
                Volatile.Read(ref _tileAccepted), _samples, _disarmed);
            Record(it, verdict);
        }

        private void Record(Item it, (string Status, string Detail) v)
        {
            var lines = _run.Capture.Lines(_seq0)
                .Where(l => l.Source != null && l.Source.StartsWith("Byzantine", StringComparison.Ordinal) &&
                            (l.Text.IndexOf("cursor", StringComparison.OrdinalIgnoreCase) >= 0 || l.Text.IndexOf("ghost", StringComparison.OrdinalIgnoreCase) >= 0 ||
                             l.Text.IndexOf("stock frame", StringComparison.Ordinal) >= 0 || l.Text.IndexOf("another mod", StringComparison.Ordinal) >= 0))
                .Select(l => l.Source + ": " + l.Text).Take(3).ToList();
            string flies = string.Join(" | ", _flies.Values.OrderBy(f => f.Id).Take(6).Select(f =>
                $"id {f.Id} type {f.Type} info {f.InfoType}/{f.InfoData} file {f.File} image {f.Image} {(f.New ? "new" : "existing")} x{f.Calls}"));
            string cursors = string.Join(" | ", new[] { 1, 2 }.Where(c => _cursorReq[c]).Select(c => $"cursor{c} file {_cursorFile[c]} image {_cursorImage[c]}"));
            string records = string.Join(" ", _records.Select((n, t) => (n, t)).Where(x => x.n > 0).Select(x => (x.t == OtherRecord ? "other" : "t" + x.t) + ":" + x.n));
            string pixieRec = _pixieRecords > 0 ? $"id {_pixieRecId} file {_pixieRecFile} image {_pixieRecImage}" : "";
            string painted = string.Join(" | ", _painted.Values.OrderByDescending(t => t.Calls).Take(6).Select(t =>
                $"#{t.Index} {t.Name}{Owner(t.Renderer)} file {t.File} image {t.Image} x{t.Calls}"));
            string place = $"{Volatile.Read(ref _placeHover)} hover / {Volatile.Read(ref _placeClick)} placing";
            string cursorRec = _cursorRecords > 0 ? $"file {_cursorRecFile} image {_cursorRecImage}" : "";
            string bounds = Bounds();
            string detail = v.Detail + $"; route: {(_p?.Route ?? "")}; hover ticks {Volatile.Read(ref _hoverCalls)} (tile accepted {Volatile.Read(ref _tileAccepted)}), " +
                $"cursor paints {_cursorPaints}{(cursors.Length > 0 ? " [" + cursors + "]" : "")}, flies updated {_flies.Count}{(flies.Length > 0 ? " [" + flies + "]" : "")}" +
                $"; census: PlaceMapperItem calls {place}{(_placeLast.Length > 0 ? " (last " + _placeLast + ")" : "")}, " +
                $"draw records in {_buffers} buffers [{(records.Length > 0 ? records : "none")}], cursor records {_cursorRecords}{(cursorRec.Length > 0 ? " (" + cursorRec + ")" : "")}, " +
                $"pixie records {_pixieRecords}{(pixieRec.Length > 0 ? " (last " + pixieRec + ")" : "")}, " +
                $"body paints {_paintsTotal} ({_paintsKnown} on entries alive before the hover; {_painted.Count} other renderer(s){(painted.Length > 0 ? ": " + painted : "")}); {bounds}" +
                (lines.Count > 0 ? "; plugin lines: " + string.Join(" / ", lines) : "; no Byzantine cursor/ghost log line during the hover");
            Ev.Check(CheckPrefix + it.Plan.Label, v.Status, detail, required: false);
            Ev.Bz("editor_ghost", v.Status == "FAIL", "kind", it.Plan.ExpectedKey ?? ("stock:" + it.Plan.Label.ToLowerInvariant().Replace(' ', '_')),
                "group", it.Plan.Group, "armed", _p != null && _p.Armed, "tile", $"{_gx},{_gy}", "tilemap", $"{_tx},{_ty}",
                "hover_ticks", Volatile.Read(ref _hoverCalls), "tile_accepted", Volatile.Read(ref _tileAccepted), "cursor_paints", _cursorPaints,
                "cursors", cursors, "flies", flies, "samples", _samples.Count, "stock_samples", _samples.Count(s => s.ShownIsStock),
                "created", Volatile.Read(ref _created), "disarmed_frames", _disarmed,
                "place_hover", Volatile.Read(ref _placeHover), "place_click", Volatile.Read(ref _placeClick), "place_last", _placeLast,
                "buffers", _buffers, "records", records, "cursor_records", _cursorRecords, "cursor_record", cursorRec,
                "pixie_records", _pixieRecords, "pixie_record", pixieRec,
                "paints", _paintsTotal, "paints_known", _paintsKnown, "painted", painted, "bounds", bounds, "status", v.Status);
        }

        /// <summary>The hover tile's row and column against the render bounds the engine was last given (DLL_RunTick).</summary>
        private string Bounds()
        {
            try
            {
                var map = global::GameMap.instance;
                var tile = map?.getMapTile(_tx, _ty);
                if (map == null || tile == null) return "render bounds unknown";
                return $"hover tile row {tile.row} column {tile.column}; render bounds columns {map.cachedRenderBoundsLeft}-{map.cachedRenderBoundsRight} " +
                    $"rows {map.cachedRenderBoundsTop}-{map.cachedRenderBoundsBottom}; screen centre tile {map.ScreenCentreTileX},{map.ScreenCentreTileY}";
            }
            catch (Exception ex) { return "render bounds unreadable: " + ex.GetType().Name; }
        }

        /// <summary>Which live entry a painted renderer belongs to now, or "" (an unowned pooled renderer).</summary>
        private string Owner(SpriteRenderer r)
        {
            if (r == null) return " (destroyed)";
            int c = CursorOf(r);
            if (c != 0) return " (cursor" + c + ")";
            var flies = Flies();
            if (flies != null)
                foreach (var pair in flies)
                    if (pair.Value != null && (pair.Value.sprRenderer == r || pair.Value.sprRenderer2 == r)) return $" (fly {pair.Key})";
            var chimps = Chimps();
            if (chimps != null)
                foreach (var pair in chimps)
                    if (pair.Value != null && ChimpRenderers(pair.Value).Contains(r))
                        return $" (unit entry {pair.Key}{(_chimpsBefore.Contains(pair.Key) ? "" : " new")})";
            return "";
        }

        // ------------------------------------------------------------------ hooks (outermost: installed after every plugin's)

        private static void PreDll(PreDllOrig orig, global::EditorDirector self, ref int x, ref int y)
        {
            var probe = _live;
            if (probe == null || !probe._hovering || self == null) { orig(self, ref x, ref y); return; }
            object ox = null, oy = null, ou = null;
            bool set = false;
            try
            {
                ox = FTileX.GetValue(self); oy = FTileY.GetValue(self); ou = FOverUi.GetValue(self);
                FTileX.SetValue(self, probe._tx + 0.5f);
                FTileY.SetValue(self, probe._ty + 0.5f);
                FOverUi.SetValue(self, false);
                set = true;
            }
            catch { }
            try { orig(self, ref x, ref y); }
            finally
            {
                if (set) { try { FTileX.SetValue(self, ox); FTileY.SetValue(self, oy); FOverUi.SetValue(self, ou); } catch { } }
                Interlocked.Increment(ref probe._hoverCalls);
                if (x >= 0 && y >= 0) Interlocked.Increment(ref probe._tileAccepted);
            }
        }

        private static void Paint(PaintOrig orig, SpriteRenderer r, int file, int image, int colour, bool alt, int chop, int transparency)
        {
            orig(r, file, image, colour, alt, chop, transparency);
            var probe = _live;
            if (probe == null || !probe._observing || ReferenceEquals(r, null)) return;
            try
            {
                int c = probe.CursorOf(r);
                if (c != 0)
                {
                    probe._cursorPaints++;
                    probe._cursorReq[c] = true;
                    probe._cursorFile[c] = file;
                    probe._cursorImage[c] = image;
                    return;
                }
                if (!probe._hovering) return;
                probe._paintsTotal++;
                if (probe._known.Contains(r)) { probe._paintsKnown++; return; }
                if (!probe._painted.TryGetValue(r, out var t))
                {
                    if (probe._painted.Count >= MaxPainted) return;
                    var parent = r.transform.parent;
                    probe._painted[r] = t = new PaintTrack
                    {
                        Index = probe._painted.Count + 1, Renderer = r,
                        Name = r.gameObject.name + (parent != null ? "<" + parent.name : ""),
                    };
                }
                t.Calls++;
                t.File = file;
                t.Image = image;
            }
            catch { }
        }

        private static void Place(PlaceOrig orig, int item, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState)
        {
            orig(item, x, y, size, player, inGame, constructingOnly, mouseState);
            var probe = _live;
            if (probe == null || !probe._hovering) return;
            if (constructingOnly) Interlocked.Increment(ref probe._placeHover);
            else Interlocked.Increment(ref probe._placeClick);
            probe._placeLast = $"item {item} at {x},{y} size {size} player {player} inGame {inGame} constructingOnly {constructingOnly} mouse {mouseState}";
        }

        private static void ProcessMap(MapOrig orig, global::GameMap self, short[] map, int count, global::EngineInterface.PlayState state, byte[] radar)
        {
            var probe = _live;
            if (probe != null && probe._hovering && map != null)
            {
                try
                {
                    probe._buffers++;
                    int n = Math.Min(count, map.Length / 21);
                    for (int j = 0; j < n; j++)
                    {
                        int type = map[j * 21];
                        probe._records[type >= 0 && type < OtherRecord ? type : OtherRecord]++;
                        if (type == 8 || type == 9)
                        {
                            probe._pixieRecords++;
                            probe._pixieRecFile = map[j * 21 + 3];
                            probe._pixieRecImage = map[j * 21 + 4];
                            probe._pixieRecId = map[j * 21 + 10];
                        }
                        if (type != 5) continue;
                        probe._cursorRecords++;
                        probe._cursorRecFile = map[j * 21 + 3];
                        probe._cursorRecImage = map[j * 21 + 4];
                    }
                }
                catch { }
            }
            orig(self, map, count, state, radar);
        }

        private static void AddUpdateFly(FlyOrig orig, global::GameMap self, int id, int x, int y, int tileX, int tileY, float height, int file,
            int image, int colour, int transparency, int layerDelay, int type, int infoType, int infoData)
        {
            orig(self, id, x, y, tileX, tileY, height, file, image, colour, transparency, layerDelay, type, infoType, infoData);
            var probe = _live;
            if (probe == null || !probe._observing) return;
            try
            {
                if (!probe._flies.TryGetValue(id, out var t))
                    probe._flies[id] = t = new FlyTrack { Id = id, New = !probe._fliesBefore.Contains(id) };
                t.Calls++;
                t.File = file; t.Image = image; t.Type = type; t.InfoType = infoType; t.InfoData = infoData;
                var flies = probe.Flies();
                if (flies != null && flies.TryGetValue(id, out var fly) && fly != null) t.Renderer = fly.sprRenderer;
            }
            catch { }
        }

        private void OnUnitCreate(UnitCreateEventArgs args)
        {
            if (args != null && args.Phase == EventHookPhase.Post && args.ReturnValue > 0 && _hovering) Interlocked.Increment(ref _created);
        }

        // ------------------------------------------------------------------ sampling (LateUpdate, after every Update)

        private void Sample()
        {
            if (!_observing || _step != Step.Hover) return;
            try
            {
                for (int c = 1; c <= 2; c++)
                {
                    if (!_cursorReq[c] || !CursorActive(c)) continue;
                    Add("cursor" + c, -1, -1, _cursorFile[c], _cursorImage[c], c == 1 ? _c1 : _c2);
                }
                foreach (var f in _flies.Values)
                    if (f.Renderer != null && f.Renderer.gameObject.activeInHierarchy && FlyAlive(f.Id))
                        Add("fly", f.Id, f.Type, f.File, f.Image, f.Renderer);
                // A display entry the engine adds as a unit (case 2, addUpdateChimp) during a hover that created no unit.
                var chimps = Chimps();
                var sampled = new HashSet<SpriteRenderer>();
                if (chimps != null)
                    foreach (var pair in chimps)
                    {
                        if (_chimpsBefore.Contains(pair.Key) || pair.Value == null || pair.Value.sprRenderer == null) continue;
                        _ghostChimps.Add(pair.Key);
                        foreach (var r in ChimpRenderers(pair.Value)) sampled.Add(r);
                        if (pair.Value.sprRenderer.gameObject.activeInHierarchy)
                            Add("chimp", pair.Key, pair.Value.gameObjectType, pair.Value.file1, pair.Value.image1, pair.Value.sprRenderer);
                    }
                // A pixie (records 8/9, GameMap.addUpdatePixie) that appeared during the hover: what it shows against its
                // own request (Pixie.type = file, Pixie.state = image).
                var pixies = Pixies();
                if (pixies != null)
                    foreach (var pair in pixies)
                    {
                        if (_pixiesBefore.Contains(pair.Key) || pair.Value == null || pair.Value.sprRenderer == null) continue;
                        sampled.Add(pair.Value.sprRenderer);
                        if (pair.Value.sprRenderer.gameObject.activeInHierarchy)
                            Add("pixie", pair.Key, -1, pair.Value.type, pair.Value.state, pair.Value.sprRenderer);
                    }
                // A renderer of no entry alive before the hover, painted during it (the Expansion's EDITOR-01 trace saw
                // the preview on such an unbound pooled simpleSprite): what it shows against its last request.
                foreach (var t in _painted.Values)
                    if (t.Renderer != null && !sampled.Contains(t.Renderer) && CursorOf(t.Renderer) == 0 && !FlyRenderer(t.Renderer) &&
                        t.Renderer.gameObject.activeInHierarchy)
                        Add("paint", t.Index, -1, t.File, t.Image, t.Renderer);
            }
            catch { }
        }

        private void Add(string source, int id, int type, int file, int image, SpriteRenderer r)
        {
            if (_samples.Count >= MaxSamples || r == null) return;
            Sprite stock = null;
            try { stock = global::SpriteMapping.getBodyImage(file, image, false); } catch { }
            Sprite shown = r.sprite;
            _samples.Add(new GhostSample
            {
                Source = source, ObjectId = id, ObjectType = type, File = file, Image = image,
                ShownIsStock = shown == stock,
                Shown = shown != null ? shown.name : "(none)",
                Stock = stock != null ? stock.name : "(none)",
            });
        }

        // ------------------------------------------------------------------ helpers

        /// <summary>The armed tool is still this kind's: the editor action and sub-action, and the owner's own armed state.</summary>
        private bool StillArmed(Item it)
        {
            try
            {
                var controls = global::MainControls.instance;
                if (controls == null || controls.CurrentAction != 7 || controls.CurrentSubAction != _p.Mapper) return false;
                if (it.Plan.Group == "units") return _b.IsArmed(it.Plan.Variant);
                if (it.Plan.Group == "preview") return _b.PreviewArmed(it.Plan.Owner);
                return true;
            }
            catch { return false; }
        }

        private Dictionary<int, global::Fly> Flies()
        {
            var map = global::GameMap.instance;
            return map == null ? null : FFlies.GetValue(map) as Dictionary<int, global::Fly>;
        }

        private bool FlyAlive(int id) => Flies()?.ContainsKey(id) == true;

        private bool FlyRenderer(SpriteRenderer r)
        {
            var flies = Flies();
            return flies != null && flies.Values.Any(f => f != null && (f.sprRenderer == r || f.sprRenderer2 == r));
        }

        private static SpriteRenderer[] ChimpRenderers(global::Chimp c) => new[]
            { c.sprRenderer, c.sprRenderer2, c.sprRenderer3, c.sprRenderer4, c.sprRenderer5, c.sprRenderer6, c.sprRenderer7 };

        /// <summary>Every renderer of the fly, unit and pixie entries alive now: their paints are not the preview.</summary>
        private HashSet<SpriteRenderer> KnownRenderers()
        {
            var set = new HashSet<SpriteRenderer>();
            foreach (var f in Flies()?.Values ?? Enumerable.Empty<global::Fly>())
                if (f != null) { set.Add(f.sprRenderer); set.Add(f.sprRenderer2); }
            foreach (var c in Chimps()?.Values ?? Enumerable.Empty<global::Chimp>())
                if (c != null) foreach (var r in ChimpRenderers(c)) set.Add(r);
            foreach (var x in Pixies()?.Values ?? Enumerable.Empty<global::Pixie>())
                if (x != null) set.Add(x.sprRenderer);
            set.Remove(null);
            return set;
        }

        private Dictionary<int, global::Pixie> Pixies()
        {
            var map = global::GameMap.instance;
            return map == null || FPixies == null ? null : FPixies.GetValue(map) as Dictionary<int, global::Pixie>;
        }

        private Dictionary<int, global::Chimp> Chimps()
        {
            var map = global::GameMap.instance;
            return map == null ? null : FChimps.GetValue(map) as Dictionary<int, global::Chimp>;
        }

        private void Cache()
        {
            int frame = Time.frameCount;
            if (frame == _cacheFrame) return;
            _cacheFrame = frame;
            _c1 = _c2 = null;
            var map = global::GameMap.instance;
            if (map == null) return;
            if (FCursor1.GetValue(map) is GameObject a && a != null) _c1 = a.GetComponent<SpriteRenderer>();
            if (FCursor2.GetValue(map) is GameObject b && b != null) _c2 = b.GetComponent<SpriteRenderer>();
        }

        private int CursorOf(SpriteRenderer r)
        {
            Cache();
            if (_c1 != null && _c1 == r) return 1;
            if (_c2 != null && _c2 == r) return 2;
            return 0;
        }

        private bool CursorActive(int c)
        {
            Cache();
            var r = c == 1 ? _c1 : _c2;
            return r != null && r.gameObject.activeSelf;
        }

        public void Dispose()
        {
            _hovering = false;
            _observing = false;
            SelfTestDriver.LateTick = null;
            try { _createSub?.Dispose(); } catch { }
            _createSub = null;
            try { _mapHook?.Dispose(); } catch { }
            try { _placeHook?.Dispose(); } catch { }
            try { _flyHook?.Dispose(); } catch { }
            try { _paintHook?.Dispose(); } catch { }
            try { _preHook?.Dispose(); } catch { }
            _mapHook = _placeHook = _flyHook = _paintHook = null;
            _preHook = null;
            if (ReferenceEquals(_live, this)) _live = null;
        }
    }
}
