using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.IO;
using System.Reflection;

namespace StrongholdStaticPreview
{
    internal sealed class GarrisonBuildButton
    {
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private static readonly MethodInfo nativeHoverEnter = typeof(HUD_Main).GetMethod(
            "MouseEnterBuildingIconHandler", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly MethodInfo nativeHoverLeave = typeof(HUD_Main).GetMethod(
            "MouseLeaveBuildingIconHandler", BindingFlags.Instance | BindingFlags.NonPublic);
        private static readonly FieldInfo nativeHoverStruct = typeof(HUD_Main).GetField(
            "HoverStruct", BindingFlags.Instance | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly string iconPath;
        private readonly GarrisonPlacementAction placement;
        private HUD_Main hud;
        private Grid menu;
        private Button garrison;
        private Button nativeStone, nativeArabian, nativeBedouin;
        private readonly float[] originalWidths = new float[3], originalHeights = new float[3];
        private readonly Thickness[] originalMargins = new Thickness[3];
        private bool layoutSaved;
        private bool inMenu, shown, hovered;
        private bool failed;
        private string lastPlacementState;

        internal bool Visible => shown && inMenu && garrison != null &&
            PropEx.GetButtonVisibility(garrison) == Visibility.Visible;
        internal bool AllFourVisible => Visible && nativeStone != null && nativeArabian != null &&
            nativeBedouin != null && nativeStone.Visibility == Visibility.Visible &&
            nativeArabian.Visibility == Visibility.Visible && nativeBedouin.Visibility == Visibility.Visible &&
            PropEx.GetButtonVisibility(nativeStone) == Visibility.Visible &&
            PropEx.GetButtonVisibility(nativeArabian) == Visibility.Visible &&
            PropEx.GetButtonVisibility(nativeBedouin) == Visibility.Visible;
        internal string LayoutState => "stone=" + nativeStone?.Visibility + "/" + nativeStone?.IsEnabled +
            " arabian=" + nativeArabian?.Visibility + "/" + nativeArabian?.IsEnabled +
            " bedouin=" + nativeBedouin?.Visibility + "/" + nativeBedouin?.IsEnabled +
            " garrison=" + garrison?.Visibility + "/" + garrison?.IsEnabled;

        internal GarrisonBuildButton(ManualLogSource logger, string directory, GarrisonPlacementAction placementAction)
        {
            log = logger;
            placement = placementAction;
            iconPath = System.IO.Path.Combine(directory, "assets", "imperial_garrison.png");
        }

        private static MainViewModel ViewModel() => viewModelField?.GetValue(null) as MainViewModel;

        internal void Update()
        {
            if (failed) return;
            try
            {
                if (!placement.IsAvailable) { SetShown(false, false); return; }
                MainViewModel vm = ViewModel();
                if (vm?.HUDmain == null)
                {
                    SetShown(false, false);
                    return;
                }
                if (vm.HUDmain != null && !ReferenceEquals(hud, vm.HUDmain)) Attach(vm.HUDmain);
                if (garrison == null) return;
                bool show = vm.Show_HUD_Main && vm.SubMode == 10 && vm.buildScreenID == 1 &&
                    (!vm.IsMapEditorMode || vm.MEMode == 1);
                SetShown(show, show && (vm.IsMapEditorMode || placement.CanAfford()));
                string state = "editor=" + vm.IsMapEditorMode + " hud=" + vm.Show_HUD_Main + " subMode=" + vm.SubMode +
                    " page=" + vm.buildScreenID + " shown=" + show + " enabled=" + garrison.IsEnabled;
                if (state != lastPlacementState) {
                    lastPlacementState = state;
                    log.LogInfo("Garrison build availability: " + state + " " + placement.AvailabilityDetails());
                }
                if (!show) return;
                Layout(nativeStone, 232, 3, 46, 36);
                Layout(nativeArabian, 283, 3, 48, 36);
                Layout(nativeBedouin, 283, 43, 48, 37);
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Imperial Garrison build button could not attach: " + ex);
                Detach();
            }
        }

        private static void Layout(Button button, float x, float y, float width, float height)
        {
            button.Width = width;
            button.Height = height;
            button.Margin = new Thickness(x, y, 0, 0);
        }

        private void SetShown(bool show, bool enabled)
        {
            shown = show;
            if (garrison == null || menu == null) return;
            if (!show && inMenu)
            {
                menu.Children.Remove(garrison);
                inMenu = false;
            }
            garrison.IsEnabled = enabled;
            garrison.IsHitTestVisible = show;
            garrison.Visibility = show ? Visibility.Visible : Visibility.Hidden;
            PropEx.SetButtonVisibility(garrison, show ? Visibility.Visible : Visibility.Hidden);
            if (show && !inMenu)
            {
                menu.Children.Add(garrison);
                inMenu = true;
            }
            if (!show && hovered)
            {
                nativeHoverStruct?.SetValue(hud, 0);
                hud.HoverString = "";
                hovered = false;
            }
        }

        private void Attach(HUD_Main target)
        {
            Detach();
            hud = target;
            menu = target.FindName("BuildMenuGrid") as Grid
                ?? throw new InvalidOperationException("HUD_Main.BuildMenuGrid is missing.");
            nativeStone = target.FindName("ButtonBuildStoneBarracks") as Button
                ?? throw new InvalidOperationException("Crusader Barracks button is missing.");
            nativeArabian = target.FindName("ButtonBuildWoodenBarracks") as Button
                ?? throw new InvalidOperationException("Arabian Barracks button is missing.");
            nativeBedouin = target.FindName("ButtonBuildWoodenBedouinStockade") as Button
                ?? throw new InvalidOperationException("Bedouin Barracks button is missing.");
            if (nativeHoverEnter == null || nativeHoverLeave == null)
                throw new MissingMethodException(nameof(HUD_Main), "MouseEnter/LeaveBuildingIconHandler");
            Button[] natives = { nativeStone, nativeArabian, nativeBedouin };
            for (int i = 0; i < natives.Length; i++)
            {
                originalWidths[i] = (float)natives[i].Width;
                originalHeights[i] = (float)natives[i].Height;
                originalMargins[i] = natives[i].Margin;
            }
            layoutSaved = true;
            var button = new Button
            {
                Width = 46, Height = 37, Margin = new Thickness(232, 43, 0, 0),
                HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top,
                Style = nativeStone.Style,
                CommandParameter = "STRUCT_BARRACKS_STONE",
                IsEnabled = false,
                IsHitTestVisible = false,
                Visibility = Visibility.Hidden
            };
            ImageSource icon = ViewModel().LoadImageFile(File.ReadAllBytes(iconPath));
            PropEx.SetSprite1(button, icon);
            PropEx.SetSprite2(button, icon);
            PropEx.SetButtonVisibility(button, Visibility.Hidden);
            button.Tag = "Imperial Garrison";
            button.MouseEnter += (sender, args) =>
            {
                hovered = true;
                nativeHoverEnter.Invoke(target, new object[] { sender, args });
            };
            button.MouseLeave += (sender, args) =>
            {
                hovered = false;
                nativeHoverLeave.Invoke(target, new object[] { sender, args });
            };
            button.Click += delegate { Place(); };
            garrison = button;
            log.LogInfo("Three native Barracks and the Imperial Garrison placement button are attached.");
        }

        private void Place()
        {
            ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "entry");
            if ((object)ViewModel() == null)
            {
                ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "reject-viewmodel");
                return;
            }
            if (!Visible)
            {
                ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "reject-hidden");
                return;
            }
            if (!garrison.IsEnabled)
            {
                ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "reject-disabled");
                return;
            }
            ByzantineGarrisonDiagnostics.ClickTrace.Context(log);
            ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "begin");
            if (!placement.Begin())
            {
                ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "cursor-not-armed");
                log.LogWarning("Imperial Garrison placement did not arm.");
                return;
            }
            ByzantineGarrisonDiagnostics.ClickTrace.Emit(log, "cursor-armed");
        }

        internal bool PlaceForAudit()
        {
            if (!Visible || !garrison.IsEnabled) return false;
            Place();
            return MainControls.instance != null && MainControls.instance.CurrentAction == 5;
        }

        internal bool CrusaderForAudit()
        {
            if (nativeStone?.Command == null ||
                !Equals(nativeStone.CommandParameter, "STRUCT_BARRACKS_STONE")) return false;
            nativeStone.Command.Execute(nativeStone.CommandParameter);
            return MainControls.instance != null && MainControls.instance.CurrentAction == 5;
        }

        private void Detach()
        {
            SetShown(false, false);
            Button[] natives = { nativeStone, nativeArabian, nativeBedouin };
            for (int i = 0; layoutSaved && i < natives.Length; i++)
                if (natives[i] != null)
                {
                    natives[i].Width = originalWidths[i];
                    natives[i].Height = originalHeights[i];
                    natives[i].Margin = originalMargins[i];
                    PropEx.SetButtonVisibility(natives[i], Visibility.Visible);
                }
            layoutSaved = false;
            inMenu = shown = hovered = false;
            hud = null;
            menu = null;
            garrison = null;
            nativeStone = nativeArabian = nativeBedouin = null;
        }
    }
}
