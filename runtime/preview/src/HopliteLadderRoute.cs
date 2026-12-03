using BepInEx;
using BepInEx.Logging;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;

namespace ByzantinePreview
{
    /// <summary>
    /// Optional exact-identity ladder route for the Pikeman-backed Hoplite.
    /// Trace forwards both native calls unchanged. Enabled is only suitable with a
    /// complete private climb atlas and SpriteSwap's state-104 guard installed.
    /// No native table or ordinary Pikeman is modified.
    /// </summary>
    internal sealed unsafe class HopliteLadderRoute : IDisposable
    {
        internal enum RouteMode { Off, Trace, Enabled }

        private const int PermissionRva = 0x181E00;
        private const int PermissionLength = 0x2C;
        private const string PermissionHash = "123e80d9de1f8d55aa176789dc42d04dc940d30fd2bac0bc75988b8cfd5fb086";
        private const int SharedRva = 0x19AB10;
        private const int SharedLength = 0x60;
        private const string SharedHash = "181ab2574270ecabb1e981c525798b88a9acdb593571a3149df0ba854edb8dc1";
        private const string GameHash = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private const int UnitArrayOffset = 0x65C;
        private const int UnitSize = 0x490;
        private const uint LadderGroup = 0x379;
        private const int LadderState = 104;
        private const int LadderClass = 1;
        private const int TraceLimit = 64;
        // If PolyHook cannot detach during a partial startup failure, the native
        // jump must never outlive its managed callback. Keep the forwarding route
        // alive for the rest of the process even if PreviewPlugin drops its field.
        private static readonly List<HopliteLadderRoute> FailedReleaseRoots =
            new List<HopliteLadderRoute>();

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int PermissionDelegate(IntPtr manager, int unitId, int connectionClass);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SharedLadderDelegate(IntPtr manager, int unitId);

        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly object engineLock;
        private X64ManagedFunctionDetour<PermissionDelegate> permissionHook;
        private X64ManagedFunctionDetour<SharedLadderDelegate> sharedHook;
        private PermissionDelegate permissionCallback;
        private SharedLadderDelegate sharedCallback;
        private int mode, traceCount, disposed;
        private readonly HashSet<uint> permissionLogged = new HashSet<uint>();
        private readonly HashSet<uint> climbLogged = new HashSet<uint>();
        private readonly HashSet<uint> visualLogged = new HashSet<uint>();
        private readonly HashSet<uint> pathModeLogged = new HashSet<uint>();
        private readonly Dictionary<int, uint> changedPathModes = new Dictionary<int, uint>();
        private readonly Dictionary<int, ClimbPresentation> climbPresentation = new Dictionary<int, ClimbPresentation>();
        private bool tickSubscribed;

        private struct ClimbPresentation
        {
            internal uint Global, Group, Mode;
        }

        internal HopliteLadderRoute(ManualLogSource log, HoplitePlacement hoplites)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.hoplites = hoplites ?? throw new ArgumentNullException(nameof(hoplites));
            engineLock = typeof(global::EngineInterface).GetField("threadLock",
                BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal bool Enabled => Volatile.Read(ref mode) == (int)RouteMode.Enabled;

        /// <summary>
        /// Both hooks are installed with mutation OFF. The permission hook is armed last;
        /// a partial installation can never let a Hoplite enter a ladder.
        /// </summary>
        internal void Install(IntPtr module, ReadOnlySpan<byte> originalImage, RouteMode requested,
            bool completePrivateAtlas)
        {
            if (requested == RouteMode.Off) return;
            if (requested == RouteMode.Enabled && !completePrivateAtlas)
                throw new InvalidOperationException("Hoplite ladder access requires a complete private climb atlas.");
            if (permissionHook != null || sharedHook != null)
                throw new InvalidOperationException("Hoplite ladder hooks are already installed.");
            if (GameNetworkAPI.IsMultiplayerGame())
                throw new InvalidOperationException("The Hoplite ladder candidate is single-player only.");
            VerifyLayout();
            VerifyDiskGame();
            VerifyFunction(module, originalImage, PermissionRva, PermissionLength, PermissionHash);
            VerifyFunction(module, originalImage, SharedRva, SharedLength, SharedHash);
            try
            {
                sharedCallback = OnSharedLadder;
                sharedHook = new X64ManagedFunctionDetour<SharedLadderDelegate>(
                    unchecked((ulong)module.ToInt64()) + SharedRva, sharedCallback, true);
                if (!sharedHook.IsHooked() || sharedHook.Trampoline == null)
                    throw new InvalidOperationException("Shared ladder hook did not activate.");
                permissionCallback = OnPermission;
                permissionHook = new X64ManagedFunctionDetour<PermissionDelegate>(
                    unchecked((ulong)module.ToInt64()) + PermissionRva, permissionCallback, true);
                if (!permissionHook.IsHooked() || permissionHook.Trampoline == null)
                    throw new InvalidOperationException("Ladder permission hook did not activate.");
                GameTimeManagerAPI.Instance.OnTick += OnTick;
                tickSubscribed = true;
                Volatile.Write(ref mode, (int)requested);
                log.LogInfo("Hoplite ladder route " + requested +
                    ": exact global-ID guard; native Pikemen retain their permission and death art.");
            }
            catch
            {
                Dispose();
                throw;
            }
        }

        /// <summary>Visual guard used after stock SetBodySprite. It never changes game state.</summary>
        internal bool TryPrivateSlot(int unitId, int expectedGlobal, int image, out int privateSlot)
        {
            privateSlot = -1;
            if (!Enabled || image <= 0 || unitId <= 0 || expectedGlobal <= 0 ||
                !CanModifyCurrentGame()) return false;
            bool entered = false;
            try
            {
                Monitor.TryEnter(engineLock, ref entered);
                if (!entered || !GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) ||
                    unit == null || unit->r_GlobalId != (uint)expectedGlobal ||
                    unit->r_AIState != LadderState ||
                    unit->r_SelectedConnectionRecordId == 0 ||
                    unit->r_SelectedConnectionRecordGlobalId == 0 ||
                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    unit->r_AliveState != AliveState.IsAlive) return false;
                hoplites.ReadIdentity(unitId, out int liveGlobal, out bool tagged);
                if (!tagged || liveGlobal != expectedGlobal) return false;
                // Unity can still be painting the preceding native image after the
                // engine has advanced the phase (especially 12 -> 1 at a rung).
                // Rejecting that delayed request briefly restores carrier art.
                // Use the coherent live climb image under the engine lock; state
                // and exact identity still exclude Pikeman arrow-death frames.
                if (!HopliteLadderSequence.TrySlot((int)unit->r_AnimationFrame - 1,
                    true, false, out int mappedSlot)) return false;
                privateSlot = mappedSlot;
                LogOnce(visualLogged, unit, unitId, "private sprite selected");
                return true;
            }
            finally { if (entered) Monitor.Exit(engineLock); }
        }

        private int OnPermission(IntPtr manager, int unitId, int connectionClass)
        {
            PermissionDelegate trampoline = permissionHook?.Trampoline;
            if (trampoline == null) return 0;
            int native = trampoline(manager, unitId, connectionClass);
            if (!CanModifyCurrentGame() || connectionClass != LadderClass || native != 0 ||
                Volatile.Read(ref mode) == (int)RouteMode.Off) return native;
            bool entered = false;
            try
            {
                Monitor.TryEnter(engineLock, ref entered);
                if (!entered || !TryExact(manager, unitId, false, out GameUnit* unit)) return native;
                if (Volatile.Read(ref mode) == (int)RouteMode.Trace)
                {
                    Trace("permission", unitId, unit->r_GlobalId, unit->r_AIState, native);
                    return native;
                }
                IncludeLadders(unitId, unit);
                LogOnce(permissionLogged, unit, unitId, "permission granted (native=0 effective=1)");
                return 1; // Spearman's native class-1 result; only this exact Hoplite.
            }
            catch (Exception ex)
            {
                TraceFailure("permission", ex);
                return native;
            }
            finally { if (entered) Monitor.Exit(engineLock); }
        }

        private void OnSharedLadder(IntPtr manager, int unitId)
        {
            SharedLadderDelegate trampoline = sharedHook?.Trampoline;
            if (trampoline == null) return;
            bool entered = false;
            bool nativeCalled = false;
            try
            {
                if (!CanModifyCurrentGame())
                {
                    nativeCalled = true;
                    trampoline(manager, unitId);
                    return;
                }
                Monitor.TryEnter(engineLock, ref entered);
                if (!entered || Volatile.Read(ref mode) == (int)RouteMode.Off ||
                    !TryExact(manager, unitId, true, out GameUnit* unit))
                {
                    nativeCalled = true;
                    trampoline(manager, unitId);
                    return;
                }
                if (Volatile.Read(ref mode) == (int)RouteMode.Trace)
                {
                    Trace("shared", unitId, unit->r_GlobalId, unit->r_AIState,
                        (int)unit->r_SpriteAnimationGroup);
                    nativeCalled = true;
                    trampoline(manager, unitId);
                    return;
                }
                LogOnce(climbLogged, unit, unitId, "native climb reached");
                uint global = unit->r_GlobalId;
                // Capture before the FIRST climb update. Capturing each tick just
                // saves our own ladder group again, so the final exit restores
                // ladder presentation instead of the pre-climb carrier settings.
                if (!climbPresentation.TryGetValue(unitId, out ClimbPresentation previous) ||
                    previous.Global != global)
                {
                    previous = new ClimbPresentation { Global = global,
                        Group = unit->r_SpriteAnimationGroup, Mode = unit->N000000FE };
                    climbPresentation[unitId] = previous;
                }
                unit->r_SpriteAnimationGroup = LadderGroup;
                unit->N000000FE = 0;
                try
                {
                    nativeCalled = true;
                    trampoline(manager, unitId);
                }
                finally
                {
                    // The native climb routine may leave state 104 at a wall top or on
                    // ladder destruction. Never carry a ladder group into the next state.
                    if (unit->r_GlobalId == global && unit->r_UnitChimp == eChimps.CHIMP_TYPE_PIKEMAN &&
                        unit->r_AIState != LadderState)
                    {
                        if (unit->r_SpriteAnimationGroup == LadderGroup)
                            unit->r_SpriteAnimationGroup = previous.Group;
                        if (unit->N000000FE == 0) unit->N000000FE = previous.Mode;
                        climbPresentation.Remove(unitId);
                    }
                }
            }
            catch (Exception ex)
            {
                // A managed preflight fault must still let this native update run.
                Volatile.Write(ref mode, (int)RouteMode.Off);
                TraceFailure("shared update", ex);
                if (!nativeCalled) trampoline(manager, unitId);
            }
            finally { if (entered) Monitor.Exit(engineLock); }
        }

        // Install occurs before a map exists. Query the current mode on every
        // active entry; a later multiplayer game must retain native behavior.
        private bool CanModifyCurrentGame()
        {
            try { return !GameNetworkAPI.IsMultiplayerGame(); }
            catch (Exception error)
            {
                if (Interlocked.Increment(ref traceCount) <= TraceLimit)
                    try { log.LogWarning("Hoplite ladder network mode unavailable; keeping native behavior: " + error.GetType().Name); }
                    catch { /* Diagnostic failure must not escape a native callback. */ }
                return false;
            }
        }

        private bool TryExact(IntPtr manager, int unitId, bool climbing, out GameUnit* unit)
        {
            unit = null;
            if (manager == IntPtr.Zero || unitId <= 0 ||
                unitId >= GameUnitManager.NativeUnitSlotCount) return false;
            // Native slots reserve record zero. The callback ID and the API ID are
            // the SAME value: API array begins at record 1, then indexes ID - 1.
            // Adding one here selects the next soldier and makes this guard always fail.
            GameUnit* expected = (GameUnit*)((byte*)manager.ToPointer() +
                UnitArrayOffset + unitId * UnitSize);
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* live) ||
                live == null || live != expected || live->r_GlobalId == 0 ||
                live->r_GlobalId > int.MaxValue ||
                live->r_AliveState != AliveState.IsAlive ||
                live->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                (climbing && (live->r_AIState != LadderState ||
                              live->r_SelectedConnectionRecordId == 0 ||
                              live->r_SelectedConnectionRecordGlobalId == 0))) return false;
            hoplites.ReadIdentity(unitId, out int global, out bool tagged);
            if (!tagged || global != live->r_GlobalId) return false;
            unit = live;
            return true;
        }

        private static void VerifyLayout()
        {
            if (Marshal.SizeOf(typeof(GameUnit)) != UnitSize ||
                Marshal.OffsetOf(typeof(GameUnitManager), nameof(GameUnitManager.GameUnitArray)).ToInt32() != UnitArrayOffset ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_SpriteAnimationGroup)).ToInt32() != 4 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.N000000FE)).ToInt32() != 0x2C ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AIState)).ToInt32() != 0x2BC ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_PathConnectionMode)).ToInt32() != 0x35C)
                throw new InvalidOperationException("Script Extender unit layout differs from the audited ladder layout.");
        }

        // Permission and macro-route filtering are independent. Native Pikeman
        // initialization copies 0 (exclude ladders) into this per-unit field from
        // RVA 0x32B0C0; Spearman/Archer use 1 (include all). Leave the type table
        // untouched. Reconcile after native ticks so new units and loaded saves
        // regain the exact Hoplite setting after native initialization/reset.
        private void OnTick(int tick)
        {
            if (!Enabled || !CanModifyCurrentGame()) return;
            bool entered = false;
            try
            {
                Monitor.TryEnter(engineLock, ref entered);
                if (!entered) return;
                Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                for (int index = 0; index < units.Length; index++)
                {
                    ref GameUnit unit = ref units[index];
                    if (unit.r_AliveState != AliveState.IsAlive ||
                        unit.r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                        unit.r_PathConnectionMode != 0 || unit.r_GlobalId == 0 ||
                        unit.r_GlobalId > int.MaxValue) continue;
                    hoplites.ReadIdentity(index + 1, out int global, out bool tagged);
                    if (!tagged || global != unit.r_GlobalId) continue;
                    if (GameUnitManagerAPI.Instance.TryGetUnitById(index + 1, out GameUnit* live))
                        IncludeLadders(index + 1, live);
                }
            }
            catch (Exception ex) { TraceFailure("path-mode reconciliation", ex); }
            finally { if (entered) Monitor.Exit(engineLock); }
        }

        private void IncludeLadders(int unitId, GameUnit* unit)
        {
            if (unit->r_PathConnectionMode != 0) return;
            changedPathModes[unitId] = unit->r_GlobalId;
            unit->r_PathConnectionMode = 1;
            LogOnce(pathModeLogged, unit, unitId, "macro path mode changed from exclude-ladders to include-all");
        }

        private static void VerifyDiskGame()
        {
            string path = Path.Combine(Paths.GameRootPath,
                "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(path))
                if (!string.Equals(Hex(sha.ComputeHash(stream)), GameHash, StringComparison.Ordinal))
                    throw new InvalidOperationException("Game DLL hash differs from the audited ladder build.");
        }

        private static void VerifyFunction(IntPtr module, ReadOnlySpan<byte> image, int rva, int length,
            string expectedHash)
        {
            if (module == IntPtr.Zero || image.Length < rva + length)
                throw new InvalidOperationException("Native ladder image is unavailable.");
            byte[] expected = image.Slice(rva, length).ToArray();
            using (var sha = SHA256.Create())
                if (!string.Equals(Hex(sha.ComputeHash(expected)), expectedHash, StringComparison.Ordinal))
                    throw new InvalidOperationException($"Native ladder function RVA 0x{rva:X} fingerprint differs.");
            // Refuse to stack over another mod's inline patch.
            byte[] live = new byte[Math.Min(32, length)];
            Marshal.Copy(IntPtr.Add(module, rva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++)
                if (live[i] != expected[i])
                    throw new InvalidOperationException($"Native ladder entry RVA 0x{rva:X} was patched by another mod.");
        }

        private static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();

        // These milestones remain visible in Enabled mode. Each is emitted once per
        // exact global ID, capped separately so frequent permission queries cannot
        // hide the first native climb or private sprite selection.
        private void LogOnce(HashSet<uint> seen, GameUnit* unit, int unitId, string milestone)
        {
            if (seen.Count < TraceLimit && seen.Add(unit->r_GlobalId))
                log.LogInfo($"Hoplite ladder {milestone}: unit={unitId} global={unit->r_GlobalId} " +
                    $"state={unit->r_AIState} connection={unit->r_SelectedConnectionRecordId}/{unit->r_SelectedConnectionRecordGlobalId} " +
                    $"height={unit->r_HeightElevation} image={unit->r_AnimationFrame} group={unit->r_SpriteAnimationGroup} mode={unit->N000000FE} pathMode={unit->r_PathConnectionMode}.");
        }

        private void Trace(string kind, int unitId, uint global, int state, int result)
        {
            if (Interlocked.Increment(ref traceCount) <= TraceLimit)
                log.LogInfo($"Hoplite ladder trace {kind}: unit={unitId} global={global} state={state} result/group={result}.");
        }

        private void TraceFailure(string kind, Exception ex)
        {
            if (Interlocked.Increment(ref traceCount) <= TraceLimit)
                log.LogWarning("Hoplite ladder " + kind + " disabled after diagnostic fault: " + ex);
        }

        public void Dispose()
        {
            if (Interlocked.Exchange(ref disposed, 1) != 0) return;
            Volatile.Write(ref mode, (int)RouteMode.Off);
            if (tickSubscribed)
            {
                GameTimeManagerAPI.Instance.OnTick -= OnTick;
                tickSubscribed = false;
            }
            try
            {
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    try
                    {
                        // Teardown may follow a later multiplayer game. Restore
                        // native state only when the current game is known SP.
                        if (CanModifyCurrentGame())
                        {
                            foreach (KeyValuePair<int, uint> saved in changedPathModes)
                            {
                                if (!GameUnitManagerAPI.Instance.TryGetUnitById(saved.Key, out GameUnit* unit) ||
                                    unit == null || unit->r_GlobalId != saved.Value ||
                                    unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                                    unit->r_PathConnectionMode != 1) continue;
                                hoplites.ReadIdentity(saved.Key, out int global, out bool tagged);
                                if (tagged && global == saved.Value) unit->r_PathConnectionMode = 0;
                            }
                        }
                    }
                    finally
                    {
                        changedPathModes.Clear();
                        climbPresentation.Clear();
                    }
                }
            }
            finally
            {
                bool permissionReleased = permissionHook == null, sharedReleased = sharedHook == null;
                try { permissionHook?.Dispose(); permissionReleased = true; }
                catch (Exception ex)
                {
                    try { log.LogWarning("Hoplite ladder permission hook release failed: " + ex.Message); }
                    catch { /* Preserve callback rooting even if diagnostics fail. */ }
                }
                try { sharedHook?.Dispose(); sharedReleased = true; }
                catch (Exception ex)
                {
                    try { log.LogWarning("Hoplite ladder shared hook release failed: " + ex.Message); }
                    catch { /* Still release the other detour and preserve rooting. */ }
                }
                // Keep a callback and trampoline rooted if a detour could not be removed.
                if (permissionReleased) { permissionHook = null; permissionCallback = null; }
                if (sharedReleased) { sharedHook = null; sharedCallback = null; }
                if (!permissionReleased || !sharedReleased)
                    lock (FailedReleaseRoots) FailedReleaseRoots.Add(this);
            }
        }
    }
}
