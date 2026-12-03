#nullable disable
// Identical source and assertions for baseline and candidate. No expected-mode switch.
// This host tests actual compiled production methods against declared managed boundaries.
using BepInEx.Logging;
using ByzantineSdk;
using CrusaderDE;
using RangerPrototype;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using StrongholdStaticPreview;
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text.Json;
using UnityEngine;

internal static class Program
{
    private const int Iterations = 10000;
    private static readonly Dictionary<string, object> observations = new();

    private static int Main()
    {
        var cases = new (string Name, Action Body)[] {
            ("Begin.SdkUnavailableDoesNotReuseSuccess", () => FailedRetry(false, false)),
            ("BeginRuin.SdkUnavailableDoesNotReuseSuccess", () => FailedRetry(true, false)),
            ("Begin.NoCallbackDoesNotReuseSuccess", () => FailedRetry(false, true)),
            ("BeginRuin.NoCallbackDoesNotReuseSuccess", () => FailedRetry(true, true)),
            ("Mapper.FreshSuccess", FreshSuccess),
            ("Mapper.WrongMapperRejected", () => BadStart(12345, 0, 5)),
            ("Mapper.NegativeResultRejected", () => BadStart(null, -1, 5)),
            ("Mapper.NonPlacementActionRejected", () => BadStart(null, 0, 1)),
            ("Mapper.Preconditions", Preconditions),
            ("Mapper.FinallyCleanup", FinallyCleanup),
            ("Mapper.CancelAndMapReset", CancelAndMapReset),
            ("Mapper.CommittedAndPreviewOwnership", CommittedAndPreviewOwnership),
            ("Mapper.RuinCommittedCapture", RuinCommittedCapture),
            ("Mapper.RuinPriorOwnerIsNotCaptured", RuinPriorOwnerIsNotCaptured),
            ("Capture.IncompleteAndSpawnResolution", CaptureResolution),
            ("Capture.CompletedExpiry", CaptureCompletedExpiry),
            ("Capture.IncompleteExpiryAndAdmission", CaptureIncompleteExpiryAndAdmission),
            ("Capture.EmptyUpdateAllocatesZero", EmptyCaptureAllocation),
            ("Carrier.StoredOverwriteAndClear", CarrierStoredValues),
            ("Carrier.WarmedOverwriteAllocatesZero", CarrierAllocation)
        };
        cases = System.Linq.Enumerable.ToArray(
            System.Linq.Enumerable.Concat(cases, RuinsCodecChecks.Cases()));
#if !GARRISON_PITCH_CHECKS
        cases = System.Linq.Enumerable.ToArray(
            System.Linq.Enumerable.Concat(cases, GarrisonIdentityCodecChecks.Cases()));
#endif
#if GARRISON_PITCH_CHECKS
        cases = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Concat(
            System.Linq.Enumerable.Concat(cases, PitchContractChecks.Cases()), ReceiptIsolationChecks.Cases()));
#endif
        var failed = new List<string>();
        foreach (var test in cases)
        {
            try { test.Body(); Console.WriteLine("PASS " + test.Name); }
            catch (Exception ex)
            {
                failed.Add(test.Name);
                Console.WriteLine("FAIL " + test.Name + " :: " + ex.GetType().Name + ": " + ex.Message);
            }
        }
        Type ground = typeof(RuinSpriteSwap).GetNestedType("CarrierGround", BindingFlags.NonPublic);
        observations["CarrierGround.IsValueType"] = ground.IsValueType;
        observations["CarrierGround.IsReadOnlyAttribute"] = ground.IsDefined(typeof(IsReadOnlyAttribute), false);
        Console.WriteLine(JsonSerializer.Serialize(new {
            schema = "garrison-managed-source-boundary-host-1", rawExit = failed.Count == 0 ? 0 : 1,
            totalCases = cases.Length, failedNames = failed, observations,
            scope = "Actual production methods; managed boundary stubs; no native ABI, rendering, timing, GUI or gameplay acceptance"
        }));
        return failed.Count == 0 ? 0 : 1;
    }

    private static void Check(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }

    private static T Field<T>(object instance, string name) =>
        (T)instance.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(instance);

    private sealed class Fixture : IDisposable
    {
        internal readonly ManualLogSource Log = new();
        internal readonly NativeRangerPlacement Native = new();
        internal readonly RuinsIdentityStore Store = new();
        internal readonly RuinsPlacementCapture Capture;
        internal readonly GarrisonPlacementAction Action;
        internal bool CanEdit = true;
        internal Fixture()
        {
            MainViewModel.Instance = new MainViewModel();
            MainControls.instance = new MainControls();
            EditorDirector.instance = new EditorDirector();
            Director.instance = new Director();
            GamePlayerManagerAPI.Instance.LocalPlayer = 1;
            GameBuildingManagerAPI.Instance.Reset();
            GameMapperAPI.SetAvailable(true);
            Capture = new RuinsPlacementCapture(Log, Store, () => CanEdit);
            Action = new GarrisonPlacementAction(Log, Native, Capture);
        }
        internal bool Attempt(bool ruin) => ruin ? Action.BeginRuin(0) : Action.Begin();
        internal void Callback(int? mapperOverride = null, int result = 0, int action = 5, bool publish = true)
        {
            EditorDirector.instance.Callback = mapper => {
                MainControls.instance.CurrentAction = action;
                if (publish)
                    GameMapperAPI.OnStarted.Publish(new MapperStartedEventArgs(mapperOverride ?? (int)mapper, result));
            };
        }
        public void Dispose() { Action.Dispose(); Capture.Dispose(); GameMapperAPI.SetAvailable(false); }
    }

    private static void FailedRetry(bool ruin, bool noCallback)
    {
        using var f = new Fixture();
        f.Callback();
        Check(f.Attempt(ruin), "Initial callback/action-5 start must succeed.");
        int calls = EditorDirector.instance.Calls;
        if (noCallback) f.Callback(publish: false);
        else GameMapperAPI.SetAvailable(false);
        Check(!f.Attempt(ruin), "Retry must not reuse earlier armed state when this start has no success event.");
        Check(EditorDirector.instance.Calls == calls + (noCallback ? 1 : 0), "Actual SDK availability must govern boundary invocation.");
    }

    private static void FreshSuccess()
    {
        foreach (bool ruin in new[] { false, true })
        {
            using var f = new Fixture();
            f.Callback();
            Check(f.Attempt(ruin), "Fresh matching nonnegative event plus action 5 must succeed.");
            Check(EditorDirector.instance.Calls == 1, "Exactly one editor-boundary call expected.");
            Check(!Field<bool>(f.Action, "arming") && Field<int>(f.Action, "requestedRuin") == -1,
                "Attempt context must be cleared after success.");
        }
    }

    private static void BadStart(int? mapper, int result, int action)
    {
        foreach (bool ruin in new[] { false, true })
        {
            using var f = new Fixture();
            f.Callback(mapper, result, action);
            Check(!f.Attempt(ruin), "Wrong mapper, negative result or non-5 action must reject a fresh start.");
        }
    }

    private static void Preconditions()
    {
        using (var f = new Fixture())
        {
            f.Callback();
            EditorDirector.instance = null;
            Check(!f.Action.Begin() && !f.Action.BeginRuin(0), "Missing editor boundary must reject.");
            EditorDirector.instance = new EditorDirector();
            MainControls.instance = null;
            Check(!f.Action.Begin() && !f.Action.BeginRuin(0), "Missing controls boundary must reject.");
            MainControls.instance = new MainControls();
            f.Native.Affordable = false;
            Check(!f.Action.Begin(), "Unavailable paid affordability must reject.");
            Check(!f.Action.BeginRuin(-1) && !f.Action.BeginRuin(BuildingPreviewCatalog.Entries.Length),
                "Out-of-range catalog index must reject.");
            Check(EditorDirector.instance.Calls == 0, "Rejected preconditions must not invoke placement boundary.");
        }
        using (var f = new Fixture())
        {
            f.Action.Dispose();
            Check(!f.Action.Begin() && !f.Action.BeginRuin(0), "Disposed action must reject.");
            Check(EditorDirector.instance.Calls == 0, "Disposed action must not invoke placement boundary.");
        }
    }

    private static void FinallyCleanup()
    {
        using var f = new Fixture();
        EditorDirector.instance.Callback = _ => throw new ApplicationException("injected managed boundary fault");
        foreach (bool ruin in new[] { false, true })
        {
            bool threw = false;
            try { f.Attempt(ruin); } catch (ApplicationException) { threw = true; }
            Check(threw, "Boundary fault must be observable to this host.");
            Check(!Field<bool>(f.Action, "arming") && Field<int>(f.Action, "requestedRuin") == -1,
                "finally must clear attempt context after a fault.");
        }
    }

    private static void CancelAndMapReset()
    {
        using var f = new Fixture();
        f.Callback();
        Check(f.Action.Begin(), "Initial Garrison start expected.");
        MainControls.instance.CurrentAction = 1;
        f.Action.Update();
        Check(!Field<bool>(f.Action, "armed") && Field<int>(f.Action, "armedRuin") == -1,
            "Non-placement action must clear local armed state.");
        Check(f.Action.BeginRuin(0), "Initial ruin start expected.");
        MapLoaderR3EventHooks.OnUnloadMap.Publish(0);
        Check(!Field<bool>(f.Action, "armed") && Field<int>(f.Action, "armedRuin") == -1 && f.Native.ClearCalls == 1,
            "Map lifecycle reset must clear local state and delegated pending work.");
    }

    private static MapperPlacementEventArgs Click(int mapper, bool inGame = true, bool constructing = false,
        int mouse = 1, bool skip = false) => new MapperPlacementEventArgs(EventHookPhase.Pre,
            mapper, 10, 10, 5, 1, inGame, constructing, mouse) { SkipOriginal = skip };

    // Explicit event-boundary delivery; native original/preview/rendering is not executed or modeled.
    private static void Deliver(MapperPlacementEventArgs pre)
    {
        GameMapperAPI.OnPlacement.Publish(pre);
        GameMapperAPI.OnPlacement.Publish(new MapperPlacementEventArgs(EventHookPhase.Post, pre.Mapper,
            pre.CursorTileX, pre.CursorTileY, pre.Size, pre.PlayerId, pre.InGame, pre.ConstructingOnly, pre.MouseState) {
            SkipOriginal = pre.SkipOriginal
        });
    }

    private static void CommittedAndPreviewOwnership()
    {
        using var f = new Fixture();
        f.Callback();
        Check(f.Action.Begin(), "Garrison must start.");
        var preview = Click(1, constructing: true);
        Deliver(preview);
        var noClick = Click(1, mouse: 0);
        Deliver(noClick);
        var ordinary = Click(999);
        Deliver(ordinary);
        Check(!preview.SkipOriginal && !noClick.SkipOriginal && !ordinary.SkipOriginal && f.Native.PaidCalls == 0,
            "Preview, non-click and unrelated mapper must retain normal ownership.");
        var alreadyOwned = Click(1, skip: true);
        Deliver(alreadyOwned);
        Check(f.Native.PaidCalls == 0, "A prior owner must be respected.");
        var paid = Click(1);
        Deliver(paid);
        Check(paid.SkipOriginal && f.Native.PaidCalls == 1 && f.Native.LastRequest == (10, 10, 1),
            "Committed Garrison click must delegate once with unchanged cursor/player.");
        f.Native.Accepted = false;
        var rejected = Click(1);
        Deliver(rejected);
        Check(rejected.SkipOriginal && f.Native.PaidCalls == 2,
            "Delegated rejection must still suppress ordinary Barracks creation.");
        var editor = Click(1, inGame: false);
        Deliver(editor);
        Check(editor.SkipOriginal && f.Native.EditorCalls == 1, "Editor commit must use editor boundary once.");
        Check(Field<Stack<int>>(f.Action, "ruinClicks").Count == 0, "Pre/post token stack must balance.");
    }

    private static void RuinCommittedCapture()
    {
        using var f = new Fixture();
        f.Callback();
        Check(f.Action.BeginRuin(0), "Ruin must start.");
        int mapper = (int)BuildingPreviewCatalog.Entries[0].Mapper;
        var pre = new MapperPlacementEventArgs(EventHookPhase.Pre, mapper, 10, 10, 4, 1, false, false, 1);
        GameMapperAPI.OnPlacement.Publish(pre);
        Check(!pre.SkipOriginal && PendingCount(f.Capture) == 1, "Ruin must track commit without owning native operation.");
        PutSpawn(1, 501, 8, 8, 4);
        GameMapperAPI.OnPlacement.Publish(new MapperPlacementEventArgs(EventHookPhase.Post, mapper, 10, 10, 4, 1, false, false, 1));
        Check(f.Store.TryGet(501, out int index) && index == 0 && PendingCount(f.Capture) == 0,
            "Post event must complete actual tracked capture.");
        Check(Field<Stack<int>>(f.Action, "ruinClicks").Count == 0, "Ruin token stack must balance.");
    }

    private static void RuinPriorOwnerIsNotCaptured()
    {
        using var f = new Fixture();
        f.Callback();
        // The existing Click helper supplies footprint5; select the actual
        // five-tile entry so size rejection cannot hide the ownership regression.
        const int index = 1;
        var entry = BuildingPreviewCatalog.Entries[index];
        var alreadyOwned = Click((int)entry.Mapper, inGame: false, skip: true);
        Check(entry.Scale == alreadyOwned.Size, "This fixture must reach capture with a matching real catalog footprint.");
        Check(f.Action.BeginRuin(index), "The selected actual Ruin mapper must arm.");
        int queriesBefore = GameBuildingManagerAPI.Instance.QueryCalls;
        Deliver(alreadyOwned);

        Check(alreadyOwned.SkipOriginal, "The existing owner must retain suppression of the original operation.");
        Check(PendingCount(f.Capture) == 0, "An already-owned Ruin click must not create a capture request.");
        Check(GameBuildingManagerAPI.Instance.QueryCalls == queriesBefore,
            "An already-owned Ruin click must not query buildings for capture.");
        // This checks only capture refusal for suppression already present at Pre.
        // Pairing protocol is unchanged; later Pre cancellation, native placement
        // and GUI behavior remain unqualified.
    }

    private static int PendingCount(RuinsPlacementCapture capture) => Field<IList>(capture, "pending").Count;

    private static void PutSpawn(int id, uint global, int x, int y, int scale)
    {
        GameBuildingManagerAPI.Instance.Put(id, global, x, y, scale);
        BuildingR3EventHooks.OnBuildingSpawn.Publish(new BuildingSpawnEventArgs {
            Phase = EventHookPhase.Post, Building = SHCDESE.Interop.eStructs.STRUCT_RUINS,
            TileX = x, TileY = y, BuildingScale = scale, PlayerId = 1, ReturnValue = id
        });
    }

    private static void ExpireOnlyPending(RuinsPlacementCapture capture)
    {
        IList requests = Field<IList>(capture, "pending");
        Check(requests.Count == 1, "Finite expiry fixture requires exactly one actual request.");
        object request = requests[0];
        request.GetType().GetField("Expires", BindingFlags.Instance | BindingFlags.NonPublic)
            .SetValue(request, DateTime.UtcNow.AddSeconds(-1));
    }

    private static void CaptureResolution()
    {
        using var f = new Fixture();
        int token = f.Capture.TrackClick(0, 10, 10, 4, 1);
        Check(token > 0 && PendingCount(f.Capture) == 1, "Actual TrackClick must admit request.");
        f.Capture.Update();
        Check(PendingCount(f.Capture) == 1 && GameBuildingManagerAPI.Instance.QueryCalls == 1,
            "Incomplete request must not resolve or rescan.");
        PutSpawn(1, 601, 8, 8, 4);
        Check(!f.Store.TryGet(601, out _), "Spawn alone must wait for completion.");
        f.Capture.CompleteClick(token);
        Check(f.Store.TryGet(601, out int index) && index == 0 && PendingCount(f.Capture) == 0,
            "CompleteClick must retain spawned identity and consume request.");
    }

    private static void CaptureCompletedExpiry()
    {
        using var f = new Fixture();
        int token = f.Capture.TrackClick(0, 10, 10, 4, 1);
        f.Capture.CompleteClick(token);
        Check(PendingCount(f.Capture) == 1, "Completed unresolved request must remain before expiry.");
        ExpireOnlyPending(f.Capture);
        f.Capture.Update();
        Check(PendingCount(f.Capture) == 0, "Expired completed request must be consumed.");
        Check(f.Log.Lines.Exists(line => line.Contains("no identifiable new building", StringComparison.Ordinal)),
            "Expired unresolved request must retain its warning.");
    }

    private static void CaptureIncompleteExpiryAndAdmission()
    {
        using var f = new Fixture();
        Check(f.Capture.TrackClick(0, 10, 10, 4, 1) > 0, "Initial admission expected.");
        ExpireOnlyPending(f.Capture);
        f.Capture.Update();
        Check(PendingCount(f.Capture) == 1, "Update must preserve existing incomplete-request pruning semantics.");
        Check(f.Capture.TrackClick(0, 20, 20, 4, 1) > 0 && PendingCount(f.Capture) == 1,
            "Next admission must prune old incomplete request.");
        f.Capture.ClearPending();
        Check(f.Capture.TrackClick(0, 10, 10, 99, 1) == 0 && f.Capture.TrackClick(-1, 10, 10, 4, 1) == 0,
            "Mismatched footprint and invalid index must reject.");
        f.CanEdit = false;
        Check(f.Capture.TrackClick(0, 10, 10, 4, 1) == 0, "Non-editor admission must reject.");
        f.Capture.Dispose();
        f.Capture.Update();
        Check(PendingCount(f.Capture) == 0, "Dispose and empty Update must preserve cleared state.");
    }

    private static void EmptyCaptureAllocation()
    {
        using var f = new Fixture();
        for (int i = 0; i < 1000; i++) f.Capture.Update();
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < Iterations; i++) f.Capture.Update();
        long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
        observations["Capture.EmptyUpdate.Calls"] = Iterations;
        observations["Capture.EmptyUpdate.AllocatedBytes"] = bytes;
        Check(bytes == 0, "Empty actual capture Update allocated " + bytes + " bytes.");
    }

    private static IDictionary CarrierMap() => (IDictionary)typeof(RuinSpriteSwap)
        .GetField("carrierGround", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null);

    private static void CarrierStoredValues()
    {
        RuinSpriteSwap.ClearCarrierTiles();
        var first = new Sprite();
        var second = new Sprite();
        RuinSpriteSwap.HideCarrierTile(2, 3, first);
        IDictionary map = CarrierMap();
        Check(map.Count == 1 && map.Contains(1603), "Actual key must remain gameX * 800 + gameY.");
        object value = map[1603];
        Check(ReferenceEquals(Field<Sprite>(value, "Sprite"), first) && !Field<bool>(value, "FollowsFlattenMode"),
            "Stored sprite and default flatten flag must match.");
        RuinSpriteSwap.HideCarrierTile(2, 3, second, true);
        value = map[1603];
        Check(map.Count == 1 && ReferenceEquals(Field<Sprite>(value, "Sprite"), second) && Field<bool>(value, "FollowsFlattenMode"),
            "Overwrite must replace sprite/flag without adding a key.");
        RuinSpriteSwap.ClearCarrierTiles();
        Check(map.Count == 0, "Actual clear must remove keys.");
    }

    private static void CarrierAllocation()
    {
        RuinSpriteSwap.ClearCarrierTiles();
        var sprite = new Sprite();
        for (int i = 0; i < 16; i++) RuinSpriteSwap.HideCarrierTile(i, 1, sprite, (i & 1) == 0);
        for (int i = 0; i < 1000; i++) RuinSpriteSwap.HideCarrierTile(i & 15, 1, sprite, (i & 1) == 0);
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < Iterations; i++) RuinSpriteSwap.HideCarrierTile(i & 15, 1, sprite, (i & 1) == 0);
        long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
        observations["Carrier.WarmedOverwrite.Calls"] = Iterations;
        observations["Carrier.WarmedOverwrite.Keys"] = 16;
        observations["Carrier.WarmedOverwrite.AllocatedBytes"] = bytes;
        Check(bytes == 0, "Actual warmed carrier overwrite allocated " + bytes + " bytes.");
        Check(CarrierMap().Count == 16, "Bounded overwrite must retain sixteen keys.");
        RuinSpriteSwap.ClearCarrierTiles();
    }
}
