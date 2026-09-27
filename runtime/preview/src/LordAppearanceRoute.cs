using BepInEx.Configuration;
using BepInEx.Logging;
using CrusaderDE;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Threading;

namespace ByzantinePreview
{
    /// <summary>
    /// Exact identity for the Byzantine Lord appearance. The native Lord appearance value stays
    /// 0-7; this route selects our private art only for a specific CHIMP_TYPE_LORD global ID.
    /// The private atlas is loaded separately from the carrier-wide art table; this route
    /// never changes the native LordType or a stock Lord GM file.
    /// </summary>
    internal sealed class LordAppearanceRoute : IDisposable
    {
        private const string SaveKey = "ByzantinePreview.LordAppearance";

        private readonly ManualLogSource log;
        private readonly ConfigEntry<bool> playerChoice;
        private readonly object engineLock;
        private readonly Dictionary<uint, LordAppearanceTag> tags = new Dictionary<uint, LordAppearanceTag>();
        private readonly Dictionary<int, uint> deleting = new Dictionary<int, uint>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private bool saveRegistered;
        private int revision;

        internal LordAppearanceRoute(ManualLogSource log, ConfigEntry<bool> playerChoice)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.playerChoice = playerChoice ?? throw new ArgumentNullException(nameof(playerChoice));
            engineLock = typeof(global::EngineInterface).GetField("threadLock",
                BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal int Revision => Volatile.Read(ref revision);
        internal bool PlayerSelected => playerChoice.Value;

        /// <summary>
        /// Called by the Byzantine tile in the pregame Lord Options section. Native choice 0-7
        /// remains untouched. The guarded refresh also supports internal changes during a match.
        /// </summary>
        internal void SelectByzantine()
        {
            playerChoice.Value = true;
            RefreshLocalLordChoice();
        }

        /// <summary>Called after a native Lord tile wins; clears only our private choice.</summary>
        internal void SelectNative()
        {
            playerChoice.Value = false;
            RefreshLocalLordChoice();
        }

        internal unsafe void Install()
        {
            if (saveRegistered) throw new InvalidOperationException("Lord route is already installed.");
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
                context => Save(),
                (bytes, context) =>
                {
                    Dictionary<uint, LordAppearanceTag> loaded = LordAppearanceData.Decode(bytes);
                    lock (engineLock)
                    {
                        tags.Clear();
                        foreach (KeyValuePair<uint, LordAppearanceTag> row in loaded) tags.Add(row.Key, row.Value);
                        deleting.Clear();
                    }
                    Interlocked.Increment(ref revision);
                },
                () =>
                {
                    lock (engineLock) { tags.Clear(); deleting.Clear(); }
                    Interlocked.Increment(ref revision);
                }))
                throw new InvalidOperationException("Lord save handler identifier is already registered.");
            saveRegistered = true;
            try
            {
                subscriptions.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(args =>
                {
                    if (args.Phase != EventHookPhase.Post ||
                        args.UnitType != eChimps.CHIMP_TYPE_LORD || args.ReturnValue <= 0 ||
                        args.ReturnValue > int.MaxValue) return;
                    CaptureSpawn((int)args.ReturnValue);
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(args =>
                {
                    int id = (int)args.UnitId;
                    lock (engineLock)
                    {
                        if (args.Phase == EventHookPhase.Pre)
                        {
                            deleting[id] = GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* before)
                                && before != null ? before->r_GlobalId : 0;
                            return;
                        }
                        if (!deleting.TryGetValue(id, out uint global)) return;
                        deleting.Remove(id);
                        if (global != 0 &&
                            (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* after) ||
                             after == null || after->r_GlobalId != global ||
                             after->r_AliveState == 0) && tags.Remove(global))
                            Interlocked.Increment(ref revision);
                    }
                }));
                if (playerChoice.Value) RefreshLocalLordChoice();
            }
            catch { Dispose(); throw; }
        }

        private unsafe void CaptureSpawn(int id)
        {
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) ||
                    unit == null || unit->r_UnitChimp != eChimps.CHIMP_TYPE_LORD ||
                    unit->r_GlobalId == 0) return;
                byte owner = unit->r_ControllableForPlayerId;
                if (owner < 1 || owner > 8) return;
                LordAppearanceKind? origin = ResolveOrigin(owner);
                if (origin.HasValue && tags.Count < LordAppearanceData.MaxTags)
                {
                    tags[unit->r_GlobalId] = new LordAppearanceTag(owner, origin.Value);
                    Interlocked.Increment(ref revision);
                    log.LogInfo($"Byzantine Lord appearance tagged owner={owner} global={unit->r_GlobalId} origin={origin.Value}.");
                }
            }
        }

        /// <summary>
        /// Read a renderer's current native unit, owner and global ID in one engine-locked
        /// snapshot. It also checks that an AI tag still names the same registered custom Lord.
        /// A renderer pooled for another Lord or another GM file cannot inherit this tag.
        /// </summary>
        internal unsafe bool TryRead(int unitId, out uint global, out byte owner)
        {
            global = 0;
            owner = 0;
            if (unitId <= 0) return false;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_UnitChimp != eChimps.CHIMP_TYPE_LORD ||
                    unit->r_GlobalId == 0) return false;
                global = unit->r_GlobalId;
                owner = unit->r_ControllableForPlayerId;
                // Custom AI metadata can arrive after OnUnitCreate(Post). Reconcile only an
                // untagged, current Lord whose owner is an AI and whose complete registered
                // name is one of our four keys. Never infer a player choice from profile state
                // here: that could restyle an unrelated Lord when an old save is loaded.
                if (!tags.ContainsKey(global) && owner >= 1 && owner <= 8 &&
                    tags.Count < LordAppearanceData.MaxTags && GamePlayerManagerAPI.Instance.IsAIPlayer(owner))
                {
                    LordAppearanceKind? ai = ResolveAI(owner);
                    if (ai.HasValue)
                    {
                        tags.Add(global, new LordAppearanceTag(owner, ai.Value));
                        Interlocked.Increment(ref revision);
                        log.LogInfo($"Byzantine Lord appearance reconciled after AI registration owner={owner} global={global} origin={ai.Value}.");
                    }
                }
                if (!tags.TryGetValue(global, out LordAppearanceTag tag) || tag.Owner != owner) return false;
                if (tag.Kind == LordAppearanceKind.PlayerChoice)
                    return !GameNetworkAPI.IsMultiplayerGame() &&
                           !GameNetworkAPI.IsNetworkedEnvironment() &&
                           owner == GameNetworkAPI.GetLocalPlayerId() &&
                           !GamePlayerManagerAPI.Instance.IsAIPlayer(owner);
                return GamePlayerManagerAPI.Instance.IsAIPlayer(owner) &&
                       ResolveAI(owner) == tag.Kind;
            }
        }

        /// <summary>
        /// If an internal caller changes the choice during a match, update the live
        /// single-player Lord by exact ID. Native Options hides its Lord grid during
        /// simulation; a reload uses its own saved exact tag.
        /// </summary>
        private unsafe void RefreshLocalLordChoice()
        {
            if (GameNetworkAPI.IsMultiplayerGame() || GameNetworkAPI.IsNetworkedEnvironment()) return;
            if (Director.instance == null || !Director.instance.SimRunning) return;
            int local = GameNetworkAPI.GetLocalPlayerId();
            if (local < 1 || local > 8) return;
            var ids = new List<int>();
            lock (engineLock)
            {
                GameUnitManagerAPI.Instance.GetAllUnits(ids, unitType: eChimps.CHIMP_TYPE_LORD);
                foreach (int id in ids)
                {
                    if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) ||
                        unit == null || unit->r_UnitChimp != eChimps.CHIMP_TYPE_LORD ||
                        unit->r_ControllableForPlayerId != local || unit->r_GlobalId == 0) continue;
                    if (playerChoice.Value)
                    {
                        if (tags.Count < LordAppearanceData.MaxTags || tags.ContainsKey(unit->r_GlobalId))
                            tags[unit->r_GlobalId] = new LordAppearanceTag((byte)local, LordAppearanceKind.PlayerChoice);
                    }
                    else if (tags.TryGetValue(unit->r_GlobalId, out LordAppearanceTag old) &&
                             old.Kind == LordAppearanceKind.PlayerChoice)
                        tags.Remove(unit->r_GlobalId);
                }
            }
            Interlocked.Increment(ref revision);
        }

        private LordAppearanceKind? ResolveOrigin(byte owner)
        {
            if (GamePlayerManagerAPI.Instance.IsAIPlayer(owner))
                return ResolveAI(owner);
            if (!GameNetworkAPI.IsMultiplayerGame() && !GameNetworkAPI.IsNetworkedEnvironment() &&
                owner == GameNetworkAPI.GetLocalPlayerId() && playerChoice.Value)
                return LordAppearanceKind.PlayerChoice;
            return null;
        }

        private static LordAppearanceKind? ResolveAI(byte owner)
        {
            string name;
            try { name = GameAIManagerAPI.Instance.GetCustomAILordNameByPlayerId(owner); }
            catch { return null; }
            if (string.IsNullOrEmpty(name)) return null;
            try { if (!GameAIManagerAPI.Instance.IsSupportedCustomLord(name)) return null; }
            catch { return null; }
            return LordAppearanceData.TryAIKey(name, out LordAppearanceKind kind) ? kind : (LordAppearanceKind?)null;
        }

        private byte[] Save()
        {
            lock (engineLock)
                return LordAppearanceData.Encode(tags);
        }

        public void Dispose()
        {
            for (int i = subscriptions.Count - 1; i >= 0; i--)
            {
                try { subscriptions[i].Dispose(); }
                catch (Exception ex) { log.LogWarning("Lord event subscription could not unwind: " + ex.Message); }
            }
            subscriptions.Clear();
            if (saveRegistered)
            {
                saveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey); }
                catch (Exception ex) { log.LogWarning("Lord save handler could not unwind: " + ex.Message); }
            }
        }
    }
}
