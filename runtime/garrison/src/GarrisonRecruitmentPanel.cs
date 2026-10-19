using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using ByzantineSdk;
using SHCDESE.Interop;
using System;
using System.IO;

namespace StrongholdStaticPreview
{
    // An independent view attached after native selection and GUI refresh.
    internal sealed class GarrisonRecruitmentPanel : IDisposable
    {
        private const int SlotLeft = 12, SlotPitch = 68, SlotWidth = 68;
        private readonly ManualLogSource log;
        private readonly GarrisonRecruitment recruitment;
        private readonly Func<int, bool> isGarrison;
        private readonly IDisposable registration;
        private readonly Func<BuildingUIContext, string, object> loadIcon;
        private ToggleButton[] portraits;
        private Button[] hitboxes;
        private TextBlock details, peasants;
        private int selectedId, hovered = -1;
        private uint selectedGlobal;
        private string lastTrace;
        private bool disposed;

        internal GarrisonRecruitmentPanel(ManualLogSource logger, GarrisonRecruitment nativeRecruitment,
            Func<int, bool> isGarrisonBuilding, Func<BuildingUIContext, string, object> iconLoader = null)
        {
            log = logger; recruitment = nativeRecruitment; isGarrison = isGarrisonBuilding;
            loadIcon = iconLoader;
            registration = GameBuildingUIAPI.RegisterRecruitmentPanel("byzantine:imperial_garrison", Matches, Create, Refresh);
        }

        internal static Func<BuildingUIContext, string, object> InstalledIcons(string directory) => (context, key) => {
            string art = key.Substring("byzantine:".Length);
            if (art == "varangian") art = "varangian_sword_shield";
            string path = System.IO.Path.Combine(directory, "menu_" + art + ".png");
            return File.Exists(path) ? context.ViewModel.LoadImageFile(File.ReadAllBytes(path)) : null;
        };

        private bool Matches(BuildingUIContext context)
        {
            lock (GameSimulationAPI.SyncRoot)
                return !disposed && context.NativeType == eStructs.STRUCT_BARRACKS_STONE && isGarrison(context.BuildingId);
        }

        private FrameworkElement Create(BuildingUIContext context)
        {
            hovered = -1; lastTrace = null;
            Grid template = context.HUD.RefBarracksPanel;
            var root = new Grid {
                Name = "ImperialGarrisonRecruitmentPanel", Width = template.Width, Height = template.Height,
                HorizontalAlignment = template.HorizontalAlignment, VerticalAlignment = template.VerticalAlignment,
                Margin = template.Margin, IsHitTestVisible = true, Tag = "IgnoreSelf"
            };
            foreach (UIElement child in template.Children)
                if (child is Image background)
                {
                    root.Children.Add(new Image { Source = background.Source, Width = background.Width, Height = background.Height,
                        HorizontalAlignment = background.HorizontalAlignment, VerticalAlignment = background.VerticalAlignment,
                        Margin = background.Margin, IsHitTestVisible = false });
                    AddEightArchFrame(root, background);
                    break;
                }
            ToggleButton source = context.HUD.RefRecruitArcherButton
                ?? throw new InvalidOperationException("Native barracks portrait resource is missing.");
            int slots = GarrisonRecruitment.Entries.Length;
            if (slots != 8) throw new InvalidOperationException("The Imperial Garrison requires eight recruitment slots.");
            portraits = new ToggleButton[slots]; hitboxes = new Button[slots];
            for (int i = 0; i < slots; i++)
            {
                GarrisonRecruitment.Entry entry = GarrisonRecruitment.Entries[i];
                int left = SlotLeft + i * SlotPitch;
                var portrait = new ToggleButton {
                    Name = "GarrisonPortrait_" + i, Style = source.Style, Width = 60, Height = 75,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Margin = new Thickness(left + 4, 58, 0, 0), IsHitTestVisible = false, Visibility = Visibility.Visible
                };
                object icon = loadIcon?.Invoke(context, entry.Key);
                if (icon != null) {
                    PropEx.SetSprite1(portrait, icon); PropEx.SetSprite2(portrait, icon);
                    PropEx.SetSprite3(portrait, icon); PropEx.SetSprite4(portrait, icon);
                }
                PropEx.SetImageButtonDisabledOpacity(portrait, 0.45);
                portraits[i] = portrait; root.Children.Add(portrait);
                var button = new Button {
                    Name = "ByzantineRecruit_" + i, Width = SlotWidth, Height = 120,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom,
                    Margin = new Thickness(left, 0, 0, 47), IsHitTestVisible = true,
                    ToolTip = entry.Label + " — " + entry.Gold + " gold; " + DescribeGoods(entry)
                };
                foreach (UIElement child in template.Children)
                    if (child is Button nativeButton) { button.Style = nativeButton.Style; break; }
                int index = i;
                button.Click += (sender, args) => Recruit(index);
                button.MouseEnter += (sender, args) => { hovered = index; UpdateDetails(); };
                button.MouseLeave += (sender, args) => { if (hovered == index) hovered = -1; UpdateDetails(); };
                hitboxes[i] = button; root.Children.Add(button);
                root.Children.Add(new TextBlock {
                    Name = "GarrisonName_" + i, Text = entry.Label.Replace(" ", "\n"), FontSize = 10,
                    Width = SlotWidth, Height = 28, Margin = new Thickness(left, 140, 0, 0), TextAlignment = TextAlignment.Center,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Foreground = context.HUD.RefTroopNameText.Foreground, IsHitTestVisible = false
                });
                root.Children.Add(new TextBlock {
                    Name = "GarrisonPrice_" + i, Text = entry.Gold + " gold", FontSize = 11,
                    Width = SlotWidth, Height = 16, Margin = new Thickness(left, 172, 0, 0), TextAlignment = TextAlignment.Center,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Foreground = context.HUD.RefTroopNameText.Foreground, IsHitTestVisible = false
                });
            }
            TextBlock nativeDetails = context.HUD.RefTroopHelpText;
            details = new TextBlock {
                Name = "GarrisonDetails", Text = "Imperial Garrison — select a troop", FontSize = 14, Width = 210, Height = 105,
                Foreground = nativeDetails.Foreground, Background = nativeDetails.Background,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(574, 60, 0, 0), Padding = nativeDetails.Padding,
                TextWrapping = TextWrapping.Wrap, IsHitTestVisible = false
            };
            root.Children.Add(details);
            peasants = new TextBlock {
                Name = "GarrisonPeasants", FontSize = 12, Width = 210, Height = 20,
                Foreground = nativeDetails.Foreground, Background = nativeDetails.Background,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(574, 174, 0, 0), IsHitTestVisible = false
            };
            root.Children.Add(peasants);
            return root;
        }

        private static void AddEightArchFrame(Grid root, Image nativeBackground)
        {
            // UI-HUD 005 is a 1600x390 source rendered at 800x195. Its middle
            // stone bay spans 78 logical pixels. Repeat that native bay in eight
            // 68-pixel clipped columns; retain the native outer frame/details area.
            // This creates eight visible arches without changing shared atlas art.
            const float sourceLeft = 90, sourceWidth = 78;
            float scale = SlotPitch / sourceWidth;
            for (int i = 0; i < 8; i++) {
                var bay = new Grid {
                    Name = "GarrisonArch_" + i, Width = SlotPitch, Height = 195,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Margin = new Thickness(SlotLeft + i * SlotPitch, 0, 0, 0), IsHitTestVisible = false,
                    Clip = new RectangleGeometry { Rect = new Rect(0, 0, SlotPitch, 195) }
                };
                bay.Children.Add(new Image {
                    Source = nativeBackground.Source, Width = 800 * scale, Height = 195, Stretch = Stretch.Fill,
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    Margin = new Thickness(-sourceLeft * scale, 0, 0, 0), IsHitTestVisible = false
                });
                root.Children.Add(bay);
            }
        }

        private void Refresh(BuildingUIContext context, FrameworkElement root)
        {
            if (selectedGlobal != context.GlobalId) { hovered = -1; lastTrace = null; }
            selectedId = context.BuildingId; selectedGlobal = context.GlobalId;
            string status = "selected=" + selectedId + "/" + selectedGlobal + " owner=" + context.OwnerPlayerId + " enabled=";
            for (int i = 0; i < hitboxes.Length; i++)
            {
                bool enabled = recruitment.CanRecruit(selectedId, GarrisonRecruitment.Entries[i].Key);
                portraits[i].IsEnabled = enabled; portraits[i].IsChecked = hovered == i;
                hitboxes[i].IsEnabled = enabled;
                status += enabled ? "1" : "0";
            }
            UpdateDetails();
            peasants.Text = "Available peasants: " + context.ViewModel.AvailablePeasantText;
            status += " medium=" + MediumArmorBridge.Stock(context.OwnerPlayerId) +
                " swords=" + GamePlayerManagerAPI.Instance.GetGoodAmount(context.OwnerPlayerId, eGoods.STORED_SWORDS) +
                " maces=" + GamePlayerManagerAPI.Instance.GetGoodAmount(context.OwnerPlayerId, eGoods.STORED_MACES);
            if (status != lastTrace) { lastTrace = status; log.LogInfo("Garrison native UI refresh: " + status); }
        }

        private void UpdateDetails()
        {
            if (details == null) return;
            if (hovered < 0)
            {
                int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                int armor = MediumArmorBridge.Stock(owner);
                details.Text = "Imperial Garrison — select a troop\nMedium armour: " + (armor < 0 ? "unavailable" : armor.ToString()) +
                    "\nSwords: " + GamePlayerManagerAPI.Instance.GetGoodAmount(owner, eGoods.STORED_SWORDS);
                return;
            }
            GarrisonRecruitment.Entry entry = GarrisonRecruitment.Entries[hovered];
            details.Text = entry.Label + " — " + entry.Gold + " gold; " + DescribeGoods(entry);
        }

        private unsafe void Recruit(int index)
        {
            GarrisonRecruitment.Entry entry = GarrisonRecruitment.Entries[index];
            lock (GameSimulationAPI.SyncRoot)
            {
                if (disposed || MainViewModel.Instance?.Show_HUD_Building != true ||
                    GameData.Instance?.lastGameState?.in_structure != selectedId || GameData.Instance.app_sub_mode != 1 ||
                    !isGarrison(selectedId) || !GameBuildingManagerAPI.Instance.TryGetBuildingById(selectedId, out GameBuilding* building) ||
                    building == null || building->r_GlobalId != selectedGlobal) return;
                int amount = KeyManager.instance?.isCtrlDown() == true ? 1000 : KeyManager.instance?.isShiftDown() == true ? 5 : 1;
                bool queued = recruitment.Request(selectedId, entry.Key, amount);
                log.LogInfo("Garrison UI click: key=" + entry.Key + " origin=" + selectedId + "/" + selectedGlobal +
                    " amount=" + amount + " result=" + (queued ? "queued" : "rejected"));
            }
        }

        private static string DescribeGoods(GarrisonRecruitment.Entry entry)
        {
            UnitGoodCosts costs = entry.Goods;
            string result = "";
            foreach (eGoods32 good in new[] { costs.cost1, costs.cost2, costs.cost3, costs.cost4 })
            {
                if (good == eGoods32.STORED_NULL) continue;
                string name;
                switch (good)
                {
                    case eGoods32.STORED_SPEARS: name = "spear"; break;
                    case eGoods32.STORED_BOWS: name = "bow"; break;
                    case eGoods32.STORED_SWORDS: name = "sword"; break;
                    case eGoods32.STORED_MACES: name = "mace"; break;
                    case eGoods32.STORED_LEATHER_ARMOUR: name = "leather armour"; break;
                    case eGoods32.STORED_METAL_ARMOUR: name = "heavy armour"; break;
                    case eGoods32.STORED_PITCH_RAW: name = "pitch"; break;
                    case eGoods32.STORED_PITCH_REFINED: name = "pitch"; break;
                    case eGoods32._SE_REQUIRE_HORSE: name = "horse"; break;
                    default: name = good.ToString(); break;
                }
                result += (result.Length == 0 ? "" : ", ") + "1 " + name;
            }
            if (entry.UsesMedium) result += (result.Length == 0 ? "" : ", ") + "1 medium armour";
            return result.Length == 0 ? "no goods" : result;
        }

        public void Dispose() { if (disposed) return; disposed = true; registration.Dispose(); }
    }
}
