using BepInEx.Logging;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using SHCDESE.API;
using System;
using System.IO;
using System.Reflection;

namespace ByzantinePreview
{
    /// <summary>
    /// A ninth, project-owned tile on the pregame Options Lord page. The native grid is hidden
    /// during a simulation. This tile never sends a new LordType value: 0-7 remain the engine's
    /// values and the private appearance route decides which exact Lord gets Byzantine art.
    ///
    /// The own-art portrait occupies the unused centre position in the native 60x60 Lord grid.
    /// Its placement and visual style still need in-game QA.
    /// </summary>
    internal sealed class LordOptionsSelector : IDisposable
    {
        private delegate void ButtonClickedDelegate(HUD_Options self, int command);
        private static readonly FieldInfo ViewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly LordAppearanceRoute route;
        private readonly string portraitPath;
        private Hook nativeClickHook;
        private ButtonClickedDelegate nativeClickOriginal;
        private HUD_Options attached;
        private Grid lordGrid;
        private Button tile;
        private Button nativeCrusaderTile;
        private SolidColorBrush normalBrush, selectedBrush;
        private bool? lastSelected;
        private bool lordPageVisible;
        private bool portraitLoaded;
        private bool internalCrusaderBaseClick;
        private bool failed;

        private static bool IsMultiplayerContext() => GameNetworkAPI.IsMultiplayerGame() ||
            GameNetworkAPI.IsLobbyEnvironment();

        internal LordOptionsSelector(ManualLogSource log, LordAppearanceRoute route, string portraitPath)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.route = route ?? throw new ArgumentNullException(nameof(route));
            this.portraitPath = portraitPath;
        }

        internal void Install()
        {
            MethodInfo click = typeof(HUD_Options).GetMethod(nameof(HUD_Options.ButtonClicked),
                BindingFlags.Public | BindingFlags.Instance)
                ?? throw new MissingMethodException(nameof(HUD_Options), nameof(HUD_Options.ButtonClicked));
            nativeClickHook = new Hook(click, (ButtonClickedDelegate)NativeButtonClicked);
            nativeClickOriginal = nativeClickHook.GenerateTrampoline<ButtonClickedDelegate>();
        }

        private void NativeButtonClicked(HUD_Options self, int command)
        {
            // Snapshot before stock handles the click: the locked Scribe tile only opens the
            // newsletter prompt and is not a successful choice of native Lord art.
            bool singlePlayer = !IsMultiplayerContext();
            bool clearsChoice = LordAppearanceData.ClearsByzantineChoice(command,
                FrontendMenus.newsletterSignUp, singlePlayer, internalCrusaderBaseClick);
            nativeClickOriginal(self, command);
            // Multiplayer uses stock Lord selection. It must not erase the saved
            // single-player Byzantine preference while the ninth tile is hidden.
            if (clearsChoice)
                route.SelectNative();
            else if (command == -1000 && route.PlayerSelected && singlePlayer)
            {
                // Stock MouseLeave restores its selected native Lord label. Our ninth
                // appearance keeps the native LordType, so restore our label here instead.
                MainViewModel vm = ViewModelField?.GetValue(null) as MainViewModel;
                if (vm != null) vm.Options_CurrentLord = "Byzantine";
            }
        }

        /// <summary>Call on the Unity thread from PreviewDriver.Update.</summary>
        internal void Update()
        {
            if (failed) return;
            try
            {
                MainViewModel vm = ViewModelField?.GetValue(null) as MainViewModel;
                HUD_Options options = vm?.HUDOptions;
                Button currentCrusaderTile = options?.FindName("CrusaderLordButton") as Button;
                if (!ReferenceEquals(options, attached) ||
                    !ReferenceEquals(currentCrusaderTile, nativeCrusaderTile) ||
                    (tile != null && !ReferenceEquals(tile.Parent, lordGrid))) Attach(options);
                if (tile == null || nativeCrusaderTile == null) return;
                bool lordPage = options != null && options.IsVisible && nativeCrusaderTile.IsVisible;
                bool multiplayer = IsMultiplayerContext();
                // A Byzantine preference from an earlier session may still have an
                // Arabic/Bedouin native type underneath. Reapply the Crusader base
                // while in the frontend, before a new single-player map is created.
                if (!multiplayer && !vm.Show_InGame && route.PlayerSelected &&
                    Director.instance != null && !Director.instance.SimRunning)
                    ApplyCrusaderBuildingStyle();
                bool enteredLordPage = lordPage && !lordPageVisible;
                lordPageVisible = lordPage;
                tile.Visibility = lordPage && !multiplayer ? Visibility.Visible : Visibility.Collapsed;
                bool justSelectedByzantine = lastSelected != route.PlayerSelected && route.PlayerSelected;
                if (lastSelected != route.PlayerSelected)
                {
                    lastSelected = route.PlayerSelected;
                    if (!portraitLoaded) tile.Content = route.PlayerSelected ? "BYZ ✓" : "BYZ";
                    tile.Background = route.PlayerSelected ? selectedBrush : normalBrush;
                    // LordType 0 underlies Byzantine for cathedral buildings, but
                    // only the Byzantine portrait should look selected in Options.
                    if (ConfigSettings.Settings_LordType == LordAppearanceData.ByzantineBaseLordType)
                        SetCrusaderPortraitSelected(vm, !route.PlayerSelected);
                }
                // Native MouseEnter previews each stock portrait's name. Set our label only
                // on page entry or selection, then let native hover/leave events own it.
                if (lordPage && !multiplayer && route.PlayerSelected &&
                    (enteredLordPage || justSelectedByzantine))
                    vm.Options_CurrentLord = "Byzantine";
            }
            catch (Exception ex)
            {
                failed = true;
                log.LogError("Byzantine Lord Options tile unavailable; stock choices remain. " + ex);
                Detach();
            }
        }

        private void Attach(HUD_Options options)
        {
            Detach();
            if (options == null) return;
            nativeCrusaderTile = options.FindName("CrusaderLordButton") as Button;
            if (nativeCrusaderTile == null) return;
            lordGrid = nativeCrusaderTile.Parent as Grid
                ?? throw new InvalidOperationException("The stock Lord selector parent grid is missing.");
            attached = options;
            normalBrush = new SolidColorBrush(Color.FromArgb(255, 58, 39, 69));
            selectedBrush = new SolidColorBrush(Color.FromArgb(255, 117, 81, 38));
            // The eight stock portraits are 60x60 on four columns and two rows. This
            // unoccupied centre cell on row two uses the same size and click region.
            tile = new Button
            {
                Content = "BYZ", Width = 60, Height = 60, FontSize = 11,
                Padding = new Thickness(2),
                Margin = new Thickness(0, 95, 0, 5),
                HorizontalAlignment = HorizontalAlignment.Center,
                VerticalAlignment = VerticalAlignment.Top,
                Background = normalBrush,
                Foreground = new SolidColorBrush(Color.FromArgb(255, 248, 227, 172)),
                Visibility = Visibility.Collapsed
            };
            ImageSource icon = LoadPortrait();
            if (icon != null)
            {
                var stack = new StackPanel { Orientation = Orientation.Vertical };
                stack.Children.Add(new Image { Source = icon, Width = 52, Height = 43,
                    Stretch = Stretch.Uniform });
                stack.Children.Add(new TextBlock { Text = "BYZ", FontSize = 9, Width = 52,
                    TextAlignment = TextAlignment.Center,
                    Foreground = new SolidColorBrush(Color.FromArgb(255, 248, 227, 172)) });
                tile.Content = stack;
                portraitLoaded = true;
            }
            tile.Click += OnByzantineClick;
            Panel.SetZIndex(tile, 100);
            lordGrid.Children.Add(tile);
            log.LogInfo("Byzantine Lord Options tile attached to the current native selector.");
        }

        private ImageSource LoadPortrait()
        {
            if (string.IsNullOrEmpty(portraitPath) || !File.Exists(portraitPath)) return null;
            try
            {
                MainViewModel vm = ViewModelField?.GetValue(null) as MainViewModel;
                return vm?.LoadImageFile(File.ReadAllBytes(portraitPath));
            }
            catch (Exception ex)
            {
                log.LogWarning("Byzantine Lord portrait could not load; using text on its Options tile. " + ex.Message);
                return null;
            }
        }

        private void OnByzantineClick(object sender, RoutedEventArgs args)
        {
            if (IsMultiplayerContext())
                return;
            try
            {
                // Use the native UI's complete LordType path (config save and engine
                // action) so Byzantine inherits the Crusader cathedral building style.
                // The internal command is guarded in NativeButtonClicked above.
                ApplyCrusaderBuildingStyle();
                route.SelectByzantine();
                log.LogInfo("Byzantine Lord selected in pregame Options.");
                MainViewModel vm = ViewModelField?.GetValue(null) as MainViewModel;
                if (vm != null) vm.Options_CurrentLord = "Byzantine";
            }
            catch (Exception ex)
            {
                log.LogError("Byzantine Lord choice could not apply the Crusader building style. " + ex);
            }
        }

        private void ApplyCrusaderBuildingStyle()
        {
            if (ConfigSettings.Settings_LordType == LordAppearanceData.ByzantineBaseLordType)
                return;
            if (attached == null)
                throw new InvalidOperationException("The native Lord selector is unavailable.");
            internalCrusaderBaseClick = true;
            try
            {
                attached.ButtonClicked(LordAppearanceData.CrusaderTileCommand);
                if (ConfigSettings.Settings_LordType != LordAppearanceData.ByzantineBaseLordType)
                    throw new InvalidOperationException("The native Crusader Lord choice did not apply.");
            }
            finally { internalCrusaderBaseClick = false; }
        }

        private void SetCrusaderPortraitSelected(MainViewModel vm, bool selected)
        {
            var normal = vm.GameSprites[396];
            var over = vm.GameSprites[397];
            PropEx.SetSprite1(nativeCrusaderTile, selected ? over : normal);
            PropEx.SetSprite2(nativeCrusaderTile, over);
            PropEx.SetSprite3(nativeCrusaderTile, over);
            PropEx.SetSprite4(nativeCrusaderTile, selected ? over : normal);
        }

        private void Detach()
        {
            if (lordGrid != null && tile != null)
            {
                tile.Click -= OnByzantineClick;
                lordGrid.Children.Remove(tile);
            }
            tile = nativeCrusaderTile = null;
            lordGrid = null;
            attached = null;
            normalBrush = selectedBrush = null;
            lastSelected = null;
            lordPageVisible = false;
            portraitLoaded = false;
            internalCrusaderBaseClick = false;
        }

        public void Dispose()
        {
            Detach();
            try { nativeClickHook?.Dispose(); }
            catch (Exception ex) { log.LogWarning("Lord Options hook could not unwind: " + ex.Message); }
            nativeClickHook = null;
            nativeClickOriginal = null;
        }
    }
}
