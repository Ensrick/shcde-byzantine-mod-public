using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;

namespace ByzantinePreview
{
    /// <summary>
    /// Map Editor buttons that place our preview units. A button arms the editor's own unit tool for the
    /// stock unit that carries ours, exactly as that unit's tile on the Units tab does
    /// (EditorDirector.placeBuildingInteraction with its MAPPER_PEOPLE_* mapper, which placeEditorTroop
    /// turns into MainControls action 7). The Hoplite button additionally arms an exact editor
    /// placement scope; ordinary Pikemen keep their own sprites. The panel sits where the Expansion
    /// mod's "+ Custom" editor panel was: a
    /// "Preview" toggle with the unit buttons above it, on the editor's European, Arabian and Bedouin troop
    /// tabs. Technique from ranger-sprite-prototype/ui-research/RangerHudAdapter.cs. Unity thread only; a
    /// failure logs once and removes the panel, never the sprite preview.
    /// </summary>
    internal sealed class EditorButtons
    {
        internal sealed class Entry
        {
            internal Entry(string label, string carrier, global::Enums.eMappers mapper, string iconPath)
            {
                Label = label; Carrier = carrier; Mapper = mapper; IconPath = iconPath;
            }

            internal string Label { get; }
            internal string Carrier { get; }
            internal global::Enums.eMappers Mapper { get; }
            internal string IconPath { get; }
        }

        // The Expansion mod's editor panel geometry (RangerHudAdapter.AttachMain, HobilarUiPolicy).
        private const float ToggleLeft = 278, ToggleTop = 112, PanelLeft = 284, PanelTop = 44, PanelHeight = 65;
        private const float ButtonWidth = 56, ButtonHeight = 57, ButtonStep = 60;
        // MainViewModel.Instance creates the view model when it does not exist yet; the buttons only
        // ever read the game's own one, through its backing field.
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly List<Entry> entries;
        private readonly HoplitePlacement hoplites;
        private readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private HUD_Main attached;
        private Grid root, panel;
        private Button toggle;
        private bool expanded = true, failed, previewPanelWasVisible;

        internal EditorButtons(ManualLogSource log, List<Entry> entries, HoplitePlacement hoplites)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.entries = entries ?? throw new ArgumentNullException(nameof(entries));
            this.hoplites = hoplites;
        }

        /// <summary>Each frame: attach to the current editor HUD, show the panel on the troop tabs.</summary>
        internal void Update(bool unifiedMenuRegistered = false)
        {
            if (failed) return;
            try
            {
                // The ByzantineUnits troop strip owns the placement controls once it accepts
                // the exact callbacks. Keep this old panel only as the optional-plugin fallback.
                if (unifiedMenuRegistered)
                {
                    if (toggle != null) toggle.Visibility = Visibility.Hidden;
                    if (panel != null) panel.Visibility = Visibility.Hidden;
                    previewPanelWasVisible = false;
                    return;
                }
                if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModel();
                if (vm == null)
                {
                    hoplites?.Sync(false);
                    SpriteSwap.CancelHopliteCelebratePreview();
                    previewPanelWasVisible = false;
                    return;
                }
                if (vm.HUDmain != null && !ReferenceEquals(vm.HUDmain, attached)) Attach(vm.HUDmain);
                if (toggle == null)
                {
                    hoplites?.Sync(false);
                    SpriteSwap.CancelHopliteCelebratePreview();
                    previewPanelWasVisible = false;
                    return;
                }
                bool show = vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1 && IsTroopTab(vm.SubMode, vm.buildScreenID);
                hoplites?.Sync(show);
                bool panelVisible = show && expanded;
                if (previewPanelWasVisible && !panelVisible) SpriteSwap.CancelHopliteCelebratePreview();
                previewPanelWasVisible = panelVisible;
                toggle.Visibility = show ? Visibility.Visible : Visibility.Hidden;
                toggle.Content = (expanded ? "- " : "+ ") + "Preview";
                panel.Visibility = panelVisible ? Visibility.Visible : Visibility.Hidden;
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Editor preview buttons failed and were removed; the sprite preview keeps working. " + ex);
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
            toggle = MakeButton("- Preview", 76, 20);
            toggle.FontSize = 11;
            toggle.Margin = new Thickness(ToggleLeft, ToggleTop, 0, 0);
            toggle.Click += delegate { expanded = !expanded; };
            bool hasHoplite = hoplites != null && entries.Exists(e => e.Label == "Hoplite");
            panel = new Grid
            {
                Width = 4 + ButtonStep * (entries.Count + (hasHoplite ? 1 : 0)), Height = PanelHeight,
                Margin = new Thickness(PanelLeft, PanelTop, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(248, 35, 42, 30)),
                Visibility = Visibility.Hidden
            };
            var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(4) };
            foreach (Entry entry in entries)
            {
                Button button = MakeUnitButton(entry);
                Entry placed = entry;
                button.Click += delegate { Place(placed); };
                row.Children.Add(button);
            }
            if (hasHoplite)
            {
                Button victory = MakeButton("Cheer", ButtonWidth, ButtonHeight);
                victory.Visibility = Visibility.Visible;
                victory.Margin = new Thickness(0, 0, ButtonStep - ButtonWidth, 0);
                victory.Click += delegate { PreviewVictory(); };
                row.Children.Add(victory);
            }
            panel.Children.Add(row);
            Panel.SetZIndex(toggle, 100);
            Panel.SetZIndex(panel, 100);
            root.Children.Add(toggle);
            root.Children.Add(panel);
            if (loggedOnce.Add("attached"))
                log.LogInfo($"Map Editor preview buttons ready on the troop tabs: {string.Join(", ", entries.ConvertAll(e => e.Label))}.");
        }

        private void Detach()
        {
            SpriteSwap.CancelHopliteCelebratePreview();
            previewPanelWasVisible = false;
            hoplites?.Sync(false);
            if (root != null)
            {
                if (toggle != null) root.Children.Remove(toggle);
                if (panel != null) root.Children.Remove(panel);
            }
            root = panel = null;
            toggle = null;
            attached = null;
        }

        /// <summary>Arms the editor's unit tool for the carrier, as its Units-tab tile does.</summary>
        private void Place(Entry entry)
        {
            try
            {
                SpriteSwap.CancelHopliteCelebratePreview();
                MainViewModel vm = ViewModel();
                if (vm == null || !vm.IsMapEditorMode || EditorDirector.instance == null) return;
                if (entry.Label == "Hoplite")
                {
                    if (hoplites == null) return;
                    hoplites.Arm(() => EditorDirector.instance.placeBuildingInteraction(entry.Mapper));
                }
                else EditorDirector.instance.placeBuildingInteraction(entry.Mapper);
                bool armed = entry.Label == "Hoplite" ? hoplites.IsArmed :
                    MainControls.instance != null && MainControls.instance.CurrentAction == 7 &&
                    MainControls.instance.CurrentSubAction == (int)entry.Mapper;
                if (loggedOnce.Add("place:" + entry.Label))
                    log.LogInfo($"{entry.Label} button: the editor's {entry.Carrier} tool ({entry.Mapper}) " +
                        (armed ? "is armed; click the map to place." : "did not arm (the game may be paused)."));
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add("error:" + entry.Label))
                    log.LogWarning($"{entry.Label} button could not arm the editor's {entry.Carrier} tool: {ex.Message}");
            }
        }

        private void PreviewVictory()
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || !vm.IsMapEditorMode || !vm.Show_HUD_Main || vm.MEMode != 1 ||
                    !IsTroopTab(vm.SubMode, vm.buildScreenID) || !expanded || hoplites == null) return;
                SpriteSwap.PreviewHopliteCelebrate();
            }
            catch (Exception ex)
            {
                SpriteSwap.CancelHopliteCelebratePreview();
                if (loggedOnce.Add("victory-preview-error"))
                    log.LogWarning("Hoplite victory preview could not start: " + ex.Message);
            }
        }

        private static Button MakeButton(string label, float width, float height)
        {
            return new Button
            {
                Content = label, Width = width, Height = height, FontSize = 14,
                Padding = new Thickness(3, 1, 3, 1),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(255, 79, 91, 48)),
                Foreground = new SolidColorBrush(Color.FromArgb(255, 255, 242, 202)),
                Visibility = Visibility.Hidden
            };
        }

        /// <summary>A 56 x 57 tile like the native building buttons: our portrait over the unit's name.</summary>
        private Button MakeUnitButton(Entry entry)
        {
            Button button = MakeButton(entry.Label, ButtonWidth, ButtonHeight);
            button.Visibility = Visibility.Visible;
            button.Margin = new Thickness(0, 0, ButtonStep - ButtonWidth, 0);
            ImageSource icon = LoadIcon(entry);
            if (icon == null) return button;
            var stack = new StackPanel { Orientation = Orientation.Vertical };
            stack.Children.Add(new Image { Source = icon, Width = 48, Height = 38, Stretch = Stretch.Uniform });
            stack.Children.Add(new TextBlock
            {
                Text = entry.Label, FontSize = 10, Width = 48, TextAlignment = TextAlignment.Center,
                VerticalAlignment = VerticalAlignment.Center,
                Foreground = new SolidColorBrush(Color.FromArgb(255, 255, 242, 202))
            });
            button.Content = stack;
            return button;
        }

        private ImageSource LoadIcon(Entry entry)
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || entry.IconPath == null || !File.Exists(entry.IconPath)) return null;
                return vm.LoadImageFile(File.ReadAllBytes(entry.IconPath));
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add("icon:" + entry.Label))
                    log.LogWarning($"{entry.Label} button picture could not be loaded; the button shows its name only. {ex.Message}");
                return null;
            }
        }
    }
}
