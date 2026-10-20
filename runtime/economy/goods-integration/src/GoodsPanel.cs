using System;
using System.IO;
using System.Linq;
using CrusaderDE;
using Noesis;

namespace ByzantineGoodsIntegration
{
    internal sealed class GoodsPanel
    {
        private readonly PublishedViewModel viewModels = new PublishedViewModel();
        private readonly Integration runtime;
        private readonly string assets;
        private HUD_Scenario scenario;
        private Grid traderGrid;
        private Button tradeButton;
        private HUD_MissionOver results;
        private Grid summary;
        private TextBlock produced, bought, sold, equipped;
        private bool scenarioFailed, resultsFailed;
        internal GoodsPanel(Integration owner, string assetDirectory) { runtime = owner; assets = assetDirectory; }
        internal void Update()
        {
            var vm = viewModels.ReadLoaded();
            if (vm == null) return;
            if (!scenarioFailed && vm.HUDScenario != null)
            {
                try
                {
                    if (!ReferenceEquals(scenario, vm.HUDScenario)) AttachScenario(vm.HUDScenario, vm);
                    if (tradeButton != null && IsEditingTrading(vm))
                    {
                        bool allowed = runtime.TradingAllowed();
                        PropEx.SetTextRight(tradeButton, Translate.Instance.lookUpText(global::Enums.eTextSections.TEXT_SCENARIO,
                            allowed ? global::Enums.eTextValues.TEXT_SCN_ON : global::Enums.eTextValues.TEXT_SCN_OFF));
                        PropEx.SetBorderVisibility(tradeButton, allowed ? Visibility.Visible : Visibility.Hidden);
                        tradeButton.IsEnabled = !runtime.State.Corrupt && runtime.SinglePlayer;
                    }
                }
                catch (Exception ex) { scenarioFailed = true; runtime.Error("scenario_ui", ex); }
            }
            if (!resultsFailed && vm.HUDMissionOver != null && vm.Show_HUD_MissionOver)
            {
                try
                {
                    if (!ReferenceEquals(results, vm.HUDMissionOver)) AttachResults(vm.HUDMissionOver, vm);
                    var counts = runtime.Results;
                    summary.Visibility = counts == null ? Visibility.Hidden : Visibility.Visible;
                    if (counts != null)
                    {
                        int player = runtime.ResultPlayer;
                        produced.Text = "Produced  " + counts[player, 0]; bought.Text = "Bought  " + counts[player, 1];
                        sold.Text = "Sold  " + counts[player, 2]; equipped.Text = "Equipped  " + counts[player, 3];
                    }
                }
                catch (Exception ex) { resultsFailed = true; runtime.Error("results_ui", ex); }
            }
            else if (summary != null) summary.Visibility = Visibility.Hidden;
        }
        internal bool EditingTrading => IsEditingTrading(viewModels.ReadLoaded());
        internal bool IsEditingTrading(MainViewModel vm) => vm != null && traderGrid?.IsVisible == true &&
            vm.ScenarioEditorMode == global::Enums.ScenarioViews.TradedGoods;
        private void AttachScenario(HUD_Scenario target, MainViewModel vm)
        {
            scenario = target;
            var grid = target.FindName("ScenarioViewTradedGoods") as Grid ?? throw new MissingMemberException("ScenarioViewTradedGoods");
            traderGrid = grid;
            // Native 6-column goods matrix: the fifth cell of the armor row is
            // unused. Retain every existing icon and All/None command.
            var template = grid.Children.OfType<Button>().Single(button => (button.CommandParameter as string) == "24");
            if (grid.Children.OfType<Button>().Any(button => button.HorizontalAlignment == HorizontalAlignment.Left &&
                button.VerticalAlignment == VerticalAlignment.Bottom && button.Margin.Left == 510 && button.Margin.Bottom == 150))
                throw new InvalidOperationException("Medium scenario slot is already occupied; refusing to cover another mod's control.");
            tradeButton = new Button {
                Name = "ByzantineMediumTrading", Width = template.Width, Height = template.Height,
                Style = template.Style, HorizontalAlignment = template.HorizontalAlignment,
                VerticalAlignment = template.VerticalAlignment, Margin = new Thickness(510, 0, 0, 150) };
            PropEx.SetSprite1(tradeButton, vm.LoadImageFile(File.ReadAllBytes(System.IO.Path.Combine(assets, "medium_armor_normal.png"))));
            PropEx.SetSprite1Width(tradeButton, 26); PropEx.SetSprite1Height(tradeButton, 26);
            PropEx.SetGlowButtonFontSize(tradeButton, vm.ScenarioTradeTextSize);
            PropEx.SetGlowButtonTextHeight(tradeButton, vm.ScenarioTradeTextHeight);
            PropEx.SetTextCentre(tradeButton, ""); PropEx.SetTextLeft(tradeButton, "");
            tradeButton.Click += (s, e) => {
                try { if (EditingTrading && runtime.SinglePlayer) runtime.SetTrading(!runtime.TradingAllowed()); }
                catch (Exception ex) { runtime.Error("scenario_command", ex); }
            };
            tradeButton.MouseEnter += (s, e) => vm.HUDmain.SetRolloverOtherString("Medium armor trading");
            tradeButton.MouseLeave += (s, e) => vm.HUDmain.SetRolloverOtherString("");
            grid.Children.Add(tradeButton);
            runtime.Info("scenario_ui", "Medium armor attached to native traded-goods matrix.");
        }
        private void AttachResults(HUD_MissionOver target, MainViewModel vm)
        {
            results = target;
            var root = target.FindName("LayoutRoot") as Grid ?? throw new MissingMemberException("MissionOver.LayoutRoot");
            summary = new Grid { Name = "ByzantineMediumResults", Width = 850, Height = 65,
                HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(0, 0, 0, 100), IsHitTestVisible = false, Visibility = Visibility.Hidden };
            var image = new Image { Width = 40, Height = 40, HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Center,
                Source = vm.LoadImageFile(File.ReadAllBytes(System.IO.Path.Combine(assets, "medium_armor_normal.png"))) };
            summary.Children.Add(image);
            Label("Medium armor", 50, 0, 800, 23);
            produced = Label("", 50, 30, 190, 24); bought = Label("", 250, 30, 190, 24);
            sold = Label("", 450, 30, 190, 24); equipped = Label("", 650, 30, 190, 24);
            root.Children.Add(summary);
            runtime.Info("results_ui", "Medium armor local-player counters attached; native scoring remains unchanged.");
        }
        private TextBlock Label(string text, float x, float y, float width, float font)
        {
            var label = new TextBlock { Text = text, FontSize = font, Width = width,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(x, y, 0, 0), Foreground = new SolidColorBrush(Color.FromArgb(255, 239, 243, 198)), IsHitTestVisible = false };
            summary.Children.Add(label); return label;
        }
    }
}
