// S3 retained-cargo acceptance (APIShared #170; harness 0.1.35, opt-in -S3RetainedCargo, default off).
// The harness never references APIShared: one missing type would break every scenario on a rig without the #170
// build. The separate test-only assembly runtime/selftest-s3cargo (ByzantineSelfTest.S3Cargo.dll, staged by the
// runner only for this flag) implements IS3CargoProbe against APIShared and registers it with S3CargoHost. This file
// holds that contract and the pure rules (GuardTests compile it directly). No game or Unity type appears here.
using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineSelfTest.S3Cargo
{
    /// <summary>What the fixture assembly provides. Every read is called by the harness while it holds the engine
    /// monitor (EngineInterface.threadLock) on the Unity thread; the request is called on the Unity thread.</summary>
    public interface IS3CargoProbe
    {
        /// <summary>Fixture version, the loaded APIShared assembly version and MVID, the registered good and option ids.</summary>
        string Identity { get; }
        /// <summary>The registered option's base yield (the full Armory credit expected after delivery).</summary>
        int Yield { get; }
        /// <summary>Startup result: the Armory good, the Armourer option and the building-removal observer.</summary>
        bool Registered(out string detail);
        /// <summary>WeaponProduction.RequestSelection for this exact workshop as the local participant.</summary>
        bool TryRequestSelection(int buildingId, uint globalId, out string detail);
        /// <summary>WeaponProduction.TryGetSelection: whether Next / Current is the fixture option.</summary>
        bool TryReadSelection(int buildingId, uint globalId, out bool nextIsFixture, out bool currentIsFixture, out string detail);
        /// <summary>WeaponProduction.TryGetWorkerBatch. False by contract once the home is destroyed.</summary>
        bool TryReadWorkerBatch(int unitId, uint globalId, out S3CargoBatch batch, out string detail);
        /// <summary>NativeStorage.TryObserve plus the registered good's TryGetQuantity for one Armory.</summary>
        bool TryReadArmoryQuantity(int buildingId, out int quantity, out string detail);
        /// <summary>WorldMutationEvents.TryGetCurrentWorld.</summary>
        bool TryReadWorld(out long sessionId, out long worldGeneration);
        /// <summary>Copies the completed building-removal receipts from index <paramref name="from"/> on; returns the total count.</summary>
        int CopyRemovals(int from, List<S3CargoRemoval> into);
    }

    /// <summary>Detached copy of one WeaponProductionWorkerBatch read.</summary>
    public struct S3CargoBatch
    {
        public int Phase;              // WeaponProductionBatchPhase: 0 Manufacturing, 1 LocalProduct, 2 Cargo
        public bool FixtureOption;     // the batch's option is the fixture's registered option
        public bool FixtureOutput;     // its stored output is the fixture's registered good
        public int HomeBuildingId;
        public uint HomeGlobalId;
    }

    /// <summary>One BuildingRemoval receipt (WorldMutationCompletion.TryGetRemovedActor) joined with its outer batch.</summary>
    public struct S3CargoRemoval
    {
        public int ObjectId;
        public uint GlobalId;
        public int Owner;
        public int NativeType;
        public long BatchId;
        public bool OriginalReturned;
        public bool BatchReturnedNormally;
        public bool BatchContainsFailure;
        public bool BatchCurrentWorld;
    }

    /// <summary>The single registration point. Requested is set by the harness from its guard decision before the
    /// fixture plugin's Awake (the fixture depends on the harness plugin); an unrequested fixture stays inert.</summary>
    public static class S3CargoHost
    {
        private static readonly object Sync = new object();
        private static volatile bool _requested;
        private static IS3CargoProbe _probe;
        private static string _refusal;

        public static bool Requested => _requested;
        internal static void Request() => _requested = true;

        public static void Register(IS3CargoProbe probe)
        {
            if (probe == null) throw new ArgumentNullException(nameof(probe));
            lock (Sync)
            {
                if (_probe != null || _refusal != null) throw new InvalidOperationException("The S3 cargo fixture registers once.");
                _probe = probe;
            }
        }

        /// <summary>The fixture could not start (missing APIShared feature, registration refused...).</summary>
        public static void Refuse(string reason)
        {
            lock (Sync) { if (_probe == null && _refusal == null) _refusal = string.IsNullOrEmpty(reason) ? "unspecified" : reason; }
        }

        internal static IS3CargoProbe Probe { get { lock (Sync) return _probe; } }
        internal static string Refusal { get { lock (Sync) return _refusal; } }

        internal static void ResetForTests() { lock (Sync) { _probe = null; _refusal = null; _requested = false; } }
    }

    /// <summary>Where the carrier's native home link points after the workshop's terminal removal.</summary>
    internal enum S3CargoHome { RetainedOldLink, Cleared, NewHome }

    internal static class S3CargoRules
    {
        internal const string CheckRegistered = "S3 cargo fixture registered (APIShared #170 Armory good and Armourer option)";
        internal const string CheckSelected = "S3 cargo option selected for the fixture Armourer";
        internal const string CheckControl = "S3 cargo control batch delivered without demolition (expected yield)";
        internal const string CheckIssued = "S3 cargo issued to the fixture worker";
        internal const string CheckRemoved = "S3 cargo workshop removed by the stock demolish (terminal receipt)";
        internal const string CheckCheckpointSave = "S3 cargo checkpoint save written between removal and first credit";
        internal const string CheckReload = "S3 cargo reload: fresh world, same worker, no new home";
        internal const string CheckCredited = "S3 cargo credited to the Armory: the control yield, first credit keeps the remainder";
        internal const string CheckFinalSave = "S3 cargo final save written with the worker alive";

        internal static readonly string[] Checks =
        {
            CheckRegistered, CheckSelected, CheckControl, CheckIssued, CheckRemoved, CheckCheckpointSave, CheckReload, CheckCredited, CheckFinalSave,
        };

        // 0.1.49 (framework-stack, lead): -S3CargoDemolishFaded demolishes while the carrier is still faded inside the
        // workshop (AI 109, phase Cargo) and watches its slot for FadedWatchTicks. #170 rules a carrier at its building
        // out of scope only if the worker does not return to IsAlive; a return means #170 retired custody too early.
        internal const string CheckFadedIssued = "S3 cargo faded carrier: phase Cargo while faded inside the workshop";
        internal const string CheckFadedOutcome = "S3 cargo faded carrier: no return to IsAlive within the watch after the removal";
        internal const int FadedWatchTicks = 120;

        internal static readonly string[] FadedChecks =
        {
            CheckRegistered, CheckSelected, CheckControl, CheckFadedIssued, CheckRemoved, CheckFadedOutcome,
        };

        // 0.1.58: -S3CargoNoReload keeps the world running after the removal receipt (no checkpoint save, no reload) until
        // the credit, then the final save: in-world custody versus post-load custody (rig run-20261204-092526 lost the
        // carrier 13 ticks after the reload, at the worker state timer 50, link cleared, no hook).
        internal static readonly string[] NoReloadChecks =
        {
            CheckRegistered, CheckSelected, CheckControl, CheckIssued, CheckRemoved, CheckCredited, CheckFinalSave,
        };

        // 0.1.61 (framework-stack, lead): -S3CargoVanilla (with -S3CargoNoReload) is the vanilla twin: the stock
        // STORED_METAL_ARMOUR recipe (no #170 selection), demolished with its worker delivering outside, no save. Rig
        // run-20261204-093635 lost the #170 carrier in-world (no reload) about 40 ticks after the removal, link cleared,
        // no hook; if the stock carrier vanishes the same way, every homeless carrier is removed natively.
        internal static readonly string[] VanillaChecks =
        {
            CheckRegistered, CheckControl, CheckIssued, CheckRemoved, CheckCredited, CheckFinalSave,
        };

        internal static string[] ChecksFor(bool faded, bool noReload = false, bool vanilla = false) =>
            faded ? FadedChecks : vanilla ? VanillaChecks : noReload ? NoReloadChecks : Checks;

        /// <summary>The faded variant demolishes at phase Cargo while the carrier is still faded in (AI 109).</summary>
        internal static bool CarrierFadedInside(int aiState) => aiState == FadeAiState;

        internal const string ArmourerChimp = "CHIMP_TYPE_ARMOURER";

        /// <summary>0.1.62 (framework-stack): the native un-employment of a homeless carrier (vanilla twin
        /// run-20261204-094633): the same global id IsAlive again as another chimp after a non-IsAlive tick. Named as
        /// such, not as "new home" or "not alive".</summary>
        internal static bool IsUnemployment(uint expectedGlobal, uint global, bool alive, string chimp)
            => global == expectedGlobal && alive && !string.IsNullOrEmpty(chimp) && chimp != ArmourerChimp;

        internal static string DescribeUnemployment(string chimp, long link, int ai)
            => $"un-employed (converted to {chimp}, home {link}, AI {ai}): the native job loss of a carrier whose workshop is gone";

        /// <summary>0.1.53 (framework-stack): a return still looks like a carrier when the worker is IsAlive again with
        /// its global id, still an Armourer, in the stored-output search (7) or the delivery walk (8): those native
        /// states run only with stored cargo.</summary>
        internal static bool ReturnLooksLikeCarrier(string chimp, int aiState)
            => chimp == ArmourerChimp && (aiState == StoredOutputSearchAiState || aiState == DeliveryAiState);

        /// <summary>The faded-carrier verdict. FAIL when the worker came back as a carrier (#170 retired custody too
        /// early) or the Armory was credited although no carrier came back (a credit without a live carrier). Otherwise
        /// PASS; a return without carrier state (another chimp or AI state) is reported as a note in the detail.</summary>
        internal static string FadedVerdict(bool returned, string chimp, int aiState, bool armoryCredited, out bool pass, out string note)
        {
            pass = false; note = null;
            bool carrier = returned && ReturnLooksLikeCarrier(chimp, aiState);
            if (carrier) return $"the faded carrier returned to IsAlive as a carrier ({chimp}, AI {aiState}): #170 retired the custody row too early";
            if (armoryCredited) return "the Armory was credited during the watch although no live carrier returned: a credit without a live carrier";
            if (returned) note = $"returned without carrier state ({chimp}, AI {aiState}); #170 retiring that row is correct";
            pass = true;
            return null;
        }

        internal const int PhaseCargo = 2;

        // 0.1.48: rig run-20261204-084155 demolished while the carrier was still at the workshop (entrance tile, AI 109/7,
        // phase Cargo): the stock demolish took the worker with the building (AliveState outside the SE enum, death
        // ticker 11, home link 0, no SE delete or kill hook). In the control batch the same worker left the entrance
        // 11 ticks after phase Cargo (AI 8, walking to the Armory). The retained cargo is the carrier OUTSIDE the
        // workshop, so the harness demolishes only once the carrier is this many tiles from the workshop footprint.
        internal const int CarrierClearTiles = 3;

        /// <summary>Chebyshev tile distance from (x, y) to a footprint [fx, fx + width) x [fy, fy + height); 0 inside.</summary>
        internal static int DistanceToFootprint(int x, int y, int fx, int fy, int width, int height)
        {
            int dx = x < fx ? fx - x : x >= fx + width ? x - (fx + width - 1) : 0;
            int dy = y < fy ? fy - y : y >= fy + height ? y - (fy + height - 1) : 0;
            return Math.Max(dx, dy);
        }

        internal static bool CarrierClearOfWorkshop(int x, int y, int fx, int fy, int width, int height)
            => DistanceToFootprint(x, y, fx, fy, width, height) >= CarrierClearTiles;

        // framework-stack (#170 WeaponProductionNativeRuntime.Ingredients.cs:11): AI state 0x6D (109) is the native fade
        // state, the worker inside its building; 7 is the Armourer's stored-output search and 8 its delivery walk.
        internal const int FadeAiState = 109, StoredOutputSearchAiState = 7, DeliveryAiState = 8;

        /// <summary>The carrier may be demolished behind: not faded into the building, resumed to the stored-output search
        /// or the delivery walk, and CarrierClearTiles from the footprint.</summary>
        internal static bool CarrierOutside(int aiState, int tilesFromWorkshop)
            => aiState != FadeAiState && (aiState == StoredOutputSearchAiState || aiState == DeliveryAiState) && tilesFromWorkshop >= CarrierClearTiles;

        /// <summary>Old link kept or cleared is the retained-delivery contract; any other nonzero link is a new home.</summary>
        internal static S3CargoHome ClassifyHome(int linkId, uint linkGlobal, int oldHomeId, uint oldHomeGlobal)
        {
            if (linkId == 0 && linkGlobal == 0) return S3CargoHome.Cleared;
            if (linkId == oldHomeId && linkGlobal == oldHomeGlobal) return S3CargoHome.RetainedOldLink;
            return S3CargoHome.NewHome;
        }

        internal static string Describe(S3CargoHome home, int linkId, uint linkGlobal)
            => home == S3CargoHome.RetainedOldLink ? $"home link retained the old exact value {linkId}/{linkGlobal}"
            : home == S3CargoHome.Cleared ? "home link cleared (0/0)"
            : $"NEW HOME {linkId}/{linkGlobal}";

        /// <summary>The receipt that proves this workshop's terminal removal: same slot, global, type and owner, the
        /// original returned, and its outer batch completed normally in the current world without an original failure.</summary>
        internal static bool IsTerminalRemoval(S3CargoRemoval r, int slot, uint global, int nativeType, int owner)
            => r.ObjectId == slot && r.GlobalId == global && r.NativeType == nativeType && r.Owner == owner &&
               r.OriginalReturned && r.BatchReturnedNormally && !r.BatchContainsFailure && r.BatchCurrentWorld;

        internal static string Describe(S3CargoRemoval r)
            => $"object {r.ObjectId}/{r.GlobalId} type {r.NativeType} owner {r.Owner} batch {r.BatchId} originalReturned={r.OriginalReturned} batchNormal={r.BatchReturnedNormally} batchFailure={r.BatchContainsFailure} currentWorld={r.BatchCurrentWorld}";
    }

    internal enum S3CreditState { Waiting, Pass, Fail, NotSeparable }

    /// <summary>Armory quantity of the registered good, sampled every frame under the engine monitor with the
    /// simulation tick count. A commit is a change between two consecutive samples.</summary>
    internal sealed class S3CargoCredits
    {
        internal struct Commit
        {
            internal int TickBefore, TickAfter, Delta, Quantity;
        }

        private readonly int _baseline, _yield;
        private int _lastQuantity, _lastTick;
        private readonly List<Commit> _commits = new List<Commit>();

        /// <summary>Records commits with no expected total (the control batch); only Commits and Credited are meaningful.</summary>
        internal static S3CargoCredits Recorder(int baseline, int tick) => new S3CargoCredits(baseline, int.MaxValue, tick);

        internal S3CargoCredits(int baseline, int yield, int tick)
        {
            if (yield <= 0) throw new ArgumentOutOfRangeException(nameof(yield));
            _baseline = baseline; _yield = yield; _lastQuantity = baseline; _lastTick = tick;
        }

        internal IReadOnlyList<Commit> Commits => _commits;
        internal int Credited => _lastQuantity - _baseline;

        internal void Observe(int tick, int quantity)
        {
            if (quantity != _lastQuantity)
                _commits.Add(new Commit { TickBefore = _lastTick, TickAfter = tick, Delta = quantity - _lastQuantity, Quantity = quantity });
            _lastQuantity = quantity; _lastTick = tick;
        }

        internal S3CreditState Verdict(out string detail)
        {
            string list = _commits.Count == 0 ? "none" : string.Join(", ", _commits.Select(c => $"{(c.Delta > 0 ? "+" : "")}{c.Delta} at tick {c.TickAfter} (sampled {c.TickAfter - c.TickBefore} tick(s) after the previous read) -> {c.Quantity}"));
            detail = $"baseline {_baseline}, yield {_yield}, credited {Credited}; commits: {list}";
            if (_commits.Any(c => c.Delta < 0)) return S3CreditState.Fail;
            if (Credited > _yield) return S3CreditState.Fail;
            if (Credited < _yield) return S3CreditState.Waiting;
            var first = _commits[0];
            if (first.Delta < _yield) return S3CreditState.Pass;
            // The whole yield arrived in one observed change: separate commits only show if the samples were one tick apart.
            return first.TickAfter - first.TickBefore > 1 ? S3CreditState.NotSeparable : S3CreditState.Fail;
        }
    }
}
