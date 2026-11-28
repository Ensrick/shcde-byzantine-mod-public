// runtime/selftest/src/EditorPlacement.cs
//
// PURPOSE: The editor placement route S1 and S2 share (moved out of ScenarioS1.cs unchanged, 2026-10-13, so S2
//          places its units through exactly the route S1 verifies):
//   - the "Place Byzantine Troops" tab's own Click handler (EditorPanel.OnByzantineClick) and each unit tile's own
//     Click handler (EditorPanel.OnTile): Units variants through Ready (UnitSprites.Covers) and Place, Hoplite and
//     Border Rider through ExternalAction.Ready and TryArm;
//   - only when the tab cannot be opened: the tile body with the SAME precondition (a false precondition is the
//     author's tile refusing; the caller reports it);
//   - stock units through the native editor tool (EditorDirector.placeBuildingInteraction);
//   - then the exact call the editor's mouse release makes (EditorDirector.preDLLCallActions, mouse state 3,
//     action 7): EngineInterface.PlaceMapperItem(MainControls.CurrentSubAction, x, y, 0, ActivePlayerID,
//     !IsMapEditorMode, false, 3) on the main thread under EngineInterface.threadLock;
//   - the units the call creates (SE OnUnitCreate Post during the call).
//
// IMPORTANT FOR AI AGENTS: behaviour changes here change S1's verdicts too; keep both scenarios on one route.
//
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Reflection;
using System.Threading;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;

namespace ByzantineSelfTest
{
    internal sealed class PlanItem
    {
        public int Index;
        public string Label;
        public string Group;          // "stock", "units", "preview"
        public string ExpectedKey;    // exact Byzantine key, null for stock
        public int ExpectedChimp = -1;
        public int StockMapper = -1;
        public VariantInfo Variant;
        public InstalledBindings.PreviewOwner Owner;
        public int Player;
        public int X, Y;
    }

    internal sealed class CreatedUnit
    {
        public int UnitId;
        public int Chimp;
        public int OwnerArg;
        public int Global = -1;   // r_GlobalId read when the placement window closes; a slot holding another global later is a different unit
        public int TileX, TileY;
        public double AtMs;
        public bool Rendered;
    }

    internal sealed class Placement
    {
        public PlanItem Item;
        public string StartUtc;
        public string Route = "";
        public bool ButtonRoute;      // armed through the author's tab + tile click handlers
        public bool Fallback;         // armed through the tile body because the tab could not be opened
        public string Refused;        // the author's tile would refuse (precondition false)
        public bool Armed;
        public string ArmDetail = "";
        public int Mapper = -1, Player = -1;
        public double ArmMs, LockWaitMs, CallMs;
        public string Error;
        public readonly List<CreatedUnit> Units = new List<CreatedUnit>();
        public int FrameIndex0, GapIndex0;
        public long LogSeq0;
        public float OpenedAt;
        public int OpenedFrame;
        public int TicksAtOpen;
        public ArtStats UnitsArt0, PreviewArt0, OwnArt0, OwnArt1;
        // window results (S1)
        public int Over50, Over100, OverLimit;
        public double MaxFrameMs;
        public int SimGaps;
        public double MaxSimGapMs;
        public int LogLines, ArtNotices;
        public long PagesDelta = -1, SpritesDelta = -1, DecodesDelta = -1, ReadsDelta = -1, RgbaDelta = -1, ArtFailuresDelta = -1;
        public int RenderedUnits;
        public bool PlacedLogSeen;
        public string PlacedLog;
        public float ClosedAfter;
        public double Worst => Math.Max(CallMs, MaxFrameMs);
        public bool ArtExercised => PagesDelta > 0 || SpritesDelta > 0 || RenderedUnits > 0;
    }

    /// <summary>The tab, tile and native placement route of the editor (see the file header).</summary>
    internal sealed class EditorPlacer : IDisposable
    {
        private readonly SelfTestRun _run;
        private readonly Evidence Ev;
        private readonly InstalledBindings _b;
        private readonly string _checkTab;
        private readonly object _sync = new object();
        private Placement _placing;
        private IDisposable _createSub;

        internal bool TabTried, TabActive;
        internal string TabDetail = "not attempted";

        internal EditorPlacer(SelfTestRun run, InstalledBindings b, string checkTab)
        {
            _run = run;
            Ev = run.Ev;
            _b = b;
            _checkTab = checkTab;
            _createSub = UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(OnUnitCreate);
        }

        public void Dispose()
        {
            try { _createSub?.Dispose(); } catch { }
            _createSub = null;
        }

        private void OnUnitCreate(UnitCreateEventArgs args)
        {
            try
            {
                if (args == null || args.Phase != EventHookPhase.Post || args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) return;
                lock (_sync)
                {
                    if (_placing == null) return;
                    _placing.Units.Add(new CreatedUnit
                    {
                        UnitId = (int)args.ReturnValue,
                        Chimp = (int)args.UnitType,
                        OwnerArg = args.PlayerOwnerId,
                        TileX = args.WorldTileX,
                        TileY = args.WorldTileY,
                        AtMs = LogCapture.Clock.Elapsed.TotalMilliseconds,
                    });
                }
            }
            catch { }
        }

        /// <summary>Clicks the "Place Byzantine Troops" tab through its own handler; false when that route is not bound.</summary>
        internal bool OpenTab()
        {
            TabTried = true;
            if (!_b.ButtonRouteBound)
            {
                TabDetail = "the tab/tile Click handlers are not bound: " + string.Join("; ", _b.Missing.Where(m => m.IndexOf("EditorPanel", StringComparison.Ordinal) >= 0 || m.IndexOf("panel", StringComparison.Ordinal) >= 0));
                Ev.Skip(_checkTab, TabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
                return false;
            }
            try
            {
                _b.ClickByzantineTab();
                Ev.Note("Clicked the Byzantine editor tab through EditorPanel.OnByzantineClick; " + TabState());
                return true;
            }
            catch (Exception ex)
            {
                TabDetail = "EditorPanel.OnByzantineClick threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message + "; " + TabState();
                Ev.Skip(_checkTab, TabDetail + "; the Byzantine placements use the tile body with the same preconditions (route SKIP)");
                return false;
            }
        }

        /// <summary>MainViewModel.MEMode (1: the editor's troop mode, where the Byzantine tab acts), or -1 when unreadable.</summary>
        internal int EditorMode()
        {
            try { return global::CrusaderDE.MainViewModel.Instance.MEMode; }
            catch { return -1; }
        }

        /// <summary>Editor page before a tab click (the tab-click baseline compares clicks from the same page).</summary>
        internal string PageState()
        {
            try
            {
                var vm = global::CrusaderDE.MainViewModel.Instance;
                return $"MEMode {vm.MEMode}, SubMode {vm.SubMode}, buildScreenID {vm.buildScreenID}, Byzantine menu active {_b.MenuActive()}";
            }
            catch (Exception ex) { return "editor state unreadable: " + ex.Message; }
        }

        /// <summary>
        /// The map editor's stock troop tabs (HUD_Main BottomTabs1, the bar the Units plugin inserts its tab into): the first
        /// stock tab (the setup page both measured clicks start from) and the Bedouin tab (the stock tab whose native page,
        /// build screen 20, the Byzantine tab also uses). Null with a reason when either is missing.
        /// </summary>
        internal (Noesis.RadioButton Setup, Noesis.RadioButton Bedouin, string Problem, string Bar) StockTabs()
        {
            try
            {
                var hud = global::CrusaderDE.MainViewModel.Instance?.HUDmain;
                if (hud == null) return (null, null, "HUD_Main unavailable", "-");
                var bedouin = hud.FindName("RadioButtonMEBedouin") as Noesis.RadioButton;
                var bar = hud.FindName("BottomTabs1") as Noesis.StackPanel;
                if (bedouin == null || bar == null) return (null, null, "HUD_Main RadioButtonMEBedouin or BottomTabs1 missing", "-");
                Noesis.RadioButton setup = null;
                var names = new List<string>();
                for (int i = 0; i < bar.Children.Count; i++)
                {
                    if (!(bar.Children[i] is Noesis.RadioButton rb)) continue;
                    bool visible = rb.Visibility == Noesis.Visibility.Visible;
                    names.Add(TabName(rb) + (visible ? "" : " (hidden)") + (rb.IsChecked == true ? " (checked)" : ""));
                    if (setup == null && visible && rb.IsEnabled && !ReferenceEquals(rb, bedouin) && !string.Equals(rb.Tag as string, ByzantineTabTag, StringComparison.Ordinal)) setup = rb;
                }
                string list = "[" + string.Join(", ", names) + "]";
                if (bedouin.Visibility != Noesis.Visibility.Visible || !bedouin.IsEnabled) return (setup, null, "the Bedouin troop tab is hidden or disabled", list);
                return setup == null ? (null, bedouin, "no other visible stock tab in BottomTabs1", list) : (setup, bedouin, null, list);
            }
            catch (Exception ex) { return (null, null, "stock tabs unreadable: " + Inner(ex).Message, "-"); }
        }

        /// <summary>The Tag (and tooltip) the Units plugin gives its tab in the troop tab bar (EditorPanel.Attach).</summary>
        internal const string ByzantineTabTag = "Place Byzantine Troops";

        internal static string TabName(Noesis.RadioButton rb)
        {
            if (rb == null) return "-";
            string name = rb.Name;
            return string.IsNullOrEmpty(name) ? (rb.Tag as string ?? "stock tab") : name;
        }

        /// <summary>
        /// A pointer click on a stock tab, as Noesis' ButtonBase does it: the toggle (IsChecked, its Checked handlers), the Click
        /// event (the game's own handler connected by HUD_Main.ConnectEvent and the Units plugin's stock-tab handler), then the
        /// bound Command if any. Null when done, else why not.
        /// </summary>
        internal static string ClickStockTab(Noesis.RadioButton rb)
        {
            try
            {
                rb.IsChecked = true;
                rb.RaiseEvent(new Noesis.RoutedEventArgs(Noesis.ButtonBase.ClickEvent, rb));
                var cmd = rb.Command;
                if (cmd != null && cmd.CanExecute(rb.CommandParameter)) cmd.Execute(rb.CommandParameter);
                return null;
            }
            catch (Exception ex) { return "click threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message; }
        }

        internal string TabState()
        {
            try
            {
                var vm = global::CrusaderDE.MainViewModel.Instance;
                return $"IsMapEditorMode {vm.IsMapEditorMode}, Show_HUD_Main {vm.Show_HUD_Main}, MEMode {vm.MEMode}, SubMode {vm.SubMode} (51 wanted), buildScreenID {vm.buildScreenID} (20 wanted), menu available {_b.MenuAvailable()}, active {_b.MenuActive()}, tiles {_b.TileCount()}";
            }
            catch (Exception ex) { return "editor state unreadable: " + ex.Message; }
        }

        /// <summary>
        /// Sets the editor player, arms <paramref name="it"/> through its route and makes the editor's mouse-release
        /// placement call under the simulation lock. Fills the route, timing, error and created-unit fields of
        /// <paramref name="p"/>.
        /// </summary>
        internal void ArmAndPlace(PlanItem it, Placement p)
        {
            if (!ArmOnly(it, p)) return;
            bool inGame = !global::CrusaderDE.MainViewModel.Instance.IsMapEditorMode;
            object gate = _run.EngineLock ?? new object();
            bool taken = false;
            var sw = Stopwatch.StartNew();
            try
            {
                Monitor.Enter(gate, ref taken);
                p.LockWaitMs = sw.Elapsed.TotalMilliseconds;
                lock (_sync) _placing = p;
                sw.Restart();
                global::EngineInterface.PlaceMapperItem(p.Mapper, it.X, it.Y, 0, p.Player, inGame, false, 3);
                p.CallMs = sw.Elapsed.TotalMilliseconds;
            }
            catch (Exception ex)
            {
                p.CallMs = sw.Elapsed.TotalMilliseconds;
                p.Error = "PlaceMapperItem threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message;
            }
            finally
            {
                lock (_sync) _placing = null;
                if (taken) Monitor.Exit(gate);
            }
        }

        /// <summary>
        /// Sets the editor player and arms <paramref name="it"/> through its route, without placing (ArmAndPlace's first
        /// half; S1's ghost probe hovers the armed tool). True when armed; otherwise <paramref name="p"/>.Error says why.
        /// </summary>
        internal bool ArmOnly(PlanItem it, Placement p)
        {
            var ed = global::EditorDirector.instance;
            var controls = global::MainControls.instance;
            var vm = global::CrusaderDE.MainViewModel.Instance;
            if (ed == null || controls == null || vm == null) { p.Error = "EditorDirector, MainControls or MainViewModel missing"; return false; }
            if (global::Director.instance != null && global::Director.instance.Paused) { p.Error = "the editor simulation is paused (placeBuildingInteraction returns at once)"; return false; }

            try
            {
                if (ed.ActivePlayerID != it.Player) ed.SetEditorPlayerID(it.Player);
            }
            catch (Exception ex) { p.ArmDetail += "SetEditorPlayerID threw " + Inner(ex).Message + "; "; }

            var sw = Stopwatch.StartNew();
            try { Arm(it, p, ed); }
            catch (Exception ex) { p.Error = "arm threw " + Inner(ex).GetType().Name + ": " + Inner(ex).Message; }
            p.ArmMs = sw.Elapsed.TotalMilliseconds;
            p.Mapper = controls.CurrentSubAction;
            p.Player = ed.ActivePlayerID;
            p.ArmDetail += $"MainControls action {controls.CurrentAction} sub {controls.CurrentSubAction}; editor player {p.Player}";
            if (p.Refused != null && p.Error == null) p.Error = p.Refused;
            if (p.Error != null || !p.Armed) { if (p.Error == null) p.Error = "did not arm (" + p.ArmDetail + ")"; return false; }
            return true;
        }

        private void Arm(PlanItem it, Placement p, global::EditorDirector ed)
        {
            var controls = global::MainControls.instance;
            switch (it.Group)
            {
                case "stock":
                    p.Route = "native editor tool: EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)it.StockMapper + ")";
                    ed.placeBuildingInteraction((global::Enums.eMappers)it.StockMapper);
                    p.Armed = controls.CurrentAction == 7 && controls.CurrentSubAction == it.StockMapper;
                    return;

                case "units":
                {
                    var v = it.Variant;
                    bool covers = _b.Covers(v);
                    p.ArmDetail += "UnitSprites.Covers " + covers + "; ";
                    object tile = TabActive ? _b.TileFor(v) : null;
                    if (TabActive && tile != null && _b.MenuActive())
                    {
                        p.Route = "editor button: tab active, EditorPanel.OnTile(" + v.ExactKey + " tile) -> Ready (UnitSprites.Covers) -> Place";
                        _b.ClickTile(tile);
                        p.Armed = _b.IsArmed(v) && controls.CurrentAction == 7 && controls.CurrentSubAction == v.Mapper;
                        p.ButtonRoute = p.Armed;
                        if (!p.Armed && !covers) p.Refused = "the author's tile refuses: art not covered (UnitSprites.Covers false)";
                        return;
                    }
                    if (TabActive) p.ArmDetail += (tile == null ? "no editor tile for this variant; " : "menu inactive at the click; ");
                    if (!covers) { p.Refused = "the author's tile would refuse: art not covered (UnitSprites.Covers false)"; p.Route = "tile body not run (precondition false)"; return; }
                    p.Fallback = true;
                    p.Route = "fallback (tab not active): tile body UnitPlacement.Arm(" + v.ExactKey + ", EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)v.Mapper + ")) after its precondition Covers";
                    int mapper = v.Mapper;
                    Action native = () => global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)mapper);
                    _b.PlacementArm.Invoke(_b.Placement, new object[] { v.Variant, native });
                    p.Armed = _b.IsArmed(v) && controls.CurrentAction == 7 && controls.CurrentSubAction == v.Mapper;
                    return;
                }

                case "preview":
                {
                    var o = it.Owner;
                    bool? ready = _b.ExternalIsReady(it.ExpectedKey, out string readyError);
                    p.ArmDetail += "ExternalAction.Ready " + (ready.HasValue ? ready.Value.ToString() : "unknown (" + readyError + ")") + "; ";
                    object tile = TabActive ? _b.TileForExternal(it.ExpectedKey) : null;
                    if (TabActive && tile != null && _b.MenuActive())
                    {
                        p.Route = "editor button: tab active, EditorPanel.OnTile(" + it.ExpectedKey + " tile) -> ExternalAction.Ready -> TryArm";
                        _b.ClickTile(tile);
                        p.Armed = _b.PreviewArmed(o) && controls.CurrentAction == 7;
                        p.ButtonRoute = p.Armed;
                        if (!p.Armed && ready == false) p.Refused = "the author's tile refuses: " + it.ExpectedKey + " ExternalAction.Ready() is false";
                        return;
                    }
                    if (TabActive) p.ArmDetail += (tile == null ? "no editor tile for this action; " : "menu inactive at the click; ");
                    if (ready == false) { p.Refused = "the author's tile would refuse: " + it.ExpectedKey + " ExternalAction.Ready() is false"; p.Route = "tile body not run (precondition false)"; return; }
                    p.Fallback = true;
                    Func<bool> tryArm = _b.ExternalArm(it.ExpectedKey);
                    bool armed = false;
                    if (tryArm != null)
                    {
                        p.Route = "fallback (tab not active): ExternalAction.TryArm(" + it.ExpectedKey + ")";
                        armed = tryArm();
                        p.ArmDetail += "TryArm returned " + armed + "; ";
                    }
                    if (!armed && o.Mapper >= 0)
                    {
                        int mapper = o.Mapper;
                        p.Route += (p.Route.Length > 0 ? " -> " : "fallback (tab not active): ") + "owner " + o.Owner.GetType().Name + ".Arm(EditorDirector.placeBuildingInteraction(" + (global::Enums.eMappers)mapper + "))";
                        Action native = () => global::EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)mapper);
                        o.Arm.Invoke(o.Owner, new object[] { native });
                    }
                    p.Armed = _b.PreviewArmed(o) && controls.CurrentAction == 7;
                    return;
                }
            }
        }

        internal static Exception Inner(Exception ex) => ex is TargetInvocationException t && t.InnerException != null ? t.InnerException : ex;
    }
}
