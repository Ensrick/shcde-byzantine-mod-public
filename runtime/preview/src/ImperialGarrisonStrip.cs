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
    /// Optional bridge for the separate Imperial Garrison building and recruitment implementation.
    /// No building is inferred from its carrier type: callers must identify the exact live Garrison.
    /// All callbacks run on the Unity/Noesis update thread. Until all four are registered, the
    /// GUI decorator is inert and the native Barracks panel is left completely alone. The
    /// building integration must exclude this exact ID from other Barracks decorators (for
    /// example RangerHudAdapter on STRUCT_BARRACKS_STONE) before registering the bridge.
    /// </summary>
    public static class ImperialGarrisonUiBridge
    {
        internal sealed class Contract
        {
            internal Func<int, bool> IsExactGarrison;
            internal Func<int, string, bool> CanRecruit;
            internal Action<int, string> Recruit;
            internal Action<int, string, bool> Hover;
            internal Func<string, ImageSource> Portrait;
        }

        private static Contract current;
        internal static Contract Current => current;

        /// <param name="isExactGarrison">True only for the selected, live Imperial Garrison ID.</param>
        /// <param name="canRecruit">Availability for a building ID and one slot key.</param>
        /// <param name="recruit">Typed purchase request for a building ID and one slot key.</param>
        /// <param name="hover">Hover change for a building ID, slot key and enter/leave flag.</param>
        /// <param name="portrait">Optional team-aware portrait source for a slot key; null leaves arches blank.</param>
        public static void Register(Func<int, bool> isExactGarrison,
            Func<int, string, bool> canRecruit, Action<int, string> recruit,
            Action<int, string, bool> hover, Func<string, ImageSource> portrait = null)
        {
            if (isExactGarrison == null) throw new ArgumentNullException(nameof(isExactGarrison));
            if (canRecruit == null) throw new ArgumentNullException(nameof(canRecruit));
            if (recruit == null) throw new ArgumentNullException(nameof(recruit));
            if (hover == null) throw new ArgumentNullException(nameof(hover));
            current = new Contract
            {
                IsExactGarrison = isExactGarrison, CanRecruit = canRecruit,
                Recruit = recruit, Hover = hover, Portrait = portrait
            };
        }

        /// <summary>Fail closed immediately; the decorator restores the native controls on its next update.</summary>
        public static void Clear() => current = null;
    }

    /// <summary>
    /// Adds only the accepted left recruitment strip to the game's European Barracks panel. It
    /// preserves the native frame source, top text, help button and right detail window. Clipping
    /// the frame's left side prevents native art showing through transparent crenel gaps.
    /// </summary>
    internal sealed class ImperialGarrisonStrip : IDisposable
    {
        private sealed class NativeControlState
        {
            internal UIElement Element;
            internal float Opacity;
            internal bool IsHitTestVisible;
            internal bool HideVisual;
            internal bool DisableHitTest;
        }

        private static readonly FieldInfo ViewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);

        private readonly ManualLogSource log;
        private readonly string artPath;
        private readonly List<NativeControlState> nativeControls = new List<NativeControlState>();
        private readonly List<UIElement> ownedChildren = new List<UIElement>();
        private readonly ImperialGarrisonHoverLease hoverLease = new ImperialGarrisonHoverLease();
        private readonly Image[] portraits = new Image[ImperialGarrisonLayout.SlotCount];
        private HUD_Buildings hud;
        private Grid panel;
        private Image nativeFrame;
        private Geometry originalFrameClip;
        private Button nativeHelpButton;
        private int originalHelpZIndex;
        private bool active, disposed, failed;

        internal ImperialGarrisonStrip(ManualLogSource log, string artPath)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.artPath = artPath ?? throw new ArgumentNullException(nameof(artPath));
        }

        internal void Update()
        {
            if (disposed || failed) return;
            try
            {
                if (ViewModelField == null) throw new MissingFieldException(nameof(MainViewModel), "instance");
                MainViewModel vm = ViewModelField.GetValue(null) as MainViewModel;
                if (vm == null || vm.HUDBuildingPanel == null)
                {
                    Detach();
                    return;
                }
                if (!ReferenceEquals(vm.HUDBuildingPanel, hud)) Attach(vm.HUDBuildingPanel);
                ImperialGarrisonUiBridge.Contract contract = ImperialGarrisonUiBridge.Current;
                ReleaseHoverIfOwnerChanged(contract);
                int selected = GameData.Instance?.lastGameState?.in_structure ?? 0;
                ReleaseHoverIfSelectionChanged(selected);
                if (contract == null || panel == null)
                {
                    SetActive(false);
                    return;
                }

                bool candidate = panel.Visibility == Visibility.Visible &&
                    !vm.IsMapEditorMode && vm.Show_HUD_Building &&
                    GameData.Instance != null && GameData.Instance.app_sub_mode == 1 && selected > 0;
                bool exact = candidate && contract.IsExactGarrison(selected);
                bool show = ImperialGarrisonLayout.ShouldDisplay(true, vm.IsMapEditorMode,
                    vm.Show_HUD_Building, GameData.Instance?.app_sub_mode ?? -1, selected, exact);
                if (!show)
                {
                    SetActive(false);
                    return;
                }
                if (nativeFrame == null && !BuildChildren(vm)) return;
                SetActive(true);
                RefreshPortraits(contract);
            }
            catch (Exception error)
            {
                // The native panel remains usable if the optional bridge or art fails.
                try { Detach(); }
                catch (Exception restoreError)
                {
                    log.LogError("Imperial Garrison native GUI restore failed. " + restoreError);
                }
                failed = true;
                log.LogError("Imperial Garrison strip disabled; native GUI restored. " + error);
            }
        }

        private void Attach(HUD_Buildings next)
        {
            Detach();
            hud = next;
            panel = next.RefBarracksPanel;
            if (panel == null) throw new InvalidOperationException("HUD_Buildings.RefBarracksPanel was not found.");
        }

        private bool BuildChildren(MainViewModel vm)
        {
            if (panel.Width != ImperialGarrisonLayout.PanelWidth ||
                panel.Height != ImperialGarrisonLayout.PanelHeight || panel.Children.Count == 0 ||
                !(panel.Children[0] is Image frame) || frame.Width != ImperialGarrisonLayout.PanelWidth ||
                frame.Height != ImperialGarrisonLayout.PanelHeight)
                throw new InvalidOperationException("The native Barracks frame geometry changed.");

            var recruitment = new Dictionary<string, Button>(StringComparer.Ordinal);
            var rallies = new Dictionary<string, Button>(StringComparer.Ordinal);
            var nativePortraits = new Dictionary<string, ToggleButton>(StringComparer.Ordinal);
            var goodsImages = new List<Image>();
            int[] goodsImagesByPocket = new int[ImperialGarrisonLayout.NativeEquipmentCount];
            int[] goodsCountsByPocket = new int[ImperialGarrisonLayout.NativeEquipmentCount];
            Button helpButton = null;
            foreach (UIElement child in panel.Children)
            {
                if (child is ToggleButton portrait &&
                    Contains(ImperialGarrisonLayout.NativePortraitNames, portrait.Name))
                    nativePortraits.Add(portrait.Name, portrait);
                else if (child is Button button)
                {
                    if (button.Name == "BuildingBarracksHelpButton") helpButton = button;
                    if (button.CommandParameter is string command)
                    {
                        if (Contains(ImperialGarrisonLayout.NativeRecruitCommands, command))
                            recruitment.Add(command, button);
                        else if (Contains(ImperialGarrisonLayout.NativeRallyCommands, command))
                            rallies.Add(command, button);
                    }
                }
                else if (child is Image goods && goods.Width == 50 && goods.Height == 52 &&
                    goods.HorizontalAlignment == HorizontalAlignment.Left &&
                    goods.VerticalAlignment == VerticalAlignment.Bottom)
                {
                    int pocket = EquipmentPocket(goods.Margin.Left);
                    if (pocket >= 0)
                    {
                        goodsImages.Add(goods);
                        goodsImagesByPocket[pocket]++;
                    }
                }
                else if (child is TextBlock count && count.Width == 50 &&
                    count.VerticalAlignment == VerticalAlignment.Bottom && count.Margin.Bottom == -5)
                {
                    int pocket = EquipmentPocket(count.Margin.Left);
                    if (pocket >= 0) goodsCountsByPocket[pocket]++;
                }
            }
            if (recruitment.Count != ImperialGarrisonLayout.NativeRecruitCount ||
                rallies.Count != ImperialGarrisonLayout.NativeRecruitCount ||
                nativePortraits.Count != ImperialGarrisonLayout.NativeRecruitCount ||
                !AllWithinRecruitmentArea(recruitment.Values, 120, 47) ||
                !AllWithinRecruitmentArea(rallies.Values, 19, 150) ||
                helpButton == null || helpButton.Width != 19 || helpButton.Height != 19 ||
                helpButton.Margin.Left != 546 || helpButton.Margin.Bottom != 4 ||
                !EveryPocketHas(goodsImagesByPocket, 2) || !EveryPocketHas(goodsCountsByPocket, 1))
                throw new InvalidOperationException("The native Barracks recruitment/control geometry changed.");
            if (!File.Exists(artPath))
                throw new FileNotFoundException("The approved Imperial Garrison strip was not staged.", artPath);
            ImageSource art = vm.LoadImageFile(File.ReadAllBytes(artPath));
            if (art == null) throw new InvalidDataException("The Imperial Garrison strip could not be decoded.");

            // Validate before changing the panel. The native equipment row has live Opacity
            // bindings, so only its hit testing changes; our opaque art covers it visually.
            for (int i = 0; i < ImperialGarrisonLayout.NativeRecruitCount; i++)
            {
                Save(recruitment[ImperialGarrisonLayout.NativeRecruitCommands[i]], true, true);
                Save(nativePortraits[ImperialGarrisonLayout.NativePortraitNames[i]], true, false);
                Save(rallies[ImperialGarrisonLayout.NativeRallyCommands[i]], true, true);
            }
            foreach (Image goods in goodsImages) Save(goods, false, true);
            nativeFrame = frame;
            originalFrameClip = frame.Clip;
            nativeHelpButton = helpButton;
            originalHelpZIndex = Panel.GetZIndex(helpButton);
            var artImage = new Image
            {
                Width = ImperialGarrisonLayout.StripWidth,
                Height = ImperialGarrisonLayout.StripHeight,
                Source = art,
                Stretch = Stretch.Fill,
                HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top,
                IsHitTestVisible = false,
                Visibility = Visibility.Hidden
            };
            // Appending at Z=0 covers native goods/counts. Native top texts already have Z=1.
            panel.Children.Add(artImage);
            ownedChildren.Add(artImage);

            Style nativeButtonStyle = recruitment[ImperialGarrisonLayout.NativeRecruitCommands[0]].Style;
            for (int i = 0; i < ImperialGarrisonLayout.SlotCount; i++)
            {
                ImperialGarrisonSlot slot = ImperialGarrisonLayout.Slots[i];
                int portraitX = ImperialGarrisonLayout.ArtCenterX(i) - ImperialGarrisonLayout.PortraitWidth / 2;
                var picture = new Image
                {
                    Width = ImperialGarrisonLayout.PortraitWidth,
                    Height = ImperialGarrisonLayout.PortraitHeight,
                    Margin = new Thickness(portraitX, ImperialGarrisonLayout.PortraitTop, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left,
                    VerticalAlignment = VerticalAlignment.Top,
                    Stretch = Stretch.Uniform,
                    IsHitTestVisible = false,
                    Visibility = Visibility.Hidden
                };
                portraits[i] = picture;
                panel.Children.Add(picture);
                ownedChildren.Add(picture);

                // The lower pocket is blank in the accepted art. Physical-goods icons are
                // resolved from the game's own Noesis resources; gold is displayed by the
                // native top cost text and has no equipment-row icon.
                var equipmentHost = new Grid
                {
                    Width = 62, Height = 38,
                    Margin = new Thickness(ImperialGarrisonLayout.ArtCenterX(i) - 31,
                        ImperialGarrisonLayout.EquipmentTop - 6, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left,
                    VerticalAlignment = VerticalAlignment.Top,
                    IsHitTestVisible = false,
                    Visibility = Visibility.Hidden
                };
                var goods = new List<ImageSource>();
                foreach (string requirement in slot.Requirements)
                {
                    string resourceKey = ImperialGarrisonLayout.EquipmentResource(requirement);
                    if (resourceKey == null) continue;
                    ImageSource icon = hud.TryFindResource(resourceKey) as ImageSource;
                    goods.Add(icon);
                    if (icon == null) log.LogWarning(slot.Name + ": native icon " + resourceKey +
                        " was unavailable; its equipment pocket stays blank at that position.");
                }
                int iconPitch = ImperialGarrisonLayout.EquipmentIconWidth +
                    ImperialGarrisonLayout.EquipmentIconGap;
                int iconTotal = goods.Count == 0 ? 0 : goods.Count * iconPitch -
                    ImperialGarrisonLayout.EquipmentIconGap;
                int iconLeft = (62 - iconTotal) / 2;
                for (int item = 0; item < goods.Count; item++)
                {
                    if (goods[item] == null) continue;
                    equipmentHost.Children.Add(new Image
                    {
                        Source = goods[item],
                        Width = ImperialGarrisonLayout.EquipmentIconWidth,
                        Height = ImperialGarrisonLayout.EquipmentIconHeight,
                        Margin = new Thickness(iconLeft + item * iconPitch, 6, 0, 0),
                        HorizontalAlignment = HorizontalAlignment.Left,
                        VerticalAlignment = VerticalAlignment.Top,
                        Stretch = Stretch.Uniform,
                        IsHitTestVisible = false
                    });
                }
                panel.Children.Add(equipmentHost);
                ownedChildren.Add(equipmentHost);

                string key = slot.Key;
                var hitbox = new Button
                {
                    Width = ImperialGarrisonLayout.HitboxWidth,
                    Height = ImperialGarrisonLayout.HitboxHeight,
                    Margin = new Thickness(ImperialGarrisonLayout.HitboxX(i),
                        ImperialGarrisonLayout.HitboxTop, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left,
                    VerticalAlignment = VerticalAlignment.Top,
                    Style = nativeButtonStyle,
                    Focusable = false,
                    FocusVisualStyle = null,
                    Padding = new Thickness(0),
                    BorderThickness = new Thickness(0),
                    Background = new SolidColorBrush(Color.FromArgb(0, 0, 0, 0)),
                    Visibility = Visibility.Hidden
                };
                hitbox.Click += delegate { OnRecruit(key); };
                hitbox.MouseEnter += delegate { OnHover(key, true); };
                hitbox.MouseLeave += delegate { OnHover(key, false); };
                panel.Children.Add(hitbox);
                ownedChildren.Add(hitbox);
            }
            log.LogInfo("Imperial Garrison strip attached to the native Barracks panel; eight bays are ready for an exact building route.");
            return true;
        }

        private void Save(UIElement element, bool hideVisual, bool disableHitTest) => nativeControls.Add(new NativeControlState
        {
            Element = element, Opacity = element.Opacity, IsHitTestVisible = element.IsHitTestVisible,
            HideVisual = hideVisual, DisableHitTest = disableHitTest
        });

        private static int EquipmentPocket(double left)
        {
            for (int i = 0; i < ImperialGarrisonLayout.NativeEquipmentCount; i++)
                if (left == ImperialGarrisonLayout.NativeEquipmentX(i)) return i;
            return -1;
        }

        private static bool EveryPocketHas(int[] counts, int expected)
        {
            foreach (int count in counts) if (count != expected) return false;
            return true;
        }

        private static bool AllWithinRecruitmentArea(IEnumerable<Button> controls,
            double expectedHeight, double expectedBottom)
        {
            foreach (Button button in controls)
                if (button.Height != expectedHeight || button.Margin.Bottom != expectedBottom ||
                    button.Margin.Left < 0 || button.Margin.Left + button.Width > ImperialGarrisonLayout.StripWidth ||
                    button.HorizontalAlignment != HorizontalAlignment.Left ||
                    button.VerticalAlignment != VerticalAlignment.Bottom) return false;
            return true;
        }

        private static bool Contains(IReadOnlyList<string> list, string value)
        {
            for (int i = 0; i < list.Count; i++)
                if (StringComparer.Ordinal.Equals(list[i], value)) return true;
            return false;
        }

        private void SetActive(bool show)
        {
            if (nativeFrame == null || active == show) return;
            if (!show) ReleaseHover();
            active = show;
            // Only the right 238 logical pixels of the original frame remain visible while
            // active. The transparent crenel gaps then show the world, never native Barracks art.
            nativeFrame.Clip = show
                ? new RectangleGeometry(new Rect(ImperialGarrisonLayout.StripWidth, 0,
                    ImperialGarrisonLayout.PanelWidth - ImperialGarrisonLayout.StripWidth,
                    ImperialGarrisonLayout.PanelHeight))
                : originalFrameClip;
            foreach (NativeControlState saved in nativeControls)
            {
                if (saved.HideVisual) saved.Element.Opacity = show ? 0 : saved.Opacity;
                if (saved.DisableHitTest)
                    saved.Element.IsHitTestVisible = show ? false : saved.IsHitTestVisible;
            }
            // Preserve the native help button above the appended art at its original position.
            Panel.SetZIndex(nativeHelpButton, show ? 1 : originalHelpZIndex);
            foreach (UIElement child in ownedChildren)
                child.Visibility = show ? Visibility.Visible : Visibility.Hidden;
            if (!show)
                foreach (Image picture in portraits) if (picture != null) picture.Source = null;
        }

        private void RefreshPortraits(ImperialGarrisonUiBridge.Contract contract)
        {
            for (int i = 0; i < ImperialGarrisonLayout.SlotCount; i++)
            {
                ImageSource source = contract.Portrait?.Invoke(ImperialGarrisonLayout.Slots[i].Key);
                if (!ReferenceEquals(portraits[i].Source, source)) portraits[i].Source = source;
            }
        }

        private bool CanDispatch(ImperialGarrisonUiBridge.Contract contract, out int selected)
        {
            selected = GameData.Instance?.lastGameState?.in_structure ?? 0;
            MainViewModel vm = ViewModelField?.GetValue(null) as MainViewModel;
            return active && panel?.Visibility == Visibility.Visible && contract != null && vm != null &&
                ImperialGarrisonLayout.ShouldDisplay(true, vm.IsMapEditorMode, vm.Show_HUD_Building,
                    GameData.Instance?.app_sub_mode ?? -1, selected,
                    selected > 0 && contract.IsExactGarrison(selected));
        }

        private void OnRecruit(string key)
        {
            try
            {
                ImperialGarrisonUiBridge.Contract contract = ImperialGarrisonUiBridge.Current;
                if (CanDispatch(contract, out int selected) && contract.CanRecruit(selected, key))
                    contract.Recruit(selected, key);
            }
            catch (Exception error) { log.LogWarning("Imperial Garrison recruit callback failed: " + error.Message); }
        }

        private void OnHover(string key, bool entering)
        {
            try
            {
                if (!entering) { hoverLease.Exit(key); return; }
                ImperialGarrisonUiBridge.Contract contract = ImperialGarrisonUiBridge.Current;
                if (CanDispatch(contract, out int selected))
                    hoverLease.Enter(contract, selected, key, contract.Hover);
            }
            catch (Exception error) { log.LogWarning("Imperial Garrison hover callback failed: " + error.Message); }
        }

        private void ReleaseHoverIfOwnerChanged(ImperialGarrisonUiBridge.Contract next)
        {
            try { hoverLease.ReleaseIfOwnerChanged(next); }
            catch (Exception error) { log.LogWarning("Imperial Garrison hover leave failed: " + error.Message); }
        }

        private void ReleaseHoverIfSelectionChanged(int selected)
        {
            try { hoverLease.ReleaseIfSelectionChanged(selected); }
            catch (Exception error) { log.LogWarning("Imperial Garrison hover leave failed: " + error.Message); }
        }

        private void ReleaseHover()
        {
            try { hoverLease.Release(); }
            catch (Exception error) { log.LogWarning("Imperial Garrison hover leave failed: " + error.Message); }
        }

        private void Detach()
        {
            SetActive(false);
            if (panel != null)
                foreach (UIElement child in ownedChildren) panel.Children.Remove(child);
            ownedChildren.Clear();
            nativeControls.Clear();
            Array.Clear(portraits, 0, portraits.Length);
            hud = null;
            panel = null;
            nativeFrame = null;
            originalFrameClip = null;
            nativeHelpButton = null;
        }

        public void Dispose()
        {
            if (disposed) return;
            Detach();
            disposed = true;
        }
    }
}
