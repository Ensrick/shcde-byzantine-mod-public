using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;

namespace StrongholdStaticPreview
{
    internal sealed class StoneEditorButtons
    {
        private const float ToggleLeft = 278, ToggleTop = 112, PanelLeft = 284, PanelTop = 44;
        private const float ButtonWidth = 56, ButtonHeight = 57, ButtonStep = 60;
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private static readonly (string Label, global::Enums.eMappers Mapper, string File)[] ArchViews =
        {
            ("NE", global::Enums.eMappers.MAPPER_RUINS1, "arch_ne.png"),
            ("SE", global::Enums.eMappers.MAPPER_RUINS2, "arch_se.png"),
            ("SW", global::Enums.eMappers.MAPPER_RUINS3, "arch_sw.png"),
            ("NW", global::Enums.eMappers.MAPPER_RUINS4, "arch_nw.png")
        };

        private readonly ManualLogSource log;
        private readonly string assets;
        private readonly HashSet<string> logged = new HashSet<string>(StringComparer.Ordinal);
        private HUD_Main attached;
        private Grid root, panel;
        private Button archToggle;
        private int active;
        private bool failed;

        internal bool VisibleOnRuinsTab => archToggle != null && panel != null && active == 1 &&
            archToggle.Visibility == Visibility.Visible && panel.Visibility == Visibility.Visible;

        internal StoneEditorButtons(ManualLogSource logger, string directory)
        {
            log = logger;
            assets = System.IO.Path.Combine(directory, "assets");
        }

        internal void Update()
        {
            if (failed) return;
            try
            {
                if (viewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModel();
                if (vm == null) return;
                if (vm.HUDmain != null && !ReferenceEquals(vm.HUDmain, attached)) Attach(vm.HUDmain);
                if (archToggle == null) return;
                bool show = IsRuinsTab(vm);
                archToggle.Visibility = show ? Visibility.Visible : Visibility.Hidden;
                archToggle.Content = (active == 1 ? "- " : "+ ") + "Arch";
                panel.Visibility = show && active == 1 ? Visibility.Visible : Visibility.Hidden;
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Stone arch editor buttons failed; in-world art may still work. " + ex);
                try { Detach(); } catch (Exception) { }
            }
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

        private static bool IsRuinsTab(MainViewModel vm) => vm.IsMapEditorMode && vm.Show_HUD_Main &&
            vm.MEMode == 1 && vm.SubMode == 27 &&
            (vm.buildScreenID == 15 || vm.buildScreenID == 17 ||
             vm.buildScreenID == 18 || vm.buildScreenID == 21);

        internal void ShowArchForAudit() => active = 1;

        internal bool ArmForAudit(int index) => index >= 0 && index < ArchViews.Length &&
            Place(ArchViews[index].Mapper);

        private void Attach(HUD_Main hud)
        {
            Detach();
            attached = hud;
            root = hud.FindName("LayoutRoot") as Grid
                ?? throw new InvalidOperationException("HUD_Main.LayoutRoot was not found.");
            archToggle = MakeButton("+ Arch", 90, 20);
            archToggle.FontSize = 11;
            archToggle.Margin = new Thickness(ToggleLeft, ToggleTop, 0, 0);
            archToggle.Click += delegate { active = active == 1 ? 0 : 1; };
            panel = new Grid
            {
                Width = 4 + ButtonStep * ArchViews.Length, Height = 65,
                Margin = new Thickness(PanelLeft, PanelTop, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top,
                Background = new SolidColorBrush(Color.FromArgb(248, 35, 42, 30)),
                Visibility = Visibility.Hidden
            };
            panel.Children.Add(MakeRow(ArchViews));
            Panel.SetZIndex(archToggle, 100);
            Panel.SetZIndex(panel, 100);
            root.Children.Add(archToggle);
            root.Children.Add(panel);
            if (logged.Add("attached")) log.LogInfo("Arch buttons attached to the Map Editor Ruins tab.");
        }

        private StackPanel MakeRow((string Label, global::Enums.eMappers Mapper, string File)[] views)
        {
            var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(4) };
            foreach (var view in views)
            {
                var button = MakeViewButton(view.Label, view.File);
                global::Enums.eMappers mapper = view.Mapper;
                button.Click += delegate { Place(mapper); };
                row.Children.Add(button);
            }
            return row;
        }

        private void Detach()
        {
            if (root != null)
            {
                if (archToggle != null) root.Children.Remove(archToggle);
                if (panel != null) root.Children.Remove(panel);
            }
            root = panel = null;
            archToggle = null;
            attached = null;
        }

        private bool Place(global::Enums.eMappers mapper)
        {
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null || !IsRuinsTab(vm) || EditorDirector.instance == null) return false;
                EditorDirector.instance.placeBuildingInteraction(mapper);
                bool armed = MainControls.instance != null && MainControls.instance.CurrentAction == 5;
                if (logged.Add("place:" + mapper))
                    log.LogInfo("Ruins preview button: native " + mapper +
                        (armed ? " tool armed; click the map to place." : " tool did not arm."));
                return armed;
            }
            catch (Exception ex)
            {
                if (logged.Add("error:" + mapper)) log.LogWarning("Ruins preview placement failed: " + ex);
                return false;
            }
        }

        private static Button MakeButton(string label, float width, float height) => new Button
        {
            Content = label, Width = width, Height = height, FontSize = 14,
            Padding = new Thickness(3, 1, 3, 1),
            HorizontalAlignment = HorizontalAlignment.Left,
            VerticalAlignment = VerticalAlignment.Top,
            Background = new SolidColorBrush(Color.FromArgb(255, 79, 91, 48)),
            Foreground = new SolidColorBrush(Color.FromArgb(255, 255, 242, 202)),
            Visibility = Visibility.Hidden
        };

        private Button MakeViewButton(string label, string file)
        {
            Button button = MakeButton(label, ButtonWidth, ButtonHeight);
            button.Visibility = Visibility.Visible;
            button.Margin = new Thickness(0, 0, ButtonStep - ButtonWidth, 0);
            try
            {
                MainViewModel vm = ViewModel();
                string path = System.IO.Path.Combine(assets, file);
                if (vm == null || !File.Exists(path)) return button;
                ImageSource icon = vm.LoadImageFile(File.ReadAllBytes(path));
                var stack = new StackPanel { Orientation = Orientation.Vertical };
                stack.Children.Add(new Image { Source = icon, Width = 48, Height = 38, Stretch = Stretch.Uniform });
                stack.Children.Add(new TextBlock
                {
                    Text = label, FontSize = 10, Width = 48,
                    TextAlignment = TextAlignment.Center, VerticalAlignment = VerticalAlignment.Center,
                    Foreground = new SolidColorBrush(Color.FromArgb(255, 255, 242, 202))
                });
                button.Content = stack;
            }
            catch (Exception ex)
            {
                if (logged.Add("icon:" + label)) log.LogWarning("Stone Arch button icon failed: " + ex.Message);
            }
            return button;
        }
    }
}
