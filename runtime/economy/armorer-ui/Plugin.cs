using System;
using System.IO;
using System.Threading;
using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineArmorerUI
{
    // No dependency on APIShared_Serp is declared: a soft dependency would reorder the author's plugins
    // (runtime/selftest SelfTestPlugin.cs ORDER note). APIShared_Serp already sorts before this GUID. This
    // assembly names no APIShared type; the shared path is the satellite ByzantineArmorerUI.SharedStorage.dll,
    // loaded by SharedStorageAssembly only after SharedStorageProbe (by name) finds a capable APIShared.
    [BepInPlugin(Guid, "Byzantine Armorer and Medium armor", "0.2.6")]
    [BepInDependency("000shcdese")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineArmorerUI";
        private static ManualLogSource log;
        private static string directory;
        private static bool started;
        private static int yield, buy, sell;
        private static bool tradingEnabled, finishExistingBatchesOnly;
        private static MediumWorldArt worldArt;
        private static MediumRackRoute rackRoute;
        private static bool worldArtFailed;
        // Medium storage owner, fixed for this process (SHARED_STORAGE_DUAL_PATH.md).
        private static bool sharedFlag, sharedResolved;
        private static SharedStorageCapability capability;
        private static MediumEvidence evidence;
        private static object sharedClient;
        private static SharedStorageAssembly sharedAssembly;
        private static string ownerReason = "flag-off";
        private static SynchronizationContext unityContext;
        private static int unityThread;
        private static CrusaderLibraryLoadContext libraryContext;
        private void Awake()
        {
            log = Logger; directory = Path.GetDirectoryName(Info.Location);
            if (!Config.Bind("General", "Enabled", true, "Show native Heavy/Medium choices in the Armorer building panel.").Value) return;
            yield = Math.Max(1, Math.Min(10, Config.Bind("MediumArmor", "Yield", 2, "Suits per iron before native productivity bonus; applies to new batches.").Value));
            buy = Math.Max(1, Math.Min(10000, Config.Bind("MediumArmor", "BuyPrice", 30, "Gold per Medium suit.").Value));
            sell = Math.Max(1, Math.Min(buy, Config.Bind("MediumArmor", "SellPrice", 15, "Gold received per Medium suit.").Value));
            tradingEnabled = Config.Bind("MediumArmor", "TradingEnabled", true, "Allow Medium armor trading at an owned market, independently of Heavy armor's map availability. Requires Armory space and gold to buy.").Value;
            finishExistingBatchesOnly = Config.Bind("MediumArmor", "FinishExistingBatchesOnly", false,
                "Let existing Medium batches finish without starting new ones. Read once at game start.").Value;
            sharedFlag = Config.Bind("SharedStorage", "Enabled", false, "Keep finished Medium armor in APIShared NativeStorage instead of this mod's own Armory stock. Needs an APIShared release with NativeStorage; read once at game start. Off: the private Medium economy. A world saved with this on keeps its Medium economy off while it is off and APIShared is installed.").Value;
            evidence = new MediumEvidence(log, Info.Location);
            if (sharedFlag)
            {
                capability = SharedStorageProbe.Probe();
                unityContext = SynchronizationContext.Current;
                unityThread = Thread.CurrentThread.ManagedThreadId;
                string satellite = "apishared-incapable";
                if (capability.Capable && unityContext != null) sharedAssembly = SharedStorageAssembly.TryLoad(directory, out satellite);
                if (sharedAssembly != null)
                {
                    // Both readiness callbacks may run on a publisher thread; start on the Unity thread.
                    sharedAssembly.WhenReady(Guid, (client, ready) => Post(() => {
                        sharedResolved = true;
                        sharedClient = ready ? client : null;
                        if (!ready) ownerReason = "apishared-not-ready";
                        StartWhenReady();
                    }));
                    CrusaderLibrary.Instance.LibraryLoaded += context => Post(() => { libraryContext = context; StartWhenReady(); });
                    return;
                }
                ownerReason = !capability.Capable ? "apishared-incapable" : unityContext == null ? "unity-context-unavailable" : satellite;
            }
            CrusaderLibrary.Instance.LibraryLoaded += context => StartPanel(context.ModuleHandle, context.Memory);
        }
        private static void Post(Action action)
        {
            try
            {
                unityContext.Post(_ => {
                    if (Thread.CurrentThread.ManagedThreadId != unityThread) { log.LogError("Armorer UI startup refused: Unity context dispatched on another thread."); return; }
                    try { action(); }
                    catch (Exception ex) { log.LogError("Armorer UI shared startup callback failed: " + ex); }
                }, null);
            }
            catch (Exception ex) { log.LogError("Armorer UI startup dispatch failed: " + ex); }
        }
        private static void StartWhenReady()
        {
            if (started || !sharedResolved || libraryContext == null) return;
            StartPanel(libraryContext.ModuleHandle, libraryContext.Memory);
        }
        private static void StartPanel(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (started) return; started = true;
            bool shared = sharedClient != null;
            if (shared) ownerReason = "flag-on-apishared-capable";
            var parts = new LiveParts(module, sharedClient);
            try
            {
                // One transaction (FWP-D1-02): a failure in any part rolls back
                // every hook, save handler and API binding installed before it.
                ArmorerStartup.Run(parts, image, failure => log.LogError("Armorer UI rollback step failed: " + failure));
                rackRoute = parts.RackRoute;
                evidence.Line("profile", "subject=medium-storage phase=startup owner=" + (shared ? "shared" : "private") + " reason=" + ownerReason +
                    " flag=" + sharedFlag + " apishared=" + (sharedFlag ? capability.Version : "unprobed") + " probe=" + (sharedFlag ? capability.Detail : "none") +
                    (sharedAssembly != null ? " satellite_sha256=" + sharedAssembly.Sha256 : ""), false);
                log.LogInfo("Armorer native GUI ready: Heavy/Medium production, native market controls, saved batches and Armory stock.");
            }
            catch (Exception ex)
            {
                rackRoute = null;
                log.LogError("Armorer UI startup failed; Medium hooks rolled back" + (shared ? " (APIShared registrations are process-lived; restart required)" : "") + ": " + ex);
            }
        }

        private sealed class LiveParts : IArmorerStartupParts
        {
            private readonly ArmorerSelection store = new ArmorerSelection(finishExistingBatchesOnly);
            private readonly IntPtr module;
            private readonly object client;
            private MediumEconomy economy;
            private ArmorerPanel panel;
            private MediumMarketPanel market;
            internal MediumRackRoute RackRoute { get; private set; }
            internal LiveParts(IntPtr module, object sharedClient) { this.module = module; client = sharedClient; }
            public void RegisterSelectionSave()
            {
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler(Guid, _ => store.Save(),
                    (bytes, _) => { store.Clear(); store.Load(bytes); }, store.Clear))
                    throw new InvalidOperationException("Armorer UI save handler already registered.");
            }
            public void UnregisterSelectionSave() => ModSaveDataAPI.Instance.UnregisterModDataHandler(Guid);
            public IDisposable StartEconomy(ReadOnlySpan<byte> image)
            {
                var options = new MediumStorageOptions { Flag = sharedFlag, Reason = ownerReason, Evidence = evidence,
                    ExportDirectory = Path.Combine(directory, "legacy-exports") };
                object shared = client; SharedStorageAssembly assembly = sharedAssembly;
                if (shared != null) options.Shared = host => assembly.Start(shared, host);
                return economy = new MediumEconomy(log, store, yield, buy, sell, tradingEnabled, module, image, options);
            }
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
