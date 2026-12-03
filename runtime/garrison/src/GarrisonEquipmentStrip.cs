using ByzantineSdk;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.IO;

namespace StrongholdStaticPreview
{
    // Stock and hover feedback only. Neither the row nor its children can submit orders.
    internal sealed class GarrisonEquipmentStrip
    {
        private readonly Cell[] cells;

        internal GarrisonEquipmentStrip(Grid root, MainViewModel view, Brush foreground, int left, int pitch)
        {
            cells = new[] {
                new Cell(eGoods32.STORED_BOWS, "Bows", StockIcon(view, eGoods.STORED_BOWS)),
                new Cell(eGoods32.STORED_SPEARS, "Spears", StockIcon(view, eGoods.STORED_SPEARS)),
                new Cell(eGoods32.STORED_MACES, "Maces", StockIcon(view, eGoods.STORED_MACES)),
                new Cell(eGoods32.STORED_SWORDS, "Swords", StockIcon(view, eGoods.STORED_SWORDS)),
                new Cell(eGoods32.STORED_LEATHER_ARMOUR, "Leather", StockIcon(view, eGoods.STORED_LEATHER_ARMOUR)),
                new Cell(eGoods32.STORED_NULL, "Medium", MediumIcon(view)),
                new Cell(eGoods32._SE_REQUIRE_HORSE, "Horses", null),
                new Cell(eGoods32.STORED_PITCH_RAW, "Pitch", StockIcon(view, eGoods.STORED_PITCH_RAW))
            };
            for (int i = 0; i < cells.Length; i++) cells[i].Attach(root, foreground, left + pitch * i, pitch);
        }

        internal void RefreshStock(int owner)
        {
            var players = GamePlayerManagerAPI.Instance;
            if (players == null || owner < 1 || owner > 8 || owner != players.GetLocalPlayerId())
            {
                foreach (var cell in cells) cell.SetStock(-1);
                return;
            }
            foreach (var cell in cells)
            {
                int stock;
                switch (cell.Good)
                {
                    case eGoods32.STORED_NULL:
                        stock = MediumArmorBridge.Stock(owner);
                        break;
                    case eGoods32._SE_REQUIRE_HORSE:
                        stock = GameData.Instance?.lastGameState?.total_horses_available ?? -1;
                        break;
                    default:
                        stock = players.GetGoodAmount(owner, (eGoods)cell.Good);
                        break;
                }
                // Retain the source's unavailable sentinel for the existing dash display.
                cell.SetStock(stock);
            }
        }

        internal void Highlight(GarrisonRecruitment.Entry hover)
        {
            foreach (var cell in cells) cell.Highlight(hover);
        }

        internal static bool Requires(GarrisonRecruitment.Entry entry, eGoods32 good)
        {
            if (good == eGoods32.STORED_NULL) return entry.UsesMedium;
            var cost = entry.Goods;
            return good == cost.cost1 || good == cost.cost2 || good == cost.cost3 || good == cost.cost4;
        }

        // Resolve on the actual view using the game's own good-to-image mapping. The
        // item name remains available while an image is unavailable, including at HUD rebuild.
        private static ImageSource StockIcon(MainViewModel view, eGoods good)
        {
            try { return view.getSmallGoodsIcon((int)good); }
            catch (Exception) { return null; }
        }

        private static ImageSource MediumIcon(MainViewModel view)
        {
            try
            {
                string plugins = System.IO.Path.GetDirectoryName(
                    System.IO.Path.GetDirectoryName(typeof(GarrisonEquipmentStrip).Assembly.Location));
                var file = new FileInfo(System.IO.Path.Combine(
                    plugins, "ByzantineArmorerUI", "assets", "medium_armor_normal.png"));
                return file.Exists && file.Length > 0 && file.Length <= 1024 * 1024
                    ? view.LoadImageFile(File.ReadAllBytes(file.FullName)) : null;
            }
            catch (Exception) { return null; }
        }

        private sealed class Cell
        {
            private readonly string label;
            private readonly ImageSource icon;
            private Grid element;
            private TextBlock count;
            private int shown = int.MinValue;
            internal readonly eGoods32 Good;

            internal Cell(eGoods32 good, string label, ImageSource icon)
            {
                Good = good; this.label = label; this.icon = icon;
            }

            internal void Attach(Grid root, Brush foreground, int left, int width)
            {
                element = new Grid {
                    Width = width, Height = 59, Margin = new Thickness(left, 131, 0, 0),
                    HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                    IsHitTestVisible = false
                };
                if (icon != null)
                    element.Children.Add(new Image {
                        Source = icon, Width = 40, Height = 31, Stretch = Stretch.Uniform,
                        HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Top,
                        IsHitTestVisible = false
                    });
                else
                    element.Children.Add(Text(label, 11, 8, foreground));
                count = Text("–", 14, 32, foreground);
                element.Children.Add(count);
                root.Children.Add(element);
            }

            private static TextBlock Text(string text, int size, int top, Brush foreground) => new TextBlock {
                Text = text, FontSize = size, Foreground = foreground, TextAlignment = TextAlignment.Center,
                VerticalAlignment = VerticalAlignment.Top, Margin = new Thickness(0, top, 0, 0), IsHitTestVisible = false
            };

            internal void SetStock(int value)
            {
                if (shown == value) return;
                shown = value;
                count.Text = value < 0 ? "–" : value.ToString();
            }

            internal void Highlight(GarrisonRecruitment.Entry hover)
            {
                float opacity = hover == null || Requires(hover, Good) ? 1 : 0.55f;
                if (element.Opacity != opacity) element.Opacity = opacity;
            }
        }
    }
}
