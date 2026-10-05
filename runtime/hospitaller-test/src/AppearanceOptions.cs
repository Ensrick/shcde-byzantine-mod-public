using BepInEx.Configuration;
using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using System;
using System.Reflection;

namespace HospitallerTest
{
    internal sealed class AppearanceOptions : IDisposable
    {
        private static readonly FieldInfo instance=typeof(MainViewModel).GetField("instance",BindingFlags.Static|BindingFlags.NonPublic);
        private readonly ConfigEntry<Outfit> choice;
        private readonly AppearanceBank bank;
        private readonly ManualLogSource log;
        private HUD_Options attached;
        private StackPanel parent, row;
        private Grid playerPage, lordGrid;
        private ComboBox select;
        private bool synchronizing, failed;

        internal AppearanceOptions(ConfigEntry<Outfit> choice,AppearanceBank bank,ManualLogSource log)
        { this.choice=choice; this.bank=bank; this.log=log; }

        internal void Update()
        {
            if(failed) return;
            try
            {
                MainViewModel vm=instance?.GetValue(null) as MainViewModel;
                HUD_Options options=vm?.HUDOptions;
                Grid current=(options?.FindName("CrusaderLordButton") as Button)?.Parent as Grid;
                if(!ReferenceEquals(attached,options) || !ReferenceEquals(lordGrid,current) ||
                    (row!=null && !ReferenceEquals(row.Parent,parent))) Attach(options,current);
                if(row==null) return;
                bool visible=AppearancePolicy.ShowOptions(attached.IsVisible,playerPage.IsVisible,
                    GameNetworkAPI.IsMultiplayerGame() || GameNetworkAPI.IsLobbyEnvironment() || GameNetworkAPI.IsNetworkedEnvironment());
                row.Visibility=visible ? Visibility.Visible : Visibility.Collapsed;
                row.IsHitTestVisible=visible;
                Synchronize();
            }
            catch(Exception ex)
            {
                failed=true; Detach(); log.LogError("Military-order Options selector removed: "+ex);
            }
        }
        private void Attach(HUD_Options options,Grid current)
        {
            Detach();
            if(options==null || current==null) return;
            playerPage=options.FindName("NameSettings") as Grid;
            parent=current.Parent as StackPanel;
            if(playerPage==null || parent==null) return;
            attached=options; lordGrid=current;
            row=new StackPanel { Width=350,Orientation=Orientation.Vertical,Margin=new Thickness(0,6,0,10),
                HorizontalAlignment=HorizontalAlignment.Center,Visibility=Visibility.Collapsed };
            row.Children.Add(new TextBlock { Text="Military Order",FontSize=24,TextAlignment=TextAlignment.Center,
                Margin=new Thickness(0,0,0,4) });
            select=new ComboBox { Width=300,Height=32,FontSize=19,HorizontalAlignment=HorizontalAlignment.Center };
            select.Items.Add(new ComboBoxItem { Content="Hospitaller" });
            select.Items.Add(new ComboBoxItem { Content="Templar",IsEnabled=bank.TemplarReady,
                ToolTip=bank.TemplarReady ? null : "Complete Templar animation bank not installed" });
            Synchronize(); select.SelectionChanged+=Changed;
            row.Children.Add(select);
            // This is in the native scrollable Player panel's flow, not a HUD overlay.
            parent.Children.Insert(parent.Children.IndexOf(current)+1,row);
        }
        private void Synchronize()
        {
            int index=bank.Effective==Outfit.Templar ? 1 : 0;
            if(select.SelectedIndex==index) return;
            synchronizing=true;
            try { select.SelectedIndex=index; } finally { synchronizing=false; }
        }
        private void Changed(object sender,SelectionChangedEventArgs args)
        {
            if(synchronizing || row.Visibility!=Visibility.Visible || !row.IsHitTestVisible) return;
            if(GameNetworkAPI.IsMultiplayerGame() || GameNetworkAPI.IsLobbyEnvironment() || GameNetworkAPI.IsNetworkedEnvironment()) return;
            if(select.SelectedIndex!=0 && select.SelectedIndex!=1) return;
            Outfit requested=select.SelectedIndex==1 ? Outfit.Templar : Outfit.Hospitaller;
            if(requested==Outfit.Templar && !bank.TemplarReady) { Synchronize(); return; }
            Outfit before=choice.Value;
            try { choice.Value=requested; choice.ConfigFile.Save(); }
            catch(Exception ex)
            { choice.Value=before; Synchronize(); log.LogError("Military-order preference could not save: "+ex); }
        }
        private void Detach()
        {
            if(select!=null) select.SelectionChanged-=Changed;
            if(row!=null) parent?.Children.Remove(row);
            attached=null; parent=row=null; playerPage=lordGrid=null; select=null;
        }
        public void Dispose() => Detach();
    }
}
