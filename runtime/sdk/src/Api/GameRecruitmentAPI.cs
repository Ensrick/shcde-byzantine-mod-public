// Ported from the Script Extender 2.12 fork's Garrison SDK extension, as INSTALLED with Garrison 0.5.4
// (the fork build D7013CE2...; source snapshot stronghold-static-preview/backups/garrison-native-ui-20261004-171753).
// Logic is unchanged; only the namespace, the logger and SE-internal touch points moved to SeCompat
// (runtime/sdk/PORTING.md). The newer v0.5.5 form is on shcde-script-extender branch preserve/garrison-sdk-extension-2.12-fork.
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Detours;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using SHCDESE.API;

namespace ByzantineSdk;

/// <summary>A validated native recruitment bill and final gameplay carrier.</summary>
public sealed class RecruitmentOffer
{
    public string Key { get; }
    public eChimps Carrier { get; }
    public eChimps PaymentCarrier { get; }
    public int Gold { get; }
    public UnitGoodCosts Goods { get; }
    public RecruitmentOffer(string key, eChimps carrier, int gold, UnitGoodCosts goods)
    {
        if (string.IsNullOrWhiteSpace(key)) throw new ArgumentException("Offer key is required.", nameof(key));
        if (!Enum.IsDefined(typeof(eChimps), carrier) || carrier == eChimps.CHIMP_TYPE_NULL)
            throw new ArgumentOutOfRangeException(nameof(carrier));
        if (gold < 0) throw new ArgumentOutOfRangeException(nameof(gold));
        foreach (eGoods32 good in new[] { goods.cost1, goods.cost2, goods.cost3 })
            if (good < eGoods32.STORED_NULL || !Enum.IsDefined(typeof(eGoods32), good))
                throw new ArgumentException("The first three native slots require a stored good or STORED_NULL.", nameof(goods));
        if (goods.cost4 != eGoods32.STORED_NULL && goods.cost4 != eGoods32._SE_REQUIRE_HORSE)
            throw new ArgumentException("The fourth native slot is a horse flag, not a stored-good payment.", nameof(goods));
        Key = key; Carrier = carrier; Gold = gold; Goods = goods;
        PaymentCarrier = (uint)((int)carrier - (int)eChimps.CHIMP_TYPE_ARCHER) < 7 ? carrier : eChimps.CHIMP_TYPE_ARCHER;
    }
}

/// <summary>Verified payment and native peasant reservation. The native recruitment job completes conversion later.</summary>
public sealed class RecruitmentReservation
{
    public RecruitmentOffer Offer { get; }
    public int UnitId { get; }
    public uint UnitGlobalId { get; }
    public int BuildingId { get; }
    public uint BuildingGlobalId { get; }
    public int PlayerId { get; }
    public int GoldPaid { get; }
    public IReadOnlyDictionary<eGoods, int> GoodsPaid { get; }
    public bool StableLinked { get; }
    internal RecruitmentReservation(RecruitmentOffer offer, int unitId, uint globalId, int buildingId,
        uint buildingGlobalId, int playerId, int gold, Dictionary<eGoods, int> goods, bool horse)
    {
        Offer = offer; UnitId = unitId; UnitGlobalId = globalId; BuildingId = buildingId;
        BuildingGlobalId = buildingGlobalId; PlayerId = playerId; GoldPaid = gold;
        GoodsPaid = new System.Collections.ObjectModel.ReadOnlyDictionary<eGoods, int>(goods); StableLinked = horse;
    }
}

/// <summary>Audited singleplayer native recruitment, shared by independently registered building panels.</summary>
public static unsafe class GameRecruitmentAPI
{
    public const int CapabilityVersion = 1;
    private const int PurchaseRva = 0x190CA0, PurchaseLength = 0x3AA;
    private const string PurchaseHash = "8f397249e08a12338327322581cc17f0b9fe6507a426d2b2a29079a102471c6b";
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int PurchaseDelegate(IntPtr manager, int troopType, int unusedBuilding, int playerId, int queryOnly);
    private static PurchaseDelegate? purchase;
    private static Scope? activeScope;
    private static int epoch;
    private static readonly List<RecruitmentSession> sessions = new();
    private static readonly Dictionary<uint, RecruitmentReservation> origins = new();
    private static readonly List<IDisposable> subscriptions = new();
    public static bool IsAvailable => purchase != null;

    internal static void Initialize(IntPtr module, ReadOnlySpan<byte> image)
    {
        if (purchase != null) return;
        try
        {
            if (module == IntPtr.Zero || image.Length < PurchaseRva + PurchaseLength)
                throw new InvalidOperationException("Native recruitment image is unavailable.");
            byte[] audited = image.Slice(PurchaseRva, PurchaseLength).ToArray();
            string hash;
            using (var sha = SHA256.Create()) hash = BitConverter.ToString(sha.ComputeHash(audited)).Replace("-", "").ToLowerInvariant();
            if (hash != PurchaseHash) throw new InvalidOperationException("Native recruitment fingerprint differs: " + hash);
            if (!BulkUnitDetours.c_game_unit_transition_hook2_c_game_player_buy_eu_mercenary.IsInstalled)
                throw new InvalidOperationException("The native European carrier-transition hook is unavailable.");
            byte[] live = new byte[20];
            Marshal.Copy(IntPtr.Add(module, PurchaseRva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++)
                if (live[i] != audited[i]) throw new InvalidOperationException("Native recruitment entry has already been hooked.");
            subscriptions.Add(UnitR3EventHooks.OnUnitTransition.Observable.Subscribe(OnTransition));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => ResetMap()));
            subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => ResetMap()));
            GameTimeManagerAPI.Instance.OnTick += OnTick;
            purchase = Marshal.GetDelegateForFunctionPointer<PurchaseDelegate>(IntPtr.Add(module, PurchaseRva));
            LogHelper.Information("Native recruitment API ready (capability 1, audited European payment and peasant conversion).");
        }
        catch (Exception ex) { LogHelper.Error(ex, "Native recruitment API unavailable"); }
    }

    /// <summary>Create a client with explicit origin, play-state and exact-unit readiness policies.</summary>
    public static RecruitmentSession CreateSession(Func<int, bool> matchesBuilding, Func<bool> canPlay,
        Func<RecruitmentOffer, bool> isProviderReady, Action<RecruitmentReservation> reserved)
    {
        if (matchesBuilding is null || canPlay is null || isProviderReady is null || reserved is null)
            throw new ArgumentNullException(nameof(matchesBuilding));
        var session = new RecruitmentSession(matchesBuilding, canPlay, isProviderReady, reserved);
        lock (GameSimulationAPI.SyncRoot) sessions.Add(session);
        return session;
    }

    /// <summary>Look up a reservation's original building, guarding against recycled native unit slots.</summary>
    public static bool TryGetOrigin(int unitId, out RecruitmentReservation? reservation)
    {
        lock (GameSimulationAPI.SyncRoot)
        {
            reservation = null;
            return GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) && unit != null &&
                unit->r_AliveState == AliveState.IsAlive && origins.TryGetValue(unit->r_GlobalId, out reservation);
        }
    }

    private static void ResetMap()
    {
        lock (GameSimulationAPI.SyncRoot)
        {
            epoch++; origins.Clear();
            foreach (RecruitmentSession session in sessions) session.ClearPending();
        }
    }

    private static void OnTick(int tick)
    {
        lock (GameSimulationAPI.SyncRoot)
            foreach (RecruitmentSession session in sessions.ToArray())
                try { session.Process(tick); }
                catch (Exception ex) { LogHelper.Error(ex, "Recruitment client tick failed"); }
    }

    private static void OnTransition(UnitTransitionEventArgs args)
    {
        Scope? scope = activeScope;
        if (scope == null || scope.ThreadId != Thread.CurrentThread.ManagedThreadId ||
            args.Phase != EventHookPhase.Pre || args.PlayerOwnerId != scope.PlayerId ||
            args.Source != UnitTransitionSource.EuropeanBarracks || args.NextUnitType != scope.Offer.PaymentCarrier ||
            !GameUnitManagerAPI.Instance.TryGetUnitById(args.UnitId, out GameUnit* unit) || unit == null ||
            unit->r_AliveState != AliveState.IsAlive || unit->r_ControllableForPlayerId != scope.PlayerId || unit->r_GlobalId == 0) return;
        scope.Count++; scope.UnitId = args.UnitId; scope.GlobalId = unit->r_GlobalId;
        args.NextUnitType = scope.Offer.Carrier;
    }

    private static int WithCosts(RecruitmentOffer offer, Func<int> action)
        => SeCompat.WithNativeRecruitmentCosts(offer.PaymentCarrier, offer.Gold, offer.Goods, action);

    private static Dictionary<eGoods, int> Bill(RecruitmentOffer offer)
    {
        var bill = new Dictionary<eGoods, int>();
        foreach (eGoods32 good in new[] { offer.Goods.cost1, offer.Goods.cost2, offer.Goods.cost3 })
            if (good > eGoods32.STORED_NULL)
            {
                eGoods key = (eGoods)good;
                bill.TryGetValue(key, out int count); bill[key] = count + 1;
            }
        return bill;
    }

    private sealed class Scope
    {
        internal readonly int ThreadId = Thread.CurrentThread.ManagedThreadId;
        internal readonly int PlayerId;
        internal readonly RecruitmentOffer Offer;
        internal int Count, UnitId;
        internal uint GlobalId;
        internal Scope(int player, RecruitmentOffer offer) { PlayerId = player; Offer = offer; }
    }

    /// <summary>Owns bounded tick-queued requests and cancels them on disposal or map changes.</summary>
    public sealed class RecruitmentSession : IDisposable
    {
        private readonly Func<int, bool> matchesBuilding;
        private readonly Func<bool> canPlay;
        private readonly Func<RecruitmentOffer, bool> provider;
        private readonly Action<RecruitmentReservation> reserved;
        private readonly Queue<Request> pending = new();
        private bool disposed;
        internal RecruitmentSession(Func<int, bool> matches, Func<bool> play, Func<RecruitmentOffer, bool> ready,
            Action<RecruitmentReservation> callback)
        { matchesBuilding = matches; canPlay = play; provider = ready; reserved = callback; }

        private bool ValidOrigin(int id, out GameBuilding* building)
        {
            building = null;
            return !disposed && IsAvailable && canPlay() && !GameNetworkAPI.IsMultiplayerGame() &&
                id > 0 && GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out building) && building != null &&
                building->r_GlobalId != 0 && building->r_AliveState == AliveState.IsAlive &&
                building->r_PlayerIdOwner == GamePlayerManagerAPI.Instance.GetLocalPlayerId() && matchesBuilding(id);
        }

        public bool CanRecruit(int buildingId, RecruitmentOffer offer)
        {
            if (offer is null) throw new ArgumentNullException(nameof(offer));
            lock (GameSimulationAPI.SyncRoot)
                return activeScope == null && ValidOrigin(buildingId, out GameBuilding* building) && provider(offer) &&
                    Query(buildingId, building->r_PlayerIdOwner, offer);
        }

        private static bool Query(int buildingId, int player, RecruitmentOffer offer)
        {
            // Native checks each slot separately. Aggregate duplicate goods before asking it.
            if (GamePlayerManagerAPI.Instance.GetPlayerGold(player) < offer.Gold) return false;
            foreach (var item in Bill(offer))
                if (GamePlayerManagerAPI.Instance.GetGoodAmount(player, item.Key) < item.Value) return false;
            IntPtr manager = (IntPtr)GameUnitManagerAPI.Instance.GetUnitManager().Pointer;
            return manager != IntPtr.Zero && WithCosts(offer, () => purchase!(manager, (int)offer.PaymentCarrier, buildingId, player, 1)) > 0;
        }

        public bool RequestRecruitment(int buildingId, RecruitmentOffer offer, int amount = 1)
        {
            if (offer is null) throw new ArgumentNullException(nameof(offer));
            if (amount < 1 || amount > 1000) return false;
            lock (GameSimulationAPI.SyncRoot)
            {
                if (pending.Count >= 64 || !CanRecruit(buildingId, offer) || !ValidOrigin(buildingId, out GameBuilding* building)) return false;
                pending.Enqueue(new Request(buildingId, building->r_GlobalId, building->r_PlayerIdOwner, offer, amount, epoch));
                return true;
            }
        }

        public void ClearPending() { lock (GameSimulationAPI.SyncRoot) pending.Clear(); }

        internal void Process(int tick)
        {
            if (disposed) return;
            if (!canPlay() || GameNetworkAPI.IsMultiplayerGame()) { pending.Clear(); return; }
            // Limit actual purchases per tick, including Ctrl-bulk purchases, rather than only queue entries.
            for (int count = 0; count < 16 && pending.Count > 0; count++)
            {
                Request request = pending.Peek();
                bool success;
                try { success = Execute(request, tick); }
                catch (Exception ex) { LogHelper.Error(ex, "Native recruitment failed: " + request.Offer.Key); success = false; }
                if ((!success || --request.Remaining == 0) && pending.Count > 0 && ReferenceEquals(pending.Peek(), request))
                    pending.Dequeue();
            }
        }

        private bool Execute(Request request, int tick)
        {
            if (request.Epoch != epoch || activeScope != null || !ValidOrigin(request.BuildingId, out GameBuilding* building) ||
                building->r_GlobalId != request.GlobalId || building->r_PlayerIdOwner != request.PlayerId ||
                !provider(request.Offer) || !Query(request.BuildingId, request.PlayerId, request.Offer)) return false;
            RecruitmentOffer offer = request.Offer;
            var scope = new Scope(request.PlayerId, offer);
            int beforeGold = GamePlayerManagerAPI.Instance.GetPlayerGold(request.PlayerId);
            Dictionary<eGoods, int> bill = Bill(offer), beforeGoods = new(), paidGoods = new();
            foreach (var item in bill) beforeGoods[item.Key] = GamePlayerManagerAPI.Instance.GetGoodAmount(request.PlayerId, item.Key);
            int unitId;
            activeScope = scope;
            try
            {
                IntPtr manager = (IntPtr)GameUnitManagerAPI.Instance.GetUnitManager().Pointer;
                unitId = WithCosts(offer, () => purchase!(manager, (int)offer.PaymentCarrier, request.BuildingId, request.PlayerId, 0));
            }
            finally { activeScope = null; }
            if (unitId <= 0) return false;
            int goldPaid = beforeGold - GamePlayerManagerAPI.Instance.GetPlayerGold(request.PlayerId);
            bool goodsMatch = true;
            foreach (var item in bill)
            {
                int paid = beforeGoods[item.Key] - GamePlayerManagerAPI.Instance.GetGoodAmount(request.PlayerId, item.Key);
                paidGoods[item.Key] = paid; goodsMatch &= paid == item.Value;
            }
            bool horse = offer.Goods.cost4 == eGoods32._SE_REQUIRE_HORSE;
            if (scope.Count != 1 || scope.UnitId != unitId || scope.GlobalId == 0 || goldPaid != offer.Gold || !goodsMatch ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive || unit->r_GlobalId != scope.GlobalId ||
                unit->r_ControllableForPlayerId != request.PlayerId || unit->r_TransformIntoUnitOfType != offer.Carrier ||
                (horse && (unit->r_LinkedStableBuildingId == 0 || unit->r_LinkedStableGlobalId == 0)))
                throw new InvalidOperationException($"Unverified reservation {offer.Key}: unit={unitId}/{scope.UnitId}/{scope.GlobalId}, transitions={scope.Count}, gold={goldPaid}/{offer.Gold}, goods={goodsMatch}.");
            var receipt = new RecruitmentReservation(offer, unitId, scope.GlobalId, request.BuildingId, request.GlobalId,
                request.PlayerId, goldPaid, paidGoods, horse);
            origins[receipt.UnitGlobalId] = receipt;
            try { reserved(receipt); }
            catch (Exception ex) { LogHelper.Error(ex, "Recruitment reservation observer failed: " + offer.Key); }
            LogHelper.Information($"Native recruitment reserved {offer.Key}: unit={unitId}/{scope.GlobalId}, origin={request.BuildingId}/{request.GlobalId}, tick={tick}.");
            return true;
        }

        public void Dispose()
        {
            lock (GameSimulationAPI.SyncRoot) { disposed = true; pending.Clear(); sessions.Remove(this); }
        }

        private sealed class Request
        {
            internal readonly int BuildingId, PlayerId, Epoch;
            internal readonly uint GlobalId;
            internal readonly RecruitmentOffer Offer;
            internal int Remaining;
            internal Request(int id, uint global, int player, RecruitmentOffer offer, int amount, int mapEpoch)
            { BuildingId = id; GlobalId = global; PlayerId = player; Offer = offer; Remaining = amount; Epoch = mapEpoch; }
        }
    }
}
