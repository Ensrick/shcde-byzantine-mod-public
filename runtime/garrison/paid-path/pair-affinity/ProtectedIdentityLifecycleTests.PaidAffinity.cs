using Microsoft.VisualStudio.TestTools.UnitTesting;
using StrongholdStaticPreview;
using System;
using System.Threading;

namespace APISharedTests
{
    public sealed partial class ProtectedIdentityLifecycleTests
    {
        // Reuse the actual caller, SDK bodies, registry, lifecycle and owner from
        // the existing fixture. BeforeGoldRead is a declared managed host boundary
        // for synchronous reentry, not evidence that a native getter publishes a
        // lifecycle transition. No map event is published: map size and queue epoch
        // deliberately remain unchanged while the real managed pair is replaced.
        [TestMethod]
        public void PaidAffinitySamePairCreatesOnceAndPreservesPairedRuins()
        {
            using (var h = new CallerHost(editor: false))
            {
                ConfigurePaidAffinityBill();
                Assert.IsTrue(h.Caller.RequestPlacement(12, 22, 1));
                Assert.AreEqual(0, SdkAdmissionBoundary.PrefabCalls);
                AssertPaidAffinityUncharged();
                SHCDESE.API.GameTimeManagerAPI.Instance.PublishTick(31);
                SHCDESE.API.GameTimeManagerAPI.Instance.PublishTick(32);
                AssertPaidAffinityCreated(h, 31);
                AssertCallerCapture(h.F, 17, 101, true);
            }
        }

        [TestMethod]
        public void PaidAffinityTickAffordabilityReplacementRefusesBeforePrefab()
        {
            AssertPaidAffinityReplacementRefused(1);
        }

        [TestMethod]
        public void PaidAffinitySdkPreflightReplacementRefusesBeforeAdmission()
        {
            AssertPaidAffinityReplacementRefused(2);
        }

        [TestMethod]
        public void PaidAffinitySamePairAllowsQueuedHandoffToTickThread()
        {
            using (var h = new CallerHost(editor: false))
            {
                ConfigurePaidAffinityBill();
                Assert.IsTrue(h.Caller.RequestPlacement(12, 22, 1));
                Exception failure = null;
                var tickThread = new Thread(() => {
                    try { SHCDESE.API.GameTimeManagerAPI.Instance.PublishTick(33); }
                    catch (Exception error) { failure = error; }
                }) { IsBackground = true };
                tickThread.Start();
                Assert.IsTrue(tickThread.Join(TimeSpan.FromSeconds(5)),
                    "The managed queue handoff must finish without waiting for a monitor held by this test.");
                Assert.IsNull(failure);
                // A request may move from UI to simulation thread. Only the actual
                // admission/settlement lease binds those two operations to a thread.
                AssertPaidAffinityCreated(h, 33);
                AssertCallerCapture(h.F, 17, 101, true);
            }
        }

        [TestMethod]
        public void PaidAffinityLegacyPublicQueueKeepsCurrentExecutionAndCallback()
        {
            using (var h = new CallerHost(editor: false, protectedMode: false))
            {
                ConfigurePaidAffinityBill();
                byte[] oldBefore = h.Store.Save();
                Assert.IsTrue(h.Caller.RequestPlacement(12, 22, 1));
                GarrisonIdentityStore replacement = null;
                byte[] replacementBefore = null;
                bool replaced = false;
                SdkAdmissionBoundary.BeforeGoldRead = player => {
                    SdkAdmissionBoundary.BeforeGoldRead = null;
                    replaced = true;
                    h.F.LoadReady("paid-affinity-legacy-replacement.sav", Garrison(303), Ruins(403, 1));
                    replacement = CapturedBuildingStoreForPendingSaveOnly(h.F.State);
                    replacementBefore = replacement.Save();
                };
                SHCDESE.API.GameTimeManagerAPI.Instance.PublishTick(34);
                Assert.IsTrue(replaced, "The declared tick affordability reentry must run.");
                Assert.AreEqual(1, SdkAdmissionBoundary.PrefabCalls);
                Assert.AreEqual(1, h.LegacyCalls);
                Assert.AreEqual(1, h.LegacyBuilding);
                Assert.AreEqual(101, h.LegacyGlobal);
                Assert.IsTrue(h.HasSuccessLine);
                AssertPaidAffinityCharged();
                Assert.AreNotSame(h.Store, replacement);
                CollectionAssert.AreEqual(oldBefore, h.Store.Save());
                CollectionAssert.AreEqual(replacementBefore, replacement.Save());
                Assert.IsFalse(h.Store.HasPendingBuildingAdmissions);
                Assert.IsFalse(replacement.HasPendingBuildingAdmissions);
                // The declared legacy callback records its invocation; it does
                // not become an additional protected-owner identity writer.
                AssertCallerCapture(h.F, 303, 101, false, 403, 1);
            }
        }

        private static void AssertPaidAffinityReplacementRefused(int replaceAtGoldRead)
        {
            using (var h = new CallerHost(editor: false))
            {
                ConfigurePaidAffinityBill();
                long oldSession = h.F.Lifecycle.Current.SessionId;
                byte[] oldBefore = h.Store.Save();
                Assert.IsTrue(h.Caller.RequestPlacement(12, 22, 1));
                Assert.IsFalse(h.Store.HasPendingBuildingAdmissions,
                    "Queue affinity is an observation, not a quota reservation.");
                int reads = 0;
                GarrisonIdentityStore replacement = null;
                byte[] replacementBefore = null;
                SdkAdmissionBoundary.BeforeGoldRead = player => {
                    if (++reads != replaceAtGoldRead) return;
                    // Disarm before invoking the actual lifecycle/registry path.
                    SdkAdmissionBoundary.BeforeGoldRead = null;
                    h.F.LoadReady("paid-affinity-replacement.sav", Garrison(303), Ruins(403, 1));
                    replacement = CapturedBuildingStoreForPendingSaveOnly(h.F.State);
                    replacementBefore = replacement.Save();
                };
                // Read1 is caller tick affordability; read2 is the SDK's first
                // placement preflight, before its admission callback is invoked.
                SHCDESE.API.GameTimeManagerAPI.Instance.PublishTick(35);
                Assert.AreEqual(replaceAtGoldRead, reads,
                    "The selected pre-admission reentry boundary must be reached.");
                Assert.IsNotNull(replacement);
                Assert.AreNotSame(h.Store, replacement);
                Assert.AreNotEqual(oldSession, h.F.Lifecycle.Current.SessionId);
                Assert.AreEqual(0, SdkAdmissionBoundary.PrefabCalls);
                Assert.AreEqual(0, SdkAdmissionBoundary.PrefabArguments.Count);
                Assert.AreEqual(0, h.LegacyCalls);
                Assert.IsFalse(h.HasSuccessLine);
                AssertPaidAffinityUncharged();
                CollectionAssert.AreEqual(oldBefore, h.Store.Save());
                CollectionAssert.AreEqual(replacementBefore, replacement.Save());
                Assert.IsFalse(h.Store.HasPendingBuildingAdmissions);
                Assert.IsFalse(replacement.HasPendingBuildingAdmissions);
                Assert.IsTrue(h.F.Coordinator.IsBuilding(303));
                Assert.IsFalse(h.F.Coordinator.IsBuilding(101));
                AssertCallerCapture(h.F, 303, 101, false, 403, 1);
            }
        }

        private static void ConfigurePaidAffinityBill()
        {
            SdkAdmissionBoundary.GoldCost = 7;
            int cost = 2;
            foreach (SHCDESE.Interop.eGoods good in Enum.GetValues(typeof(SHCDESE.Interop.eGoods)))
                SdkAdmissionBoundary.Costs[good] = cost++;
        }

        private static void AssertPaidAffinityUncharged()
        {
            Assert.AreEqual(1000, SdkAdmissionBoundary.Gold);
            foreach (SHCDESE.Interop.eGoods good in Enum.GetValues(typeof(SHCDESE.Interop.eGoods)))
                Assert.AreEqual(1000, SdkAdmissionBoundary.Goods[good]);
        }

        private static void AssertPaidAffinityCharged()
        {
            Assert.AreEqual(993, SdkAdmissionBoundary.Gold);
            foreach (SHCDESE.Interop.eGoods good in Enum.GetValues(typeof(SHCDESE.Interop.eGoods)))
                Assert.AreEqual(1000 - SdkAdmissionBoundary.Costs[good], SdkAdmissionBoundary.Goods[good]);
        }

        private static void AssertPaidAffinityCreated(CallerHost h, int tick)
        {
            Assert.AreEqual(1, SdkAdmissionBoundary.PrefabCalls);
            Assert.AreEqual(1, SdkAdmissionBoundary.PrefabArguments.Count);
            var call = SdkAdmissionBoundary.PrefabArguments[0];
            Assert.AreEqual(1, call.Player);
            Assert.AreEqual(10, call.X); Assert.AreEqual(20, call.Y);
            Assert.AreEqual(5, call.Scale); Assert.IsFalse(call.Free); Assert.IsFalse(call.Bypass);
            Assert.AreEqual(0, h.LegacyCalls);
            Assert.IsTrue(h.F.Coordinator.IsBuilding(101));
            Assert.IsFalse(h.Store.HasPendingBuildingAdmissions);
            Assert.IsTrue(h.Log.Lines.Exists(line => line.Contains("native prefab: tick=" + tick)));
            AssertPaidAffinityCharged();
        }
    }
}
