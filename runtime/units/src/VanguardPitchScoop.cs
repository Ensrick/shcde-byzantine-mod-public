using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace ByzantineUnits
{
    /// <summary>
    /// Tagged Vanguards scoop up enemy pitch as the Demolisher does (PitchScoopRule), rebuilt from his
    /// handler's state 0x82 because the Skirmisher carrier has no scoop of its own. Singleplayer only.
    ///
    /// - Trigger, as the Demolisher's: enemy pitch, dormant or part-scooped, on the tile he stands on
    ///   (idle: states 0, 8 and 11, not while his command is dig or fill) or walks onto (state 101,
    ///   not on the first step of a path longer than 2 unless the move has ended), with no other unit
    ///   scooping that tile. There is no search radius.
    /// - Scoop: state 0x82, which the Skirmisher's handler ignores (DEC:212545-212547), driven here each
    ///   game tick with the Demolisher's writes (DEC:215738-215766): delay 3, so the unit loop steps the
    ///   counter every 4 updates; the image is the dig and fill block, slots 768-887; FX_MOAT_DIG once
    ///   a pass. Pass 2 turns the pitch part-scooped, pass 5 marks it for the pitch manager to remove,
    ///   each with the tile redraw the Demolisher calls.
    /// - After a tile: the next enemy pitch tile among the 8 neighbours, straight ahead first; else on
    ///   to where he was walking; else idle (DEC:215807-215891). A chained walk that ends without a
    ///   scoop also goes on to where he was walking (DEC:215286-215293).
    ///
    /// Everything runs on the engine thread in the Script Extender's tick. A Vanguard is never left in
    /// state 0x82 without this driver: any unit of the Skirmisher type found there without a live
    /// scoop (a loaded game, the switch off, an error, an order) is returned to state 0, idle.
    /// </summary>
    internal sealed unsafe class VanguardPitchScoop : IDisposable
    {
        internal const int SoundRva = 0x2960, RedrawRva = 0xE3B90, RedrawContextRva = 0x60AD660;
        /// <summary>The first 48 bytes of FUN_180002960, the positional sound call (DEC:1486-1490).</summary>
        internal const string SoundSha256 = "704036f91d6edd6661276b74215efe831f90a8c822473f4894340d3adeb5cf81";
        /// <summary>The first 64 bytes of FUN_1800E3B90, the tile redraw (DEC:131938).</summary>
        internal const string RedrawSha256 = "2220ebb85fbe9952bc5c5f482b4abbd193b4d89407d517f5cd08cee64526f1b7";
        /// <summary>FUN_180193B80 pauses a path: +0xF2 = 5 and the state kept at +0x2C2, the high word
        /// of the Script Extender's N000000AB (DEC:228533-228534).</summary>
        internal const int PausedStateOffset = 0x2C2, PausedPath = 5;
        /// <summary>The next unit on the same tile, the high word of N0000019A, as FUN_180193C20 walks
        /// the tile's units (DEC:228574-228583).</summary>
        internal const int NextOnTileOffset = 0x29E;
        private const int RedrawKind = 1;
        private const long LogEveryMs = 30000;

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SoundAtDelegate(IntPtr unused, int tileX, int tileY, int sound);

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void RedrawTileDelegate(IntPtr context, int kind, int tileX, int tileY);

        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly bool enabled;
        private readonly SoundAtDelegate soundAt;
        private readonly RedrawTileDelegate redrawTile;
        private readonly IntPtr redrawContext;
        private readonly Action<int> tickHandler;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly Dictionary<int, Scoop> scoops = new Dictionary<int, Scoop>();
        private readonly List<int> stale = new List<int>();
        private readonly Dictionary<int, int> pitchByTile = new Dictionary<int, int>();
        private readonly HashSet<string> noted = new HashSet<string>(StringComparer.Ordinal);
        private readonly Stopwatch clock = Stopwatch.StartNew();
        private int pitchTick = int.MinValue;
        private volatile bool clearRequested;
        private long started, tilesScooped, chains, resumed, interrupted, resets;
        private long lastLogMs;
        private string lastCounts = "";
        private bool disposed;

        /// <param name="enabled">false: only return stranded units to idle (the switch off, or the
        /// native calls unavailable).</param>
        internal VanguardPitchScoop(ManualLogSource log, UnitPlacement placement, bool enabled, IntPtr imageBase,
            ReadOnlySpan<byte> image)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            this.enabled = enabled;
            if (enabled)
            {
                NativeGuard.RequirePinnedDll(imageBase);
                NativeGuard.RequireImageBytes(image, SoundRva, 48, SoundSha256, "the positional sound call");
                NativeGuard.RequireImageBytes(image, RedrawRva, 64, RedrawSha256, "the tile redraw");
                soundAt = (SoundAtDelegate)Marshal.GetDelegateForFunctionPointer(IntPtr.Add(imageBase, SoundRva), typeof(SoundAtDelegate));
                redrawTile = (RedrawTileDelegate)Marshal.GetDelegateForFunctionPointer(IntPtr.Add(imageBase, RedrawRva), typeof(RedrawTileDelegate));
                redrawContext = IntPtr.Add(imageBase, RedrawContextRva);
            }
            tickHandler = OnTick;
            try
            {
                GameTimeManagerAPI.Instance.OnTick += tickHandler;
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => clearRequested = true));
                subscriptions.Add(MapLoaderR3EventHooks.OnStartMap.Observable.Subscribe(_ => clearRequested = true));
            }
            catch { Dispose(); throw; }
        }

        internal bool Enabled => enabled;

        private void OnTick(int tick)
        {
            try
            {
                if (disposed) return;
                if (clearRequested)
                {
                    // A loaded or new map: no scoop carries over; any unit found in state 0x82 goes idle below.
                    clearRequested = false;
                    scoops.Clear();
                    pitchByTile.Clear();
                    pitchTick = int.MinValue;
                }
                if (GameNetworkAPI.IsMultiplayerGame())
                {
                    scoops.Clear();
                    return;
                }
                bool drive = enabled && placement.IsReady;
                Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                for (int index = 0; index < units.Length; index++)
                {
                    if ((int)units[index].r_UnitChimp != PitchScoopRule.Skirmisher) continue;
                    int id = index + 1;
                    if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) || unit == null) continue;
                    try { Step(id, unit, drive, tick); }
                    catch (Exception ex) { Recover(id, unit, "step", ex); }
                }
                DropStale(units);
                LogCounts();
            }
            catch (Exception ex) { Note("tick", "Vanguard pitch scooping: a tick failed; it rests until the next tick. " + ex); }
        }

        private void Step(int id, GameUnit* unit, bool drive, int tick)
        {
            int state = unit->r_AIState;
            bool alive = unit->r_AliveState == AliveState.IsAlive;
            if (scoops.TryGetValue(id, out Scoop scoop) && (!alive || scoop.Global != unit->r_GlobalId))
            {
                scoops.Remove(id);
                scoop = null;
            }
            bool tagged = alive && placement.IsTagged(unit->r_GlobalId, UnitPlacement.Vanguard);
            if (state == PitchScoopRule.ScoopState)
            {
                if (!alive) return; // the unit loop's death handling owns him
                if (!drive || !tagged || scoop == null || !scoop.Scooping)
                {
                    Reset(id, unit, "stranded", "a unit found in the scoop state without its driver was returned to idle " +
                        "(a loaded game, the switch off or a lost tag)");
                    return;
                }
                Drive(id, unit, scoop, tick);
                return;
            }
            if (scoop != null && scoop.Scooping)
            {
                // An order or the game took him out of the scoop; the tile keeps whatever passes it had.
                scoops.Remove(id);
                scoop = null;
                interrupted++;
            }
            if (!drive || !tagged)
            {
                if (scoop != null) scoops.Remove(id);
                return;
            }
            if (scoop != null)
            {
                // Walking to the next ditch tile. A new order changes his target: then the walk is his own.
                if (state == PitchScoopRule.WalkState)
                {
                    if (unit->r_TargetTilePositionX2 != scoop.ChainX || unit->r_TargetTilePositionY2 != scoop.ChainY)
                    {
                        scoops.Remove(id);
                        return;
                    }
                }
                else if (!PitchScoopRule.IsIdle(state))
                {
                    scoops.Remove(id);
                    return;
                }
            }
            if (TryStart(id, unit, state, scoop, tick)) return;
            if (scoop != null && PitchScoopRule.IsIdle(state))
            {
                // The chained walk ended without a scoop: on to where he was walking (DEC:215286-215293).
                scoops.Remove(id);
                if (scoop.HasSaved)
                {
                    MoveTo(id, unit, scoop.SavedX, scoop.SavedY);
                    resumed++;
                }
            }
        }

        /// <summary>The Demolisher's two triggers (DEC:214911-214927 idle, DEC:215295-215342 walking).</summary>
        private bool TryStart(int id, GameUnit* unit, int state, Scoop chained, int tick)
        {
            bool walking = state == PitchScoopRule.WalkState;
            if (!walking && (!PitchScoopRule.IsIdle(state) || PitchScoopRule.IsMoatCommand(unit->r_AI_LastIssuedTribeCommand)))
                return false;
            int tile = (int)unit->r_CurrentPositionTileId;
            GameTileManagerAPI tiles = GameTileManagerAPI.Instance;
            if (!tiles.IsValidTileId(tile) || !tiles.HasTilePropertyFlag(tile, TilePropertyFlag.PitchTrap)) return false;
            if (walking)
            {
                // Not on the first step of a path longer than 2, unless the move has ended (FUN_180188340).
                bool moveEnded = unit->r_PathPlanStateBitFlags == 0 && (unit->r_SelectedConnectionRecordId == 0 ||
                    (unit->r_TargetTilePositionX2 == unit->r_CurrentTilePositionX &&
                     unit->r_TargetTilePositionY2 == unit->r_CurrentTilePositionY));
                if (unit->r_CurrentPathPlanIndex < 1 && unit->r_PathPlanLength > 2 && !moveEnded) return false;
            }
            if (!Scoopable(tile, Owner(unit), id, tick)) return false;
            Scoop scoop = chained ?? new Scoop { Global = unit->r_GlobalId };
            if (walking)
            {
                // A walk of his own: keep where it was going (the move order's target, +0xE8/+0xEA,
                // FUN_180196280 at DEC:230164-230166). A chained walk keeps what its first scoop had, so
                // a chain begun standing ends standing. The Demolisher's code would instead save the
                // first chained tile and walk back to it [inferred from DEC:215329-215331]; not copied.
                if (chained == null)
                {
                    scoop.HasSaved = true;
                    scoop.SavedX = unit->r_TargetTilePositionX2;
                    scoop.SavedY = unit->r_TargetTilePositionY2;
                }
                *(ushort*)((byte*)unit + PausedStateOffset) = unit->r_AIState;
                unit->r_PathPlanStateBitFlags = PausedPath;
            }
            scoop.Scooping = true;
            scoop.Sounded = false;
            unit->r_AIState = PitchScoopRule.ScoopState;
            unit->r_AnimationTimer = 0;
            unit->r_TimeSinceDeathTicker = 0; // the Demolisher's pass count in state 0x82
            scoops[id] = scoop;
            started++;
            return true;
        }

        /// <summary>One update of the Demolisher's case 0x82 (DEC:215737-215806).</summary>
        private void Drive(int id, GameUnit* unit, Scoop scoop, int tick)
        {
            unit->N000000FE = 0;
            unit->r_SpriteAnimationGroup = 1;
            unit->r_SpeedBonus = 0;
            unit->N0000005B = PitchScoopRule.Delay;
            int counter = (int)unit->r_AnimationTimer;
            if (counter == PitchScoopRule.SoundCounter)
            {
                if (!scoop.Sounded)
                {
                    scoop.Sounded = true;
                    soundAt(IntPtr.Zero, unit->r_CurrentTilePositionX, unit->r_CurrentTilePositionY, PitchScoopRule.DigSound);
                }
            }
            else scoop.Sounded = false;
            int image = PitchScoopRule.Image((int)unit->r_Direction, counter, out int phase, out bool endOfPass);
            unit->r_CurrentSpriteAnimationFrame = (uint)phase;
            unit->r_AnimationFrame = (uint)image;
            int tile = (int)unit->r_CurrentPositionTileId;
            GameTileManagerAPI tiles = GameTileManagerAPI.Instance;
            if (!tiles.IsValidTileId(tile) || !tiles.HasTilePropertyFlag(tile, TilePropertyFlag.PitchTrap))
            {
                Leave(id, unit, scoop, tick);
                return;
            }
            if (!endOfPass)
            {
                if (OtherScooper(tile, id)) Leave(id, unit, scoop, tick);
                return;
            }
            unit->r_AnimationTimer = 0;
            int pass = ++unit->r_TimeSinceDeathTicker;
            if (pass < PitchScoopRule.LastPass && pass != PitchScoopRule.HalfPass) return;
            int pitchId = PitchAt(tile, tick);
            GamePitchDescriptor* pitch = null;
            bool found = pitchId > 0 && GamePitchManagerAPI.Instance.TryGetPitchById(pitchId, out pitch) && pitch != null;
            bool keep = PitchScoopRule.AfterPass(pass, found, found ? (short)pitch->State : 0, out int newState, out bool changed);
            if (changed)
            {
                pitch->State = (PitchState)(short)newState;
                redrawTile(redrawContext, RedrawKind, pitch->TileX, pitch->TileY);
                if (newState == PitchScoopRule.Removed) tilesScooped++;
            }
            if (!keep) Leave(id, unit, scoop, tick);
        }

        /// <summary>After a tile: the next ditch tile, else on to his destination, else idle (DEC:215807-215891).</summary>
        private void Leave(int id, GameUnit* unit, Scoop scoop, int tick)
        {
            unit->r_AnimationTimer = 0;
            GameTileManagerAPI tiles = GameTileManagerAPI.Instance;
            int tile = (int)unit->r_CurrentPositionTileId;
            int row = unit->r_CurrentTilePositionY;
            int direction = (int)unit->r_MovementDirection & 7;
            int owner = Owner(unit);
            Span<int> deltas = tiles.GetPackedNeighborTileDeltas();
            for (int k = 0; k < PitchScoopRule.NeighbourSteps.Length; k++)
            {
                int slot = row * 8 + PitchScoopRule.NeighbourDirection(direction, k);
                if (slot < 0 || slot >= deltas.Length) continue;
                int next = tile + deltas[slot];
                if (!tiles.IsValidTileId(next) || !tiles.HasTilePropertyFlag(next, TilePropertyFlag.PitchTrap) ||
                    !Scoopable(next, owner, id, tick)) continue;
                UnmanagedVector2<UInt16> at = tiles.GetTileVectorFromId(next);
                scoop.Scooping = false;
                scoop.ChainX = at.X;
                scoop.ChainY = at.Y;
                MoveTo(id, unit, at.X, at.Y);
                chains++;
                return;
            }
            scoops.Remove(id);
            if (scoop.HasSaved)
            {
                MoveTo(id, unit, scoop.SavedX, scoop.SavedY);
                resumed++;
                return;
            }
            if (unit->r_PathPlanStateBitFlags == PausedPath) unit->r_PathPlanStateBitFlags = 0;
            unit->r_AIState = PitchScoopRule.DecideState;
        }

        /// <summary>The native move order (FUN_180196280, through the Script Extender) and state 101, as
        /// the Demolisher chains and resumes (DEC:215861-215864, 215884-215888).</summary>
        private static void MoveTo(int id, GameUnit* unit, int tileX, int tileY)
        {
            GameUnitManagerAPI.Instance.MoveToTile(id, tileX, tileY);
            unit->r_AIState = PitchScoopRule.WalkState;
        }

        /// <summary>Enemy pitch, no other unit scooping the tile, dormant or part-scooped: the
        /// Demolisher's tests in his order (DEC:214913-214921).</summary>
        private bool Scoopable(int tile, int owner, int self, int tick)
        {
            int pitchId = PitchAt(tile, tick);
            if (pitchId <= 0 || !GamePitchManagerAPI.Instance.TryGetPitchById(pitchId, out GamePitchDescriptor* pitch) ||
                pitch == null || GamePlayerManagerAPI.Instance.IsPlayerAlliedTo(pitch->OwnerId, owner) ||
                OtherScooper(tile, self)) return false;
            return PitchScoopRule.IsScoopable((short)pitch->State);
        }

        /// <summary>
        /// The pitch on a tile, as FUN_1800695C0 finds it: the first slot with an owner at that tile
        /// (DEC:61206-61227). The table is read once a tick, and only when a Vanguard needs it.
        /// </summary>
        private int PitchAt(int tile, int tick)
        {
            if (pitchTick != tick)
            {
                pitchTick = tick;
                pitchByTile.Clear();
                GameTileManagerAPI tiles = GameTileManagerAPI.Instance;
                Span<GamePitchDescriptor> table = GamePitchManagerAPI.Instance.GetPitchArrayAsSpan();
                for (int i = 1; i < table.Length; i++)
                {
                    if (table[i].OwnerId == 0) continue;
                    int at = tiles.GetTileId(table[i].TileX, table[i].TileY);
                    if (!pitchByTile.ContainsKey(at)) pitchByTile.Add(at, i);
                }
            }
            return pitchByTile.TryGetValue(tile, out int pitchId) ? pitchId : 0;
        }

        /// <summary>
        /// Another unit scooping this tile. FUN_180193C20 looks only for Demolishers (DEC:228581); here
        /// Vanguards count too, so two never share a tile.
        /// </summary>
        private static bool OtherScooper(int tile, int self)
        {
            int other = GameTileManagerAPI.Instance.GetTileUnitId(tile);
            for (int guard = 0; other >= GameUnitManager.FirstLiveUnitId && other <= GameUnitManager.LastLiveUnitId && guard < 256; guard++)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(other, out GameUnit* unit) || unit == null) return false;
                int type = (int)unit->r_UnitChimp;
                if (other != self && unit->r_AIState == PitchScoopRule.ScoopState &&
                    (type == PitchScoopRule.Demolisher || type == PitchScoopRule.Skirmisher)) return true;
                other = *(ushort*)((byte*)unit + NextOnTileOffset);
            }
            return false;
        }

        private static int Owner(GameUnit* unit) => unit->r_ControllableForPlayerId | (unit->N00000569 << 8);

        private void Reset(int id, GameUnit* unit, string reason, string message)
        {
            scoops.Remove(id);
            unit->r_AIState = PitchScoopRule.DecideState;
            unit->r_AnimationTimer = 0;
            if (unit->r_PathPlanStateBitFlags == PausedPath) unit->r_PathPlanStateBitFlags = 0;
            resets++;
            Note(reason, "Vanguard pitch scooping: " + message + "; later ones are counted, not logged.");
        }

        private void Recover(int id, GameUnit* unit, string what, Exception ex)
        {
            try
            {
                if (unit != null && unit->r_AIState == PitchScoopRule.ScoopState)
                    Reset(id, unit, "error-" + what, "a scoop failed and the unit was returned to idle (" + ex.Message + ")");
                else scoops.Remove(id);
            }
            catch { /* The unit keeps playing; the next tick returns it to idle if it is still stranded. */ }
            Note("exception-" + what, "Vanguard pitch scooping: " + ex);
        }

        /// <summary>Forget scoops of units that are gone, died or are another unit now.</summary>
        private void DropStale(Span<GameUnit> units)
        {
            if (scoops.Count == 0) return;
            stale.Clear();
            foreach (KeyValuePair<int, Scoop> pair in scoops)
            {
                int index = pair.Key - 1;
                if (index < 0 || index >= units.Length || (int)units[index].r_UnitChimp != PitchScoopRule.Skirmisher ||
                    units[index].r_GlobalId != pair.Value.Global) stale.Add(pair.Key);
            }
            foreach (int id in stale) scoops.Remove(id);
        }

        private void LogCounts()
        {
            long now = clock.ElapsedMilliseconds;
            if (now - lastLogMs < LogEveryMs) return;
            lastLogMs = now;
            string counts = $"{started}/{tilesScooped}/{chains}/{resumed}/{interrupted}/{resets}";
            if (counts == lastCounts) return;
            lastCounts = counts;
            log.LogInfo($"Vanguard pitch scooping so far: {tilesScooped} tiles scooped, {chains} chain steps, {resets} resets " +
                $"({started} scoops started, {resumed} walks resumed, {interrupted} interrupted by an order or the game).");
        }

        private void Note(string reason, string message)
        {
            try
            {
                if (!noted.Add(reason)) return;
                log.LogWarning(message);
            }
            catch { /* Logging must never stop the game. */ }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            try { GameTimeManagerAPI.Instance.OnTick -= tickHandler; } catch { /* best effort at shutdown */ }
            foreach (IDisposable subscription in subscriptions) subscription?.Dispose();
            subscriptions.Clear();
            scoops.Clear();
        }

        private sealed class Scoop
        {
            internal uint Global;
            internal bool Scooping;
            internal bool HasSaved;
            internal int SavedX, SavedY;
            internal int ChainX, ChainY;
            internal bool Sounded;
        }
    }
}
