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
    /// The Map Editor's "Byzantine" group: one button per unit and per Varangian loadout, on the
    /// European, Arabian and Bedouin troop tabs. A button arms the editor's own tool for the carrier
    /// exactly as the carrier's tile does (EditorDirector.placeBuildingInteraction, which
    /// placeEditorTroop turns into MainControls action 7), inside our placement scope, so the unit
    /// is placed by the native PlaceMapperItem and tagged by its global ID. Technique from
    /// ByzantinePreview's committed EditorButtons and the Expansion mod's RangerHudAdapter.
    ///
    /// Layout, in HUD_Main.LayoutRoot coordinates (914 x 306; the stock HUD starts at y 140): the
    /// toggle sits at x 192-274, y 112-132, left of ByzantinePreview's "Preview" toggle (x 278-354)
    /// and the Expansion mod's "+ Custom" toggle (same place); the 2 x 4 grid sits at x 2-274,
    /// y 0-110, left of their panels (x 284 onwards, y 44-109). Unity thread only; a failure logs
    /// once and removes the group, never the sprite route.
    /// </summary>
    internal sealed class EditorPanel
    {
        private const float ToggleLeft = 192, ToggleTop = 112, ToggleWidth = 82, ToggleHeight = 20;
        private const float PanelLeft = 2, PanelTop = 0, Columns = 4;
        private const float ButtonWidth = 64, ButtonHeight = 50, CellWidth = 67, CellHeight = 53;
        // MainViewModel.Instance creates the view model when it does not exist yet; only the game's
        // own one is ever read, through its backing field.
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private static readonly Color PanelColour = Color.FromArgb(240, 38, 24, 46);
        private static readonly Color ButtonColour = Color.FromArgb(255, 86, 50, 96);
        private static readonly Color ArmedColour = Color.FromArgb(255, 150, 104, 40);
        private static readonly Color TextColour = Color.FromArgb(255, 255, 242, 202);
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly string unitsDirectory;
        private readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<(UnitVariant Variant, Button Button)> buttons = new List<(UnitVariant, Button)>();
        private SolidColorBrush buttonBrush, armedBrush;
        private HUD_Main attached;
        private Grid root, panel;
        private Button toggle;
        private UnitVariant shownArmed;
        private bool expanded = true, failed;

        internal EditorPanel(ManualLogSource log, UnitPlacement placement, string unitsDirectory)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            this.unitsDirectory = unitsDirectory ?? throw new ArgumentNullException(nameof(unitsDirectory));
        }

        /// <summary>Each frame: attach to the current editor HUD and show the group on the troop tabs.</summary>
        internal void Update()
        {
            if (failed) return;
            try
            {
                if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModel();
                if (vm == null) { placement.Sync(false); return; }
                if (vm.HUDmain != null && !ReferenceEquals(vm.HUDmain, attached)) Attach(vm.HUDmain);
                if (toggle == null) { placement.Sync(false); return; }
                bool show = vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1 && IsTroopTab(vm.SubMode, vm.buildScreenID);
                placement.Sync(show);
                toggle.Visibility = show ? Visibility.Visible : Visibility.Hidden;
                toggle.Content = (expanded ? "- " : "+ ") + "Byzantine";
                panel.Visibility = show && expanded ? Visibility.Visible : Visibility.Hidden;
                UnitVariant armed = placement.ArmedVariant;
                if (!ReferenceEquals(armed, shownArmed))
                {
                    shownArmed = armed;
                    foreach ((UnitVariant variant, Button button) in buttons)
                        button.Background = ReferenceEquals(variant, armed) ? armedBrush : buttonBrush;
                }
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Byzantine editor buttons failed and were removed; tagged units keep their art. " + ex);
                try { Detach(); } catch (Exception) { }
            }
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

        /// <summary>The stock troop tabs (HUD_Main.NewBuildScreenMETroops, ...MEArabTroops, ...MEBEdouin).</summary>
        private static bool IsTroopTab(int subMode, int buildScreenId) =>
            (subMode == 26 && buildScreenId == 16) || (subMode == 29 && buildScreenId == 12) ||
            (subMode == 51 && buildScreenId == 20);

        private void Attach(HUD_Main hud)
        {
            Detach();
            attached = hud;
            root = hud.FindName("LayoutRoot") as Grid ?? throw new InvalidOperationException("HUD_Main.LayoutRoot was not found.");
            buttonBrush = new SolidColorBrush(ButtonColour);
            armedBrush = new SolidColorBrush(ArmedColour);
            toggle = MakeButton("- Byzantine", ToggleWidth, ToggleHeight);
            toggle.FontSize = 11;
            toggle.Margin = new Thickness(ToggleLeft, ToggleTop, 0, 0);
            toggle.Click += delegate { expanded = !expanded; };
            int rows = (UnitCatalog.Variants.Length + (int)Columns - 1) / (int)Columns;
            panel = new Grid
            {
                Width = 4 + CellWidth * Columns, Height = 4 + CellHeight * rows,
                Margin = new Thickness(PanelLeft, PanelTop, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(PanelColour),
                Visibility = Visibility.Hidden
            };
            var grid = new WrapPanel { Orientation = Orientation.Horizontal, Width = CellWidth * Columns, Margin = new Thickness(2) };
            buttons.Clear();
            var ready = new List<string>();
            var missing = new List<string>();
            foreach (UnitVariant variant in UnitCatalog.Variants)
            {
                bool available = UnitSprites.Covers(variant);
                Button button = MakeUnitButton(variant, available);
                UnitVariant placed = variant;
                button.Click += delegate { Place(placed); };
                grid.Children.Add(button);
                buttons.Add((variant, button));
                (available ? ready : missing).Add(variant.DisplayName);
            }
            shownArmed = null;
            panel.Children.Add(grid);
            Panel.SetZIndex(toggle, 100);
            Panel.SetZIndex(panel, 100);
            root.Children.Add(toggle);
            root.Children.Add(panel);
            if (loggedOnce.Add("attached"))
                log.LogInfo("Map Editor \"Byzantine\" buttons ready on the troop tabs. Placeable: " +
                    (ready.Count > 0 ? string.Join(", ", ready) : "none") +
                    (missing.Count > 0 ? ". Disabled until their art is installed: " + string.Join(", ", missing) : "") + ".");
        }

        private void Detach()
        {
            placement.Sync(false);
            if (root != null)
            {
                if (toggle != null) root.Children.Remove(toggle);
                if (panel != null) root.Children.Remove(panel);
            }
            root = panel = null;
            toggle = null;
            attached = null;
            buttons.Clear();
            shownArmed = null;
        }

        /// <summary>Arms the editor's tool for the carrier inside our placement scope.</summary>
        private void Place(UnitVariant variant)
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || !vm.IsMapEditorMode || EditorDirector.instance == null || !UnitSprites.Covers(variant)) return;
                var mapper = (global::Enums.eMappers)variant.Mapper;
                placement.Arm(variant, () => EditorDirector.instance.placeBuildingInteraction(mapper));
                bool armed = ReferenceEquals(placement.ArmedVariant, variant);
                if (loggedOnce.Add("place:" + variant.Index))
                    log.LogInfo($"{variant.DisplayName} button: the editor's {variant.Carrier} tool ({variant.MapperName}) " +
                        (armed ? "is armed for a tagged placement; click the map to place." : "did not arm (the game may be paused)."));
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add("error:" + variant.Index))
                    log.LogWarning($"{variant.DisplayName} button could not arm the editor's {variant.Carrier} tool: {ex.Message}");
            }
        }

        private static Button MakeButton(string label, float width, float height)
        {
            return new Button
            {
                Content = label, Width = width, Height = height, FontSize = 14,
                Padding = new Thickness(1),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(ButtonColour),
                Foreground = new SolidColorBrush(TextColour),
                Visibility = Visibility.Hidden
            };
        }

        /// <summary>A 64 x 50 tile: the unit's picture (button.png) over its name, or the name alone.</summary>
        private Button MakeUnitButton(UnitVariant variant, bool available)
        {
            Button button = MakeButton(variant.Label, ButtonWidth, ButtonHeight);
            button.Visibility = Visibility.Visible;
            button.Background = buttonBrush;
            button.Margin = new Thickness(0, 0, CellWidth - ButtonWidth, CellHeight - ButtonHeight);
            button.IsEnabled = available;
            button.Opacity = available ? 1f : 0.45f;
            var stack = new StackPanel { Orientation = Orientation.Vertical, HorizontalAlignment = HorizontalAlignment.Center };
            ImageSource icon = available ? LoadIcon(variant) : null;
            // Two 9 pt lines need about 24 px, so a two-line name gets a smaller picture.
            bool twoLines = variant.Label.IndexOf('\n') >= 0;
            if (icon != null)
                stack.Children.Add(new Image { Source = icon, Width = 40, Height = twoLines ? 22 : 30, Stretch = Stretch.Uniform });
            stack.Children.Add(new TextBlock
            {
                Text = variant.Label, FontSize = icon != null ? 9 : 10, Width = ButtonWidth - 4,
                TextAlignment = TextAlignment.Center, TextWrapping = TextWrapping.Wrap,
                VerticalAlignment = VerticalAlignment.Center,
                Foreground = new SolidColorBrush(TextColour)
            });
            button.Content = stack;
            return button;
        }

        private ImageSource LoadIcon(UnitVariant variant)
        {
            string path = System.IO.Path.Combine(System.IO.Path.Combine(unitsDirectory,
                variant.Folder.Replace('/', System.IO.Path.DirectorySeparatorChar)), "button.png");
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || !File.Exists(path)) return null;
                return vm.LoadImageFile(File.ReadAllBytes(path));
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add("icon:" + variant.Index))
                    log.LogWarning($"{variant.DisplayName} button picture could not be loaded; the button shows its name only. {ex.Message}");
                return null;
            }
        }
    }
}
