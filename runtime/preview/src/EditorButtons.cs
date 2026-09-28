using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.Collections.Generic;
using System.Reflection;

namespace ByzantinePreview
{
    /// <summary>
    /// The single legacy developer control left outside the native troop tabs. All eight Byzantine
    /// placement buttons live on the native-style tab; this control previews cheering so their
    /// motion can be compared with stock troops. Unity thread only.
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

        private const float PanelLeft = 284, PanelTop = 44, PanelHeight = 34;
        private const float ButtonWidth = 56, ButtonHeight = 27;
        // MainViewModel.Instance creates the view model when it does not exist yet; the buttons only
        // ever read the game's own one, through its backing field.
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly bool broadCheerEnabled;
        private readonly HashSet<string> loggedOnce = new HashSet<string>(StringComparer.Ordinal);
        private HUD_Main attached;
        private Grid root, panel;
        private bool failed, previewPanelWasVisible;

        internal EditorButtons(ManualLogSource log, List<Entry> entries, HoplitePlacement hoplites,
            bool broadCheerEnabled)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            if (entries == null) throw new ArgumentNullException(nameof(entries));
            this.hoplites = hoplites;
            this.broadCheerEnabled = broadCheerEnabled;
        }

        /// <summary>Each frame: attach to the current editor HUD, show the panel on the troop tabs.</summary>
        internal void Update(bool unifiedMenuRegistered = false)
        {
            if (failed) return;
            try
            {
                // The ByzantineUnits troop tab has the placement controls. This developer
                // Cheer button stays visible beside it, and beside the stock troop tabs.
                if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModel();
                if (vm == null)
                {
                    hoplites?.Sync(false);
                    StopCheer();
                    previewPanelWasVisible = false;
                    return;
                }
                if (vm.HUDmain != null && !ReferenceEquals(vm.HUDmain, attached)) Attach(vm.HUDmain);
                if (panel == null)
                {
                    hoplites?.Sync(false);
                    StopCheer();
                    previewPanelWasVisible = false;
                    return;
                }
                bool show = vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1 && IsTroopTab(vm.SubMode, vm.buildScreenID);
                hoplites?.Sync(show);
                bool panelVisible = show;
                if (previewPanelWasVisible && !panelVisible) StopCheer();
                previewPanelWasVisible = panelVisible;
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
            panel = new Grid
            {
                Width = 64, Height = PanelHeight,
                Margin = new Thickness(PanelLeft, PanelTop, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(248, 35, 42, 30)),
                Visibility = Visibility.Hidden
            };
            var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(4) };
            Button victory = MakeButton("Cheer", ButtonWidth, ButtonHeight);
            victory.Visibility = Visibility.Visible;
            victory.Click += delegate { PreviewVictory(); };
            row.Children.Add(victory);
            panel.Children.Add(row);
            Panel.SetZIndex(panel, 100);
            root.Children.Add(panel);
            if (loggedOnce.Add("attached"))
                log.LogInfo("Map Editor developer Cheer button ready on the troop tabs.");
        }

        private void Detach()
        {
            StopCheer();
            previewPanelWasVisible = false;
            hoplites?.Sync(false);
            if (root != null)
            {
                if (panel != null) root.Children.Remove(panel);
            }
            root = panel = null;
            attached = null;
        }

        private void PreviewVictory()
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || !vm.IsMapEditorMode || !vm.Show_HUD_Main || vm.MEMode != 1 ||
                    !IsTroopTab(vm.SubMode, vm.buildScreenID)) return;
                SpriteSwap.PreviewHopliteCelebrate();
                if (broadCheerEnabled) InvokeUnitsCheer("Start");
            }
            catch (Exception ex)
            {
                StopCheer();
                if (loggedOnce.Add("victory-preview-error"))
                    log.LogWarning("Developer Cheer preview could not start: " + ex.Message);
            }
        }

        private void StopCheer()
        {
            SpriteSwap.CancelHopliteCelebratePreview();
            if (broadCheerEnabled) InvokeUnitsCheer("Stop");
        }

        private void InvokeUnitsCheer(string method)
        {
            try
            {
                Assembly units = Array.Find(AppDomain.CurrentDomain.GetAssemblies(), a =>
                    string.Equals(a.GetName().Name, "ByzantineUnits", StringComparison.Ordinal));
                Type api = units?.GetType("ByzantineUnits.ByzantineCheerApi", throwOnError: false);
                api?.GetMethod(method, BindingFlags.Public | BindingFlags.Static)?.Invoke(null, null);
            }
            catch (Exception ex)
            {
                if (loggedOnce.Add("units-cheer:" + method))
                    log.LogWarning("Unit Cheer preview could not " + method.ToLowerInvariant() +
                        "; the Hoplite/Pikeman preview continues: " + ex.Message);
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

    }
}
