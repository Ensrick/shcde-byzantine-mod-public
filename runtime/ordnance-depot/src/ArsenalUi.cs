using System;
using System.Linq;
using System.Reflection;
using ByzantineSdk;
using CrusaderDE;
using Noesis;

namespace ByzantineOrdnance
{
    /// <summary>Plain candidate controls. No replacement image assets or native button mutations.</summary>
    internal sealed unsafe class ArsenalUi : IDisposable
    {
        private readonly OrdnanceRuntime runtime;
        private static readonly FieldInfo instance = typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private HUD_Main hud;
        private Panel buildHost, commandHost;
        private Button build;
        private StackPanel supplies;
        private TextBlock counts;
        private readonly IDisposable buildingPanel;
        internal ArsenalUi(OrdnanceRuntime runtime)
        {
            this.runtime = runtime;
            buildingPanel = GameBuildingUIAPI.RegisterRecruitmentPanel("byzantine:imperial_arsenal",
                context => { lock (GameSimulationAPI.SyncRoot) return runtime.TryDepot(context.BuildingId, out _); },
                context => {
                    var native = context.HUD.RefBarracksPanel;
                    var panel = new StackPanel { Width = native.Width, Height = native.Height, Margin = native.Margin,
                        HorizontalAlignment = native.HorizontalAlignment, VerticalAlignment = native.VerticalAlignment,
                        Background = new SolidColorBrush(Color.FromArgb(245, 46, 41, 32)) };
                    panel.Children.Add(new TextBlock { Text = "Imperial Arsenal", FontSize = 22, Margin = new Thickness(12) });
                    panel.Children.Add(new TextBlock { Text = "Javelins: three per Vanguard.\nFuel: six bursts per Siphoner; one pitch per refill.\nSelect troops and use Refill; they must reach the entrance.", FontSize = 14, Margin = new Thickness(12) });
                    return panel;
                }, (context, panel) => { });
        }
        private static Button Button(string label, Action action)
        {
            var b = new Button { Content = label, FontSize = 13, Height = 26, Margin = new Thickness(3) };
            b.Click += delegate { action(); }; return b;
        }
        internal void Update()
        {
            var vm = instance?.GetValue(null) as MainViewModel;
            if (vm?.HUDmain == null) return;
            if (!ReferenceEquals(hud, vm.HUDmain))
            {
                Detach(); hud = vm.HUDmain;
                buildHost = hud.FindName("BuildMenuGrid") as Panel;
                commandHost = hud.Parent as Panel;
                if (buildHost != null)
                {
                    build = Button("Imperial Arsenal", () => runtime.BeginPlacement());
                    build.Width = 150; build.Height = 24; build.Margin = new Thickness(360, 82, 0, 0);
                    build.HorizontalAlignment = HorizontalAlignment.Left; build.VerticalAlignment = VerticalAlignment.Top;
                    Panel.SetZIndex(build, 80); buildHost.Children.Add(build);
                }
                if (commandHost != null)
                {
                    supplies = new StackPanel { Orientation = Orientation.Horizontal,
                        HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom,
                        Margin = new Thickness(350, 0, 0, 180), Background = new SolidColorBrush(Color.FromArgb(245, 46, 41, 32)) };
                    counts = new TextBlock { FontSize = 13, Margin = new Thickness(8), Foreground = new SolidColorBrush(Colors.White) };
                    supplies.Children.Add(counts); supplies.Children.Add(Button("Refill", runtime.OrderNearestRefill));
                    supplies.Children.Add(Button("Hold fire", () => runtime.SetHold(true)));
                    supplies.Children.Add(Button("Fire at will", () => runtime.SetHold(false)));
                    Panel.SetZIndex(supplies, 80); commandHost.Children.Add(supplies);
                }
            }
            if (build != null) build.Visibility = runtime.Enabled && vm.Show_HUD_Main && vm.SubMode == 10 && vm.buildScreenID == 1 &&
                (!vm.IsMapEditorMode || vm.MEMode == 1) ? Visibility.Visible : Visibility.Hidden;
            if (supplies != null)
            {
                int[] selected = runtime.Selected();
                supplies.Visibility = runtime.Enabled && !vm.IsMapEditorMode && selected.Length > 0 ? Visibility.Visible : Visibility.Hidden;
                counts.Text = string.Join("  ", selected.Take(3).Select(id => runtime.Read(id, out Soldier s, out StockView v)
                    ? s.Kind + ": " + v.Count + "/" + v.Capacity + (v.Hold ? " held" : "") : "unavailable"));
            }
        }
        private void Detach()
        {
            if (build != null) buildHost?.Children.Remove(build);
            if (supplies != null) commandHost?.Children.Remove(supplies);
            hud = null; buildHost = commandHost = null; build = null; supplies = null; counts = null;
        }
        public void Dispose() { Detach(); buildingPanel.Dispose(); }
    }
}
