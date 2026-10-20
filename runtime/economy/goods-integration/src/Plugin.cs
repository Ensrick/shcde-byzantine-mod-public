using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using CrusaderDE;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using UnityEngine;

namespace ByzantineGoodsIntegration
{
    [BepInPlugin(Guid, "Byzantine Medium goods integration", "0.1.2")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineArmorerUI")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineMediumGoods";
        private Integration runtime;
        private void Awake()
        {
            if (!Config.Bind("General", "Enabled", true, "Medium armor map trade rules and score-screen statistics.").Value) return;
            CrusaderLibrary.Instance.LibraryLoaded += context => {
                if (runtime != null) return;
                Integration candidate = null;
                try
                {
                    var info = Chainloader.PluginInfos["ByzantineArmorerUI"];
                    candidate = new Integration(Logger, info.Instance.GetType().Assembly, Path.Combine(Path.GetDirectoryName(info.Location), "assets"));
                    GoodsDriver.Run(candidate.Update);
                    runtime = candidate;
                    MediumGoodsRulesApi.Bind(candidate.SetTrading);
                }
                catch (Exception ex) {
                    candidate?.Dispose(); GoodsDriver.Stop();
                    Logger.LogError("Medium goods startup failed; candidate hooks rolled back: " + ex);
                }
            };
        }
    }
    public static class MediumGoodsRulesApi
    {
        public const int CapabilityVersion = 1;
        private static Action<bool> set;
        internal static void Bind(Action<bool> setter) => set = setter;
        public static bool SetTradingAllowed(bool enabled)
        { if (set == null) return false; set(enabled); return true; }
    }
    internal sealed class Integration : IDisposable
    {
        private readonly MediumGoodsSession session = new MediumGoodsSession();
        internal MediumGoodsState State => session.State;
        private readonly object gate;
        private readonly ManualLogSource log;
        private readonly EconomyHooks economyHooks;
        private readonly List<Hook> hooks = new List<Hook>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly HashSet<string> errors = new HashSet<string>();
        private readonly GoodsPanel panel;
        private bool registered, disposed;
        internal long[,] Results { get; private set; }
        internal int ResultPlayer { get; private set; } = 1;
        private bool unloadedSinglePlayer;
        // Match the game's actual native navigation table, with native pitch 8.
        internal static readonly int[] Tradable = {12,11,13,3,14,9,16,10,2,4,6,8,17,19,21,18,20,22,23,24};
        internal bool SinglePlayer => Director.instance != null && !Director.instance.MultiplayerGame;
        private delegate void Command(MainViewModel self, object parameter);
        private delegate void Victory(HUD_MissionOver self, global::Enums.VictoryScreens screen, EngineInterface.ScoreData data);
        private delegate void Defeat(HUD_MissionOver self, global::Enums.DefeatScreens screen);
        private delegate void MPVictory(HUD_MissionOver self, global::Enums.VictoryScreens screen, EngineInterface.MPScoreData data, bool masters, bool sands);
        private delegate void MPDefeat(HUD_MissionOver self, global::Enums.DefeatScreens screen, EngineInterface.MPScoreData data);
        private Command nativeAllNone;
        private Victory nativeVictory;
        private Defeat nativeDefeat;
        private MPVictory nativeMPVictory;
        private MPDefeat nativeMPDefeat;

        internal Integration(ManualLogSource logger, Assembly armorer, string assets)
        {
            log = logger;
            // SE's KillSwitch preloader patches Assembly-CSharp in memory, so the loaded
            // assembly has no Location (FWP-D1-02). Pin the game's file on disk instead.
            ArmorerContract.RequireHash(Path.Combine(Paths.ManagedPath, "Assembly-CSharp.dll"), ArmorerContract.ManagedHash);
            gate = ArmorerContract.Field(typeof(EngineInterface), "threadLock", typeof(object), true).GetValue(null)
                ?? throw new InvalidOperationException("Simulation lock is absent.");
            var audited = new ArmorerContract(armorer, typeof(SHCDESE.EventAPI.Buildings.AddGoodToGoodsyardEventArgs));
            panel = new GoodsPanel(this, assets);
            try
            {
                economyHooks = new EconomyHooks(audited, State, gate, TradingAllowed,
                    () => GamePlayerManagerAPI.Instance.GetLocalPlayerId(), ex => Error("economy_observation", ex));
                nativeAllNone = Attach(typeof(MainViewModel), "ButtonScenarioStartingTraderToggle", (Command)AllNone, typeof(object));
                nativeVictory = Attach(typeof(HUD_MissionOver), "LoadVictoryScreen", (Victory)VictoryScreen, typeof(global::Enums.VictoryScreens), typeof(EngineInterface.ScoreData));
                nativeDefeat = Attach(typeof(HUD_MissionOver), "LoadDefeatScreen", (Defeat)DefeatScreen, typeof(global::Enums.DefeatScreens));
                nativeMPVictory = Attach(typeof(HUD_MissionOver), "LoadMPVictoryScreen", (MPVictory)MPVictoryScreen,
                    typeof(global::Enums.VictoryScreens), typeof(EngineInterface.MPScoreData), typeof(bool), typeof(bool));
                nativeMPDefeat = Attach(typeof(HUD_MissionOver), "LoadMPDefeatScreen", (MPDefeat)MPDefeatScreen,
                    typeof(global::Enums.DefeatScreens), typeof(EngineInterface.MPScoreData));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(args => {
                    if (args.Phase == EventHookPhase.Pre) BeginLoad();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(args => {
                    if (args.Phase == EventHookPhase.Pre) BeginLoad();
                }));
                if (!ModSaveDataAPI.Instance.RegisterModDataHandler(Plugin.Guid,
                    context => { lock (gate) return State.Save(context.IsSaveFile); },
                    (payload, context) => { lock (gate) { Results = null; session.Load(payload, context.IsSaveFile); } },
                    Unload))
                    throw new InvalidOperationException("Medium goods save handler is already registered.");
                registered = true;
                Info("hooks", "5 Armorer observations, 5 native UI routes and map/save persistence attached. UI and in-game behavior await observation.");
            }
            catch { Dispose(); throw; }
        }
        public void Dispose() {
            if (disposed) return; disposed = true;
            if (registered) ModSaveDataAPI.Instance.UnregisterModDataHandler(Plugin.Guid);
            foreach (var sub in subscriptions) sub.Dispose();
            for (int n = hooks.Count - 1; n >= 0; n--) hooks[n].Dispose();
            economyHooks?.Dispose();
        }
        private void BeginLoad() { lock (gate) { session.BeginLoad(); Results = null; unloadedSinglePlayer = false; } }
        private void Unload()
        {
            lock (gate) {
                try {
                    if (!session.Unloaded) {
                        unloadedSinglePlayer = SinglePlayer;
                        int local = GamePlayerManagerAPI.Instance?.GetLocalPlayerId() ?? 1;
                        if (local >= 1 && local <= 8) ResultPlayer = local;
                    }
                } catch (Exception ex) { Error("unload_player", ex); }
                finally { session.Unload(); }
            }
        }
        private T Attach<T>(Type type, string name, T callback, params Type[] arguments) where T : Delegate
        {
            var method = type.GetMethod(name, ArmorerContract.Members, null, arguments, null);
            if (method == null || method.IsStatic || method.ReturnType != callback.Method.ReturnType) throw new MissingMethodException(type.FullName, name);
            var hook = new Hook(method, callback); hooks.Add(hook); return hook.GenerateTrampoline<T>();
        }
        internal bool TradingAllowed()
        {
            lock (gate)
            {
                if (!SinglePlayer || State.Corrupt) return false;
                if (State.Rule != TradeRule.Legacy) return State.TradingAllowed(false);
                // No saved custom rule: restricted legacy missions conservatively
                // require explicit opt-in. Fully unrestricted maps retain trading.
                bool unrestricted = true;
                if (panel.EditingTrading && GameData.Instance?.scenarioOverview != null)
                {
                    var native = GameData.Instance.scenarioOverview.scenario_trader_goods_available;
                    foreach (int good in Tradable) unrestricted &= native != null && native.Length > good && native[good] > 0;
                }
                else
                {
                    if (GamePlayerManagerAPI.Instance == null || GameData.Instance?.lastGameState == null) return false;
                    foreach (int good in Tradable) unrestricted &= GamePlayerManagerAPI.Instance.IsTradeGoodAllowed((eGoods)good);
                }
                return State.TradingAllowed(unrestricted);
            }
        }
        internal void SetTrading(bool enabled)
        {
            lock (gate)
            {
                if (!SinglePlayer) throw new InvalidOperationException("Medium goods rules require singleplayer.");
                State.SetRule(enabled ? TradeRule.Allowed : TradeRule.Disabled);
            }
            Info("policy", enabled ? "Medium trading allowed for this map." : "Medium trading disabled for this map.");
        }
        private void AllNone(MainViewModel self, object parameter)
        {
            nativeAllNone(self, parameter);
            if (panel.IsEditingTrading(self) && SinglePlayer && parameter is string command)
            {
                try {
                    if (command == "1000") SetTrading(true);
                    else if (command == "1001") SetTrading(false);
                } catch (Exception ex) { Error("all_none", ex); }
            }
        }
        private void Freeze(bool historical = false)
        {
            try { lock (gate)
            {
                // Old Skirmish Masters records have no custom counters; do not
                // attach the current map's results to a historical game.
                Results = historical || !(session.Unloaded ? unloadedSinglePlayer : SinglePlayer) ? null : session.Results();
                int local = GamePlayerManagerAPI.Instance?.GetLocalPlayerId() ?? 1;
                if (local >= 1 && local <= 8) ResultPlayer = local;
            } } catch (Exception ex) { Results = null; Error("results_capture", ex); }
        }
        private void VictoryScreen(HUD_MissionOver self, global::Enums.VictoryScreens screen, EngineInterface.ScoreData data)
        { Freeze(); nativeVictory(self, screen, data); }
        private void DefeatScreen(HUD_MissionOver self, global::Enums.DefeatScreens screen)
        { Freeze(); nativeDefeat(self, screen); }
        private void MPVictoryScreen(HUD_MissionOver self, global::Enums.VictoryScreens screen, EngineInterface.MPScoreData data, bool masters, bool sands)
        { Freeze(masters); nativeMPVictory(self, screen, data, masters, sands); }
        private void MPDefeatScreen(HUD_MissionOver self, global::Enums.DefeatScreens screen, EngineInterface.MPScoreData data)
        { Freeze(); nativeMPDefeat(self, screen, data); }
        internal void Update() { if (disposed) return; try { panel.Update(); } catch (Exception ex) { Error("driver", ex); } }
        internal void Info(string stage, string message) => log.LogInfo("medium_goods stage=" + stage + " " + message);
        internal void Error(string stage, Exception error)
        { lock (errors) if (errors.Add(stage)) log.LogError("medium_goods stage=" + stage + " failed: " + error); }
    }
    public sealed class GoodsDriver : MonoBehaviour
    {
        private static Action update;
        private static GameObject host;
        internal static void Run(Action action)
        {
            update = action;
            if (host != null) return;
            host = new GameObject("ByzantineMediumGoods.Driver") { hideFlags = HideFlags.HideAndDontSave };
            DontDestroyOnLoad(host); host.AddComponent<GoodsDriver>();
        }
        internal static void Stop() { update = null; if (host != null) Destroy(host); host = null; }
        private void LateUpdate() => update?.Invoke();
    }
}
