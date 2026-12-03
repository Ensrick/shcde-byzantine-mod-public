using System;
using System.IO;
using System.Reflection;
using Path = System.IO.Path;
using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineArmorerUI
{
    internal sealed class ArmorerPanel : IDisposable
    {
        private static readonly FieldInfo ViewModelField = typeof(MainViewModel).GetField("instance", BindingFlags.NonPublic | BindingFlags.Static);
        private readonly object engineLock;
        private readonly ManualLogSource log;
        private readonly ArmorerSelection selections;
        private readonly string assets;
        private readonly MediumEconomy economy;
        private HUD_Buildings hud;
        private Grid root, panel;
        private RadioButton heavy, medium;
        private TextBlock selectionText, detailText, nativeInformation;
        private Visibility informationVisibility;
        private ArmorerIdentity displayed;
        private int displayedSlot;
        private bool active, failed, disposed;

        internal ArmorerPanel(ManualLogSource logger, ArmorerSelection store, string assetDirectory, MediumEconomy runtime)
        {
            log = logger; selections = store; assets = assetDirectory; economy = runtime;
            engineLock = typeof(EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            if (ViewModelField == null) throw new MissingFieldException("MainViewModel.instance");
        }

        private static MainViewModel ViewModel => ViewModelField.GetValue(null) as MainViewModel;

        // Snapshot the live identity under the same lock as native simulation. No native writes.
        private unsafe bool ReadSelection(out int slot, out ArmorerIdentity id, out bool canChoose)
        {
            slot = 0; id = default; canChoose = false;
            MainViewModel vm = ViewModel;
            if (vm?.HUDBuildingPanel == null || !vm.Show_HUD_Building ||
                GameData.Instance?.lastGameState == null ||
                GameData.Instance.app_sub_mode != (int)global::Enums.InBuildingModes.INSIDE_ARMOURERS_WORKSHOP ||
                vm.HUDBuildingPanel.RefBuildingPanel.Visibility != Visibility.Visible) return false;
            lock (engineLock)
            {
                slot = GameData.Instance.lastGameState.in_structure;
                if (slot <= 0 || GameBuildingManagerAPI.Instance == null ||
                    !GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b) || b == null ||
                    b->r_BuildingType != eStructs.STRUCT_ARMOURERS_WORKSHOP || b->r_AliveState != AliveState.IsAlive ||
                    b->r_PlayerIdOwner < 1 || b->r_PlayerIdOwner > 8 || b->r_GlobalId == 0) return false;
                id = new ArmorerIdentity(b->r_GlobalId, (byte)b->r_PlayerIdOwner);
                canChoose = GamePlayerManagerAPI.Instance.GetLocalPlayerId() == id.Owner &&
                    Director.instance != null && !Director.instance.MultiplayerGame;
                return true;
            }
        }

        internal void Update()
        {
            if (failed || disposed) return;
            try
            {
                MainViewModel vm = ViewModel;
                if (vm?.HUDBuildingPanel == null) { Hide(); return; }
                // Attach only when the author opens an actual Armorer. Other panels are untouched.
                if (!ReadSelection(out int slot, out ArmorerIdentity id, out bool enabled)) { Hide(); return; }
                if (!ReferenceEquals(hud, vm.HUDBuildingPanel)) Attach(vm.HUDBuildingPanel, vm);
                if (!active)
                {
                    informationVisibility = nativeInformation.Visibility;
                    nativeInformation.Visibility = Visibility.Hidden;
                    active = true;
                }
                panel.Visibility = Visibility.Visible;
                if (displayedSlot != slot || !displayed.Equals(id))
                    log.LogInfo($"Armorer panel shown: slot={slot} global={id.Global} owner={id.Owner}; native Heavy/Medium controls.");
                displayedSlot = slot; displayed = id;
                ArmorChoice selected = selections.Get(id);
                heavy.IsChecked = selected == ArmorChoice.Heavy;
                medium.IsChecked = selected == ArmorChoice.Medium;
                heavy.IsEnabled = medium.IsEnabled = enabled && economy.Ready && !selections.FinishExistingBatchesOnly;
                bool makingMedium = economy.IsMediumInProgress(id);
                selectionText.Text = "Producing: " + (makingMedium ? "Medium armor" : "Heavy armor");
                detailText.Text = !enabled ? "Select your Armorer in singleplayer." :
                    selections.FinishExistingBatchesOnly ? "New Medium batches are paused." :
                    selected != (makingMedium ? ArmorChoice.Medium : ArmorChoice.Heavy) ? "Next: " + selected + " armor" : "";
            }
            catch (Exception ex)
            {
                Hide(); failed = true;
                log.LogError("Armorer native controls unavailable: " + ex);
            }
        }

        private void Attach(HUD_Buildings target, MainViewModel vm)
        {
            Detach(); hud = target;
            root = target.FindName("InBuildingLayoutRoot") as Grid ?? throw new InvalidOperationException("Native building root missing.");
            RadioButton template = target.FindName("ProducingSwords") as RadioButton ?? throw new InvalidOperationException("Native production radio style missing.");
            if (template.Style == null) throw new InvalidOperationException("Native production style not loaded.");
            nativeInformation = target.FindName("Information") as TextBlock ?? throw new InvalidOperationException("Native workshop description missing.");
            panel = new Grid { Name = "ByzantineArmorerChoices", Width = 800, Height = 170,
                HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Bottom,
                Visibility = Visibility.Hidden };
            selectionText = Label("", 160, 66, 335, 26, 16);
            detailText = Label("", 160, 92, 205, 45, 14); detailText.TextWrapping = TextWrapping.Wrap;
            panel.Children.Add(selectionText); panel.Children.Add(detailText);
            heavy = MakeButton(vm, template.Style, ArmorChoice.Heavy, 380);
            medium = MakeButton(vm, template.Style, ArmorChoice.Medium, 437);
            panel.Children.Add(heavy); panel.Children.Add(medium);
            TextBlock a = Label("Heavy", 380, 143, 57, 22, 13); a.TextAlignment = TextAlignment.Center;
            TextBlock b = Label("Medium", 437, 143, 57, 22, 13); b.TextAlignment = TextAlignment.Center;
            panel.Children.Add(a); panel.Children.Add(b);
            root.Children.Add(panel);
            log.LogInfo("Armorer controls attached: native radio hover/pressed/checked states; Medium economy connected.");
        }

        private static TextBlock Label(string text, float x, float y, float width, float height, float size) => new TextBlock
        {
            Text = text, Width = width, Height = height, FontSize = size, Margin = new Thickness(x, y, 0, 0),
            HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
            IsHitTestVisible = false
        };

        private RadioButton MakeButton(MainViewModel vm, Style style, ArmorChoice choice, int x)
        {
            string name = choice == ArmorChoice.Heavy ? "heavy" : "medium";
            var button = new RadioButton { Name = "ByzantineArmorer" + choice, Width = 57, Height = 57,
                Margin = new Thickness(x, 85, 0, 0), HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Top, GroupName = "ByzantineArmorerChoice", Style = style,
                Tag = choice + " armor", IsEnabled = false };
            ImageSource normal = vm.LoadImageFile(File.ReadAllBytes(Path.Combine(assets, name + "_button_normal.png")));
            ImageSource hover = vm.LoadImageFile(File.ReadAllBytes(Path.Combine(assets, name + "_button_hover.png")));
            ImageSource selected = vm.LoadImageFile(File.ReadAllBytes(Path.Combine(assets, name + "_button_selected.png")));
            if (normal == null || selected == null) throw new InvalidDataException("Armor button image failed to load.");
            PropEx.SetSprite1(button, normal); PropEx.SetSprite2(button, hover);
            PropEx.SetSprite3(button, selected); PropEx.SetSprite4(button, normal);
            button.Click += (sender, args) => Select(choice);
            button.MouseEnter += (sender, args) => vm.HUDmain.SetRolloverOtherString(choice + " armor");
            button.MouseLeave += (sender, args) => vm.HUDmain.SetRolloverOtherString("");
            return button;
        }

        private void Select(ArmorChoice choice)
        {
            try
            {
                if (!active || !ReadSelection(out int slot, out ArmorerIdentity live, out bool enabled) || slot != displayedSlot) return;
                int local = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                lock (engineLock) if (!selections.Select(displayed, live, local, enabled && economy.Ready, choice)) return;
                Update();
                log.LogInfo($"Armorer choice saved: global={live.Global} owner={live.Owner} next={choice}; checked Heavy={heavy.IsChecked}, Medium={medium.IsChecked}; existing batch retains its identity.");
            }
            catch (Exception ex) { log.LogError("Armorer choice rejected: " + ex); }
        }

        private void Hide()
        {
            if (panel != null) panel.Visibility = Visibility.Hidden;
            if (active && nativeInformation != null) nativeInformation.Visibility = informationVisibility;
            active = false; displayedSlot = 0; displayed = default;
        }
        private void Detach()
        {
            Hide();
            if (root != null && panel != null) root.Children.Remove(panel);
            root = null; panel = null; hud = null; nativeInformation = null;
        }
        public void Dispose() { if (disposed) return; Detach(); disposed = true; }
    }
}
