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
        private volatile bool disposed;
        private bool faulted, pagesOverridden;
        private Exception firstFault;
        private int faultSkips, lastCounterTick = int.MinValue;
        private readonly object callbackGate = new object();
        private int activeCallbacks;
        private bool disposeQueued, disposing;
        private volatile HudOwner owner;
        private Dispatcher callbackDispatcher;

        private sealed class HudOwner
        {
            internal readonly HUD_Troops Hud;
            internal readonly Dispatcher Dispatcher;
            internal readonly Dictionary<int, OwnedButton> Buttons = new Dictionary<int, OwnedButton>();
            internal bool Closing, Cleaning, CleanupQueued, PagesPending;
            internal MainViewModel RolloverVm;
            internal string PreviousRollover, OwnRollover;
            internal Visibility PreviousRollover1, PreviousRollover2;
            internal bool RolloverPending;
            internal bool TextPending, Rollover1Pending, Rollover2Pending;
            internal HudOwner(HUD_Troops hud) { Hud = hud; Dispatcher = hud.Dispatcher; }
        }

        private sealed class OwnedButton
        {
            internal readonly HudOwner Owner;
            internal readonly Button Button;
            internal readonly Panel Parent;
            internal readonly int Kind;
            internal MouseButtonEventHandler Left, Right;
            internal MouseEventHandler Enter, Leave;
            internal bool LeftPending, RightPending, EnterPending, LeavePending;
            internal bool HidePending = true, HitTestPending = true, RemovePending = true;
            internal OwnedButton(HudOwner owner, Button button, Panel parent, int kind)
            { Owner = owner; Button = button; Parent = parent; Kind = kind; }
        }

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
                Bz("registry", false, "writer", "selection_bar", "hooks",
                    "HUD_Troops.SetupSelectedTroops,MainViewModel.TroopsLeftClickCommand,MainViewModel.TroopsRightClickCommand",
                    "writes", "troop_bar_layout,selection_by_id", "stats", "none", "gate", "singleplayer",
                    "kinds", string.Join(",", kinds));
            }
            catch { Dispose(); throw; }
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
            EnterCallback();
            try
            {
                // Keep the last validated UI dispatcher even if this native-only layout never
                // creates an owner. Reentrant shutdown still has to leave the hook stack first.
                Exception accessError = null;
                Recover(() =>
                {
                    if (self != null && !self.IsDisposed && self.CheckAccess()) callbackDispatcher = self.Dispatcher;
                }, ref accessError);
                // UI inspection is optional; a failed access probe must not skip native setup.
                setupOriginal(self);
                bool accessible = false;
                Recover(() => accessible = !disposed && self != null && !self.IsDisposed && self.CheckAccess(), ref accessError);
                if (accessError != null) SafeOnce("setup-access", () => "Selection-bar setup access probe failed: " + accessError);
                if (!accessible) return;
                if (faulted)
                {
                    RetryOwnerCleanup();
                    Exception ignored = null;
                    Recover(CountFaultSkip, ref ignored);
                    return;
                }
                try { Relayout(self); }
                catch (Exception error) { if (!disposed) Fault("layout", error, self); }
            }
            finally { ExitCallback(); }
        }

        private void Relayout(HUD_Troops hud)
        {
            if (owner == null || !ReferenceEquals(attachedPanel, hud))
            {
                HudOwner previous = owner;
                if (previous != null)
                {
                    previous.Closing = true;
                    if (!CleanupOwner(previous, out _, out _)) { QueueOwnerCleanup(previous); return; }
                    ForgetOwner(previous);
                }
                if (disposed) return;
                owner = new HudOwner(hud);
                attachedPanel = hud;
            }
            if (owner.Closing || disposed) return;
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
            pagesOverridden = true;
            owner.PagesPending = true;
            pagesField.SetValue(hud, pages);
            currentPageField.SetValue(hud, page);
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
            Exception error = null;
            if (owner != null && ReferenceEquals(owner.Hud, hud))
            {
                if (!RestoreOwnerPaging(owner, ref error) && error != null) throw error;
            }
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
            HudOwner current = owner;
            EnsureActive(current);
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
            // Save ownership before any event subscription or insertion can partially succeed.
            var owned = new OwnedButton(current, button, parent, kind);
            current.Buttons.Add(kind, owned);
            buttons.Add(kind, button);
            owned.Left = (sender, e) => OwnedClick(owned, true, e);
            owned.Right = (sender, e) => OwnedClick(owned, false, e);
            owned.Enter = (sender, e) => OwnedEnter(owned);
            owned.Leave = (sender, e) => OwnedLeave(owned);
            ImageSource icon = LoadArt(info);
            for (int i = 0; i < SpriteProperties.Length; i++)
            {
                EnsureActive(current);
                button.SetValue(SpriteProperties[i], icon ?? carrier.GetValue(SpriteProperties[i]));
            }
            EnsureActive(current); owned.LeftPending = true; button.PreviewMouseLeftButtonDown += owned.Left;
            EnsureActive(current); owned.RightPending = true; button.PreviewMouseRightButtonDown += owned.Right;
            EnsureActive(current); owned.EnterPending = true; button.MouseEnter += owned.Enter;
            EnsureActive(current); owned.LeavePending = true; button.MouseLeave += owned.Leave;
            EnsureActive(current);
            int at = parent.Children.IndexOf(carrier);
            parent.Children.Insert(at < 0 ? parent.Children.Count : at + 1, button);
            EnsureActive(current);
            return button;
        }

        private void EnsureActive(HudOwner current)
        {
            if (!IsCurrentOwner(current)) throw new ObjectDisposedException(nameof(SelectionBar));
        }

        private bool IsCurrentOwner(HudOwner current) => !disposed && !faulted && current != null &&
            ReferenceEquals(owner, current) && !current.Closing && !current.Hud.IsDisposed && current.Hud.CheckAccess();

        private bool IsCurrentButton(OwnedButton button) => IsCurrentOwner(button.Owner) && !button.Button.IsDisposed;

        private void OwnedClick(OwnedButton button, bool left, MouseButtonEventArgs args)
        {
            EnterCallback();
            try
            {
                if (!IsCurrentButton(button)) return;
                args.Handled = true;
                OnKindClick(button.Kind, left);
            }
            catch (Exception error) { SafeOnce("kind-event", () => "Selection-bar group event failed: " + error.Message); }
            finally { ExitCallback(); }
        }

        private void OwnedEnter(OwnedButton button)
        {
            EnterCallback();
            try { if (IsCurrentButton(button)) ShowRollover(button.Owner, SelectionBarPolicy.Kinds[button.Kind]); }
            catch (Exception error) { SafeOnce("tooltip-event", () => "Selection-bar rollover failed: " + error.Message); }
            finally { ExitCallback(); }
        }

        private void OwnedLeave(OwnedButton button)
        {
            EnterCallback();
            try
            {
                if (!IsCurrentButton(button)) return;
                Exception error = null;
                RestoreOwnerRollover(button.Owner, ref error);
            }
            catch (Exception error) { SafeOnce("tooltip-leave-event", () => "Selection-bar rollover leave failed: " + error.Message); }
            finally { ExitCallback(); }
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

        private void ShowRollover(HudOwner current, SelectionKind kind)
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || disposed) return;
                HUD_Troops hud = current.Hud;
                // Settle an earlier partial leave before taking a new snapshot. Native may have
                // taken ownership between events; never carry its old baseline into a fresh hover.
                Exception restoreError = null;
                if (current.RolloverPending && !RestoreOwnerRollover(current, ref restoreError)) return;
                if (!current.RolloverPending)
                {
                    current.RolloverVm = vm;
                    current.PreviousRollover = vm.TroopsPanelRollover;
                    current.PreviousRollover1 = hud.RefTroopsPanelRollover.Visibility;
                    current.PreviousRollover2 = hud.RefTroopsPanelRollover2.Visibility;
                }
                // Re-hover can follow a partially successful leave. Every field written below
                // becomes ours again, while the original native snapshot remains the baseline.
                current.RolloverPending = current.TextPending = current.Rollover1Pending = current.Rollover2Pending = true;
                CarrierButton carrier = SelectionBarPolicy.CarrierOf(kind.Carrier);
                var section = (global::Enums.eTextSections)Enum.Parse(typeof(global::Enums.eTextSections), carrier.TextSection);
                string native = null;
                try { native = Translate.Instance.lookUpText(section, carrier.TextIndex); }
                catch (KeyNotFoundException) { }
                current.OwnRollover = SelectionBarPolicy.Tooltip(native, carrier.NativeWord, kind.Plural);
                vm.TroopsPanelRollover = current.OwnRollover;
                hud.RefTroopsPanelRollover.Visibility = Visibility.Visible;
                hud.RefTroopsPanelRollover2.Visibility = Visibility.Hidden;
            }
            catch (Exception error) { Once("tooltip", true, "Selection-bar tooltip failed: " + error.Message); }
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

        private void LeftDetour(MainViewModel self, object parameter)
        {
            EnterCallback();
            try { CarrierClick(self, parameter, left: true); }
            finally { ExitCallback(); }
        }
        private void RightDetour(MainViewModel self, object parameter)
        {
            EnterCallback();
            try { CarrierClick(self, parameter, left: false); }
            finally { ExitCallback(); }
        }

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
            if (disposed) return;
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
            bool cleanupComplete, restored;
            HudOwner current = owner;
            if (current != null && ReferenceEquals(current.Hud, hud))
            {
                current.Closing = true;
                current.PagesPending = true;
                CleanupOwner(current, out restored, out cleanupComplete);
            }
            else
            {
                cleanupComplete = true;
                foreach (Button button in new List<Button>(buttons.Values))
                    if (button != null) cleanupComplete &= Recover(() => button.Visibility = Visibility.Hidden, ref recoveryError);
                restored = Recover(() => pagesField.SetValue(hud, 1), ref recoveryError);
                restored &= Recover(() => currentPageField.SetValue(hud, 0), ref recoveryError);
                restored &= Recover(() => setupOriginal(hud), ref recoveryError);
                if (restored) pagesOverridden = false;
            }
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

        private void SafeOnce(string key, Func<string> message)
        {
            Exception ignored = null;
            Recover(() => Once(key, true, message()), ref ignored);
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

        // Ownership and cleanup stay on the saved Noesis dispatcher. Counting callbacks only covers
        // callbacks which have entered this class; it is not proof of native callbacks dispatched
        // before entry, nor of the host's lifetime. This feature must remain experimental/default-off.
        private void EnterCallback()
        {
            lock (callbackGate) activeCallbacks++;
        }

        private void ExitCallback()
        {
            bool finish;
            lock (callbackGate) { activeCallbacks--; finish = disposed && activeCallbacks == 0; }
            // Even the last callback is still on its hook stack here: defer physical hook cleanup.
            if (finish) RequestDisposal(defer: true);
        }

        private void ForgetOwner(HudOwner current)
        {
            if (!ReferenceEquals(owner, current)) return;
            buttons.Clear(); art.Clear(); splitCarriers.Clear();
            attachedPanel = null; pagesOverridden = false; owner = null;
        }

        private bool RestoreOwnerPaging(HudOwner current, ref Exception error)
        {
            if (!current.PagesPending) return true;
            if (current.Hud.IsDisposed)
            {
                current.PagesPending = false;
                if (ReferenceEquals(owner, current)) pagesOverridden = false;
                return true;
            }
            bool restored = Recover(() => pagesField.SetValue(current.Hud, 1), ref error);
            restored &= Recover(() => currentPageField.SetValue(current.Hud, 0), ref error);
            restored &= Recover(() => setupOriginal(current.Hud), ref error);
            if (restored)
            {
                current.PagesPending = false;
                if (ReferenceEquals(owner, current)) pagesOverridden = false;
            }
            return restored;
        }

        private bool RestoreOwnerRollover(HudOwner current, ref Exception error)
        {
            if (!current.RolloverPending) return true;
            if (current.Hud.IsDisposed)
            {
                current.RolloverPending = false;
                return true;
            }
            // A retry must not overwrite a native/foreign rollover that arrived since the last
            // attempt. Once our text is restored, that restored text becomes the expected value.
            bool ours = false;
            string expected = current.TextPending ? current.OwnRollover : current.PreviousRollover;
            if (!Recover(() => ours = ReferenceEquals(ViewModel(), current.RolloverVm) &&
                current.RolloverVm.TroopsPanelRollover == expected, ref error)) return false;
            if (!ours) { current.RolloverPending = false; return true; }
            if (current.TextPending && Recover(() => current.RolloverVm.TroopsPanelRollover = current.PreviousRollover, ref error))
                current.TextPending = false;
            if (current.Rollover1Pending && Recover(() =>
            {
                if (current.Hud.RefTroopsPanelRollover.Visibility == Visibility.Visible)
                    current.Hud.RefTroopsPanelRollover.Visibility = current.PreviousRollover1;
            }, ref error)) current.Rollover1Pending = false;
            if (current.Rollover2Pending && Recover(() =>
            {
                if (current.Hud.RefTroopsPanelRollover2.Visibility == Visibility.Hidden)
                    current.Hud.RefTroopsPanelRollover2.Visibility = current.PreviousRollover2;
            }, ref error)) current.Rollover2Pending = false;
            current.RolloverPending = current.TextPending || current.Rollover1Pending || current.Rollover2Pending;
            return !current.RolloverPending;
        }

        private static bool CleanupButton(OwnedButton owned, ref Exception error)
        {
            Button button = owned.Button;
            if (button.IsDisposed)
            {
                // No native Noesis access is valid after its wrapper's handle has been disposed.
                owned.HidePending = owned.HitTestPending = owned.RemovePending = false;
                owned.LeftPending = owned.RightPending = owned.EnterPending = owned.LeavePending = false;
                return true;
            }
            if (owned.HitTestPending && Recover(() => button.IsHitTestVisible = false, ref error)) owned.HitTestPending = false;
            if (owned.HidePending && Recover(() => button.Visibility = Visibility.Hidden, ref error)) owned.HidePending = false;
            if (owned.LeftPending && Recover(() => button.PreviewMouseLeftButtonDown -= owned.Left, ref error)) owned.LeftPending = false;
            if (owned.RightPending && Recover(() => button.PreviewMouseRightButtonDown -= owned.Right, ref error)) owned.RightPending = false;
            if (owned.EnterPending && Recover(() => button.MouseEnter -= owned.Enter, ref error)) owned.EnterPending = false;
            if (owned.LeavePending && Recover(() => button.MouseLeave -= owned.Leave, ref error)) owned.LeavePending = false;
            if (owned.RemovePending && (owned.Parent.IsDisposed ||
                Recover(() => owned.Parent.Children.Remove(button), ref error))) owned.RemovePending = false;
            return !(owned.HidePending || owned.HitTestPending || owned.RemovePending ||
                owned.LeftPending || owned.RightPending || owned.EnterPending || owned.LeavePending);
        }

        private bool CleanupOwner(HudOwner current, out bool nativeRestored, out bool overlayClean)
        {
            nativeRestored = !current.PagesPending; overlayClean = false;
            if (current.Cleaning) return false;
            Exception error = null;
            bool accessible = false;
            if (!Recover(() => accessible = current.Dispatcher.CheckAccess() &&
                (current.Hud.IsDisposed || current.Hud.CheckAccess()), ref error) || !accessible)
            {
                // Keep the pending owner/native work, but let disposal retire independent hooks.
                if (error != null) SafeOnce("owner-cleanup-access", () => "Selection-bar cleanup access probe failed: " + error);
                return false;
            }
            current.Cleaning = true;
            try
            {
                overlayClean = true;
                foreach (OwnedButton button in new List<OwnedButton>(current.Buttons.Values))
                    overlayClean &= CleanupButton(button, ref error);
                overlayClean &= RestoreOwnerRollover(current, ref error);
                // Keep the setup continuation until pending native restoration completes; other
                // hooks and independent UI cleanup can retire even when one step must retry.
                nativeRestored = RestoreOwnerPaging(current, ref error);
                if (overlayClean && nativeRestored) current.Buttons.Clear();
            }
            finally { current.Cleaning = false; }
            if (error != null) SafeOnce("owner-cleanup", () => "Selection-bar owned cleanup remains incomplete: " + error);
            return overlayClean && nativeRestored;
        }

        private void RetryOwnerCleanup()
        {
            HudOwner current = owner;
            if (current == null || !current.Closing) return;
            if (CleanupOwner(current, out _, out _)) ForgetOwner(current);
            else QueueOwnerCleanup(current);
        }

        private void QueueOwnerCleanup(HudOwner current)
        {
            if (current.CleanupQueued) return;
            current.CleanupQueued = true;
            try
            {
                current.Dispatcher.BeginInvoke(() =>
                {
                    current.CleanupQueued = false;
                    if (CleanupOwner(current, out _, out _) && ReferenceEquals(owner, current) && (faulted || disposed))
                        ForgetOwner(current);
                    if (disposed) RequestDisposal(defer: false);
                });
            }
            catch (Exception error)
            {
                current.CleanupQueued = false;
                SafeOnce("owner-cleanup-queue", () => "Selection-bar cleanup dispatch failed: " + error);
            }
        }

        public void Dispose()
        {
            lock (callbackGate) disposed = true;
            RequestDisposal(defer: false);
        }

        private void RequestDisposal(bool defer)
        {
            lock (callbackGate)
                if (activeCallbacks != 0 || disposing || disposeQueued) return;
            HudOwner current = owner;
            Dispatcher dispatcher = current?.Dispatcher ?? callbackDispatcher;
            if (dispatcher == null)
            {
                // Without a validated dispatcher, an external Dispose can release unused hooks;
                // the tail of an entered callback cannot prove its native hook frame has returned.
                if (!defer) FinishDisposal();
                return;
            }
            bool canRun = false;
            Exception accessError = null;
            if (!Recover(() => canRun = dispatcher.CheckAccess(), ref accessError))
            {
                SafeOnce("dispose-dispatcher", () => "Selection-bar disposal dispatcher unavailable: " + accessError);
                return;
            }
            if (!defer && canRun) { FinishDisposal(); return; }
            lock (callbackGate)
            {
                if (disposeQueued || disposing || activeCallbacks != 0) return;
                disposeQueued = true;
            }
            try
            {
                dispatcher.BeginInvoke(() =>
                {
                    lock (callbackGate) disposeQueued = false;
                    FinishDisposal();
                });
            }
            catch (Exception error)
            {
                lock (callbackGate) disposeQueued = false;
                SafeOnce("dispose-queue", () => "Selection-bar disposal dispatch failed: " + error);
            }
        }

        private void FinishDisposal()
        {
            lock (callbackGate)
            {
                if (disposing || activeCallbacks != 0) return;
                disposing = true;
            }
            try
            {
                HudOwner current = owner;
                bool nativeRestored = true;
                if (current != null)
                {
                    current.Closing = true;
                    if (CleanupOwner(current, out nativeRestored, out _)) ForgetOwner(current);
                }
                splitCarriers.Clear();
                Exception error = null;
                // Each failure remains retryable; one hook failure does not skip the other hooks.
                if (leftHook != null && Recover(() => leftHook.Dispose(), ref error)) leftHook = null;
                if (rightHook != null && Recover(() => rightHook.Dispose(), ref error)) rightHook = null;
                if (nativeRestored && setupHook != null && Recover(() => setupHook.Dispose(), ref error)) setupHook = null;
                if (error != null) SafeOnce("hook-cleanup", () => "Selection-bar hook cleanup remains incomplete: " + error);
            }
            finally { lock (callbackGate) disposing = false; }
        }
    }
}
