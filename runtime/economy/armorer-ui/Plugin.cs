using System;
using System.IO;
using System.Threading;
using APIShared;
using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineArmorerUI
{
    [BepInPlugin(Guid, "Byzantine Armorer and Medium armor", "0.2.5")]
    [BepInDependency("000shcdese")]
    [BepInDependency("APIShared_Serp")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineArmorerUI";
        private static ManualLogSource log;
        private static string directory;
        private static bool started;
        private static SynchronizationContext unityContext;
        private static int unityThreadId, startupDispatchFailed;
        private static CrusaderLibraryLoadContext libraryContext;
        private static ModApiClient sharedClient;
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
            // Both readiness callbacks may run on a publisher thread. Capture Unity once,
            // before subscribing, and retain the SE-owned context rather than its span.
            unityContext = SynchronizationContext.Current;
            unityThreadId = Thread.CurrentThread.ManagedThreadId;
            if (unityContext == null || !string.Equals(unityContext.GetType().FullName,
                "UnityEngine.UnitySynchronizationContext", StringComparison.Ordinal))
            {
                RefuseStartup("Unity startup context is unavailable.");
                return;
            }
            try
            {
                ApiShared.ForMod(Guid).WhenReady(client => PostStartup(() => {
                    if (client.State != NativeApiState.Ready)
                    {
                        RefuseStartup("APIShared native publication is unavailable.");
                        return;
                    }
                    sharedClient = client;
                    StartPanel();
                }));
                CrusaderLibrary.Instance.LibraryLoaded += context => PostStartup(() => {
                    libraryContext = context;
                    StartPanel();
                });
            }
            catch (Exception ex) { RefuseStartup("Readiness registration failed: " + ex); }
        }
        private static void PostStartup(Action action)
        {
            SynchronizationContext context = unityContext;
            if (context == null || Volatile.Read(ref startupDispatchFailed) != 0) return;
            try
            {
                context.Post(_ => {
                    if (started || Volatile.Read(ref startupDispatchFailed) != 0) return;
                    if (Thread.CurrentThread.ManagedThreadId != unityThreadId)
                    {
                        RefuseStartup("Captured Unity context dispatched on a different thread.");
                        return;
                    }
                    try { action(); }
                    catch (Exception ex) { RefuseStartup("Readiness callback failed: " + ex); }
                }, null);
            }
            catch (Exception ex) { RefuseStartup("Unity startup dispatch failed: " + ex); }
        }
        private static void RefuseStartup(string reason)
        {
            if (Interlocked.Exchange(ref startupDispatchFailed, 1) == 0)
                log.LogError("Armorer UI startup refused; restart required before retry: " + reason);
        }
        private static void StartPanel()
        {
            if (started || Volatile.Read(ref startupDispatchFailed) != 0 || libraryContext == null || sharedClient == null) return;
            started = true;
            CrusaderLibraryLoadContext context = libraryContext;
            var parts = new LiveParts(context.ModuleHandle, sharedClient);
            try
            {
                // Roll back consumer resources on failure. APIShared hook ownership and
                // protected-save enrollment are process-lived; rollback disables callbacks
                // and refuses checkpoints, and partial startup cannot retry until restart.
                // Memory is read only here; no span crosses the readiness/Unity dispatch.
                ArmorerStartup.Run(parts, context.Memory, failure => log.LogError("Armorer UI rollback step failed: " + failure));
                rackRoute = parts.RackRoute;
                log.LogInfo("Armorer UI initialized; Medium production/delivery and recruitment remain unavailable pending qualified shared commit services.");
            }
            catch (Exception ex) { rackRoute = null; log.LogError("Armorer UI startup failed; consumer rollback requested. Shared save enrollment remains process-lived; restart required before retry: " + ex); }
        }

        private sealed class LiveParts : IArmorerStartupParts
        {
            private readonly ArmorerSelection store = new ArmorerSelection();
            private readonly IntPtr module;
            private readonly ModApiClient api;
            private MediumEconomy economy;
            private ArmorerPanel panel;
            private MediumMarketPanel market;
            internal MediumRackRoute RackRoute { get; private set; }
            internal LiveParts(IntPtr module, ModApiClient api) { this.module = module; this.api = api; }
            public void RegisterSelectionSave()
            {
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler(Guid, _ => store.Save(),
                    (bytes, _) => { store.Clear(); store.Load(bytes); }, store.Clear))
                    throw new InvalidOperationException("Armorer UI save handler already registered.");
            }
            public void UnregisterSelectionSave() => ModSaveDataAPI.Instance.UnregisterModDataHandler(Guid);
            public IDisposable StartEconomy(ReadOnlySpan<byte> image) => economy = new MediumEconomy(log, store, yield, buy, sell, tradingEnabled, module, image, api);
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
