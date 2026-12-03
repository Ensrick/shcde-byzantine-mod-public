#nullable disable
// Actual consumer/SDK query paths with named managed boundaries only. These checks
// neither qualify a manager/identity nor process a queued request or native debit.
using System;
using System.Collections.Generic;
using System.Reflection;
using BepInEx.Logging;
using ByzantineSdk;
using SHCDESE.API;
using SHCDESE.Interop;
using StrongholdStaticPreview;

internal static unsafe class GarrisonProviderReadinessChecks
{
    internal static (string Name, Action Body)[] Cases() => new (string, Action)[] {
        ("ProviderReadiness.IdempotentRegistrationPreservesQueries", IdempotentRegistration),
        ("ProviderReadiness.SelfUnregisterRefusesBeforeQuery", SelfUnregister),
        ("ProviderReadiness.ReplacementWaitsForFreshRequest", Replacement),
        ("ProviderReadiness.SameDelegateNewEntryWaitsForFreshRequest", SameDelegateNewEntry),
        ("ProviderReadiness.FalseAndThrowKeepIndependentOwnerAvailable", IndependentOwner)
    };

    private static void Check(bool value, string message)
    { if (!value) throw new InvalidOperationException(message); }

    private static GarrisonRecruitment.Entry Fire => Entry("byzantine:fire_siphoner");
    private static GarrisonRecruitment.Entry Sentinel => Entry("byzantine:sentinel");
    private static GarrisonRecruitment.Entry Entry(string key)
    {
        var entry = GarrisonRecruitment.Find(key);
        Check(entry != null && !entry.UsesMedium, "The selected real offer must exist and require no Medium boundary.");
        return entry;
    }

    private static bool Register(GarrisonRecruitment.Entry entry, Func<bool> ready)
        => GarrisonRecruitmentProviderApi.TryRegister(entry.Key, (int)entry.Carrier, ready, out _);

    private static bool Unregister(GarrisonRecruitment.Entry entry, Func<bool> ready)
        => GarrisonRecruitmentProviderApi.Unregister(entry.Key, (int)entry.Carrier, ready);

    private static void IdempotentRegistration()
    {
        using (var world = new QueryWorld())
        {
            var fire = Fire;
            int readyCalls = 0;
            bool sameRegistrationAccepted = true;
            Func<bool> ready = null;
            ready = () => {
                readyCalls++;
                sameRegistrationAccepted &= Register(fire, ready);
                return true;
            };
            world.Register(fire, ready);
            Check(Register(fire, ready), "An identical registration must remain idempotent.");

            Check(world.Recruitment.CanRecruit(1, fire.Key), "A stable provider must remain recruitable.");
            Check(readyCalls == 1 && sameRegistrationAccepted && PitchBoundaryState.NativeCalls == 1,
                "Idempotent registration inside readiness must preserve one callback and one query.");
            Check(world.Recruitment.Request(1, fire.Key), "A stable provider must still queue its request.");
            Check(readyCalls == 2 && sameRegistrationAccepted && PitchBoundaryState.NativeCalls == 2 &&
                PitchBoundaryState.SeenQueryOnly == 1,
                "A successful request must add exactly one query and preserve the registration.");
        }
    }

    private static void SelfUnregister()
    {
        using (var world = new QueryWorld())
        {
            var fire = Fire;
            int readyCalls = 0;
            bool removed = false;
            Func<bool> ready = null;
            ready = () => {
                readyCalls++;
                removed = Unregister(fire, ready);
                return true;
            };
            world.Register(fire, ready);

            bool accepted = world.Recruitment.CanRecruit(1, fire.Key);
            Check(removed && readyCalls == 1, "The readiness callback must remove its actual registration.");
            Check(!accepted && PitchBoundaryState.NativeCalls == 0 && PitchBoundaryState.ReadKeys.Count == 0,
                "Self-unregistration must refuse before any affordability query.");
            Check(!world.Recruitment.CanRecruit(1, fire.Key) && readyCalls == 1 &&
                PitchBoundaryState.NativeCalls == 0, "An absent provider must not run its former callback.");
        }
    }

    private static void Replacement()
    {
        using (var world = new QueryWorld())
        {
            var fire = Fire;
            int oldCalls = 0, replacementCalls = 0;
            bool removed = false, replaced = false;
            Func<bool> replacement = () => { replacementCalls++; return true; };
            Func<bool> ready = null;
            ready = () => {
                oldCalls++;
                removed = Unregister(fire, ready);
                replaced = Register(fire, replacement);
                return true;
            };
            world.Register(fire, ready);
            world.OwnCleanup(fire, replacement);

            bool staleAccepted = world.Recruitment.Request(1, fire.Key);
            Check(removed && replaced && oldCalls == 1, "The old callback must install the replacement.");
            Check(!staleAccepted && replacementCalls == 0 && PitchBoundaryState.NativeCalls == 0 &&
                PitchBoundaryState.ReadKeys.Count == 0,
                "The stale request must neither borrow the replacement callback nor query affordability.");
            Check(world.Recruitment.Request(1, fire.Key), "A fresh request must observe the replacement.");
            Check(oldCalls == 1 && replacementCalls == 1 && PitchBoundaryState.NativeCalls == 1 &&
                PitchBoundaryState.SeenQueryOnly == 1,
                "Only the fresh request may call the replacement and query once.");
        }
    }

    private static void SameDelegateNewEntry()
    {
        using (var world = new QueryWorld())
        {
            var fire = Fire;
            int readyCalls = 0;
            bool removed = false, registeredAgain = false;
            Func<bool> ready = null;
            ready = () => {
                readyCalls++;
                if (readyCalls == 1)
                {
                    removed = Unregister(fire, ready);
                    registeredAgain = Register(fire, ready);
                }
                return true;
            };
            world.Register(fire, ready);

            bool staleAccepted = world.Recruitment.Request(1, fire.Key);
            Check(removed && registeredAgain && readyCalls == 1,
                "The same delegate must be removed and added as a new registration entry.");
            Check(!staleAccepted && PitchBoundaryState.NativeCalls == 0 && PitchBoundaryState.ReadKeys.Count == 0,
                "Delegate equality must not keep the removed registration current.");
            Check(world.Recruitment.Request(1, fire.Key), "The new entry must be available to a fresh request.");
            Check(readyCalls == 2 && PitchBoundaryState.NativeCalls == 1 && PitchBoundaryState.SeenQueryOnly == 1,
                "The fresh same-delegate entry must run once and make one query.");
        }
    }

    private static void IndependentOwner()
    {
        using (var world = new QueryWorld())
        {
            var fire = Fire;
            var sentinel = Sentinel;
            int failedCalls = 0, sentinelCalls = 0;
            bool throwReady = false;
            var failure = new InvalidOperationException("Controlled provider-readiness failure.");
            Func<bool> failedReady = () => {
                failedCalls++;
                if (throwReady) throw failure;
                return false;
            };
            Func<bool> sentinelReady = () => { sentinelCalls++; return true; };
            world.Register(fire, failedReady);
            world.Register(sentinel, sentinelReady);

            Check(!world.Recruitment.CanRecruit(1, fire.Key) && !world.Recruitment.Request(1, fire.Key),
                "False readiness must refuse both availability and requests.");
            Check(failedCalls == 2 && PitchBoundaryState.NativeCalls == 0 && PitchBoundaryState.ReadKeys.Count == 0,
                "False readiness must precede every affordability query.");
            Check(world.Recruitment.CanRecruit(1, sentinel.Key) && sentinelCalls == 1 &&
                PitchBoundaryState.NativeCalls == 1,
                "An independent ready Sentinel owner must still query successfully.");
            int priorReads = PitchBoundaryState.ReadKeys.Count;

            throwReady = true;
            Check(!world.Recruitment.CanRecruit(1, fire.Key) && !world.Recruitment.Request(1, fire.Key),
                "A readiness exception must remain isolated for availability and requests.");
            Check(failedCalls == 4 && PitchBoundaryState.NativeCalls == 1 &&
                PitchBoundaryState.ReadKeys.Count == priorReads,
                "Throwing readiness must not query or alter the independent owner's completed query.");
            Check(world.Recruitment.Request(1, sentinel.Key) && sentinelCalls == 2 &&
                PitchBoundaryState.NativeCalls == 2 && PitchBoundaryState.SeenQueryOnly == 1,
                "The independent Sentinel request must remain valid after the other owner's exception.");
        }
    }

    private sealed class QueryWorld : IDisposable
    {
        private readonly FieldInfo purchase;
        private readonly object priorPurchase;
        private readonly bool priorEnabled;
        private readonly int priorGold, priorNativeCalls, priorSeenGold, priorSeenQueryOnly, priorLocalPlayer;
        private readonly UnitGoodCosts priorSeenGoods;
        private readonly KeyValuePair<eGoods, int>[] priorStock;
        private readonly eGoods[] priorReads;
        private readonly int[] priorNativeGold;
        private readonly UnitGoodCosts[] priorNativeGoods;
        private readonly List<(GarrisonRecruitment.Entry Entry, Func<bool> Ready)> owned = new();
        private bool disposed;
        internal readonly GarrisonRecruitment Recruitment;

        internal QueryWorld()
        {
            purchase = typeof(GameRecruitmentAPI).GetField("purchase", BindingFlags.NonPublic | BindingFlags.Static);
            Check(purchase != null, "Actual SDK purchase boundary unavailable.");
            priorPurchase = purchase.GetValue(null);
            priorEnabled = PitchBoundaryState.Enabled;
            priorGold = PitchBoundaryState.Gold;
            priorNativeCalls = PitchBoundaryState.NativeCalls;
            priorSeenGold = PitchBoundaryState.SeenGold;
            priorSeenQueryOnly = PitchBoundaryState.SeenQueryOnly;
            priorSeenGoods = PitchBoundaryState.SeenGoods;
            priorStock = new List<KeyValuePair<eGoods, int>>(PitchBoundaryState.Stock).ToArray();
            priorReads = PitchBoundaryState.ReadKeys.ToArray();
            priorNativeGold = (int[])PitchBoundaryState.NativeGold.Clone();
            priorNativeGoods = (UnitGoodCosts[])PitchBoundaryState.NativeGoods.Clone();
            priorLocalPlayer = GamePlayerManagerAPI.Instance.LocalPlayer;

            try
            {
                PitchBoundaryState.Enabled = true;
                PitchBoundaryState.Gold = 1000;
                PitchBoundaryState.Stock.Clear();
                PitchBoundaryState.Stock[eGoods.STORED_PITCH_RAW] = 10;
                PitchBoundaryState.Stock[eGoods.STORED_BOWS] = 10;
                PitchBoundaryState.Stock[eGoods.STORED_LEATHER_ARMOUR] = 10;
                PitchBoundaryState.ReadKeys.Clear();
                PitchBoundaryState.NativeCalls = 0;
                PitchBoundaryState.SeenGold = -1;
                PitchBoundaryState.SeenQueryOnly = -1;
                PitchBoundaryState.SeenGoods = default;
                GamePlayerManagerAPI.Instance.LocalPlayer = 1;

                // Owned host IDs only: slot1/global101 are not native manager or identity proof.
                GameBuildingManagerAPI.Instance.PutRecruitmentOrigin();
                Check(GameBuildingManagerAPI.Instance.TryGetBuildingById(1, out GameBuilding* building) &&
                    building != null && building->r_GlobalId == 101, "Owned host origin unavailable.");
                building->r_BuildingType = eStructs.STRUCT_BARRACKS_STONE;

                var callback = typeof(PitchBoundaryState).GetMethod("Purchase", BindingFlags.NonPublic | BindingFlags.Static);
                Check(callback != null, "Original pure query boundary unavailable.");
                purchase.SetValue(null, Delegate.CreateDelegate(purchase.FieldType, callback));
                // The identity store is unused: no tick/Process, reservation, transition or paid callback is run.
                Recruitment = new GarrisonRecruitment(new ManualLogSource(), null, id => id == 1, () => true);
                Recruitment.Initialize(IntPtr.Zero, ReadOnlySpan<byte>.Empty);
            }
            catch
            {
                Dispose();
                throw;
            }
        }

        internal void Register(GarrisonRecruitment.Entry entry, Func<bool> ready)
        {
            Check(GarrisonProviderReadinessChecks.Register(entry, ready),
                "The fixture requires an unowned or identically owned provider key: " + entry.Key);
            OwnCleanup(entry, ready);
        }

        internal void OwnCleanup(GarrisonRecruitment.Entry entry, Func<bool> ready)
            => owned.Add((entry, ready));

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            try { Recruitment?.Dispose(); }
            finally
            {
                try
                {
                    for (int i = owned.Count - 1; i >= 0; i--)
                        Unregister(owned[i].Entry, owned[i].Ready);
                }
                finally
                {
                    try { purchase.SetValue(null, priorPurchase); }
                    finally
                    {
                        PitchBoundaryState.Enabled = priorEnabled;
                        PitchBoundaryState.Gold = priorGold;
                        PitchBoundaryState.NativeCalls = priorNativeCalls;
                        PitchBoundaryState.SeenGold = priorSeenGold;
                        PitchBoundaryState.SeenQueryOnly = priorSeenQueryOnly;
                        PitchBoundaryState.SeenGoods = priorSeenGoods;
                        PitchBoundaryState.Stock.Clear();
                        foreach (var item in priorStock) PitchBoundaryState.Stock.Add(item.Key, item.Value);
                        PitchBoundaryState.ReadKeys.Clear();
                        PitchBoundaryState.ReadKeys.AddRange(priorReads);
                        Array.Copy(priorNativeGold, PitchBoundaryState.NativeGold, priorNativeGold.Length);
                        Array.Copy(priorNativeGoods, PitchBoundaryState.NativeGoods, priorNativeGoods.Length);
                        GamePlayerManagerAPI.Instance.LocalPlayer = priorLocalPlayer;
                        GameBuildingManagerAPI.Instance.Reset();
                    }
                }
            }
        }
    }
}
