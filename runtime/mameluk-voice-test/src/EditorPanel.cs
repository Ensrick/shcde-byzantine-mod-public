using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.Reflection;

namespace MamelukVoiceTest
{
    internal sealed class EditorPanel
    {
        private static readonly FieldInfo instance=typeof(MainViewModel).GetField("instance",BindingFlags.Static|BindingFlags.NonPublic);
        private readonly Runtime runtime;
        private readonly ManualLogSource log;
        private HUD_Main hud;
        private Grid root, panel;
        private Button spawn;
        private bool failed;
        internal bool Active { get; private set; }
        internal EditorPanel(Runtime runtime,ManualLogSource log)
        {
            this.runtime=runtime; this.log=log;
            if(instance==null || instance.FieldType!=typeof(MainViewModel))
                throw new MissingFieldException("MainViewModel.instance contract differs");
        }
        internal static MainViewModel VM() => instance?.GetValue(null) as MainViewModel;
        internal void Update()
        {
            if(failed) return;
            try
            {
                MainViewModel vm=VM();
                if(vm?.HUDmain==null) { Detach(); return; }
                if(!ReferenceEquals(hud,vm.HUDmain)) Attach(vm.HUDmain);
                Active=VoicePolicy.Active(vm.IsMapEditorMode,vm.Show_HUD_Main,vm.MEMode,vm.SubMode,vm.buildScreenID);
                panel.Visibility=Active ? Visibility.Visible : Visibility.Hidden;
                panel.IsHitTestVisible=Active;
                spawn.IsEnabled=runtime.Ready && Active && !SHCDESE.API.GameNetworkAPI.IsMultiplayerGame();
                if (runtime.ArtAvailable && (string)spawn.Content != "Place Mameluk")
                {
                    spawn.Content = "Place Mameluk";
                    spawn.ToolTip = "Place the custom Mameluk. Select him and issue orders to hear the Arabic dialogue.";
                }
            }
            catch(Exception ex)
            {
                failed=true;
                try { Detach(); } catch(Exception cleanup) { log.LogWarning(cleanup.Message); }
                log.LogError("Mameluk standalone editor panel removed after failure: "+ex);
            }
        }
        private void Attach(HUD_Main target)
        {
            Detach(); hud=target;
            root=hud.FindName("LayoutRoot") as Grid ?? throw new InvalidOperationException("HUD_Main.LayoutRoot missing");
            panel=new Grid { Width=228,Height=35,
                Margin=new Thickness(284,124,0,0),
                HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Top,
                Background=new SolidColorBrush(Color.FromArgb(248,35,42,30)),Visibility=Visibility.Hidden };
            spawn=new Button { Content="Place Mameluk (voice test)",Width=220,Height=27,FontSize=14,
                Margin=new Thickness(4,4,0,0),Padding=new Thickness(3,1,3,1),
                HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Top,
                Background=new SolidColorBrush(Color.FromArgb(255,79,91,48)),
                Foreground=new SolidColorBrush(Color.FromArgb(255,255,242,202)),
                ToolTip="Mameluk voices only. Horse Archer placeholder art and stats. Select and order to hear the actor." };
            spawn.Click+=OnSpawn; panel.Children.Add(spawn);
            Panel.SetZIndex(panel,100); root.Children.Add(panel);
            log.LogInfo("Standalone Place Mameluk (voice test) button attached below Cheer, clear of the landscape toggle; no animation dropdown.");
        }
        private void OnSpawn(object sender,RoutedEventArgs args) { if(Active) runtime.Arm(); }
        internal void Detach()
        {
            Active=false;
            if(spawn!=null) spawn.Click-=OnSpawn;
            if(panel!=null) root?.Children.Remove(panel);
            hud=null; root=panel=null; spawn=null;
        }
    }
}
