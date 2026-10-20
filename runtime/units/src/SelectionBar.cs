using BepInEx.Logging;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;

namespace ByzantineUnits
{
    /// <summary>
    /// #64: Byzantine units get their own groups on the troop selection bar. Ported from the Expansion
    /// mod's VariantSelectionBar (ranger-sprite-prototype/runtime), without its team-colour art.
    ///
    /// Native (HUD_Troops.SetupSelectedTroops) lays the bar out from one int[89] count per chimp type
    /// (EditorDirector.getSelectedChimpTypes), eight per page, each type owning one named button
    /// ("SwordsmenSelected" for type 27). Our units keep their carrier's type and are known only by
    /// global ID, so a Varangian counts and shows as a Swordsman, and the group's click keeps or drops
    /// both together (MainViewModel.TroopsLeft/RightClickCommand deselect by type through
    /// GameAction(Troops_DeSelectExceptType / Troops_DeSelectType)).
    ///
    /// So, after native lays the bar out, this re-lays it with each kind (SelectionBarPolicy.Kinds) as
    /// its own group straight after its carrier's, using native's own helpers for every native button.
    /// A kind's button is a copy of the carrier's style with the kind's editor menu icon, tooltip and
    /// ID-based clicks; the carrier's own clicks act by ID only while a kind of that carrier is split
    /// off. Any failure puts native's layout back and leaves the bar native for the session.
    /// </summary>
    internal sealed unsafe class SelectionBar : IDisposable
    {
        private const string PreviewGuid = "ByzantinePreview";
        private static readonly DependencyProperty[] SpriteProperties = {
            PropEx.Sprite1Property, PropEx.Sprite2Property, PropEx.Sprite3Property };
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);

        private delegate void SetupDelegate(HUD_Troops self);
        private delegate void ClickDelegate(MainViewModel self, object parameter);
        private delegate void ReadIdentity(int unitId, out int global, out bool tagged);

        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly string assetsDirectory;
        private readonly object engineLock;
        private readonly SetupDelegate setupCallback;
        private readonly ClickDelegate leftCallback, rightCallback;
        private readonly FieldInfo positionsField, pagesField, currentPageField, page1Field, page2Field;
        private readonly Dictionary<int, Button> buttons = new Dictionary<int, Button>();
        private readonly Dictionary<int, ImageSource> art = new Dictionary<int, ImageSource>();
        private readonly HashSet<int> splitCarriers = new HashSet<int>();
        private readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private readonly string version, sha256;
        private Hook setupHook, leftHook, rightHook;
        private SetupDelegate setupOriginal;
        private ClickDelegate leftOriginal, rightOriginal;
        private HUD_Troops attachedPanel;
        private bool disposed, faulted, pagesOverridden;
        private Exception firstFault;
        private int faultSkips, lastCounterTick = int.MinValue;

        // ByzantinePreview's owners (PreviewPlugin.hoplites / borderRiders), bound by reflection.
        private readonly FieldInfo[] previewFields = new FieldInfo[2];
        private readonly object[] previewOwners = new object[2];
        private readonly ReadIdentity[] previewReaders = new ReadIdentity[2];
        private readonly int[] previewKinds = { SelectionBarPolicy.KindOf(SelectionBarPolicy.HopliteKey), SelectionBarPolicy.KindOf(SelectionBarPolicy.BorderRiderKey) };
        private bool previewResolved;

        internal SelectionBar(ManualLogSource log, UnitPlacement placement, string unitsDirectory)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            if (unitsDirectory == null) throw new ArgumentNullException(nameof(unitsDirectory));
            assetsDirectory = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(unitsDirectory), "assets");
            Assembly self = typeof(SelectionBar).Assembly;
            version = self.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? UnitsPlugin.Version;
            sha256 = HashOf(self.Location);
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
            const BindingFlags instance = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            positionsField = Field(typeof(HUD_Troops), "SelTroopPositions", instance);
            pagesField = Field(typeof(HUD_Troops), "pages", instance);
            currentPageField = Field(typeof(HUD_Troops), "currentPage", instance);
            page1Field = Field(typeof(HUD_Troops), "RefButtonTroopPanelPage1", instance);
            page2Field = Field(typeof(HUD_Troops), "RefButtonTroopPanelPage2", instance);
            foreach (CarrierButton carrier in SelectionBarPolicy.Carriers)
                Enum.Parse(typeof(global::Enums.eTextSections), carrier.TextSection);
            var kinds = new List<string>();
            foreach (SelectionKind kind in SelectionBarPolicy.Kinds)
                kinds.Add(kind.DisplayName + "@" + (SelectionBarPolicy.CarrierOf(kind.Carrier)?.Button
                    ?? throw new InvalidOperationException("No carrier button for " + kind.DisplayName)));

            MethodInfo setup = typeof(HUD_Troops).GetMethod("SetupSelectedTroops", instance, null, Type.EmptyTypes, null)
                ?? throw new MissingMethodException("HUD_Troops.SetupSelectedTroops");
            MethodInfo left = typeof(MainViewModel).GetMethod("TroopsLeftClickCommand", instance, null, new[] { typeof(object) }, null)
                ?? throw new MissingMethodException("MainViewModel.TroopsLeftClickCommand");
            MethodInfo right = typeof(MainViewModel).GetMethod("TroopsRightClickCommand", instance, null, new[] { typeof(object) }, null)
                ?? throw new MissingMethodException("MainViewModel.TroopsRightClickCommand");
            setupCallback = SetupDetour; leftCallback = LeftDetour; rightCallback = RightDetour;
            try
            {
                setupHook = new Hook(setup, setupCallback);
                setupOriginal = setupHook.GenerateTrampoline<SetupDelegate>();
                leftHook = new Hook(left, leftCallback);
                leftOriginal = leftHook.GenerateTrampoline<ClickDelegate>();
                rightHook = new Hook(right, rightCallback);
                rightOriginal = rightHook.GenerateTrampoline<ClickDelegate>();
            }
            catch { Dispose(); throw; }
            Bz("registry", false, "writer", "selection_bar", "hooks",
                "HUD_Troops.SetupSelectedTroops,MainViewModel.TroopsLeftClickCommand,MainViewModel.TroopsRightClickCommand",
                "writes", "troop_bar_layout,selection_by_id", "stats", "none", "gate", "singleplayer",
                "kinds", string.Join(",", kinds));
        }

        private static FieldInfo Field(Type type, string name, BindingFlags flags) =>
            type.GetField(name, flags) ?? throw new MissingFieldException(type.Name + "." + name);

        private static MainViewModel ViewModel() => viewModelField.GetValue(null) as MainViewModel;

        private static bool CanPresent() => !GameNetworkAPI.IsMultiplayerGame();

        // ----------------------------------------------------------------- selection snapshot

        private sealed class Selected
        {
            internal readonly List<int> Ids = new List<int>();
            internal readonly List<int> Types = new List<int>();
            internal readonly List<int> Kinds = new List<int>();
            internal bool AnyKind;
        }

        /// <summary>The live selection with each unit classified, or null when it cannot be read cleanly;
        /// then every caller leaves native behaviour untouched.</summary>
        private Selected Capture()
        {
            ResolvePreview();
            lock (engineLock)
            {
                var state = GameData.Instance?.lastGameState;
                if (state == null || state.selectedChimps == null || state.selectedChimpTypes == null ||
                    state.numSelectedChimps < 0 || state.numSelectedChimps > state.selectedChimps.Length ||
                    state.numSelectedChimps > state.selectedChimpTypes.Length) return null;
                var result = new Selected();
                var seen = new HashSet<int>();
                for (int i = 0; i < state.numSelectedChimps; i++)
                {
                    int id = state.selectedChimps[i];
                    if (!seen.Add(id) || !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) || unit == null ||
                        unit->r_GlobalId == 0 || unit->r_AliveState != AliveState.IsAlive ||
                        (int)unit->r_UnitChimp != state.selectedChimpTypes[i]) return null;
                    int type = (int)unit->r_UnitChimp;
                    int kind = SelectionBarPolicy.IsCarrier(type) ? Classify(id, type) : -1;
                    result.Ids.Add(id); result.Types.Add(type); result.Kinds.Add(kind);
                    result.AnyKind |= kind >= 0;
                }
                return result;
            }
        }

        /// <summary>The unit's kind by exact identity (engine lock held; both readers re-enter it).</summary>
        private int Classify(int id, int type)
        {
            if (placement.TryReadTag(id, out _, out UnitVariant variant, out _, out _))
                return SelectionBarPolicy.KindOf(variant);
            for (int i = 0; i < previewReaders.Length; i++)
            {
                if (previewReaders[i] == null || SelectionBarPolicy.Kinds[previewKinds[i]].Carrier != type) continue;
                previewReaders[i](id, out _, out bool tagged);
                if (tagged) return previewKinds[i];
            }
            return -1;
        }

        /// <summary>
        /// Bind ByzantinePreview's ReadIdentity(int, out int, out bool) on its live owners. The owners are
        /// made in Preview's own start, so the field is re-read on every capture; a missing plugin or member
        /// leaves Hoplites and Border Riders in their carrier's native group (logged once).
        /// </summary>
        private void ResolvePreview()
        {
            if (!previewResolved)
            {
                previewResolved = true;
                Type plugin = null;
                foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                    if (assembly.GetName().Name == PreviewGuid) { plugin = assembly.GetType("ByzantinePreview.PreviewPlugin", false); break; }
                string[] names = { "hoplites", "borderRiders" };
                for (int i = 0; i < names.Length; i++)
                    previewFields[i] = plugin?.GetField(names[i], BindingFlags.Static | BindingFlags.NonPublic);
                if (previewFields[0] == null || previewFields[1] == null)
                    Once("preview-missing", false, "ByzantinePreview.PreviewPlugin.hoplites/borderRiders not found" +
                        (plugin == null ? " (plugin not loaded)" : "") + "; Hoplites and Border Riders stay in their carrier's group.");
            }
            for (int i = 0; i < previewFields.Length; i++)
            {
                object owner = previewFields[i]?.GetValue(null);
                if (ReferenceEquals(owner, previewOwners[i])) continue;
                previewOwners[i] = owner;
                previewReaders[i] = null;
                if (owner == null) continue;
                MethodInfo read = owner.GetType().GetMethod("ReadIdentity", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public,
                    null, new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null);
                string key = SelectionBarPolicy.Kinds[previewKinds[i]].Key;
                if (read == null || read.ReturnType != typeof(void))
                {
                    Once("preview-read:" + key, false, owner.GetType().FullName + ".ReadIdentity(int, out int, out bool) not found; " +
                        key + " stays in its carrier's group.");
                    continue;
                }
                previewReaders[i] = (ReadIdentity)Delegate.CreateDelegate(typeof(ReadIdentity), owner, read);
                Bz("registry", false, "event", "preview_identity_bound", "kind_key", key, "reader", owner.GetType().FullName + ".ReadIdentity");
            }
        }

        // ------------------------------------------------------------------------- layout

        private void SetupDetour(HUD_Troops self)
        {
            setupOriginal(self);
            if (disposed || self == null) return;
            if (faulted) { CountFaultSkip(); return; }
            try { Relayout(self); }
            catch (Exception error) { Fault("layout", error, self); }
        }

        private void Relayout(HUD_Troops hud)
        {
            if (!ReferenceEquals(attachedPanel, hud))
            {
                // A new HUD: the old buttons, icons and page override belonged to the old one.
                buttons.Clear();
                art.Clear();
                pagesOverridden = false;
                attachedPanel = hud;
            }
            Selected selection = CanPresent() ? Capture() : null;
            if (selection == null || !selection.AnyKind)
            {
                HideButtons();
                splitCarriers.Clear();
                RestoreNativePaging(hud);
                return;
            }

            // Native counts with every kind unit taken out of its carrier's count.
            var nativeCounts = new int[SelectionBarPolicy.MaxTypes];
            var kindCounts = new int[SelectionBarPolicy.Kinds.Length];
            for (int i = 0; i < selection.Ids.Count; i++)
            {
                if (selection.Kinds[i] >= 0) kindCounts[selection.Kinds[i]]++;
                else if (selection.Types[i] >= 0 && selection.Types[i] < SelectionBarPolicy.MaxTypes) nativeCounts[selection.Types[i]]++;
            }
            List<BarEntry> entries = SelectionBarPolicy.Entries(nativeCounts, kindCounts);

            var positions = (TranslateTransform[])positionsField.GetValue(hud);
            int pages = SelectionBarPolicy.Pages(entries.Count);
            int page = SelectionBarPolicy.ClampPage((int)currentPageField.GetValue(hud), pages);
            pagesField.SetValue(hud, pages);
            currentPageField.SetValue(hud, page);
            pagesOverridden = true;
            SetPageButtons(hud, pages, page);

            hud.HideAllSelectedTroops();
            hud.HideAllSelectedTroopsNumbers();
            HideButtons();
            for (int slot = 0, index = page * SelectionBarPolicy.PageSize;
                 slot < SelectionBarPolicy.PageSize && index < entries.Count; slot++, index++)
            {
                BarEntry entry = entries[index];
                if (entry.Kind < 0)
                {
                    positions[slot].Y = hud.SetSelectedTroopVisible(entry.Type);
                    hud.SetSelectedTroopPosition(entry.Type, slot);
                }
                else
                {
                    Button button = EnsureButton(hud, entry.Kind);
                    positions[slot].Y = CarrierY(hud, entry.Type);
                    button.RenderTransform = positions[slot];
                    button.Visibility = Visibility.Visible;
                }
                hud.ShowSelectedTroopsNumber(slot, entry.Count);
            }
            // The split holds on every page, so carrier clicks follow it even when the kind's group is
            // on another page.
            splitCarriers.Clear();
            for (int kind = 0; kind < kindCounts.Length; kind++)
                if (kindCounts[kind] > 0) splitCarriers.Add(SelectionBarPolicy.Kinds[kind].Carrier);
            if (loggedOnce.Add("first-layout"))
            {
                var native = new List<string>();
                var ours = new List<string>();
                foreach (BarEntry entry in entries)
                    if (entry.Kind < 0) native.Add(entry.Type + ":" + entry.Count);
                    else ours.Add(SelectionBarPolicy.Kinds[entry.Kind].DisplayName + ":" + entry.Count);
                Bz("summary", false, "event", "first_split_layout", "groups", entries.Count, "pages", pages, "page", page,
                    "selected", selection.Ids.Count, "native", string.Join(",", native), "kinds", string.Join(",", ours));
            }
        }

        /// <summary>
        /// Native never lowers its page count (SetupSelectedTroops only raises it at the 9th, 18th and 27th
        /// group). When our split last raised it and this selection has no kind, lay native out again from a
        /// single page, so a page we added cannot leave native reading past its own groups.
        /// </summary>
        private void RestoreNativePaging(HUD_Troops hud)
        {
            if (!pagesOverridden) return;
            pagesField.SetValue(hud, 1);
            currentPageField.SetValue(hud, 0);
            setupOriginal(hud);
            pagesOverridden = false;
        }

        private void SetPageButtons(HUD_Troops hud, int pages, int page)
        {
            if (!(page1Field.GetValue(hud) is Button page1) || !(page2Field.GetValue(hud) is Button page2)) return;
            SelectionBarPolicy.PageButtons(pages, page, out bool show1, out bool show2);
            PropEx.SetButtonVisibility(page1, show1 ? Visibility.Visible : Visibility.Hidden);
            PropEx.SetButtonVisibility(page2, show2 ? Visibility.Visible : Visibility.Hidden);
        }

        /// <summary>The vertical offset native gives the carrier's button, without leaving it visible.</summary>
        private static int CarrierY(HUD_Troops hud, int carrier)
        {
            Button carrierButton = hud.FindName(SelectionBarPolicy.CarrierOf(carrier).Button) as Button;
            Visibility before = carrierButton?.Visibility ?? Visibility.Hidden;
            int y = hud.SetSelectedTroopVisible(carrier);
            if (carrierButton != null) carrierButton.Visibility = before;
            return y;
        }

        private Button EnsureButton(HUD_Troops hud, int kind)
        {
            if (buttons.TryGetValue(kind, out Button existing) && existing != null) return existing;
            SelectionKind info = SelectionBarPolicy.Kinds[kind];
            CarrierButton names = SelectionBarPolicy.CarrierOf(info.Carrier);
            if (!(hud.FindName(names.Button) is Button carrier) || !(carrier.Parent is Panel parent))
                throw new InvalidOperationException("HUD_Troops." + names.Button + " or its panel is missing.");
            var button = new Button
            {
                Style = carrier.Style, Template = carrier.Template,
                Width = carrier.Width, Height = carrier.Height, Margin = carrier.Margin,
                HorizontalAlignment = carrier.HorizontalAlignment, VerticalAlignment = carrier.VerticalAlignment,
                Visibility = Visibility.Hidden,
            };
            ImageSource icon = LoadArt(info);
            for (int i = 0; i < SpriteProperties.Length; i++)
                button.SetValue(SpriteProperties[i], icon ?? carrier.GetValue(SpriteProperties[i]));
            button.PreviewMouseLeftButtonDown += (sender, e) => { e.Handled = true; OnKindClick(kind, left: true); };
            button.PreviewMouseRightButtonDown += (sender, e) => { e.Handled = true; OnKindClick(kind, left: false); };
            button.MouseEnter += (sender, e) => ShowRollover(hud, info);
            button.MouseLeave += (sender, e) => HideRollover(hud);
            int at = parent.Children.IndexOf(carrier);
            parent.Children.Insert(at < 0 ? parent.Children.Count : at + 1, button);
            buttons[kind] = button;
            return button;
        }

        /// <summary>The kind's approved editor menu icon for normal, hover and pressed; null keeps the carrier's.</summary>
        private ImageSource LoadArt(SelectionKind kind)
        {
            if (art.TryGetValue(kind.Index, out ImageSource cached)) return cached;
            ImageSource image = null;
            string path = System.IO.Path.Combine(assetsDirectory, "menu_" + kind.ArtKey + ".png");
            try
            {
                if (File.Exists(path)) image = ViewModel()?.LoadImageFile(File.ReadAllBytes(path));
                if (image == null) Once("art:" + kind.ArtKey, true, "No selection-bar icon for " + kind.DisplayName + " (" + path + "); using the carrier's.");
            }
            catch (Exception ex) { Once("art:" + kind.ArtKey, true, "Selection-bar icon for " + kind.DisplayName + " failed (" + ex.Message + "); using the carrier's."); }
            art[kind.Index] = image;
            return image;
        }

        private void HideButtons()
        {
            foreach (Button button in buttons.Values) if (button != null) button.Visibility = Visibility.Hidden;
        }

        // ------------------------------------------------------------------------ tooltip

        private void ShowRollover(HUD_Troops hud, SelectionKind kind)
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || disposed) return;
                CarrierButton carrier = SelectionBarPolicy.CarrierOf(kind.Carrier);
                var section = (global::Enums.eTextSections)Enum.Parse(typeof(global::Enums.eTextSections), carrier.TextSection);
                string native = null;
                try { native = Translate.Instance.lookUpText(section, carrier.TextIndex); }
                catch (KeyNotFoundException) { }
                vm.TroopsPanelRollover = SelectionBarPolicy.Tooltip(native, carrier.NativeWord, kind.Plural);
                hud.RefTroopsPanelRollover.Visibility = Visibility.Visible;
                hud.RefTroopsPanelRollover2.Visibility = Visibility.Hidden;
            }
            catch (Exception error) { Once("tooltip", true, "Selection-bar tooltip failed: " + error.Message); }
        }

        private static void HideRollover(HUD_Troops hud)
        {
            if (hud?.RefTroopsPanelRollover != null) hud.RefTroopsPanelRollover.Visibility = Visibility.Hidden;
            if (hud?.RefTroopsPanelRollover2 != null) hud.RefTroopsPanelRollover2.Visibility = Visibility.Hidden;
        }

        // ------------------------------------------------------------------------- clicks

        private void OnKindClick(int kind, bool left)
        {
            try
            {
                if (disposed || faulted || !CanPresent()) return;
                Selected selection = Capture();
                if (selection == null) return;
                bool nativeAttempted = false;
                SelectWhere(selection, SelectionBarPolicy.KindClick(selection.Kinds, kind, left),
                    SelectionBarPolicy.Kinds[kind].DisplayName, left, ref nativeAttempted);
            }
            catch (Exception error) { Once("kind-click", true, "Selection-bar group click failed: " + error.Message); }
        }

        private void LeftDetour(MainViewModel self, object parameter) => CarrierClick(self, parameter, left: true);
        private void RightDetour(MainViewModel self, object parameter) => CarrierClick(self, parameter, left: false);

        /// <summary>
        /// The carrier's own group button. Native keeps/drops by chimp type, which would keep/drop the
        /// kind too; while a kind of this carrier is split off, act on the carrier's plain units by ID.
        /// Otherwise native runs untouched.
        /// </summary>
        private void CarrierClick(MainViewModel self, object parameter, bool left)
        {
            bool nativeAttempted = false;
            try
            {
                if (!disposed && !faulted && self != null && CanPresent())
                {
                    int type = (int)self.getChimpEnum(parameter as string);
                    if (splitCarriers.Contains(type) && SelectionBarPolicy.IsCarrier(type))
                    {
                        Selected selection = Capture();
                        if (selection != null && SelectionBarPolicy.CarrierClickByIds(selection.Types, selection.Kinds, type))
                        {
                            SelectWhere(selection, SelectionBarPolicy.CarrierClick(selection.Types, selection.Kinds, type, left),
                                SelectionBarPolicy.CarrierOf(type).Button, left, ref nativeAttempted);
                            return;
                        }
                    }
                }
            }
            catch (Exception error)
            {
                // An attempted native call may have changed selection before throwing. Never follow
                // it with the broader type-based action, including after logging or refresh fails.
                try { Once("carrier-click", true, "Carrier group click failed" +
                    (nativeAttempted ? " after native dispatch; no second action: " : " before native dispatch; using native: ") + error.Message); }
                catch (Exception) { /* Diagnostics must not decide whether selection is dispatched twice. */ }
            }
            if (!nativeAttempted) (left ? leftOriginal : rightOriginal)(self, parameter);
        }

        private void SelectWhere(Selected selection, Func<int, bool> keep, string target, bool left, ref bool nativeAttempted)
        {
            // Native ignores group clicks while paused (EditorDirector.removeSelectedChimpTypes); so do we.
            if (Director.instance != null && Director.instance.Paused) return;
            int[] drop = SelectionBarPolicy.IdsToDeselect(selection.Ids, keep);
            if (drop.Length == 0) return;
            bool none = drop.Length == selection.Ids.Count;
            lock (engineLock)
            {
                // Nothing kept: deselect by type, the game's own path, once per selected type.
                if (none)
                    foreach (int type in new HashSet<int>(selection.Types))
                    {
                        nativeAttempted = true;
                        global::EngineInterface.GameAction(global::Enums.GameActionCommand.Troops_DeSelectType, 0, type);
                    }
                else
                {
                    nativeAttempted = true;
                    global::EngineInterface.TroopSelectionChanged(drop);
                }
            }
            if (loggedOnce.Add("first-click:" + target + ":" + left))
                Bz("summary", false, "event", "first_click", "target", target, "button", left ? "left" : "right",
                    "selected", selection.Ids.Count, "deselected", drop.Length, "path", none ? "deselect_by_type" : "deselect_ids");
            ViewModel()?.HUDTroopPanel?.SelectedTroops();
        }

        // -------------------------------------------------------------------- evidence

        private void Fault(string where, Exception error, HUD_Troops hud)
        {
            faulted = true;
            if (firstFault == null) firstFault = error;
            splitCarriers.Clear();
            Exception recoveryError = null;
            bool cleanupComplete = true;
            foreach (Button button in new List<Button>(buttons.Values))
                if (button != null) cleanupComplete &= Recover(() => button.Visibility = Visibility.Hidden, ref recoveryError);

            // Keep the hook/trampoline alive while restoring native state. One failed cleanup step
            // must not prevent the remaining steps, and a failed reset is not marked complete.
            bool restored = true;
            if (pagesOverridden)
            {
                restored &= Recover(() => pagesField.SetValue(hud, 1), ref recoveryError);
                restored &= Recover(() => currentPageField.SetValue(hud, 0), ref recoveryError);
            }
            restored &= Recover(() => setupOriginal(hud), ref recoveryError);
            if (restored) pagesOverridden = false;
            string result = restored
                ? (cleanupComplete ? "native_layout_restored" : "native_restored_cleanup_incomplete")
                : (cleanupComplete ? "native_restore_failed" : "native_restore_failed_cleanup_incomplete");
            Recover(() => Bz("fault", true, "state", "faulted", "where", where,
                "error", firstFault.GetType().Name + ": " + firstFault.Message,
                "result", result, "native_restored", restored ? 1 : 0,
                "cleanup_complete", cleanupComplete ? 1 : 0), ref recoveryError);
            Recover(() => log.LogWarning("Selection bar disabled for this session after a fault. Native layout restoration: " +
                (restored ? "complete" : "FAILED") + "; custom overlay cleanup: " +
                (cleanupComplete ? "complete" : "incomplete") + ". " + firstFault), ref recoveryError);
            if (recoveryError != null)
                Recover(() => log.LogWarning("Native troop bar recovery also failed: " + recoveryError.Message), ref recoveryError);
        }

        private static bool Recover(Action action, ref Exception firstError)
        {
            try { action(); return true; }
            catch (Exception error) { if (firstError == null) firstError = error; return false; }
        }

        /// <summary>While faulted, one counter line per 400 simulation ticks at most: never silent.</summary>
        private void CountFaultSkip()
        {
            faultSkips++;
            int tick = Tick();
            if (tick < 0 || (lastCounterTick != int.MinValue && tick - lastCounterTick < 400 && tick >= lastCounterTick)) return;
            lastCounterTick = tick;
            Bz("counter", true, "state", "faulted", "native_layouts", faultSkips);
        }

        private void Once(string key, bool warn, string message)
        {
            if (!loggedOnce.Add(key)) return;
            if (warn) log.LogWarning(message); else log.LogInfo(message);
        }

        private static int Tick()
        {
            try { return Director.instance != null ? Director.instance.getSimTickCount() : -1; }
            catch (Exception) { return -1; }
        }

        /// <summary>One BZSTAT line (CONVENTIONS.md section 9 grammar) through the plugin's log.</summary>
        private void Bz(string kind, bool warn, params object[] keyValues)
        {
            var line = new StringBuilder(256).Append("BZSTAT schema=1 kind=").Append(kind)
                .Append(" plugin=").Append(UnitsPlugin.Guid).Append(" ver=").Append(Quote(version))
                .Append(" sha256=").Append(sha256).Append(" tick=").Append(Tick().ToString(CultureInfo.InvariantCulture))
                .Append(" utc=").Append(DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ", CultureInfo.InvariantCulture))
                .Append(" feature=selection_bar");
            for (int i = 0; i + 1 < keyValues.Length; i += 2)
                line.Append(' ').Append(keyValues[i]).Append('=')
                    .Append(Quote(Convert.ToString(keyValues[i + 1], CultureInfo.InvariantCulture)));
            if (warn) log.LogWarning(line.ToString()); else log.LogInfo(line.ToString());
        }

        private static string Quote(string value)
        {
            if (string.IsNullOrEmpty(value)) return "-";
            value = value.Replace("\r", " ").Replace("\n", " ");
            if (value.IndexOfAny(new[] { ' ', '"', '=' }) < 0) return value;
            return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
        }

        private static string HashOf(string path)
        {
            try
            {
                using (var sha = SHA256.Create())
                using (FileStream stream = File.OpenRead(path))
                    return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
            }
            catch (Exception) { return "unknown"; }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            HideButtons();
            splitCarriers.Clear();
            foreach (Button button in buttons.Values)
                if (button?.Parent is Panel parent) parent.Children.Remove(button);
            buttons.Clear();
            setupHook?.Dispose(); leftHook?.Dispose(); rightHook?.Dispose();
        }
    }
}
