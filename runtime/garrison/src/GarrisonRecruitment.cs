using BepInEx.Logging;
using SHCDESE.API;
using ByzantineSdk;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;

namespace StrongholdStaticPreview
{
    /// <summary>
    /// Paid reservation evidence owned by one notification observer. The mutable
    /// receipt and GoodsPaid dictionary may be retained or edited independently.
    /// Native peasant-to-carrier conversion can still be pending.
    /// </summary>
    public sealed class GarrisonRecruitmentReceipt
    {
        public string UnitKey { get; internal set; }
        public eChimps NativeCarrier { get; internal set; }
        public int UnitId { get; internal set; }
        public int UnitGlobalId { get; internal set; }
        public int OwnerPlayerId { get; internal set; }
        public int GarrisonId { get; internal set; }
        public int GarrisonGlobalId { get; internal set; }
        public int GoldPaid { get; internal set; }
        public readonly Dictionary<eGoods, int> GoodsPaid = new Dictionary<eGoods, int>();
        public bool StableLinked { get; internal set; }
        public int MediumArmorPaid { get; internal set; }
    }

    public static class GarrisonRecruitmentEvents
    {
        /// <summary>
        /// Notifies observers synchronously, in subscription order, after verified
        /// payment/reservation. Production publication runs under the SDK engine's
        /// GameSimulationAPI.SyncRoot monitor. Each observer receives its own copy;
        /// changing it cannot veto/refund payment or change another observer's bill.
        /// Subscriber failures and their best-effort diagnostic failures do not
        /// prevent later observers in this captured notification from receiving a copy.
        /// This is not a settled-unit, rendering or native UI notification.
        /// </summary>
        public static event Action<GarrisonRecruitmentReceipt> NativePurchaseReserved;

        internal static void Publish(GarrisonRecruitmentReceipt receipt)
        {
            Action<GarrisonRecruitmentReceipt> observers = NativePurchaseReserved;
            if (observers == null) return;
            foreach (Action<GarrisonRecruitmentReceipt> observer in observers.GetInvocationList())
            {
                try { observer(CopyForObserver(receipt)); }
                catch (Exception ex)
                {
                    // Payment/identity publication precedes this notification. A diagnostic
                    // failure must not escape or skip another independent observer.
                    try { SHCDESE.Logging.LogHelper.Error(ex, "Garrison reservation observer failed: " + receipt.UnitKey); }
                    catch { }
                }
            }
        }

        // Notification observers own their payload; retaining or editing one
        // cannot change the producer's paid evidence or a later observer's bill.
        private static GarrisonRecruitmentReceipt CopyForObserver(GarrisonRecruitmentReceipt receipt)
        {
            var copy = new GarrisonRecruitmentReceipt {
                UnitKey = receipt.UnitKey, NativeCarrier = receipt.NativeCarrier,
                UnitId = receipt.UnitId, UnitGlobalId = receipt.UnitGlobalId,
                OwnerPlayerId = receipt.OwnerPlayerId, GarrisonId = receipt.GarrisonId,
                GarrisonGlobalId = receipt.GarrisonGlobalId, GoldPaid = receipt.GoldPaid,
                StableLinked = receipt.StableLinked, MediumArmorPaid = receipt.MediumArmorPaid
            };
            foreach (var item in receipt.GoodsPaid) copy.GoodsPaid.Add(item.Key, item.Value);
            return copy;
        }
    }

    internal sealed class GarrisonRecruitment : IDisposable
    {
        internal sealed class Entry
        {
            internal readonly string Key, Label;
            internal readonly eChimps Carrier, PaymentCarrier;
            internal readonly int Gold;
            internal readonly UnitGoodCosts Goods;
            internal readonly RecruitmentOffer Offer;
            internal bool UsesMedium => Key == "byzantine:cataphract" || Key == "byzantine:icon_bearer";

            internal Entry(string key, string label, eChimps carrier, int gold,
                eGoods32 a = eGoods32.STORED_NULL, eGoods32 b = eGoods32.STORED_NULL,
                eGoods32 c = eGoods32.STORED_NULL, eGoods32 d = eGoods32.STORED_NULL)
            {
                Key = key; Label = label; Carrier = carrier; Gold = gold;
                // The native European purchase routine and SDK goods table accept
                // only IDs 22..28. Non-European carriers use a supported payment
                // row, then the scoped SDK transition hook chooses the final type.
                PaymentCarrier = (uint)((int)carrier - (int)eChimps.CHIMP_TYPE_ARCHER) < 7 ? carrier : eChimps.CHIMP_TYPE_ARCHER;
                Goods = new UnitGoodCosts(a, b, c, d);
                Offer = new RecruitmentOffer(key, carrier, gold, Goods);
            }
        }

        // Native goods and Medium are separate bills, committed under the same
        // simulation lock. Medium costs follow the confirmed 2026-10-02 design.
        internal static readonly Entry[] Entries = {
            new Entry("byzantine:hoplite", "Hoplite", eChimps.CHIMP_TYPE_PIKEMAN, 50,
                eGoods32.STORED_SPEARS, eGoods32.STORED_LEATHER_ARMOUR),
            new Entry("byzantine:sentinel", "Sentinel", eChimps.CHIMP_TYPE_ARCHER, 20,
                eGoods32.STORED_BOWS, eGoods32.STORED_LEATHER_ARMOUR),
            new Entry("byzantine:vanguard", "Vanguard", eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER, 80,
                eGoods32.STORED_SWORDS),
            new Entry("byzantine:border_rider", "Border Rider", eChimps.CHIMP_TYPE_ARAB_HORSEMAN, 140,
                eGoods32.STORED_SPEARS, eGoods32.STORED_BOWS),
            new Entry("byzantine:cataphract", "Cataphract", eChimps.CHIMP_TYPE_KNIGHT, 45,
                eGoods32.STORED_MACES, eGoods32.STORED_NULL,
                eGoods32.STORED_NULL, eGoods32._SE_REQUIRE_HORSE),
            new Entry("byzantine:varangian", "Varangian", eChimps.CHIMP_TYPE_SWORDSMAN, 250),
            new Entry("byzantine:icon_bearer", "Icon Bearer", eChimps.CHIMP_TYPE_BEDOUIN_HEALER, 180,
                eGoods32.STORED_SWORDS),
            new Entry("byzantine:fire_siphoner", "Fire Siphoner", eChimps.CHIMP_TYPE_ARAB_GRENADIER, 350,
                eGoods32.STORED_PITCH_RAW)
        };

        private readonly ManualLogSource log;
        private readonly GarrisonIdentityStore identities;
        private readonly Func<int, bool> isGarrison;
        private readonly Func<bool> canPlay;
        private GameRecruitmentAPI.RecruitmentSession session;
        private bool disposed;

        internal GarrisonRecruitment(ManualLogSource logger, GarrisonIdentityStore store,
            Func<int, bool> isGarrisonBuilding, Func<bool> canRecruit)
        { log = logger; identities = store; isGarrison = isGarrisonBuilding; canPlay = canRecruit; }

        internal void Initialize(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (disposed) throw new ObjectDisposedException(nameof(GarrisonRecruitment));
            if (session != null) return;
            if (!GameRecruitmentAPI.IsAvailable)
                throw new InvalidOperationException("The installed Script Extender does not provide audited native recruitment capability 1.");
            session = GameRecruitmentAPI.CreateSession(IsOrigin, canPlay,
                OfferReady, OnReserved);
            log.LogInfo("Imperial Garrison uses Script Extender native recruitment capability 1.");
        }

        private unsafe bool IsOrigin(int id) => isGarrison(id) &&
            GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) && building != null &&
            building->r_GlobalId <= int.MaxValue && building->r_BuildingType == eStructs.STRUCT_BARRACKS_STONE;

        internal static Entry Find(string key) => Array.Find(Entries, entry => entry.Key == key);

        private bool OfferReady(RecruitmentOffer offer)
        {
            var entry = Find(offer.Key);
            return entry != null && GarrisonRecruitmentProviderApi.IsReady(offer.Key, (int)offer.Carrier) &&
                (!entry.UsesMedium || MediumArmorBridge.Stock(GamePlayerManagerAPI.Instance.GetLocalPlayerId()) > 0);
        }

        internal bool CanRecruit(int buildingId, string key)
        {
            Entry entry = Find(key);
            return !disposed && session != null && entry != null && session.CanRecruit(buildingId, entry.Offer);
        }

        internal bool Request(int buildingId, string key, int amount = 1)
        {
            Entry entry = Find(key);
            return !disposed && session != null && entry != null && session.RequestRecruitment(buildingId, entry.Offer, amount);
        }

        private void OnReserved(RecruitmentReservation reservation)
        {
            if (reservation.UnitGlobalId > int.MaxValue || reservation.BuildingGlobalId > int.MaxValue)
                throw new InvalidOperationException("Garrison save format cannot represent this native global ID.");
            int mediumPaid = 0;
            if (Find(reservation.Offer.Key)?.UsesMedium == true)
            {
                // The SDK calls OfferReady again immediately before each native
                // purchase and invokes this verified callback under SyncRoot.
                // Failed/rejected native purchases never call us. No stock writer
                // can intervene between that check and this one-suit debit.
                if (!System.Threading.Monitor.IsEntered(GameSimulationAPI.SyncRoot) ||
                    !MediumArmorBridge.Consume(reservation.PlayerId, reservation.Offer.Key, reservation.UnitGlobalId))
                    throw new InvalidOperationException("Verified recruitment could not debit its checked Medium stock: " + reservation.Offer.Key);
                mediumPaid = 1;
            }
            var receipt = new GarrisonRecruitmentReceipt {
                UnitKey = reservation.Offer.Key, NativeCarrier = reservation.Offer.Carrier,
                UnitId = reservation.UnitId, UnitGlobalId = (int)reservation.UnitGlobalId,
                OwnerPlayerId = reservation.PlayerId, GarrisonId = reservation.BuildingId,
                GarrisonGlobalId = (int)reservation.BuildingGlobalId, GoldPaid = reservation.GoldPaid,
                StableLinked = reservation.StableLinked, MediumArmorPaid = mediumPaid
            };
            foreach (var item in reservation.GoodsPaid) receipt.GoodsPaid.Add(item.Key, item.Value);
            identities.AddUnit(receipt.UnitGlobalId, receipt.UnitKey, receipt.GarrisonGlobalId);
            GarrisonRecruitmentEvents.Publish(receipt);
        }

        internal void ClearPending() => session?.ClearPending();
        public void Dispose() { if (disposed) return; disposed = true; session?.Dispose(); session = null; }
    }
}
