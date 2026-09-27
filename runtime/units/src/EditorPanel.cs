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
    /// One Map Editor tab next to the native troop tabs. It displays eight Byzantine unit types
    /// inside the native 496 x 90 Bedouin strip, while preserving all stock tabs and callbacks.
    /// Exact external placement is supplied only by ByzantinePreview's registered callbacks.
    /// </summary>
    internal sealed class EditorPanel
    {
        private sealed class Tile
        {
            internal string Key, Label, ArtKey;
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
        private Button cheer;
        private Grid varangianChoices;
        private bool stockHidden, choosingVarangian, failed;

        internal EditorPanel(ManualLogSource logger, UnitPlacement unitPlacement, string unitsDirectory)
        {
            log = logger ?? throw new ArgumentNullException(nameof(logger));
            placement = unitPlacement ?? throw new ArgumentNullException(nameof(unitPlacement));
            if (unitsDirectory == null) throw new ArgumentNullException(nameof(unitsDirectory));
            assetsDirectory = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(unitsDirectory), "assets");
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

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
                byzantineTab.Visibility = editor && bedouinTab.Visibility == Visibility.Visible
                    ? Visibility.Visible : Visibility.Hidden;
                bool active = editor && byzantineTab.IsChecked == true &&
                    vm.SubMode == 51 && vm.buildScreenID == 20;
                ByzantineEditorMenuApi.SetActive(active);
                SyncStockButtons(active);
                placement.Sync(active);
                if (!active) choosingVarangian = false;
                foreach (Tile tile in tiles)
                {
                    RefreshExternalIcon(tile);
                    bool available = Ready(tile);
                    bool show = active && !choosingVarangian;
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
                if (varangianChoices != null)
                    varangianChoices.Visibility = active && choosingVarangian ? Visibility.Visible : Visibility.Hidden;
                if (cheer != null)
                {
                    var action = ByzantineEditorMenuApi.GetAuxiliary("byzantine:hoplite:cheer");
                    cheer.Visibility = active && !choosingVarangian ? Visibility.Visible : Visibility.Hidden;
                    cheer.IsEnabled = active && !choosingVarangian && Ready(action, "cheer");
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
                Internal("byzantine:vanguard", "Vanguard", "vanguard"),
                Internal("byzantine:sentinel", "Sentinel", "sentinel"),
                Internal("byzantine:varangian", "Varangian", "varangian"),
                Internal("byzantine:fire_siphoner", "Fire Siphoner", "fire_siphoner"),
                Internal("byzantine:icon_bearer", "Icon Bearer", "icon_bearer"),
                External("byzantine:border_rider", "Border Rider", "border_rider"),
                Internal("byzantine:cataphract", "Cataphract", "cataphract")
            };
            for (int i = 0; i < ordered.Length; i++) AddTile(ordered[i], i);
            AddCheer();
            AddVarangianChoices();
            ByzantineEditorMenuApi.SetAvailable(true);
            if (loggedOnce.Add("attached"))
                log.LogInfo("Place Byzantine Troops tab attached: eight unit types, native Bedouin row. " +
                    "External tiles require exact placement callbacks.");
        }

        private static Tile External(string key, string label, string artKey) =>
            new Tile { Key = key, Label = label, ArtKey = artKey };

        private static Tile Internal(string key, string label, string artKey)
        {
            foreach (UnitVariant candidate in UnitCatalog.Variants)
                if (candidate.Key == key)
                    return new Tile { Key = key, Label = label, ArtKey = artKey, Variant = candidate };
            throw new InvalidOperationException("Missing catalog unit type: " + key);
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
            // Bedouin buttons are 55 high. Eight 50-pixel pictures at 53-pixel pitch fit in 496.
            int x = 4 + 53 * index;
            Button button = new Button
            {
                Width = 50, Height = 55, Margin = new Thickness(x, 2, 0, 0),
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
                Text = tile.Label.Replace(" ", "\n"), FontSize = 8, Width = 50, Height = 28,
                Margin = new Thickness(x, 60, 0, 0), TextAlignment = TextAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Foreground = captionBrush,
                IsHitTestVisible = false, Visibility = Visibility.Hidden
            };
            tile.Caption = caption;
            AddOwned(caption);
            tiles.Add(tile);
        }

        private void AddCheer()
        {
            cheer = new Button
            {
                Content = "Cheer", Width = 46, Height = 26, FontSize = 10,
                Margin = new Thickness(426, 54, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(255, 82, 68, 47)),
                Foreground = captionBrush,
                ToolTip = "Preview the Hoplite victory animation", Visibility = Visibility.Hidden,
                IsEnabled = false
            };
            cheer.Click += delegate
            {
                var action = ByzantineEditorMenuApi.GetAuxiliary("byzantine:hoplite:cheer");
                if (!ByzantineEditorMenuApi.IsActive || !Ready(action, "cheer")) return;
                try { action.TryArm(); }
                catch (Exception ex) { LogOnce("cheer-action", "Hoplite Cheer failed: " + ex.Message); }
            };
            AddOwned(cheer);
        }

        private void AddVarangianChoices()
        {
            varangianChoices = new Grid
            {
                Width = 380, Height = 78, Margin = new Thickness(34, 4, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(248, 48, 38, 29)),
                Visibility = Visibility.Hidden
            };
            varangianChoices.Children.Add(new TextBlock
            {
                Text = "Varangian loadout", FontSize = 11, Foreground = captionBrush,
                Margin = new Thickness(10, 3, 0, 0), HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top
            });
            string[] labels = { "Danish axe", "Sword + shield", "One-hand axe" };
            int option = 0;
            foreach (UnitVariant variant in UnitCatalog.Variants)
            {
                if (variant.Key != "byzantine:varangian") continue;
                int index = option++;
                Button button = new Button
                {
                    Content = labels[index], Width = 105, Height = 35, FontSize = 10,
                    Margin = new Thickness(10 + index * 111, 29, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Background = new SolidColorBrush(Color.FromArgb(255, 88, 73, 50)),
                    Foreground = captionBrush,
                    IsEnabled = UnitSprites.Covers(variant)
                };
                UnitVariant selected = variant;
                button.Click += delegate { Place(selected); choosingVarangian = false; Update(); };
                varangianChoices.Children.Add(button);
            }
            if (option != 3) throw new InvalidOperationException("Expected three Varangian loadouts.");
            Button back = new Button
            {
                Content = "X", Width = 25, Height = 23, FontSize = 13,
                Margin = new Thickness(348, 2, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top
            };
            back.Click += delegate { choosingVarangian = false; Update(); };
            varangianChoices.Children.Add(back);
            AddOwned(varangianChoices);
        }

        private void AddOwned(UIElement element)
        {
            menu.Children.Add(element);
            owned.Add(element);
        }

        private void OnByzantineClick(object sender, RoutedEventArgs args)
        {
            MainViewModel vm = ViewModel();
            if (vm == null || !vm.IsMapEditorMode || vm.MEMode != 1) return;
            foreach (RadioButton stockTab in stockTabs) stockTab.IsChecked = false;
            byzantineTab.IsChecked = true;
            vm.SubMode = 51; // Native eight-slot Bedouin screen; our buttons own the strip.
            EditorDirector.instance?.reportSubModeTabChange(51);
            hud.SetupNewBuildScreen(20);
            // The game may reselect its Bedouin radio while preparing screen 20. Reassert our
            // tab after setup; assigning IsChecked does not invoke either tab's Click handler.
            foreach (RadioButton stockTab in stockTabs) stockTab.IsChecked = false;
            byzantineTab.IsChecked = true;
            choosingVarangian = false;
            Update();
        }

        private void OnStockTabClick(object sender, RoutedEventArgs args)
        {
            choosingVarangian = false;
            if (byzantineTab != null) byzantineTab.IsChecked = false;
            ByzantineEditorMenuApi.SetActive(false);
            placement.Sync(false);
            // Let the next Unity update observe the page chosen by the native Click handler.
            // It will release only the attached visibility property we own.
        }

        private void OnTile(Tile tile)
        {
            if (!ByzantineEditorMenuApi.IsActive || !Ready(tile)) return;
            if (tile.Key == "byzantine:varangian")
            {
                choosingVarangian = true;
                Update();
                return;
            }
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
            if (tile.Variant != null)
            {
                if (tile.Key != "byzantine:varangian") return UnitSprites.Covers(tile.Variant);
                foreach (UnitVariant variant in UnitCatalog.Variants)
                    if (variant.Key == tile.Key && UnitSprites.Covers(variant)) return true;
                return false;
            }
            return Ready(ByzantineEditorMenuApi.GetExternal(tile.Key), tile.Key);
        }

        private void RefreshExternalIcon(Tile tile)
        {
            if (tile.Variant != null) return;
            string path = ByzantineEditorMenuApi.GetExternal(tile.Key)?.IconPath;
            if (string.Equals(path, tile.ExternalIconPath, StringComparison.Ordinal)) return;
            tile.ExternalIconPath = path;
            // A bridge may supply a final framed 50x55 icon. Source button.png portraits are
            // 96x76; for those keep the committed, proportion-correct native-size crop.
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) return;
            try
            {
                using (var stream = File.OpenRead(path))
                {
                    byte[] header = new byte[24];
                    if (stream.Read(header, 0, header.Length) != header.Length ||
                        header[0] != 137 || header[1] != 80 || header[2] != 78 || header[3] != 71 ||
                        header[19] != 50 || header[23] != 55) return;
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
            try { return ViewModel()?.LoadImageFile(File.ReadAllBytes(path)); }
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
            if (cheer != null) cheer.Visibility = Visibility.Hidden;
            if (varangianChoices != null) varangianChoices.Visibility = Visibility.Hidden;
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
            cheer = null;
            varangianChoices = null;
            choosingVarangian = false;
            stockHidden = false;
        }

        private void LogOnce(string key, string message)
        {
            if (loggedOnce.Add(key)) log.LogWarning(message);
        }
    }
}
