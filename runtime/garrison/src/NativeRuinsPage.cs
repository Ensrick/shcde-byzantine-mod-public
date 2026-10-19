using BepInEx.Logging;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;

namespace StrongholdStaticPreview
{
    internal sealed class NativeRuinsPage
    {
        private delegate void ToggleDelegate(HUD_Main hud);
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private static readonly MethodInfo nativeHoverEnter = typeof(HUD_Main).GetMethod(
            "MouseEnterBuildingIconHandler", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly MethodInfo nativeHoverLeave = typeof(HUD_Main).GetMethod(
            "MouseLeaveBuildingIconHandler", BindingFlags.Instance | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly string directory;
        private readonly GarrisonPlacementAction placement;
        private readonly List<Button> icons = new List<Button>();
        private Hook nextHook, backHook;
        private ToggleDelegate originalNext, originalBack;
        private HUD_Main hud;
        private Grid menu;
        private Button backArrow;
        private bool inMenu;
        private bool failed;

        internal bool Visible => inMenu && hud != null && ViewModel()?.buildScreenID == 22 &&
            icons.Count == BuildingPreviewCatalog.Entries.Length;
        internal bool ArrowsVisible => inMenu && backArrow != null && backArrow.IsEnabled;
        internal string ArrowState => "back=" + backArrow?.Visibility + "/" + backArrow?.IsEnabled +
            " attached=" + inMenu;

        internal NativeRuinsPage(ManualLogSource logger, string assetsDirectory, GarrisonPlacementAction placementAction)
        {
            log = logger;
            directory = System.IO.Path.Combine(assetsDirectory, "assets");
            placement = placementAction;
            MethodInfo next = typeof(HUD_Main).GetMethod("NewBuildScreenToggleRuins4")
                ?? throw new MissingMethodException(nameof(HUD_Main), "NewBuildScreenToggleRuins4");
            MethodInfo back = typeof(HUD_Main).GetMethod("NewBuildScreenToggleRuins2")
                ?? throw new MissingMethodException(nameof(HUD_Main), "NewBuildScreenToggleRuins2");
            nextHook = new Hook(next, (ToggleDelegate)ToggleNext);
            originalNext = nextHook.GenerateTrampoline<ToggleDelegate>();
            backHook = new Hook(back, (ToggleDelegate)ToggleBack);
            originalBack = backHook.GenerateTrampoline<ToggleDelegate>();
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

        internal void Update()
        {
            if (failed) return;
            try
            {
                MainViewModel vm = ViewModel();
                if (vm == null) return;
                if (vm.HUDmain != null && !ReferenceEquals(vm.HUDmain, hud)) Attach(vm.HUDmain);
                if (menu == null) return;
                bool show = vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1 &&
                    vm.SubMode == 27 && vm.buildScreenID == 22;
                SetShown(show);
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("The fifth native Ruins page could not attach: " + ex);
                Detach();
            }
        }

        private void ToggleNext(HUD_Main target)
        {
            MainViewModel vm = ViewModel();
            if (vm != null && vm.IsMapEditorMode && vm.SubMode == 27 && vm.buildScreenID == 21)
            {
                if (target.SetupNewBuildScreen(22)) ByzantineAudioQuarantine.QuietPageTransition.Begin(target);
                Update();
                return;
            }
            originalNext(target);
        }

        private void ToggleBack(HUD_Main target)
        {
            MainViewModel vm = ViewModel();
            if (vm != null && vm.IsMapEditorMode && vm.SubMode == 27 && vm.buildScreenID == 22)
            {
                SetShown(false);
                if (target.SetupNewBuildScreen(21)) ByzantineAudioQuarantine.QuietPageTransition.Begin(target);
                Update();
                return;
            }
            originalBack(target);
        }

        private void Attach(HUD_Main target)
        {
            Detach();
            hud = target;
            menu = target.FindName("BuildMenuGrid") as Grid
                ?? throw new InvalidOperationException("HUD_Main.BuildMenuGrid is missing.");
            Button nativeBack = target.FindName("ButtonBuildRuinsPageToggle4b") as Button
                ?? throw new InvalidOperationException("Native Ruins back arrow is missing.");
            MainViewModel vm = ViewModel();
            if (nativeHoverEnter == null || nativeHoverLeave == null)
                throw new MissingMethodException(nameof(HUD_Main), "MouseEnter/LeaveBuildingIconHandler");
            backArrow = CloneArrow(nativeBack, "RUINSTOGGLE4b", vm, target);
            Button nativeRuin = target.FindName("ButtonBuildMERuins11") as Button
                ?? throw new InvalidOperationException("Native Ruins icon style is missing.");
            for (int i = 0; i < BuildingPreviewCatalog.Entries.Length; i++)
            {
                BuildingPreviewEntry entry = BuildingPreviewCatalog.Entries[i];
                var button = new Button
                {
                    Width = 74, Height = 75, Margin = new Thickness(5 + i * 82, 7, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left,
                    VerticalAlignment = VerticalAlignment.Top,
                    Style = nativeRuin.Style,
                    ToolTip = entry.Label,
                    Tag = entry.Label,
                    Visibility = Visibility.Hidden
                };
                PropEx.SetSprite1(button, vm.LoadImageFile(File.ReadAllBytes(
                    System.IO.Path.Combine(directory, "ui_" + entry.Key + ".png"))));
                PropEx.SetSprite2(button, vm.LoadImageFile(File.ReadAllBytes(
                    System.IO.Path.Combine(directory, "ui_" + entry.Key + "_hover.png"))));
                int index = i;
                button.Click += delegate { Place(index); };
                icons.Add(button);
            }
            log.LogInfo("Fifth native Ruins carousel page attached with five Byzantine building buttons.");
        }

        private void SetShown(bool show)
        {
            if (show == inMenu || menu == null) return;
            if (show)
            {
                foreach (Button icon in icons)
                {
                    icon.Visibility = Visibility.Visible;
                    icon.IsEnabled = true;
                    menu.Children.Add(icon);
                }
                backArrow.Visibility = Visibility.Visible;
                backArrow.IsEnabled = true;
                menu.Children.Add(backArrow);
            }
            else
            {
                foreach (Button icon in icons) menu.Children.Remove(icon);
                menu.Children.Remove(backArrow);
            }
            inMenu = show;
        }

        private static Button CloneArrow(Button native, string command,
            MainViewModel vm, HUD_Main target)
        {
            var button = new Button
            {
                Style = native.Style, Width = native.Width, Height = native.Height,
                Margin = native.Margin,
                HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top,
                Command = vm.ButtonBuildCommand, CommandParameter = command,
                Tag = native.Tag, ToolTip = "Previous Ruins page",
                Visibility = Visibility.Hidden
            };
            PropEx.SetSprite1(button, PropEx.GetSprite1(native));
            PropEx.SetSprite2(button, PropEx.GetSprite2(native));
            button.MouseEnter += (sender, args) => nativeHoverEnter.Invoke(target, new object[] { sender, args });
            button.MouseLeave += (sender, args) => nativeHoverLeave.Invoke(target, new object[] { sender, args });
            return button;
        }

        private void Place(int index)
        {
            MainViewModel vm = ViewModel();
            if (vm == null || !vm.IsMapEditorMode || vm.buildScreenID != 22 ||
                EditorDirector.instance == null) return;
            if (!placement.BeginRuin(index))
                log.LogWarning("Byzantine ruin placement did not arm: " + BuildingPreviewCatalog.Entries[index].Key);
        }

        internal bool PlaceForAudit(int index)
        {
            if (!Visible || (uint)index >= BuildingPreviewCatalog.Entries.Length) return false;
            Place(index);
            return MainControls.instance != null && MainControls.instance.CurrentAction == 5;
        }

        private void Detach()
        {
            if (menu != null)
            {
                foreach (Button icon in icons) menu.Children.Remove(icon);
                if (backArrow != null) menu.Children.Remove(backArrow);
            }
            icons.Clear();
            inMenu = false;
            hud = null;
            menu = null;
            backArrow = null;
        }
    }
}
