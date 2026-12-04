using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;

namespace ByzantineUnits
{
    /// <summary>
    /// One Map Editor tab next to the native troop tabs. It displays ten Byzantine unit choices
    /// inside the native 496 x 90 troop panel, while preserving stock tabs and callbacks.
    /// Exact external placement is supplied only by ByzantinePreview's registered callbacks.
    /// </summary>
    internal sealed class EditorPanel
    {
        private sealed class Tile
        {
            internal string Key, Label, ArtKey, CaptionText;
            internal string ExternalIconPath;
            internal UnitVariant Variant;
            internal Button Button;
            internal TextBlock Caption;
        }

        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private static readonly string[] nativeNames = {
            "ButtonBuildMECamelLancer", "ButtonBuildMEHealer", "ButtonBuildMEEunuch",
            "ButtonBuildMEAmbusher", "ButtonBuildMESkirmisher", "ButtonBuildMEHeavyCamel",
            "ButtonBuildMESapper", "ButtonBuildMEDemolisher"
        };
        private static readonly Color captionColour = Color.FromArgb(255, 238, 220, 175);
        private static readonly Color disabledColour = Color.FromArgb(255, 147, 143, 136);
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly string assetsDirectory;
        private readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<Tile> tiles = new List<Tile>();
        private readonly List<UIElement> owned = new List<UIElement>();
        private readonly List<RadioButton> stockTabs = new List<RadioButton>();
        private readonly Button[] stock = new Button[8];
        private readonly Visibility[] stockButtonVisibilityBeforeCustom = new Visibility[8];
        private HUD_Main hud;
        private Grid menu;
        private SolidColorBrush captionBrush, disabledBrush;
        private StackPanel tabs;
        private RadioButton byzantineTab, bedouinTab;
        private bool stockHidden, failed;

        internal EditorPanel(ManualLogSource logger, UnitPlacement unitPlacement, string unitsDirectory)
        {
            log = logger ?? throw new ArgumentNullException(nameof(logger));
            placement = unitPlacement ?? throw new ArgumentNullException(nameof(unitPlacement));
            if (unitsDirectory == null) throw new ArgumentNullException(nameof(unitsDirectory));
            assetsDirectory = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(unitsDirectory), "assets");
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

        private bool editorWasOpen;

        // Group icons use the same installed menu assets and Noesis decoder as the editor tiles.
        internal static Func<string, ImageSource> TryGetTroopHudIconLoader(string unitsDirectory)
        {
            MainViewModel vm = ViewModel();
            HUD_Main panel = vm?.HUDmain;
            if (panel == null || panel.IsDisposed || !panel.CheckAccess()) return null;
            string assets = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(unitsDirectory), "assets");
            return artKey => ReadMenuImage(vm, System.IO.Path.Combine(assets, "menu_" + artKey + ".png"));
        }

        private static ImageSource ReadMenuImage(MainViewModel vm, string path) =>
            vm == null || !File.Exists(path) ? null : vm.LoadImageFile(File.ReadAllBytes(path));

        internal void Update()
        {
            if (failed) return;
            try
            {
                if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModel();
                if (vm?.HUDmain == null)
                {
                    Detach();
                    placement.Sync(false);
                    return;
                }
                if (!ReferenceEquals(hud, vm.HUDmain)) Attach(vm.HUDmain);
                if (menu == null || byzantineTab == null) return;
                bool editor = vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1;
                // 0.1.77.8: map-editor mode just opened; read the ghost page files in the background before the tab opens.
                if (editor && !editorWasOpen) UnitSprites.WarmEditorGhostFiles();
                editorWasOpen = editor;
                byzantineTab.Visibility = editor && bedouinTab.Visibility == Visibility.Visible
                    ? Visibility.Visible : Visibility.Hidden;
                bool active = editor && byzantineTab.IsChecked == true &&
                    vm.SubMode == 51 && vm.buildScreenID == 20;
                // PERF-02d: the tab just opened; realize the ghost pages before the first button is pressed.
                if (active && !ByzantineEditorMenuApi.IsActive) UnitSprites.PrepareEditorGhosts();
                ByzantineEditorMenuApi.SetActive(active);
                SyncStockButtons(active);
                placement.Sync(active);
                foreach (Tile tile in tiles)
                {
                    RefreshExternalIcon(tile);
                    bool available = Ready(tile);
                    bool show = active;
                    tile.Button.Visibility = show ? Visibility.Visible : Visibility.Hidden;
                    PropEx.SetButtonVisibility(tile.Button, show ? Visibility.Visible : Visibility.Hidden);
                    // BTN_Building fades IsEnabled=false controls out completely. Keep the art
                    // visible and dim it, while removing hit testing until exact placement works.
                    tile.Button.IsEnabled = show;
                    tile.Button.IsHitTestVisible = show && available;
                    tile.Button.Opacity = available ? 1f : 0.48f;
                    tile.Caption.Visibility = show ? Visibility.Visible : Visibility.Hidden;
                    tile.Caption.Foreground = available ? captionBrush : disabledBrush;
                }
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Byzantine editor tab failed and was removed; tagged units keep their art. " + ex);
                try { Detach(); } catch (Exception) { }
            }
        }

        private void Attach(HUD_Main target)
        {
            Detach();
            hud = target;
            menu = target.FindName("BuildMenuGrid") as Grid
                ?? throw new InvalidOperationException("HUD_Main.BuildMenuGrid is missing.");
            captionBrush = new SolidColorBrush(captionColour);
            disabledBrush = new SolidColorBrush(disabledColour);
            tabs = target.FindName("BottomTabs1") as StackPanel
                ?? throw new InvalidOperationException("HUD_Main.BottomTabs1 is missing.");
            bedouinTab = target.FindName("RadioButtonMEBedouin") as RadioButton
                ?? throw new InvalidOperationException("Native Bedouin troop tab is missing.");
            for (int i = 0; i < nativeNames.Length; i++)
            {
                stock[i] = target.FindName(nativeNames[i]) as Button
                    ?? throw new InvalidOperationException(nativeNames[i] + " is missing.");
            }
            byzantineTab = new RadioButton
            {
                Width = 30, Height = 35, Margin = new Thickness(6, 0, 0, 0),
                Style = bedouinTab.Style, Tag = "Place Byzantine Troops",
                ToolTip = "Place Byzantine Troops", Visibility = Visibility.Hidden
            };
            SetTabSprites();
            byzantineTab.Click += OnByzantineClick;
            foreach (UIElement child in tabs.Children)
                if (child is RadioButton stockTab)
                {
                    stockTab.Click += OnStockTabClick;
                    stockTabs.Add(stockTab);
                }
            tabs.Children.Insert(tabs.Children.IndexOf(bedouinTab) + 1, byzantineTab);

            Tile[] ordered = {
                External("byzantine:hoplite", "Hoplite", "hoplite"),
                Internal("byzantine:sentinel", "Sentinel", "sentinel"),
                Internal("byzantine:vanguard", "Vanguard", "vanguard"),
                External("byzantine:border_rider", "Border Rider", "border_rider"),
                Internal("byzantine:cataphract", "Cataphract", "cataphract"),
                Internal("byzantine:varangian", "Varangian (Danish axe)", "varangian_danish_axe",
                    UnitCatalog.DanishAxe, "Varangian\nDanish axe"),
                Internal("byzantine:varangian", "Varangian (sword and shield)", "varangian_sword_shield",
                    UnitCatalog.SwordShield, "Varangian\nSword+shield"),
                Internal("byzantine:varangian", "Varangian (one-hand axe)", "varangian_one_hand_axe",
                    UnitCatalog.OneHandAxe, "Varangian\n1-hand axe"),
                Internal("byzantine:icon_bearer", "Icon Bearer", "icon_bearer"),
                Internal("byzantine:fire_siphoner", "Fire Siphoner", "fire_siphoner")
            };
            for (int i = 0; i < ordered.Length; i++) AddTile(ordered[i], i);
            ByzantineEditorMenuApi.SetAvailable(true);
            if (loggedOnce.Add("attached"))
                log.LogInfo("Place Byzantine Troops tab attached: ten unit choices on the native troop panel. " +
                    "External tiles require exact placement callbacks.");
        }

        private static Tile External(string key, string label, string artKey) =>
            new Tile { Key = key, Label = label, ArtKey = artKey };

        private static Tile Internal(string key, string label, string artKey,
            string loadout = null, string captionText = null)
        {
            foreach (UnitVariant candidate in UnitCatalog.Variants)
                if (candidate.Key == key && candidate.Loadout == loadout)
                    return new Tile { Key = key, Label = label, ArtKey = artKey,
                        CaptionText = captionText, Variant = candidate };
            throw new InvalidOperationException("Missing catalog unit choice: " + key + "/" + loadout);
        }

        private void SetTabSprites()
        {
            PropEx.SetSprite1(byzantineTab, LoadAsset("tab_normal.png") ?? PropEx.GetSprite1(bedouinTab));
            PropEx.SetSprite2(byzantineTab, LoadAsset("tab_hover.png") ?? PropEx.GetSprite2(bedouinTab));
            PropEx.SetSprite3(byzantineTab, LoadAsset("tab_active.png") ?? PropEx.GetSprite3(bedouinTab));
            PropEx.SetSprite4(byzantineTab, LoadAsset("tab_disabled.png") ?? PropEx.GetSprite4(bedouinTab));
        }

        private void AddTile(Tile tile, int index)
        {
            // The native HUD clip exposes only the first 474 pixels of this 496-pixel grid.
            // Ten unframed, 44-pixel pictures at 47-pixel pitch end at x=468.
            int x = 1 + 47 * index;
            Button button = new Button
            {
                Width = 44, Height = 55, Margin = new Thickness(x, 2, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Style = stock[0].Style, Tag = tile.Label, ToolTip = tile.Label,
                Visibility = Visibility.Hidden, IsEnabled = false
            };
            ImageSource icon = LoadAsset("menu_" + tile.ArtKey + ".png");
            if (icon != null)
            {
                PropEx.SetSprite1(button, icon);
                PropEx.SetSprite2(button, icon);
            }
            PropEx.SetButtonVisibility(button, Visibility.Hidden);
            tile.Button = button;
            button.Click += delegate { OnTile(tile); };
            AddOwned(button);
            TextBlock caption = new TextBlock
            {
                Text = tile.CaptionText ?? tile.Label.Replace(" ", "\n"),
                FontSize = 7, Width = 44, Height = 28,
                Margin = new Thickness(x, 60, 0, 0), TextAlignment = TextAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Foreground = captionBrush,
                IsHitTestVisible = false, Visibility = Visibility.Hidden
            };
            tile.Caption = caption;
            AddOwned(caption);
            tiles.Add(tile);
        }

        private void AddOwned(UIElement element)
        {
            menu.Children.Add(element);
            owned.Add(element);
        }

        // PERF-02 (Units 0.1.77.7): S1 run-20261127-172740 frame 5627 took 243.1 ms when this handler ran, with only 8.9 ms
        // of logged Byzantine rows. tab-click times the whole handler, tab-native the game's own calls inside it (sub-mode,
        // tab report and build-screen setup), so the difference is ours; rows only at 2 ms or more (FramePhases).
        private void OnByzantineClick(object sender, RoutedEventArgs args)
        {
            long phase = ByzantineStartupArt.FramePhases.Start();
            try { ByzantineClick(); }
            finally { ByzantineStartupArt.FramePhases.End("tab-click", phase, "tab=byzantine"); }
        }

        private void ByzantineClick()
        {
            MainViewModel vm = ViewModel();
            if (vm == null || !vm.IsMapEditorMode || vm.MEMode != 1) return;
            bool wasActive = ByzantineEditorMenuApi.IsActive;
            foreach (RadioButton stockTab in stockTabs) stockTab.IsChecked = false;
            byzantineTab.IsChecked = true;
            bool screenChanged;
            long native = ByzantineStartupArt.FramePhases.Start();
            try
            {
                vm.SubMode = 51; // Native eight-slot Bedouin screen; our buttons own the troop panel.
                EditorDirector.instance?.reportSubModeTabChange(51);
                screenChanged = hud.SetupNewBuildScreen(20);
            }
            finally { ByzantineStartupArt.FramePhases.End("tab-native", native, "tab=byzantine"); }
            // Native troop tabs start this transition after changing screens. Switching from
            // Bedouin also changes our panel contents while retaining native screen 20.
            // Sound quarantine (recipe ff3cefd2 "quiet-ui"): the native page animation without its sound.
            if (screenChanged || !wasActive) ByzantineAudioQuarantine.QuietPageTransition.Begin(hud);
            // The game may reselect its Bedouin radio while preparing screen 20. Reassert our
            // tab after setup; assigning IsChecked does not invoke either tab's Click handler.
            foreach (RadioButton stockTab in stockTabs) stockTab.IsChecked = false;
            byzantineTab.IsChecked = true;
            Update();
        }

        private void OnStockTabClick(object sender, RoutedEventArgs args)
        {
            // PERF-02 (Units 0.1.77.7): our share of a stock troop tab click; the game's own handler for that tab is not ours
            // to time, so the S1 stock-tab baseline is the frame time itself.
            long phase = ByzantineStartupArt.FramePhases.Start();
            try
            {
                if (byzantineTab != null) byzantineTab.IsChecked = false;
                ByzantineEditorMenuApi.SetActive(false);
                placement.Sync(false);
                // Let the next Unity update observe the page chosen by the native Click handler.
                // It will release only the attached visibility property we own.
            }
            finally { ByzantineStartupArt.FramePhases.End("tab-click", phase, "tab=stock"); }
        }

        private void OnTile(Tile tile)
        {
            if (!ByzantineEditorMenuApi.IsActive || !Ready(tile)) return;
            if (tile.Variant != null) { Place(tile.Variant); return; }
            var action = ByzantineEditorMenuApi.GetExternal(tile.Key);
            if (!Ready(action, tile.Key)) return;
            try
            {
                if (!action.TryArm())
                    LogOnce("arm:" + tile.Key, tile.Label + " did not arm; exact placement is unavailable.");
            }
            catch (Exception ex) { LogOnce("action:" + tile.Key, tile.Label + " could not arm: " + ex.Message); }
        }

        private bool Ready(Tile tile)
        {
            if (tile.Variant != null) return UnitSprites.Covers(tile.Variant);
            return Ready(ByzantineEditorMenuApi.GetExternal(tile.Key), tile.Key);
        }

        private void RefreshExternalIcon(Tile tile)
        {
            if (tile.Variant != null) return;
            string path = ByzantineEditorMenuApi.GetExternal(tile.Key)?.IconPath;
            if (string.Equals(path, tile.ExternalIconPath, StringComparison.Ordinal)) return;
            tile.ExternalIconPath = path;
            // A bridge may supply a final 44x55 icon. Source button.png portraits are
            // 96x76; for those keep the committed full-body idle picture.
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) return;
            try
            {
                using (var stream = File.OpenRead(path))
                {
                    byte[] header = new byte[24];
                    if (stream.Read(header, 0, header.Length) != header.Length ||
                        header[0] != 137 || header[1] != 80 || header[2] != 78 || header[3] != 71 ||
                        header[16] != 0 || header[17] != 0 || header[18] != 0 || header[19] != 44 ||
                        header[20] != 0 || header[21] != 0 || header[22] != 0 || header[23] != 55) return;
                }
                ImageSource icon = ViewModel()?.LoadImageFile(File.ReadAllBytes(path));
                if (icon != null)
                {
                    PropEx.SetSprite1(tile.Button, icon);
                    PropEx.SetSprite2(tile.Button, icon);
                }
            }
            catch (Exception ex) { LogOnce("external-icon:" + tile.Key, tile.Label + " icon failed: " + ex.Message); }
        }

        private bool Ready(ByzantineEditorMenuApi.ExternalAction action, string key)
        {
            if (action == null) return false;
            try { return action.Ready(); }
            catch (Exception ex) { LogOnce("ready:" + key, key + " availability failed: " + ex.Message); return false; }
        }

        private bool Place(UnitVariant variant)
        {
            try
            {
                if (!ByzantineEditorMenuApi.IsActive || EditorDirector.instance == null ||
                    !UnitSprites.Covers(variant)) return false;
                var mapper = (global::Enums.eMappers)variant.Mapper;
                placement.Arm(variant, () => EditorDirector.instance.placeBuildingInteraction(mapper));
                bool armed = ReferenceEquals(placement.ArmedVariant, variant);
                if (!armed) LogOnce("arm:" + variant.Index, variant.DisplayName + " editor tool did not arm.");
                return armed;
            }
            catch (Exception ex)
            {
                LogOnce("action:" + variant.Index, variant.DisplayName + " could not arm: " + ex.Message);
                return false;
            }
        }

        private ImageSource LoadAsset(string name)
        {
            string path = System.IO.Path.Combine(assetsDirectory, name);
            if (!File.Exists(path)) { LogOnce("asset:" + name, "Editor menu asset missing: " + path); return null; }
            try { return ReadMenuImage(ViewModel(), path); }
            catch (Exception ex) { LogOnce("asset:" + name, "Editor menu asset failed: " + ex.Message); return null; }
        }

        private void SyncStockButtons(bool customActive)
        {
            if (customActive == stockHidden) return;
            for (int i = 0; i < stock.Length; i++)
            {
                if (stock[i] == null) continue;
                if (customActive)
                    stockButtonVisibilityBeforeCustom[i] = PropEx.GetButtonVisibility(stock[i]);
                PropEx.SetButtonVisibility(stock[i], customActive
                    ? Visibility.Hidden : stockButtonVisibilityBeforeCustom[i]);
            }
            stockHidden = customActive;
        }

        private void ReleaseStockButtons()
        {
            if (!stockHidden) return;
            // The HUD is detaching. Restore the attached property captured immediately before
            // our tab hid it; native Button.Visibility remains entirely the game's responsibility.
            SyncStockButtons(false);
        }

        private void Hide()
        {
            ByzantineEditorMenuApi.SetActive(false);
            ReleaseStockButtons();
            if (byzantineTab != null) byzantineTab.Visibility = Visibility.Hidden;
            foreach (Tile tile in tiles)
            {
                tile.Button.Visibility = Visibility.Hidden;
                PropEx.SetButtonVisibility(tile.Button, Visibility.Hidden);
                tile.Caption.Visibility = Visibility.Hidden;
            }
        }

        private void Detach()
        {
            ByzantineEditorMenuApi.SetAvailable(false);
            Hide();
            foreach (RadioButton stockTab in stockTabs) stockTab.Click -= OnStockTabClick;
            stockTabs.Clear();
            if (byzantineTab != null)
            {
                byzantineTab.Click -= OnByzantineClick;
                tabs?.Children.Remove(byzantineTab);
            }
            if (menu != null) foreach (UIElement element in owned) menu.Children.Remove(element);
            owned.Clear();
            tiles.Clear();
            for (int i = 0; i < stock.Length; i++) stock[i] = null;
            hud = null;
            menu = null;
            captionBrush = disabledBrush = null;
            tabs = null;
            byzantineTab = bedouinTab = null;
            stockHidden = false;
        }

        private void LogOnce(string key, string message)
        {
            if (loggedOnce.Add(key)) log.LogWarning(message);
        }
    }
}
