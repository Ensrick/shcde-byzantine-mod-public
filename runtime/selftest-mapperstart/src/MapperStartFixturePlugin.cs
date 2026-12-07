// TEST-ONLY fixture for the M1/M2 acceptance of APIShared #204 (MapperStartEvents) with the ByzantineSdk 1.0.0.4
// candidate (harness 0.1.51). Never shipped, never installed by an installer: tools/selftest/run_headless.ps1 copies
// this DLL into the test plugin folder BepInEx\plugins\ByzantineSelfTest for one M1/M2 run and archives the folder.
// Inert unless the harness (byzantine.selftest, a hard dependency) requested it from its own guard decision.
//
// On the harness's request (EnsureRegistered, on the initialized Unity thread) it registers, through public APIs only:
// one APIShared MapperStartEvents observer (starting, completed), one APIShared MapperSelectionCameraEvents policy
// (Pre sets SuppressCamera only while the harness asks; Post records SuppressionActive and the original result), and
// one subscription to the SDK's public GameMapperAPI.OnStarted. Every event is appended, in arrival order, to one list
// the harness reads (IM1MapperProbe). No hook, no native write.
using System;
using System.Collections.Generic;
using APIShared.Presentation;
using BepInEx;
using ByzantineSelfTest.M1Mapper;
using R3;

namespace ByzantineSelfTest.MapperStartFixture
{
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency("000shcdese", BepInDependency.DependencyFlags.HardDependency)]
    [BepInDependency("APIShared_Serp", BepInDependency.DependencyFlags.HardDependency)]
    [BepInDependency("byzantine.selftest", BepInDependency.DependencyFlags.HardDependency)]
    public sealed class MapperStartFixturePlugin : BaseUnityPlugin
    {
        public const string Guid = "byzantine.selftest.mapperstart";
        public const string Name = "Byzantine self-test #204 mapper-start fixture (never shipped)";
        public const string Version = "0.1.19";   // 0.1.3: plugin versions in the identity; 0.1.4-0.1.19: rebuilt against harness 0.1.58-0.1.73
        private const int Order = 1000;   // after the SDK's own observer (default order), so its OnStarted precedes our completed

        private void Awake()
        {
            if (!M1MapperHost.Requested) return;   // a normal launch or another scenario: nothing at all
            Logger.LogWarning("[ByzSelfTest.MapperStart] requested by the harness; observers register when the harness asks (Unity thread)");
            try { M1MapperHost.Register(new Probe(Logger)); }
            catch (Exception ex) { M1MapperHost.Refuse("fixture startup threw " + ex.GetType().Name + ": " + ex.Message); Logger.LogError("[ByzSelfTest.MapperStart] " + ex); }
        }

        private sealed class Probe : IM1MapperProbe
        {
            private readonly BepInEx.Logging.ManualLogSource log;
            private readonly object sync = new object();
            private readonly List<M1Event> events = new List<M1Event>();
            private bool registered;
            private string registeredDetail;
            private PresentationRegistration startRegistration;
            private IDisposable sdkSubscription;
            private volatile bool suppress;

            internal Probe(BepInEx.Logging.ManualLogSource logger) { log = logger; }

            // 0.1.3 (framework-stack): the BepInPlugin versions too (the SDK's assembly version stays 1.0.0.0).
            public string Identity => $"fixture {Version}; APIShared plugin {PluginVersion("APIShared_Serp")} assembly {typeof(MapperStartEvents).Assembly.GetName().Version} MVID {typeof(MapperStartEvents).Module.ModuleVersionId}; " +
                $"ByzantineSdk plugin {PluginVersion("byzantine.sdk")} assembly {typeof(ByzantineSdk.GameMapperAPI).Assembly.GetName().Version} MVID {typeof(ByzantineSdk.GameMapperAPI).Module.ModuleVersionId}";

            private static string PluginVersion(string guid) =>
                BepInEx.Bootstrap.Chainloader.PluginInfos.TryGetValue(guid, out var info) && info?.Metadata != null ? info.Metadata.Version.ToString() : "not loaded";

            public bool SuppressCamera { get => suppress; set => suppress = value; }

            public int Count { get { lock (sync) return events.Count; } }

            public void CopyEvents(int from, List<M1Event> into)
            {
                lock (sync) for (int i = Math.Max(0, from); i < events.Count; i++) into.Add(events[i]);
            }

            private void Add(string kind, int mapper, int result, bool flag)
            {
                lock (sync) events.Add(new M1Event { Seq = events.Count, Kind = kind, Mapper = mapper, Result = result, Flag = flag });
            }

            public bool EnsureRegistered(out string detail)
            {
                if (registered) { detail = registeredDetail; return true; }
                if (!MapperStartEvents.TryRegister(Guid, "m1-lifecycle",
                        starting: mapper => Add(M1Kinds.Start, mapper, 0, false),
                        completed: (mapper, result) => Add(M1Kinds.Done, mapper, result, false),
                        initiallyEnabled: true, out startRegistration, out string startReason, Order))
                { detail = "APIShared MapperStartEvents.TryRegister refused: " + startReason; return false; }
                if (!MapperSelectionCameraEvents.TryRegister(Guid, "m1-camera",
                        pre: a => { bool s = suppress; if (s) a.SuppressCamera = true; Add(M1Kinds.CamPre, a.Mapper, 0, s); },
                        post: a => Add(M1Kinds.CamPost, a.Mapper, a.Result, a.SuppressionActive),
                        out string cameraReason, Order))
                { detail = "APIShared MapperSelectionCameraEvents.TryRegister refused: " + cameraReason; return false; }
                sdkSubscription = ByzantineSdk.GameMapperAPI.OnStarted.Observable.Subscribe(a => Add(M1Kinds.Sdk, a.Mapper, a.Result, false));
                registered = true;
                registeredDetail = $"MapperStartEvents observer (order {Order}, enabled {startRegistration?.IsEnabled}), camera policy (order {Order}), SDK GameMapperAPI.OnStarted subscribed (SDK available {ByzantineSdk.GameMapperAPI.IsAvailable})";
                log.LogInfo("[ByzSelfTest.MapperStart] " + registeredDetail);
                detail = registeredDetail;
                return true;
            }
        }
    }
}
