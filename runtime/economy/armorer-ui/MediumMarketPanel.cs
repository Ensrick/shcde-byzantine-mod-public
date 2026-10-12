using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using BepInEx.Logging;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using Noesis;
using SHCDESE.API;
using Path = System.IO.Path;

namespace ByzantineArmorerUI
{
    // Extend the actual mode-57 trade panel. Never create another trade panel or
    // put a virtual resource ID into the engine's fixed 25-resource arrays.
    internal sealed class MediumMarketPanel : IDisposable
    {
        private delegate void Command(MainViewModel self, object parameter);
        private delegate void Refresh(FatControler self);
        private static readonly FieldInfo VmField = typeof(MainViewModel).GetField("instance", BindingFlags.NonPublic | BindingFlags.Static);
        private readonly ManualLogSource log;
        private readonly MediumEconomy economy;
        private readonly string assets;
        private readonly List<Hook> hooks = new List<Hook>();
        private readonly MediumTradeSession session = new MediumTradeSession();
        private readonly Command nativeOpen, nativeCycle, nativeTrade, nativeBack, nativeExtended;
        private readonly Refresh nativeRefresh;
        private readonly List<TextBlock> stockLabels = new List<TextBlock>();
        private readonly List<Button> entryButtons = new List<Button>();
        private HUD_Buildings hud;
        private MainViewModel vm;
        private ImageSource normal, hover, marketImage;
        private bool failed;
        private Visibility autoVisibility;
        private int pendingNative = -1;

        internal MediumMarketPanel(ManualLogSource logger, MediumEconomy runtime, string path)
        {
            log = logger; economy = runtime; assets = path;
            try
            {
                using (var sha = SHA256.Create())
                    // SE's KillSwitch preloader patches Assembly-CSharp in memory, so the loaded
                    // assembly has no Location (FWP-D1-02). Hash the game's file on disk.
                    if (BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(Path.Combine(BepInEx.Paths.ManagedPath, "Assembly-CSharp.dll")))).Replace("-", "").ToLowerInvariant()
                        != "bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789")
                        throw new InvalidDataException("Native managed market UI changed; re-audit its commands and bindings before enabling Medium trading.");
                nativeOpen = HookCommand("ButtonNewTradeGoodsType", OpenNative);
                nativeCycle = HookCommand("ButtonCycleTradeGoodsType", Cycle);
                nativeTrade = HookCommand("ButtonBuySell", Trade);
                nativeBack = HookCommand("ButtonNewTradeType", Back);
                nativeExtended = HookCommand("ButtonExtendedFeaturesFunction", Extended);
                var hook = new Hook(typeof(FatControler).GetMethod("NoesisGUIUpdateChecksInGame"), (Refresh)AfterNativeRefresh);
                hooks.Add(hook); nativeRefresh = hook.GenerateTrampoline<Refresh>();
            }
            catch { foreach (var hook in hooks) hook.Dispose(); throw; }
        }
        // Startup rollback (FWP-D1-02): removes the six managed market hooks, newest first.
        public void Dispose()
        {
            failed = true;
            for (int i = hooks.Count - 1; i >= 0; i--) hooks[i].Dispose();
            hooks.Clear();
        }
        private Command HookCommand(string name, Command detour)
        {
            var method = typeof(MainViewModel).GetMethod(name, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                ?? throw new MissingMethodException(typeof(MainViewModel).FullName, name);
            var hook = new Hook(method, detour); hooks.Add(hook); return hook.GenerateTrampoline<Command>();
        }
        private void AfterNativeRefresh(FatControler self) { nativeRefresh(self); Update(); }
        private bool InTrade => vm != null && vm.Show_HUD_Building && GameData.Instance?.app_sub_mode == 57 &&
            GameData.Instance.lastGameState?.app_sub_mode == 57;
        private bool Available => economy.IsTradeAvailable(out _, out _);
        private bool NativeAvailable(int good) => good >= 0 && good < vm.AllStoredGoodsVisible.Count && vm.AllStoredGoodsVisible[good];
        private int Current => session.Selected ? MediumTradeNavigation.Medium : GameData.Instance.lastGameState.trading_current_goods;
        private int Next(bool forward) => MediumTradeNavigation.Next(Current, forward, NativeAvailable, Available);
        private void Clear()
        {
            if (session.Selected && hud != null) hud.RefTrade_GoTo_Auto.Visibility = autoVisibility;
            session.Clear(); pendingNative = -1;
        }
        private bool ValidateSession()
        {
            var data = GameData.Instance;
            int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            int slot = data?.lastGameState?.in_structure ?? 0;
            bool wasSelected = session.Selected, wasReady = session.Ready;
            bool valid = session.Observe(data?.app_mode == 16 && Available, InTrade, owner, slot,
                economy.SelectedBuildingIdentity(slot, owner), data?.lastGameState?.trading_current_goods ?? 0);
            if (valid && !wasReady) log.LogInfo($"Medium native trade panel bound: owner={owner}, slot={slot}, anchor={data.lastGameState.trading_current_goods}; native gold/commands retained.");
            if (wasSelected && !session.Selected)
            {
                hud.RefTrade_GoTo_Auto.Visibility = autoVisibility;
                // Do not leave a Medium image clickable after its context expires.
                if (InTrade) nativeBack(vm, "0");
            }
            return valid;
        }
        internal void Update()
        {
            if (failed) return;
            try
            {
                vm = VmField.GetValue(null) as MainViewModel;
                if (vm?.HUDBuildingPanel?.RefArmouryPanel == null || vm.HUDBuildingPanel.RefTradingTradePanel == null) return;
                if (!ReferenceEquals(hud, vm.HUDBuildingPanel)) Attach(vm.HUDBuildingPanel);
                if (GameData.Instance?.lastGameState == null) { Clear(); return; }
                int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
                if (vm.Show_HUD_Building)
                {
                    int stock = owner >= 1 && owner <= 8 ? economy.Stock(owner) : 0;
                    foreach (var label in stockLabels) label.Text = stock.ToString();
                    // Mission availability controls presentation. Owning a market only gates opening/trading.
                    foreach (var entry in entryButtons) entry.IsEnabled = Available;
                }
                bool wasSelected = session.Selected;
                if (wasSelected && !ValidateSession())
                {
                    if (!session.Selected) { hud.RefTrade_GoTo_Auto.Visibility = autoVisibility; pendingNative = -1; }
                    return;
                }
                if (!InTrade) { pendingNative = -1; return; }
                if (pendingNative >= 0)
                {
                    if (GameData.Instance.lastGameState.trading_current_goods == pendingNative) pendingNative = -1;
                    else { hud.RefTradeBuyButton.IsEnabled = hud.RefTradeSellButton.IsEnabled = false; return; }
                }
                if (hud.RefTradePost_Trade_Auto.Visibility == Visibility.Visible) return;
                if (!Available && !session.Selected) return;
                ProjectNeighbor(Next(false), false); ProjectNeighbor(Next(true), true);
                if (!session.Ready) return;
                hud.RefTrade_GoTo_Auto.Visibility = Visibility.Hidden;
                int[] size = MarketSize(100);
                vm.TradeGoodsImage = marketImage; vm.SpriteWidth1 = size[0]; vm.SpriteHeight1 = size[1];
                vm.TradeGoodsAmountText = economy.Stock(owner).ToString();
                int quantity = MediumTradeNavigation.Quantity(KeyManager.instance != null && KeyManager.instance.isShiftDown());
                vm.BuyText = ReplaceQuantity(vm.BuyText, "TEXT_IN_TRADEPOST_006", quantity);
                vm.SellText = ReplaceQuantity(vm.SellText, "TEXT_IN_TRADEPOST_007", quantity);
                vm.BuyPriceText = (quantity * economy.BuyPrice).ToString();
                vm.SellPriceText = (quantity * economy.SellPrice).ToString();
                bool canTrade = economy.CanTrade(out _, out _);
                hud.RefTradeBuyButton.IsEnabled = canTrade;
                hud.RefTradeSellButton.IsEnabled = canTrade && economy.Stock(owner) >= quantity;
            }
            catch (Exception ex) { Fail(ex); }
        }
        private static string ReplaceQuantity(string native, string key, int amount) =>
            !string.IsNullOrEmpty(native) && Regex.IsMatch(native, @"\d+$") ? Regex.Replace(native, @"\d+$", amount.ToString()) : Translate.Instance.lookUpText(key) + "  " + amount;
        private void ProjectNeighbor(int good, bool forward)
        {
            if (good == MediumTradeNavigation.Medium)
            {
                int[] size = MarketSize(50);
                if (forward) { vm.TradeNextGoodsImage = marketImage; vm.SpriteWidth4 = size[0]; vm.SpriteHeight4 = size[1]; }
                else { vm.TradePrevGoodsImage = marketImage; vm.SpriteWidth3 = size[0]; vm.SpriteHeight3 = size[1]; }
            }
            else
            {
                int sprite = (int)vm.goodsSpriteEnumFromGoodsEnum((global::Enums.Goods)good);
                if (forward) { vm.TradeNextGoodsImage = vm.GameSprites[sprite]; vm.SetSpriteWidth4(sprite, 50); }
                else { vm.TradePrevGoodsImage = vm.GameSprites[sprite]; vm.SetSpriteWidth3(sprite, 50); }
            }
        }
        private int[] MarketSize(int percent)
        {
            int armor = (int)global::Enums.eUISprites.SPRITE_GOODS_LARGE_ARMOUR;
            return MediumMarketArt.Fit(vm.GameSpriteDims[armor, 0], vm.GameSpriteDims[armor, 1], percent);
        }
        private void OpenNative(MainViewModel self, object parameter)
        {
            Clear(); nativeOpen(self, parameter);
            if (int.TryParse(parameter as string, out int target)) WaitForNative(target);
        }
        private void Back(MainViewModel self, object parameter) { Clear(); nativeBack(self, parameter); }
        private void Extended(MainViewModel self, object parameter)
        {
            // Header toggles such as Goods/Objectives do not leave the trade page.
            bool selectsGood = int.TryParse(parameter as string, out int target);
            if (selectsGood) Clear();
            nativeExtended(self, parameter);
            if (selectsGood) WaitForNative(target);
        }
        private void WaitForNative(int target)
        {
            if (failed || !Available || hud == null) return;
            pendingNative = target;
            hud.RefTradeBuyButton.IsEnabled = hud.RefTradeSellButton.IsEnabled = false;
        }
        private void OpenMedium(bool fromArmory)
        {
            if (failed || !economy.CanTrade(out int owner, out _)) return;
            Clear();
            // The anchor is only a valid native screen context. Its inventory is never traded for Medium.
            if (fromArmory) nativeExtended(vm, "24");
            else nativeOpen(vm, "24");
            autoVisibility = Visibility.Visible; // Medium is singleplayer; native mode 57 enables auto here.
            session.Begin(owner, 24);
            hud.RefTrade_GoTo_Auto.Visibility = Visibility.Hidden;
            log.LogInfo("Medium native trade panel requested; entry=" + (fromArmory ? "Armory" : "market") + ".");
            Update();
        }
        private void Cycle(MainViewModel self, object parameter)
        {
            if (failed || !InTrade || (!Available && !session.Selected) || hud.RefTradePost_Trade_Auto.Visibility == Visibility.Visible) { nativeCycle(self, parameter); return; }
            try
            {
                if (pendingNative >= 0 || (session.Selected && !ValidateSession())) return;
                int target = Next(Convert.ToInt32(parameter as string) != 0);
                if (target == MediumTradeNavigation.Medium)
                {
                    if (session.Selected) return;
                    autoVisibility = hud.RefTrade_GoTo_Auto.Visibility;
                    session.Begin(GamePlayerManagerAPI.Instance.GetLocalPlayerId(), GameData.Instance.lastGameState.trading_current_goods);
                    Update();
                }
                else if (session.Selected)
                {
                    Clear(); pendingNative = target; nativeOpen(self, target.ToString());
                    // Keep buy/sell inert until the selected native resource snapshot arrives.
                    hud.RefTradeBuyButton.IsEnabled = hud.RefTradeSellButton.IsEnabled = false;
                }
                else
                {
                    pendingNative = target; nativeCycle(self, parameter);
                    hud.RefTradeBuyButton.IsEnabled = hud.RefTradeSellButton.IsEnabled = false;
                }
            }
            catch (Exception ex) { Fail(ex); }
        }
        private void Trade(MainViewModel self, object parameter)
        {
            // Never fall through to the native anchor on pending, rejected or exceptional custom clicks.
            if (pendingNative >= 0) return;
            if (!session.Selected) { nativeTrade(self, parameter); return; }
            try
            {
                if (!ValidateSession() || (parameter as string != "1" && parameter as string != "2")) return;
                int quantity = MediumTradeNavigation.Quantity(KeyManager.instance != null && KeyManager.instance.isShiftDown());
                bool success = economy.Trade(parameter as string == "1", quantity, out string result);
                if (success)
                {
                    vm.TradeErrorText = Translate.Instance.lookUpText(global::Enums.eTextSections.TEXT_NEW_TEXT2, 130);
                    lock (economy.Gate) vm.AllStoredGoods[15] = GamePlayerManagerAPI.Instance.GetPlayerGold(GamePlayerManagerAPI.Instance.GetLocalPlayerId());
                }
                else
                {
                    hud.RefTradeErrorAnination.Seek(TimeSpan.Zero);
                    vm.TradeErrorText = result; hud.RefTradeErrorAnination.Begin();
                }
                Update();
            }
            catch (Exception ex) { Fail(ex); }
        }
        private void Fail(Exception ex)
        {
            bool close = session.Selected && InTrade;
            Clear(); failed = true;
            if (close) nativeBack(vm, "0");
            log.LogError("Medium native market integration disabled: " + ex);
        }
        private ImageSource Load(string name) => vm.LoadImageFile(File.ReadAllBytes(Path.Combine(assets, name + ".png"))) ?? throw new InvalidDataException(name);
        private void Attach(HUD_Buildings target)
        {
            Clear(); hud = target; stockLabels.Clear(); entryButtons.Clear();
            normal = Load("medium_armor_normal"); hover = Load("medium_armor_hover"); marketImage = Load("medium_armor_market");
            AddInventory(hud.RefArmouryPanel, "ArmouryShow", 16);
            AddInventory(hud.RefTradingWeaponsPanel, "Trade", 20);
            var template = (Button)hud.FindName("ArmourPrice");
            var price = MakeIcon(template.Style, 550, 48, 34); price.Click += (s, e) => OpenMedium(false);
            hud.RefTradingPricesPanel.Children.Add(price); entryButtons.Add(price);
            var priceText = new TextBlock { Text = economy.BuyPrice + "/" + economy.SellPrice, Width = 64, Height = 28,
                FontSize = 16, HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top,
                Margin = new Thickness(535, 122, 0, 0), TextAlignment = TextAlignment.Center, IsHitTestVisible = false };
            hud.RefTradingPricesPanel.Children.Add(priceText);
            log.LogInfo("Medium market attached to native mode 57: original gold, buy/sell, arrows, back, typography and error animation; 5 suits / Shift 25.");
        }
        private void AddInventory(Grid parent, string prefix, int countBottom)
        {
            string[] suffix = { "Bows", "Spears", "Maces", "XBows", "Pikes", "Swords", "LeatherArmour", "Armour" };
            Style style = null;
            for (int i = 0; i < suffix.Length; i++)
            {
                var button = hud.FindName(prefix + suffix[i]) as Button ?? throw new InvalidOperationException("Native stock icon missing: " + prefix + suffix[i]);
                style = button.Style;
                int x = 20 + (i == 7 ? 8 : i) * 52;
                button.Margin = new Thickness(x, 0, 0, 52);
                int index = parent.Children.IndexOf(button);
                if (index < 0 || index + 1 >= parent.Children.Count || !(parent.Children[index + 1] is TextBlock count)) throw new InvalidOperationException("Native stock row structure changed.");
                count.Width = 50; count.HorizontalAlignment = HorizontalAlignment.Left; count.TextAlignment = TextAlignment.Center;
                count.Margin = new Thickness(x, 0, 0, countBottom); count.IsHitTestVisible = false;
                if (prefix == "Trade" && index + 2 < parent.Children.Count && parent.Children[index + 2] is Image auto)
                { auto.HorizontalAlignment = HorizontalAlignment.Left; auto.Margin = new Thickness(x + 25, 0, 0, 82); auto.IsHitTestVisible = false; }
            }
            var medium = MakeIcon(style, 384, 52, 50);
            if (prefix == "ArmouryShow") PropEx.SetBuildingButtonDisabledOpacity(medium, 1);
            medium.Click += (s, e) => OpenMedium(prefix == "ArmouryShow"); parent.Children.Add(medium); entryButtons.Add(medium);
            var number = new TextBlock { Text = "0", Width = 50, Height = 28, FontSize = prefix == "Trade" ? 20 : 22,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(384, 0, 0, countBottom), TextAlignment = TextAlignment.Center, IsHitTestVisible = false };
            parent.Children.Add(number); stockLabels.Add(number);
        }
        private Button MakeIcon(Style style, int x, int bottom, int size)
        {
            var button = new Button { Width = size, Height = size, Style = style, Margin = new Thickness(x, 0, 0, bottom),
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom };
            PropEx.SetSprite1(button, normal); PropEx.SetSprite2(button, hover);
            button.MouseEnter += (s, e) => vm.HUDmain.SetRolloverOtherString("Medium armor");
            button.MouseLeave += (s, e) => vm.HUDmain.SetRolloverOtherString("");
            return button;
        }
    }
}
