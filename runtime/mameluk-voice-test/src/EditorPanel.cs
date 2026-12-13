using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using System;
using System.IO;
using System.Reflection;

namespace MamelukVoiceTest
{
    /// <summary>
    /// The Mameluk tile on the Map Editor's Arabian troop tab (RadioButtonMEArabTroops, SubMode 29,
    /// screen 12). It lives in the native BuildMenuGrid next to the stock Arabian units, uses their
    /// BTN_Building style and the Mameluk portrait, and sits right of the last visible stock tile
    /// (measured each time the tab shows, so other mods that move or hide stock tiles are respected).
    /// Clicking arms the same editor placement as before.
    /// </summary>
    internal sealed class EditorPanel
    {
        private const int ArabSubMode = 29, ArabScreen = 12;
        private const float TileHeight = 55f, Gap = 4f;
        private static readonly string[] ArabRow =
        {
            "ButtonBuildMEArabBow", "ButtonBuildMEArabSlave", "ButtonBuildMEArabSlinger", "ButtonBuildMEArabAssassin",
            "ButtonBuildMEArabHorseArcher", "ButtonBuildMEArabSwordsman", "ButtonBuildMEArabGrenadier", "ButtonBuildMEArabBallista"
        };
        private static readonly FieldInfo instance=typeof(MainViewModel).GetField("instance",BindingFlags.Static|BindingFlags.NonPublic);
        private readonly Runtime runtime;
        private readonly ManualLogSource log;
        private readonly string portraitPath;
        private HUD_Main hud;
        private Grid menu;
        private Button tile, styleSource;
        private Button[] row;
        private bool failed, iconSet, placedLogged;
        /// <summary>Any editor troop tab (European, Arabian, Byzantine): placement and the S1 probe stay armed here, as before.</summary>
        internal bool Active { get; private set; }
        /// <summary>The Arabian troop tab, where the tile is shown.</summary>
        internal bool OnArabTab { get; private set; }
        internal EditorPanel(Runtime runtime,ManualLogSource log,string pluginDirectory=null)
        {
            this.runtime=runtime; this.log=log;
            portraitPath=System.IO.Path.Combine(pluginDirectory ?? System.IO.Path.GetDirectoryName(typeof(EditorPanel).Assembly.Location),"art","portrait.png");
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
                OnArabTab=Active && vm.SubMode==ArabSubMode && vm.buildScreenID==ArabScreen;
                bool usable=OnArabTab && runtime.Ready && runtime.ArtAvailable && !SHCDESE.API.GameNetworkAPI.IsMultiplayerGame();
                if(OnArabTab && !iconSet) SetIcon(vm);
                if(OnArabTab) Place();
                Visibility shown=OnArabTab ? Visibility.Visible : Visibility.Hidden;
                tile.Visibility=shown;
                PropEx.SetButtonVisibility(tile,shown);
                tile.IsEnabled=usable;
                tile.IsHitTestVisible=usable;
                tile.Opacity=usable ? 1f : 0.48f;
            }
            catch(Exception ex)
            {
                failed=true;
                try { Detach(); } catch(Exception cleanup) { log.LogWarning(cleanup.Message); }
                log.LogError("Mameluk editor tile removed after failure: "+ex);
            }
        }
        private void Attach(HUD_Main target)
        {
            Detach(); hud=target;
            menu=hud.FindName("BuildMenuGrid") as Grid ?? throw new InvalidOperationException("HUD_Main.BuildMenuGrid missing");
            row=new Button[ArabRow.Length];
            for(int i=0;i<ArabRow.Length;i++)
                row[i]=hud.FindName(ArabRow[i]) as Button ?? throw new InvalidOperationException(ArabRow[i]+" missing");
            styleSource=row[0];
            tile=new Button { Height=TileHeight, Width=Math.Max(30f,(float)Math.Round(TileHeight*128f/204f)),
                Margin=new Thickness(220,2,0,0),
                HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Top,
                Style=styleSource.Style, Tag="Mameluk", ToolTip="Mameluk",
                Visibility=Visibility.Hidden, IsEnabled=false };
            PropEx.SetButtonVisibility(tile,Visibility.Hidden);
            tile.Click+=OnSpawn;
            menu.Children.Add(tile);
            iconSet=false; placedLogged=false;
            log.LogInfo("Mameluk tile attached to the editor's Arabian troop tab (BuildMenuGrid, after the last visible stock unit).");
        }
        private void SetIcon(MainViewModel vm)
        {
            iconSet=true;
            if(!File.Exists(portraitPath)) { log.LogWarning("Mameluk editor portrait missing: "+portraitPath); return; }
            ImageSource icon=vm.LoadImageFile(File.ReadAllBytes(portraitPath));
            if(icon==null) { log.LogWarning("Mameluk editor portrait could not be loaded."); return; }
            PropEx.SetSprite1(tile,icon);
            PropEx.SetSprite2(tile,icon);
        }
        private void Place()
        {
            float right=float.MinValue, top=2f;
            foreach(Button b in row)
            {
                if(b.Visibility!=Visibility.Visible || PropEx.GetButtonVisibility(b)!=Visibility.Visible) continue;
                float w=b.ActualWidth;
                if(w<=0 || float.IsNaN(w)) return; // not laid out yet; try next frame
                if(b.Margin.Left+w>right) right=b.Margin.Left+w;
            }
            if(right==float.MinValue) return;
            float x=right+Gap;
            if(Math.Abs(tile.Margin.Left-x)>0.5f) tile.Margin=new Thickness(x,top,0,0);
            if(!placedLogged)
            {
                placedLogged=true;
                log.LogInfo($"Mameluk tile placed at x={x:0} y={top:0} ({tile.Width:0}x{tile.Height:0}) right of the stock Arabian units.");
            }
        }
        private void OnSpawn(object sender,RoutedEventArgs args) { if(OnArabTab) runtime.Arm(); }
        internal void Detach()
        {
            Active=false; OnArabTab=false;
            if(tile!=null) { tile.Click-=OnSpawn; menu?.Children.Remove(tile); }
            hud=null; menu=null; tile=null; row=null; styleSource=null;
        }
    }
}
