using System;
using System.IO;
using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineArmorerUI
{
    [BepInPlugin(Guid, "Byzantine Armorer and Medium armor", "0.2.5")]
    [BepInDependency("000shcdese")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineArmorerUI";
        private static ManualLogSource log;
        private static string directory;
        private static bool started;
        private static int yield, buy, sell;
        private static bool tradingEnabled;
        private static MediumWorldArt worldArt;
        private static MediumRackRoute rackRoute;
        private static bool worldArtFailed;
        private void Awake()
        {
            log = Logger; directory = Path.GetDirectoryName(Info.Location);
            if (!Config.Bind("General", "Enabled", true, "Show native Heavy/Medium choices in the Armorer building panel.").Value) return;
            yield = Math.Max(1, Math.Min(10, Config.Bind("MediumArmor", "Yield", 2, "Suits per iron before native productivity bonus; applies to new batches.").Value));
            buy = Math.Max(1, Math.Min(10000, Config.Bind("MediumArmor", "BuyPrice", 30, "Gold per Medium suit.").Value));
            sell = Math.Max(1, Math.Min(buy, Config.Bind("MediumArmor", "SellPrice", 15, "Gold received per Medium suit.").Value));
            tradingEnabled = Config.Bind("MediumArmor", "TradingEnabled", true, "Allow Medium armor trading at an owned market, independently of Heavy armor's map availability. Requires Armory space and gold to buy.").Value;
            CrusaderLibrary.Instance.LibraryLoaded += context => StartPanel(context.ModuleHandle, context.Memory);
        }
        private static void StartPanel(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (started) return; started = true;
            var parts = new LiveParts(module);
            try
            {
                // One transaction (FWP-D1-02): a failure in any part rolls back
                // every hook, save handler and API binding installed before it.
                ArmorerStartup.Run(parts, image, failure => log.LogError("Armorer UI rollback step failed: " + failure));
                rackRoute = parts.RackRoute;
                log.LogInfo("Armorer native GUI ready: Heavy/Medium production, native market controls, saved batches and Armory stock.");
            }
            catch (Exception ex) { rackRoute = null; log.LogError("Armorer UI startup failed; Medium hooks rolled back: " + ex); }
        }

        private sealed class LiveParts : IArmorerStartupParts
        {
            private readonly ArmorerSelection store = new ArmorerSelection();
            private readonly IntPtr module;
            private MediumEconomy economy;
            private ArmorerPanel panel;
            private MediumMarketPanel market;
            internal MediumRackRoute RackRoute { get; private set; }
            internal LiveParts(IntPtr module) { this.module = module; }
            public void RegisterSelectionSave()
            {
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler(Guid, _ => store.Save(),
                    (bytes, _) => { store.Clear(); store.Load(bytes); }, store.Clear))
                    throw new InvalidOperationException("Armorer UI save handler already registered.");
            }
            public void UnregisterSelectionSave() => ModSaveDataAPI.Instance.UnregisterModDataHandler(Guid);
            public IDisposable StartEconomy(ReadOnlySpan<byte> image) => economy = new MediumEconomy(log, store, yield, buy, sell, tradingEnabled, module, image);
            public void BindRecruitment() => MediumRecruitmentApi.Bind(economy.RecruitmentStock, economy.ConsumeReserved);
            public void UnbindRecruitment() => MediumRecruitmentApi.Unbind();
            public IDisposable StartRackRoute(ReadOnlySpan<byte> image) => RackRoute = new MediumRackRoute(economy, module, image, log);
            public IDisposable CreatePanel() => panel = new ArmorerPanel(log, store, Path.Combine(directory, "assets"), economy);
            public IDisposable StartMarket() => market = new MediumMarketPanel(log, economy, Path.Combine(directory, "assets"));
            public void StartDriver()
            {
                var economy = this.economy; var panel = this.panel; var market = this.market;
                ArmorerUIDriver.Run(() => {
                    if (worldArt == null && !worldArtFailed && spriteLoader.instance != null)
                    {
                        try { worldArt = new MediumWorldArt(economy, Path.Combine(directory, "assets", "world"), log); }
                        catch (Exception ex) { worldArtFailed = true; log.LogError("Medium world art startup: " + ex); }
                    }
                    panel.Update(); market.Update();
                });
            }
            public void StopDriver() => ArmorerUIDriver.Stop();
        }
    }

    // The game's startup destroys plugin objects; use the established persistent driver.
    public sealed class ArmorerUIDriver : MonoBehaviour
    {
        private static Action tick;
        private static GameObject host;
        internal static void Run(Action action)
        {
            tick = action;
            if (host != null) return;
            host = new GameObject("ByzantineArmorerUI.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host); host.AddComponent<ArmorerUIDriver>();
        }
        internal static void Stop() { tick = null; if (host != null) Destroy(host); host = null; }
        private void LateUpdate() => tick?.Invoke();
    }
}
