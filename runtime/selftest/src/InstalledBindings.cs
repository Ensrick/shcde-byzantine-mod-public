// runtime/selftest/src/InstalledBindings.cs
//
// PURPOSE: Every member of an installed Byzantine plugin the harness reaches, bound by reflection at run
//          time (no compile-time reference: the installed DLLs are IL-patched builds, so repo source is not
//          the installed code). Each lookup is recorded as verified or missing; a check that needs a
//          missing member is SKIP with the member named, never PASS.
//
// TARGETS (each one read in the ilspycmd 9.1 decompiles of the INSTALLED bytes on 2026-10-12:
//          ByzantineUnits 0.1.71 sha256 178aedb3..., ByzantinePreview 0.1.12 4f4908f8...,
//          ByzantineRosterBalance 0.1.4 754c3a81...; tools/selftest/README.md lists them with lines):
//   ByzantineUnits.UnitsPlugin.placement            private static UnitPlacement (also read by RosterBalance)
//   ByzantineUnits.UnitsPlugin.panel                private static EditorPanel
//   ByzantineUnits.UnitPlacement.Arm(UnitVariant, Action)   internal; the editor tile's arm route
//   ByzantineUnits.UnitPlacement.ArmedVariant       internal property (needs MainControls action 7 + mapper)
//   ByzantineUnits.UnitPlacement.IsReady            internal property
//   ByzantineUnits.UnitPlacement.TryReadTag(int, out int, out UnitVariant, out int, out int)  internal
//   ByzantineUnits.EditorPanel.Place(UnitVariant)   private; the editor tile handler (needs the menu active)
//   ByzantineUnits.EditorPanel.OnByzantineClick(object, RoutedEventArgs)  private; the "Place Byzantine Troops"
//                                                   tab's Click handler (needs IsMapEditorMode and MEMode 1)
//   ByzantineUnits.EditorPanel.OnTile(Tile)         private; the Click handler of each of the ten unit tiles
//   ByzantineUnits.EditorPanel.tiles / Tile.{Key,Label,Variant}  private; the tiles the tab built (Attach)
//   ByzantineUnits.ByzantineEditorMenuApi.IsAvailable; ExternalAction.Ready (the tile's precondition)
//   ByzantineStartupArt.DeferredArt.GetStatistics() public static, in ByzantineUnits AND ByzantinePreview
//                                                   (each assembly has its own copy): uncapped art counters
//   ByzantineUnits.UnitCatalog.Variants             public static UnitVariant[]
//   ByzantineUnits.UnitVariant.{Index,Key,Loadout,DisplayName,Chimp,Mapper}  public properties
//   ByzantineUnits.UnitSprites.Covers(UnitVariant)  internal static (art loaded for the variant)
//   ByzantineUnits.ByzantineEditorMenuApi.{IsActive,GetExternal,external}; ExternalAction.TryArm
//   ByzantinePreview.PreviewPlugin.{hoplites,borderRiders}  private static (also read by RosterBalance)
//   ByzantinePreview.HoplitePlacement / BorderRiderPlacement: Arm(Action), IsArmed, ReadIdentity(int, out int, out bool), const Mapper
//   ByzantineStats.StatProfile (ByzantineRosterBalance): static Profiles; fields Key, Carrier, NativeHp, Hp, NativeSpeed, Speed
//   ByzantineRosterBalance config (public BepInEx API): [General] Enabled, [Profile] Health
//   S2 speed writers (read only, ResolveWriters; decompiles of the installed bytes 2026-10-13: RosterBalance 0.1.4
//   754c3a81..., HopliteBalance 0.3.0 52242c82...):
//     ByzantineStats.RosterBalancePlugin.runtimes   private static List<IDisposable> (the ExactUnitStatsRuntime instances)
//     ByzantineStats.ExactUnitStatsRuntime.{speed (private readonly bool), saveKey (private readonly string),
//       MovementAdjustments (internal long property), records (private Dictionary<uint, Record>)}
//     ByzantineStats.ExactUnitStatsRuntime/Record.{SpeedActive (bool), AppliedSpeed (ushort), LastMarker (uint)}
//     ByzantineStats.HopliteBalancePlugin.movement  private static HopliteMovementRuntime (null when [Profile] Movement is off)
//     ByzantineStats.HopliteMovementRuntime.SpeedApplications  internal long property
//     configs (public BepInEx API): ByzantineRosterBalance [Profile] Movement, ByzantineHopliteBalance [Profile] Movement
//
// PLUGIN TYPES (review 2026-10-13): a plugin's type is the class carrying [BepInPlugin(guid)] in the loaded assembly whose
// Location is Chainloader.PluginInfos[guid].Location (public BepInEx API; PluginInfo.TypeName is internal in BepInEx
// 5.4.23.5), NEVER found through `info.Instance == null`:
// PluginInfo.Instance is a BaseUnityPlugin, so `==` is UnityEngine.Object's operator, which reads a destroyed
// MonoBehaviour as null. Every plugin instance read as null that way (run-20261013-011246 bzstat.log: 25 of 25
// plugins instance=0), so S1/S2 would have bound no Byzantine member and measured stock units only. The teardown is
// not special to batch mode: the author's windowed 19:06 session shows the same after 'Chainloader startup complete'
// (LogOutput_1906.log:1080-1083, as R0 :1085-1088), and the writers S2 measures keep running through SE OnTick
// (review 2026-10-13). Whether Unity still considers the instance alive is reported as a NOTE (Notes).
//
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using BepInEx.Bootstrap;

namespace ByzantineSelfTest
{
    internal sealed class VariantInfo
    {
        public object Variant;     // ByzantineUnits.UnitVariant
        public int Index;
        public string Key;
        public string Loadout;
        public string DisplayName;
        public int Chimp;
        public int Mapper;
        public string ExactKey => Loadout == null ? Key : Key + ":" + Loadout;
    }

    /// <summary>One read of ByzantineStartupArt.DeferredArt.GetStatistics() (uncapped totals of one assembly).</summary>
    internal sealed class ArtStats
    {
        public bool Ok;
        public string Error;
        public long PagesRealized, SpritesRealized, DecodeAttempts, FileReads, ResidentRgbaBytes, Failures;

        public static readonly string[] Fields = { "PagesRealized", "SpritesRealized", "DecodeAttempts", "FileReads", "ResidentRgbaBytes", "Failures" };
    }

    internal sealed class ProfileInfo
    {
        public string Key;
        public int Carrier;
        public int NativeHp, Hp, NativeSpeed, Speed;
    }

    internal sealed class InstalledBindings
    {
        private const BindingFlags Static = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        private const BindingFlags Instance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        public readonly List<string> Verified = new List<string>();
        public readonly List<string> Missing = new List<string>();
        public readonly List<string> Notes = new List<string>();   // facts that are not members (Unity-alive state of the plugin objects)

        // ByzantineUnits
        public Assembly Units;
        public object Placement;
        public MethodInfo PlacementArm;
        public PropertyInfo ArmedVariant, PlacementIsReady;
        public MethodInfo TryReadTag;
        public MethodInfo VanguardShieldFor;
        public object Panel;
        public MethodInfo PanelPlace;
        public MethodInfo SpritesCovers;
        public PropertyInfo MenuIsActive;
        public MethodInfo MenuGetExternal;
        public FieldInfo MenuExternalTable;
        public FieldInfo ExternalTryArm;
        public FieldInfo ExternalReady;
        public PropertyInfo MenuIsAvailable;
        public MethodInfo PanelOnByzantineClick, PanelOnTile;
        public FieldInfo PanelTiles, TileKey, TileLabel, TileVariant;
        public MethodInfo UnitsArtStatistics;
        public readonly List<VariantInfo> Variants = new List<VariantInfo>();

        // ByzantinePreview
        public Assembly Preview;
        public readonly Dictionary<string, PreviewOwner> PreviewOwners = new Dictionary<string, PreviewOwner>(StringComparer.Ordinal);
        public MethodInfo PreviewArtStatistics;

        // ByzantineRosterBalance
        public Assembly Roster;
        public readonly Dictionary<string, ProfileInfo> Profiles = new Dictionary<string, ProfileInfo>(StringComparer.Ordinal);
        public bool? RosterEnabled, RosterHealth;   // null: the config entry was not readable

        // Speed writers (S2, ResolveWriters): counters and records read on the simulation thread, never written.
        public readonly List<object> RosterSpeedRuntimes = new List<object>();
        public readonly List<string> RosterSpeedRuntimeKeys = new List<string>();
        public PropertyInfo RosterMovementAdjustments;
        public FieldInfo RosterRecords, RosterRecordSpeedActive, RosterRecordAppliedSpeed, RosterRecordLastMarker;
        public bool? RosterMovement, HopliteMovement;   // [Profile] Movement of each plugin; null: not readable
        public object HopliteMovementRuntime;
        public PropertyInfo HopliteSpeedApplications;
        public bool WritersResolved;

        internal sealed class PreviewOwner
        {
            public string Key;          // byzantine:hoplite / byzantine:border_rider
            public string Label;
            public object Owner;        // HoplitePlacement / BorderRiderPlacement instance
            public MethodInfo Arm;      // internal void Arm(Action)
            public PropertyInfo IsArmed;
            public MethodInfo ReadIdentity;
            public int Mapper = -1;     // private const int Mapper
            public string PlacedLogText;  // the owner's own placement log line prefix
        }

        public bool UnitsReady => Placement != null && PlacementArm != null && ArmedVariant != null && TryReadTag != null && Variants.Count > 0;

        /// <summary>The author's editor-button route can be driven: the tab's Click handler, the tile handler and the tiles.</summary>
        public bool ButtonRouteBound => Panel != null && PanelOnByzantineClick != null && PanelOnTile != null && PanelTiles != null && TileKey != null && TileVariant != null;

        public static InstalledBindings Resolve()
        {
            var b = new InstalledBindings();
            b.ResolveUnits();
            b.ResolvePreview();
            b.ResolveRoster();
            return b;
        }

        private void Ok(string what) => Verified.Add(what);
        private void Miss(string what, string why) => Missing.Add(what + " (" + why + ")");

        /// <summary>
        /// The plugin's class: the [BepInPlugin(guid)] class of the loaded assembly at PluginInfo.Location, or null when the
        /// GUID is not loaded. Never tests Instance with Unity's == (see the header).
        /// </summary>
        internal static Type PluginType(string guid) => PluginType(guid, null);

        private static Type PluginType(string guid, List<string> notes)
        {
            if (!Chainloader.PluginInfos.TryGetValue(guid, out var info) || info == null) return null;
            object instance = info.Instance;   // reference only: no UnityEngine.Object operator
            Type type = null;
            try
            {
                string location = string.IsNullOrEmpty(info.Location) ? null : System.IO.Path.GetFullPath(info.Location);
                if (location != null)
                    foreach (Assembly a in AppDomain.CurrentDomain.GetAssemblies())
                    {
                        string l;
                        try { l = a.IsDynamic || string.IsNullOrEmpty(a.Location) ? null : System.IO.Path.GetFullPath(a.Location); } catch { l = null; }
                        if (l == null || !string.Equals(l, location, StringComparison.OrdinalIgnoreCase)) continue;
                        Type[] types;
                        try { types = a.GetTypes(); } catch (ReflectionTypeLoadException ex) { types = ex.Types; }
                        foreach (Type t in types)
                        {
                            if (t == null) continue;
                            foreach (object attr in t.GetCustomAttributes(typeof(BepInEx.BepInPlugin), false))
                                if (attr is BepInEx.BepInPlugin bp && string.Equals(bp.GUID, guid, StringComparison.Ordinal)) { type = t; break; }
                            if (type != null) break;
                        }
                        if (type != null) break;
                    }
            }
            catch { type = null; }
            if (type == null && instance != null) type = instance.GetType();   // a managed reference exists even when Unity calls it destroyed
            if (notes != null)
            {
                bool alive = false;
                try { alive = info.Instance; } catch { }   // UnityEngine.Object's bool operator: false for a destroyed object
                notes.Add($"{guid}: plugin type {(type == null ? "NOT FOUND" : type.FullName)} ([BepInPlugin] class of {info.Location}); instance reference {(instance == null ? "null" : "set")}, Unity-alive {alive}");
            }
            return type;
        }

        /// <summary>The plugin's BepInEx config through the managed reference (fine for a Unity-destroyed object), or null with a MISSING line.</summary>
        private BepInEx.Configuration.ConfigFile PluginConfig(string guid)
        {
            if (!Chainloader.PluginInfos.TryGetValue(guid, out var info) || info == null) return null;
            var plugin = (object)info.Instance as BepInEx.BaseUnityPlugin;
            if (ReferenceEquals(plugin, null)) { Miss(guid + " config", "PluginInfo.Instance is a true null (no managed reference)"); return null; }
            return plugin.Config;
        }

        // ------------------------------------------------------------------ ByzantineUnits

        private void ResolveUnits()
        {
            Type plugin = PluginType("ByzantineUnits", Notes);
            if (plugin == null) { Miss("ByzantineUnits plugin", "not loaded"); return; }
            Units = plugin.Assembly;
            Ok($"ByzantineUnits plugin type {plugin.FullName} in {Units.GetName().Name}");

            FieldInfo placementField = plugin.GetField("placement", Static);
            if (placementField == null) Miss("ByzantineUnits.UnitsPlugin.placement", "field not found");
            else
            {
                Placement = placementField.GetValue(null);
                if (Placement == null) Miss("ByzantineUnits.UnitsPlugin.placement", "field is null: the editor identity route did not install");
                else Ok("ByzantineUnits.UnitsPlugin.placement (static field, live " + Placement.GetType().FullName + ")");
            }

            Type catalog = Units.GetType("ByzantineUnits.UnitCatalog", false);
            Type variantType = Units.GetType("ByzantineUnits.UnitVariant", false);
            if (catalog == null || variantType == null) Miss("ByzantineUnits.UnitCatalog / UnitVariant", "type not found");
            else
            {
                FieldInfo variants = catalog.GetField("Variants", Static);
                PropertyInfo index = variantType.GetProperty("Index", Instance), key = variantType.GetProperty("Key", Instance),
                    loadout = variantType.GetProperty("Loadout", Instance), display = variantType.GetProperty("DisplayName", Instance),
                    chimp = variantType.GetProperty("Chimp", Instance), mapper = variantType.GetProperty("Mapper", Instance);
                if (variants == null || index == null || key == null || loadout == null || display == null || chimp == null || mapper == null)
                    Miss("ByzantineUnits.UnitCatalog.Variants / UnitVariant.{Index,Key,Loadout,DisplayName,Chimp,Mapper}", "member not found");
                else if (variants.GetValue(null) is Array array)
                {
                    foreach (object v in array)
                    {
                        if (v == null) continue;
                        Variants.Add(new VariantInfo
                        {
                            Variant = v,
                            Index = (int)index.GetValue(v),
                            Key = (string)key.GetValue(v),
                            Loadout = (string)loadout.GetValue(v),
                            DisplayName = (string)display.GetValue(v),
                            Chimp = (int)chimp.GetValue(v),
                            Mapper = (int)mapper.GetValue(v),
                        });
                    }
                    Ok($"ByzantineUnits.UnitCatalog.Variants ({Variants.Count}: {string.Join(", ", Variants.Select(x => x.ExactKey))})");
                }
                else Miss("ByzantineUnits.UnitCatalog.Variants", "not an array");

                Type sprites = Units.GetType("ByzantineUnits.UnitSprites", false);
                SpritesCovers = sprites?.GetMethod("Covers", Static, null, new[] { variantType }, null);
                if (SpritesCovers == null) Miss("ByzantineUnits.UnitSprites.Covers(UnitVariant)", "method not found");
                else Ok("ByzantineUnits.UnitSprites.Covers(UnitVariant)");
            }

            Type placementType = Units.GetType("ByzantineUnits.UnitPlacement", false);
            if (placementType == null) Miss("ByzantineUnits.UnitPlacement", "type not found");
            else
            {
                PlacementArm = variantType == null ? null : placementType.GetMethod("Arm", Instance, null, new[] { variantType, typeof(Action) }, null);
                ArmedVariant = placementType.GetProperty("ArmedVariant", Instance);
                PlacementIsReady = placementType.GetProperty("IsReady", Instance);
                TryReadTag = placementType.GetMethod("TryReadTag", Instance);
                VanguardShieldFor = placementType.GetMethod("VanguardShieldFor", Instance, null, new[] { typeof(int) }, null);
                if (VanguardShieldFor != null && VanguardShieldFor.ReturnType != typeof(int)) VanguardShieldFor = null;
                Report("ByzantineUnits.UnitPlacement.Arm(UnitVariant, Action)", PlacementArm);
                Report("ByzantineUnits.UnitPlacement.ArmedVariant", ArmedVariant);
                Report("ByzantineUnits.UnitPlacement.IsReady", PlacementIsReady);
                Report("ByzantineUnits.UnitPlacement.VanguardShieldFor(int global) -> int (shield pattern + 9 x shape)", VanguardShieldFor);
                ParameterInfo[] p = TryReadTag?.GetParameters();
                if (TryReadTag == null || TryReadTag.ReturnType != typeof(bool) || p == null || p.Length != 5 || p[0].ParameterType != typeof(int)
                    || p[1].ParameterType != typeof(int).MakeByRefType() || !p[2].IsOut || p[3].ParameterType != typeof(int).MakeByRefType() || p[4].ParameterType != typeof(int).MakeByRefType())
                {
                    Miss("ByzantineUnits.UnitPlacement.TryReadTag(int, out int, out UnitVariant, out int, out int)", "signature differs");
                    TryReadTag = null;
                }
                else Ok("ByzantineUnits.UnitPlacement.TryReadTag(int, out int global, out UnitVariant, out int aiState, out int facing)");
            }

            FieldInfo panelField = plugin.GetField("panel", Static);
            Panel = panelField?.GetValue(null);
            Type panelType = Units.GetType("ByzantineUnits.EditorPanel", false);
            PanelPlace = variantType == null ? null : panelType?.GetMethod("Place", Instance, null, new[] { variantType }, null);
            if (panelField == null || PanelPlace == null) Miss("ByzantineUnits.UnitsPlugin.panel / EditorPanel.Place(UnitVariant)", "member not found");
            else Ok("ByzantineUnits.EditorPanel.Place(UnitVariant) (editor tile handler; panel instance " + (Panel == null ? "null" : "live") + ")");

            Type menu = Units.GetType("ByzantineUnits.ByzantineEditorMenuApi", false);
            MenuIsActive = menu?.GetProperty("IsActive", Static);
            MenuGetExternal = menu?.GetMethod("GetExternal", Static, null, new[] { typeof(string) }, null);
            MenuExternalTable = menu?.GetField("external", Static);
            ExternalTryArm = MenuGetExternal?.ReturnType.GetField("TryArm", Instance);
            Report("ByzantineUnits.ByzantineEditorMenuApi.IsActive", MenuIsActive);
            Report("ByzantineUnits.ByzantineEditorMenuApi.GetExternal(string)", MenuGetExternal);
            Report("ByzantineUnits.ByzantineEditorMenuApi.external (registered external editor actions)", MenuExternalTable);
            Report("ByzantineUnits.ByzantineEditorMenuApi.ExternalAction.TryArm", ExternalTryArm);
            MenuIsAvailable = menu?.GetProperty("IsAvailable", Static);
            ExternalReady = MenuGetExternal?.ReturnType.GetField("Ready", Instance);
            Report("ByzantineUnits.ByzantineEditorMenuApi.IsAvailable", MenuIsAvailable);
            Report("ByzantineUnits.ByzantineEditorMenuApi.ExternalAction.Ready", ExternalReady);

            // The author's button route: the tab's Click handler and the tiles' handler (EditorPanel, private).
            if (panelType != null)
            {
                PanelOnByzantineClick = panelType.GetMethod("OnByzantineClick", Instance);
                if (PanelOnByzantineClick != null && (PanelOnByzantineClick.GetParameters().Length != 2 || PanelOnByzantineClick.ReturnType != typeof(void))) PanelOnByzantineClick = null;
                Type tileType = panelType.GetNestedType("Tile", BindingFlags.Public | BindingFlags.NonPublic);
                PanelOnTile = tileType == null ? null : panelType.GetMethod("OnTile", Instance, null, new[] { tileType }, null);
                PanelTiles = panelType.GetField("tiles", Instance);
                TileKey = tileType?.GetField("Key", Instance);
                TileLabel = tileType?.GetField("Label", Instance);
                TileVariant = tileType?.GetField("Variant", Instance);
                if (TileVariant != null && variantType != null && TileVariant.FieldType != variantType) TileVariant = null;
            }
            Report("ByzantineUnits.EditorPanel.OnByzantineClick(object, RoutedEventArgs) (the Byzantine tab's Click handler)", PanelOnByzantineClick);
            Report("ByzantineUnits.EditorPanel.OnTile(Tile) (the unit tiles' Click handler)", PanelOnTile);
            Report("ByzantineUnits.EditorPanel.tiles", PanelTiles);
            Report("ByzantineUnits.EditorPanel.Tile.{Key,Variant}", TileKey != null && TileVariant != null ? (MemberInfo)TileKey : null);

            UnitsArtStatistics = ArtStatisticsMethod(Units);
            Report("ByzantineStartupArt.DeferredArt.GetStatistics() in ByzantineUnits", UnitsArtStatistics);
        }

        private static MethodInfo ArtStatisticsMethod(Assembly assembly)
        {
            Type t = assembly?.GetType("ByzantineStartupArt.DeferredArt", false);
            MethodInfo m = t?.GetMethod("GetStatistics", BindingFlags.Static | BindingFlags.Public, null, Type.EmptyTypes, null);
            if (m == null) return null;
            foreach (string f in ArtStats.Fields)
                if (m.ReturnType.GetField(f, Instance)?.FieldType != typeof(long)) return null;
            return m;
        }

        /// <summary>The uncapped art counters of one assembly (Units or Preview); Ok false with the error when unreadable.</summary>
        public static ArtStats ReadArt(MethodInfo statistics)
        {
            var a = new ArtStats();
            if (statistics == null) { a.Error = "DeferredArt.GetStatistics not bound"; return a; }
            try
            {
                object s = statistics.Invoke(null, null);
                if (s == null) { a.Error = "GetStatistics returned null"; return a; }
                Type t = s.GetType();
                long F(string n) => (long)t.GetField(n, Instance).GetValue(s);
                a.PagesRealized = F("PagesRealized");
                a.SpritesRealized = F("SpritesRealized");
                a.DecodeAttempts = F("DecodeAttempts");
                a.FileReads = F("FileReads");
                a.ResidentRgbaBytes = F("ResidentRgbaBytes");
                a.Failures = F("Failures");
                a.Ok = true;
            }
            catch (Exception ex) { a.Error = (ex is TargetInvocationException t2 && t2.InnerException != null ? t2.InnerException : ex).Message; }
            return a;
        }

        // ------------------------------------------------------------------ the author's editor-button route

        /// <summary>Invokes the Byzantine tab's own Click handler, as a click on "Place Byzantine Troops" does.</summary>
        public void ClickByzantineTab() => PanelOnByzantineClick.Invoke(Panel, new object[] { null, null });

        /// <summary>The live tile of a Units variant (same UnitVariant instance), or null.</summary>
        public object TileFor(VariantInfo v) => Tiles().FirstOrDefault(t => ReferenceEquals(TileVariant.GetValue(t), v.Variant));

        /// <summary>The live tile of an external action (no variant, same key), or null.</summary>
        public object TileForExternal(string key) =>
            Tiles().FirstOrDefault(t => TileVariant.GetValue(t) == null && string.Equals((string)TileKey.GetValue(t), key, StringComparison.Ordinal));

        public int TileCount() => Tiles().Count;

        private List<object> Tiles()
        {
            var list = new List<object>();
            if (!ButtonRouteBound) return list;
            if (PanelTiles.GetValue(Panel) is IEnumerable e) foreach (object t in e) if (t != null) list.Add(t);
            return list;
        }

        /// <summary>Invokes a tile's own Click handler (EditorPanel.OnTile), as a click on that tile does.</summary>
        public void ClickTile(object tile) => PanelOnTile.Invoke(Panel, new[] { tile });

        public bool MenuAvailable()
        {
            try { return MenuIsAvailable != null && (bool)MenuIsAvailable.GetValue(null, null); }
            catch { return false; }
        }

        /// <summary>The registered external action's Ready() (the tile's own precondition); null when not bound.</summary>
        public bool? ExternalIsReady(string key, out string error)
        {
            error = null;
            try
            {
                object action = MenuGetExternal?.Invoke(null, new object[] { key });
                if (action == null || ExternalReady == null) { error = "external action or Ready not bound"; return null; }
                return (ExternalReady.GetValue(action) as Func<bool>)?.Invoke();
            }
            catch (Exception ex) { error = (ex is TargetInvocationException t && t.InnerException != null ? t.InnerException : ex).Message; return null; }
        }

        private void Report(string what, MemberInfo member)
        {
            if (member == null) Miss(what, "member not found");
            else Ok(what);
        }

        /// <summary>Keys of the external editor actions other plugins registered with the Units menu.</summary>
        public List<string> ExternalKeys()
        {
            var keys = new List<string>();
            try
            {
                if (MenuExternalTable?.GetValue(null) is IDictionary table)
                {
                    lock (table.SyncRoot) foreach (object k in table.Keys) keys.Add(Convert.ToString(k));
                }
            }
            catch { }
            keys.Sort(StringComparer.Ordinal);
            return keys;
        }

        public Func<bool> ExternalArm(string key)
        {
            try
            {
                object action = MenuGetExternal?.Invoke(null, new object[] { key });
                return action == null ? null : ExternalTryArm?.GetValue(action) as Func<bool>;
            }
            catch { return null; }
        }

        public bool MenuActive()
        {
            try { return MenuIsActive != null && (bool)MenuIsActive.GetValue(null, null); }
            catch { return false; }
        }

        public bool Covers(VariantInfo v)
        {
            try { return SpritesCovers != null && (bool)SpritesCovers.Invoke(null, new[] { v.Variant }); }
            catch { return false; }
        }

        public bool IsArmed(VariantInfo v)
        {
            try { return ArmedVariant != null && Placement != null && ReferenceEquals(ArmedVariant.GetValue(Placement, null), v.Variant); }
            catch { return false; }
        }

        public bool IsPlacementReady()
        {
            try { return Placement != null && PlacementIsReady != null && (bool)PlacementIsReady.GetValue(Placement, null); }
            catch { return false; }
        }

        /// <summary>The exact Byzantine key of a unit through the Units identity record (RosterBalance's RosterIdentity pattern).</summary>
        public string UnitsKey(int unitId, out int global, out int aiState)
        {
            global = 0;
            aiState = -1;
            if (TryReadTag == null || Placement == null) return null;
            var args = new object[] { unitId, 0, null, 0, 0 };
            try
            {
                if (!(bool)TryReadTag.Invoke(Placement, args) || args[2] == null) return null;
                global = (int)args[1];
                aiState = (int)args[3];
                var v = Variants.FirstOrDefault(x => ReferenceEquals(x.Variant, args[2]));
                return v != null ? v.ExactKey : "unknown-variant";
            }
            catch { return null; }
        }

        /// <summary>The Vanguard shield bank value of a global id (UnitPlacement.VanguardShieldFor), or -1.</summary>
        public int ShieldBank(int global)
        {
            try { return VanguardShieldFor == null || Placement == null ? -1 : (int)VanguardShieldFor.Invoke(Placement, new object[] { global }); }
            catch { return -1; }
        }

        // ------------------------------------------------------------------ ByzantinePreview

        private void ResolvePreview()
        {
            Type plugin = PluginType("ByzantinePreview", Notes);
            if (plugin == null) { Miss("ByzantinePreview plugin", "not loaded"); return; }
            Preview = plugin.Assembly;
            Ok($"ByzantinePreview plugin type {plugin.FullName}");
            AddPreviewOwner(plugin, "hoplites", "ByzantinePreview.HoplitePlacement", "byzantine:hoplite", "Hoplite", "Hoplite editor unit placed id=");
            AddPreviewOwner(plugin, "borderRiders", "ByzantinePreview.BorderRiderPlacement", "byzantine:border_rider", "Border Rider", "Border Rider editor unit placed id=");
            PreviewArtStatistics = ArtStatisticsMethod(Preview);
            Report("ByzantineStartupArt.DeferredArt.GetStatistics() in ByzantinePreview", PreviewArtStatistics);
        }

        private void AddPreviewOwner(Type plugin, string field, string typeName, string key, string label, string logText)
        {
            FieldInfo f = plugin.GetField(field, Static);
            object owner = f?.GetValue(null);
            Type t = Preview.GetType(typeName, false);
            if (f == null || t == null) { Miss($"ByzantinePreview.PreviewPlugin.{field} / {typeName}", "member not found"); return; }
            if (owner == null) { Miss($"ByzantinePreview.PreviewPlugin.{field}", "field is null: the placement route did not install"); return; }
            var o = new PreviewOwner
            {
                Key = key,
                Label = label,
                Owner = owner,
                Arm = t.GetMethod("Arm", Instance, null, new[] { typeof(Action) }, null),
                IsArmed = t.GetProperty("IsArmed", Instance),
                ReadIdentity = t.GetMethod("ReadIdentity", Instance, null, new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null),
                PlacedLogText = logText,
            };
            FieldInfo mapper = t.GetField("Mapper", Static);
            if (mapper != null && mapper.IsLiteral) o.Mapper = Convert.ToInt32(mapper.GetRawConstantValue());
            if (o.Arm == null || o.IsArmed == null || o.ReadIdentity == null)
            {
                Miss($"{typeName}.Arm(Action)/IsArmed/ReadIdentity(int, out int, out bool)", "member not found");
                return;
            }
            Ok($"ByzantinePreview.PreviewPlugin.{field} ({typeName}: Arm(Action), IsArmed, ReadIdentity, const Mapper={(o.Mapper >= 0 ? o.Mapper.ToString() : "not found")})");
            PreviewOwners[key] = o;
        }

        public bool PreviewArmed(PreviewOwner o)
        {
            try { return (bool)o.IsArmed.GetValue(o.Owner, null); }
            catch { return false; }
        }

        /// <summary>The key of a Preview-owned unit (Hoplite / Border Rider), or null.</summary>
        public string PreviewKey(int unitId, out int global)
        {
            global = 0;
            foreach (var o in PreviewOwners.Values)
            {
                var args = new object[] { unitId, 0, false };
                try
                {
                    o.ReadIdentity.Invoke(o.Owner, args);
                    if (args[1] is int g && g > 0 && args[2] is bool tagged && tagged)
                    {
                        global = g;
                        return o.Key;
                    }
                }
                catch { }
            }
            return null;
        }

        // ------------------------------------------------------------------ ByzantineRosterBalance

        private void ResolveRoster()
        {
            Type plugin = PluginType("ByzantineRosterBalance", Notes);
            if (plugin == null) { Miss("ByzantineRosterBalance plugin", "not loaded"); return; }
            Roster = plugin.Assembly;
            Type profile = Roster.GetType("ByzantineStats.StatProfile", false);
            FieldInfo table = profile?.GetField("Profiles", Static);
            FieldInfo key = profile?.GetField("Key", Instance), carrier = profile?.GetField("Carrier", Instance),
                nativeHp = profile?.GetField("NativeHp", Instance), hp = profile?.GetField("Hp", Instance),
                nativeSpeed = profile?.GetField("NativeSpeed", Instance), speed = profile?.GetField("Speed", Instance);
            if (table == null || key == null || carrier == null || nativeHp == null || hp == null || nativeSpeed == null || speed == null)
            {
                Miss("ByzantineStats.StatProfile.{Profiles,Key,Carrier,NativeHp,Hp,NativeSpeed,Speed} (ByzantineRosterBalance)", "member not found");
                return;
            }
            if (!(table.GetValue(null) is IDictionary dict)) { Miss("ByzantineStats.StatProfile.Profiles", "not a dictionary"); return; }
            foreach (DictionaryEntry e in dict)
            {
                object p = e.Value;
                if (p == null) continue;
                var info = new ProfileInfo
                {
                    Key = (string)key.GetValue(p),
                    Carrier = Convert.ToInt32(carrier.GetValue(p)),
                    NativeHp = (int)nativeHp.GetValue(p),
                    Hp = (int)hp.GetValue(p),
                    NativeSpeed = (int)nativeSpeed.GetValue(p),
                    Speed = (int)speed.GetValue(p),
                };
                Profiles[info.Key] = info;
            }
            Ok($"ByzantineStats.StatProfile.Profiles in ByzantineRosterBalance ({Profiles.Count} profiles: {string.Join(", ", Profiles.Keys.OrderBy(k => k, StringComparer.Ordinal))})");

            // The installed config decides whether the HP profile is applied at all (public BepInEx API).
            try
            {
                var config = PluginConfig("ByzantineRosterBalance");
                if (config != null && config.TryGetEntry<bool>("General", "Enabled", out var enabled)) RosterEnabled = enabled.Value;
                if (config != null && config.TryGetEntry<bool>("Profile", "Health", out var health)) RosterHealth = health.Value;
            }
            catch { }
            if (RosterEnabled == null || RosterHealth == null) Miss("ByzantineRosterBalance config [General] Enabled / [Profile] Health", "entry not bound");
            else Ok($"ByzantineRosterBalance config: [General] Enabled = {RosterEnabled}, [Profile] Health = {RosterHealth}");
        }

        // ------------------------------------------------------------------ speed writers (S2)

        /// <summary>
        /// The speed writers' own counters and records (see the header). Each missing member is listed in Missing and
        /// the reading that needs it returns -1 / false ("not detectable"), never a guess.
        /// </summary>
        public void ResolveWriters()
        {
            if (WritersResolved) return;
            WritersResolved = true;
            try
            {
                if (Roster != null)
                {
                    Type plugin = Roster.GetType("ByzantineStats.RosterBalancePlugin", false);
                    Type runtime = Roster.GetType("ByzantineStats.ExactUnitStatsRuntime", false);
                    FieldInfo list = plugin?.GetField("runtimes", Static);
                    FieldInfo speed = runtime?.GetField("speed", Instance);
                    FieldInfo saveKey = runtime?.GetField("saveKey", Instance);
                    RosterMovementAdjustments = runtime?.GetProperty("MovementAdjustments", Instance);
                    if (RosterMovementAdjustments != null && RosterMovementAdjustments.PropertyType != typeof(long)) RosterMovementAdjustments = null;
                    RosterRecords = runtime?.GetField("records", Instance);
                    Type record = runtime?.GetNestedType("Record", BindingFlags.Public | BindingFlags.NonPublic);
                    RosterRecordSpeedActive = record?.GetField("SpeedActive", Instance);
                    RosterRecordAppliedSpeed = record?.GetField("AppliedSpeed", Instance);
                    RosterRecordLastMarker = record?.GetField("LastMarker", Instance);
                    if (RosterRecordSpeedActive?.FieldType != typeof(bool)) RosterRecordSpeedActive = null;
                    if (RosterRecordAppliedSpeed?.FieldType != typeof(ushort)) RosterRecordAppliedSpeed = null;
                    if (RosterRecordLastMarker?.FieldType != typeof(uint)) RosterRecordLastMarker = null;
                    if (list == null || runtime == null || speed == null) Miss("ByzantineStats.RosterBalancePlugin.runtimes / ExactUnitStatsRuntime.speed (ByzantineRosterBalance)", "member not found: the roster writer's activity is not detectable");
                    else if (list.GetValue(null) is IEnumerable items)
                    {
                        foreach (object o in items)
                        {
                            if (o == null || o.GetType() != runtime) continue;
                            if (!(speed.GetValue(o) is bool on) || !on) continue;
                            RosterSpeedRuntimes.Add(o);
                            RosterSpeedRuntimeKeys.Add(saveKey?.GetValue(o) as string ?? "?");
                        }
                        Ok($"ByzantineStats.RosterBalancePlugin.runtimes: {RosterSpeedRuntimes.Count} ExactUnitStatsRuntime with movement on ({string.Join(", ", RosterSpeedRuntimeKeys)})");
                    }
                    Report("ByzantineStats.ExactUnitStatsRuntime.MovementAdjustments (long; the roster speed writer's counter)", RosterMovementAdjustments);
                    Report("ByzantineStats.ExactUnitStatsRuntime.records / Record.{SpeedActive,AppliedSpeed,LastMarker} (per-unit roster speed record)",
                        RosterRecords != null && RosterRecordSpeedActive != null && RosterRecordAppliedSpeed != null && RosterRecordLastMarker != null ? (MemberInfo)RosterRecords : null);
                    try
                    {
                        var config = PluginConfig("ByzantineRosterBalance");
                        if (config != null && config.TryGetEntry<bool>("Profile", "Movement", out var movement)) RosterMovement = movement.Value;
                    }
                    catch { }
                    if (RosterMovement == null) Miss("ByzantineRosterBalance config [Profile] Movement", "entry not bound");
                }
                Type hoplitePlugin = PluginType("ByzantineHopliteBalance", Notes);
                if (hoplitePlugin == null) Miss("ByzantineHopliteBalance plugin", "not loaded: the Hoplite speed writer is absent");
                else
                {
                    Type runtime = hoplitePlugin.Assembly.GetType("ByzantineStats.HopliteMovementRuntime", false);
                    FieldInfo field = hoplitePlugin.GetField("movement", Static);
                    HopliteSpeedApplications = runtime?.GetProperty("SpeedApplications", Instance);
                    if (HopliteSpeedApplications != null && HopliteSpeedApplications.PropertyType != typeof(long)) HopliteSpeedApplications = null;
                    if (field == null || runtime == null || field.FieldType != runtime) Miss("ByzantineStats.HopliteBalancePlugin.movement (HopliteMovementRuntime)", "member not found");
                    else
                    {
                        HopliteMovementRuntime = field.GetValue(null);
                        Ok("ByzantineStats.HopliteBalancePlugin.movement (" + (HopliteMovementRuntime == null ? "null: the Hoplite movement writer is not running" : "live") + ")");
                    }
                    Report("ByzantineStats.HopliteMovementRuntime.SpeedApplications (long; the Hoplite speed writer's counter)", HopliteSpeedApplications);
                    try
                    {
                        var config = PluginConfig("ByzantineHopliteBalance");
                        if (config != null && config.TryGetEntry<bool>("Profile", "Movement", out var movement)) HopliteMovement = movement.Value;
                    }
                    catch { }
                    if (HopliteMovement == null) Miss("ByzantineHopliteBalance config [Profile] Movement", "entry not bound");
                }
            }
            catch (Exception ex) { Miss("speed writer bindings", "threw " + ex.GetType().Name + ": " + ex.Message); }
        }

        /// <summary>Sum of MovementAdjustments over the roster runtimes with movement on; -1 when not detectable.</summary>
        public long RosterMovementAdjustmentsTotal()
        {
            if (RosterMovementAdjustments == null || RosterSpeedRuntimes.Count == 0) return -1;
            try
            {
                long sum = 0;
                foreach (object o in RosterSpeedRuntimes) sum += (long)RosterMovementAdjustments.GetValue(o, null);
                return sum;
            }
            catch { return -1; }
        }

        /// <summary>The Hoplite writer's SpeedApplications; 0 when the writer is not running, -1 when not detectable.</summary>
        public long HopliteSpeedApplicationsTotal()
        {
            if (HopliteSpeedApplications == null) return -1;
            if (HopliteMovementRuntime == null) return 0;
            try { return (long)HopliteSpeedApplications.GetValue(HopliteMovementRuntime, null); }
            catch { return -1; }
        }

        /// <summary>
        /// The roster speed record of a global id: 1 found (applied = AppliedSpeed while SpeedActive, else -1), 0 no record,
        /// -1 not readable.
        /// </summary>
        public int RosterRecord(uint global, out int applied, out uint marker)
        {
            applied = -1;
            marker = 0;
            if (RosterRecords == null || RosterRecordSpeedActive == null || RosterRecordAppliedSpeed == null || RosterRecordLastMarker == null || RosterSpeedRuntimes.Count == 0) return -1;
            try
            {
                foreach (object o in RosterSpeedRuntimes)
                {
                    if (!(RosterRecords.GetValue(o) is IDictionary d) || !d.Contains(global)) continue;
                    object rec = d[global];
                    if (rec == null) continue;
                    marker = (uint)RosterRecordLastMarker.GetValue(rec);
                    if ((bool)RosterRecordSpeedActive.GetValue(rec)) applied = (ushort)RosterRecordAppliedSpeed.GetValue(rec);
                    return 1;
                }
                return 0;
            }
            catch { return -1; }
        }
    }
}
