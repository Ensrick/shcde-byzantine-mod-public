// S3 is a native employment/setup probe, not a Medium production or delivery test.
// It runs only after S3EconomicFixture admits the ordinary disposable world.
// No unit, population, worker link,
// production choice, timer or native stock field is written directly.
using System;
using System.Collections.Generic;
using System.Reflection;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS3 : IDisposable
    {
        internal const string CheckSetup = "S3 native economic fixture initialized";
        internal const string CheckEmployment = "S3 native Armorer employment observed";
        private const int Owner = 1, MaxCreated = 24, MaxTicks = 4800, MaxSnapshots = 26;
        private const float ReadySeconds = 15f, EmploymentSeconds = 120f;
        private const float SearchSeconds = 10f;
        internal const float RequiredSeconds = ReadySeconds + EmploymentSeconds + SearchSeconds + 10f;
        private enum Phase { Search, Place, Ready, Supply, Employ, Done }
        private sealed class Created
        {
            internal int Slot;
            internal uint Global;
            internal eStructs Type;
            internal S3Footprint Footprint;
        }
        private static readonly (eMappers Mapper, eStructs Type)[] Buildings =
        {
            (eMappers.MAPPER_KEEP1, eStructs.STRUCT_KEEP_ONE), (eMappers.MAPPER_HOVEL, eStructs.STRUCT_HOVEL),
            (eMappers.MAPPER_GRANARY, eStructs.STRUCT_GRANARY),
            (eMappers.MAPPER_ARMOURY, eStructs.STRUCT_ARMOURY), (eMappers.MAPPER_ARMOURER, eStructs.STRUCT_ARMOURERS_WORKSHOP),
        };
        private readonly SelfTestRun run;
        private readonly List<Created> created = new List<Created>(MaxCreated);
        private readonly List<int> captured = new List<int>(MaxCreated);
        private IDisposable spawn, build, validation;
        private const int DiagnosticLimit = S3EconomicContract.DiagnosticRecordLimit;
        private sealed class DiagnosticValue
        {
            internal string Point, Fault;
            internal int Thread, Sequence;
            internal ulong PublishedReceiver, CachedViewReceiver;
            internal bool? Blocked, OverrideEnabled, OverrideValue, CustomRules, ForceBlock, SkipOriginal;
            internal S3PrefabDiagnosticArgs Args;
            internal bool HasArgs;
            internal S3TargetCellObservation Inputs;
            internal string InputFault;
        }
        private readonly DiagnosticValue[] diagnostics = new DiagnosticValue[DiagnosticLimit];
        private int diagnosticCount, diagnosticFaults, diagnosticEmissionFaults;
        private bool diagnosticOverflow;
        private BuildStructureEventArgs diagnosticBuildPre;
        private BuildingPlacementValidationEventArgs diagnosticValidationPre;
        private bool? diagnosticMirrorEnabled;
        private bool? diagnosticManagerValueCreated;
        private bool diagnosticMirrorObservationAttempted;
        private string diagnosticMirrorFault;
        private bool diagnosticPublicCallAttempted;
        private readonly S3TargetCellObserver diagnosticInputObserver = new S3TargetCellObserver();
        private S3Footprint[] plan;
        private int[] scales;
        private Created existingKeep;
        private bool placeKeep = true;
        // Installed577 IsTileInsideMapBounds IL0027 fixes center400 for
        // every map size; world200 narrows radius to100, not center to200.
        private int searchAttempt, seedX = 376, seedY = 386;
        private string lastSearchProblem;
        private int fixtureHeight;
        private const int MaxPlacementEvents = 128;
        private int events, highPre, highPost, highFiltered, corePre, corePost, nullEvents, wrongPhase, wrongOwner, badReturn;
        private Phase phase;
        private int cursor, startTicks, snapshots, firstWorkerTick;
        private uint firstWorkerGlobal;
        private bool placing, overflow, setupPassed;
        private float started = -1f, nextPoll, nextSnapshot;
        internal string Progress => $"S3 {phase}, search {searchAttempt}/{S3FixturePlan.MaximumCandidates}, prefab index {cursor}/{Buildings.Length}, reusedKeep={existingKeep != null}";
        // 0.1.35: the single diagnostic Keep call is the default; BYZ_SELFTEST_S3_FULL_RUN lifts it for this run.
        private readonly bool singleCall;
        private readonly bool tokenObservationsQualified;
        private int employedWorkerSlot;
        internal bool EmploymentPassed { get; private set; }

        internal ScenarioS3(SelfTestRun owner, bool tokenObservationsQualified)
        {
            run = owner;
            singleCall = S3EconomicContract.PrefabDiagnosticSingleCall && !owner.Decision.S3Full;
            this.tokenObservationsQualified = tokenObservationsQualified;
        }

        /// <summary>The fixture identities the cargo stages continue with; valid after EmploymentPassed.</summary>
        internal S3CargoTarget CargoTarget()
        {
            Created workshop = created.Find(c => c.Type == eStructs.STRUCT_ARMOURERS_WORKSHOP);
            Created armory = created.Find(c => c.Type == eStructs.STRUCT_ARMOURY);
            if (!EmploymentPassed || workshop == null || armory == null || employedWorkerSlot <= 0 || firstWorkerGlobal == 0)
                throw new InvalidOperationException("No employed fixture worker to continue with.");
            return new S3CargoTarget
            {
                WorkshopSlot = workshop.Slot, WorkshopGlobal = workshop.Global, WorkshopFootprint = workshop.Footprint,
                ArmorySlot = armory.Slot, ArmoryGlobal = armory.Global,
                WorkerSlot = employedWorkerSlot, WorkerGlobal = firstWorkerGlobal,
            };
        }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            try
            {
                if (started < 0f)
                {
                    if (run.EngineLock == null) throw new InvalidOperationException("Actual EngineInterface.threadLock is unavailable; no fixture mutation permitted.");
                    if (run.SecondsLeft < RequiredSeconds)
                        throw new InvalidOperationException("Insufficient run time for the bounded native employment probe.");
                    started = now;
                    lock (run.EngineLock) PrepareBaseline();
                    spawn = BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(OnSpawn);
                    build = BuildingR3EventHooks.OnBuildStructure.Observable.Subscribe(OnBuild);
                    validation = BuildingR3EventHooks.OnPlacementValidation.Observable.Subscribe(OnValidation);
                }
                if (phase != Phase.Search && now < nextPoll) return false;
                nextPoll = now + (phase == Phase.Search ? 0f : 0.5f);
                lock (run.EngineLock)
                {
                    switch (phase)
                    {
                        case Phase.Search:
                            if (now - started >= SearchSeconds)
                                throw new InvalidOperationException("No complete native fixture reservation found within 64 candidates / 10 s: " + lastSearchProblem);
                            if (TryPlan()) phase = Phase.Place;
                            else if (searchAttempt >= S3FixturePlan.MaximumCandidates)
                                throw new InvalidOperationException("No complete native fixture reservation found within 64 candidates / 10 s: " + lastSearchProblem);
                            break;
                        case Phase.Place:
                            ValidateExistingKeep();
                            Place();
                            if (singleCall)
                            {
                                run.Ev.Skip(CheckSetup, "Diagnostic-only identical Keep call completed; no full fixture conclusion.");
                                run.Ev.Skip(CheckEmployment, "Diagnostic-only attempt stops before further prefabs, Supply or Employ.");
                                phase = Phase.Done;
                                break;
                            }
                            if (++cursor == Buildings.Length)
                            {
                                if (created.Count != S3FixturePlan.ExpectedCreatedFor(placeKeep)) throw new InvalidOperationException("Unexpected complete fixture capture count: " + created.Count);
                                Dispose(); phase = Phase.Ready; started = now;
                            }
                            break;
                        case Phase.Ready:
                            if (!FixtureReady(out string waiting))
                            {
                                if (now - started >= ReadySeconds) throw new InvalidOperationException("Native fixture did not initialize: " + waiting);
                                break;
                            }
                            phase = Phase.Supply;
                            break;
                        case Phase.Supply:
                            Supply();
                            setupPassed = true;
                            run.Ev.Pass(CheckSetup, $"{(placeKeep ? 5 : 4)} native CreatePrefab calls, {created.Count}/{S3FixturePlan.ExpectedCreatedFor(placeKeep)} identity-pinned captured parts; {(placeKeep ? "new nine-part Keep" : "existing Keep main identity retained")}; native Keep/housing, bread and iron verified. Setup only; existing Keep auxiliary topology is not a new capture claim.");
                            started = now; startTicks = SelfTestDriver.Ticks; nextSnapshot = now;
                            phase = Phase.Employ;
                            break;
                        case Phase.Employ:
                            bool linked = Observe(now, out string detail);
                            if (linked)
                            {
                                run.Ev.Pass(CheckEmployment, detail + "; same live reciprocal worker identity observed on two distinct simulation ticks. Production/delivery remains untested.");
                                EmploymentPassed = true;
                                phase = Phase.Done;
                            }
                            else if (now - started >= EmploymentSeconds || SelfTestDriver.Ticks - startTicks >= MaxTicks)
                            {
                                run.Ev.Fail(CheckEmployment, "Native employment not demonstrated within 120 s / 4800 OnTick events: " + detail);
                                phase = Phase.Done;
                            }
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                Refuse(ex.GetType().Name + ": " + ex.Message);
            }
            if (phase == Phase.Done) Dispose();
            return phase == Phase.Done;
        }

        internal void Refuse(string detail)
        {
            if (phase == Phase.Done) return;
            run.Ev.Fail(setupPassed ? CheckEmployment : CheckSetup, detail);
            if (!setupPassed) run.Ev.Skip(CheckEmployment, "Native setup failed; no employment conclusion.");
            phase = Phase.Done;
            Dispose();
        }

        private bool CountEvent()
        {
            if (!placing) return false;
            if (events >= MaxPlacementEvents) { overflow = true; return false; }
            events++; return true;
        }

        private void OnBuild(BuildStructureEventArgs args)
        {
            if (!CountEvent()) return;
            if (args == null) { nullEvents++; return; }
            if (args.Phase == EventHookPhase.Pre) highPre++;
            else if (args.Phase == EventHookPhase.Post) highPost++;
            else wrongPhase++;
            var item = Buildings[cursor]; var area = plan[cursor];
            if (args.PlayerId != Owner || args.Mappers != item.Mapper || args.TileX != area.X || args.TileY != area.Y ||
                args.BuildingScaleUnknown != area.Scale || !args.IsFree) highFiltered++;
            try
            {
                if (args.Phase == EventHookPhase.Pre)
                {
                    if (diagnosticBuildPre != null) diagnosticFaults++;
                    else diagnosticBuildPre = args;
                    ObserveExistingMirrorAtHighPre();
                    CaptureDiagnostic("build-pre-subscriber", BuildArgs(args), skip: args.SkipOriginalFunction);
                }
                else if (args.Phase == EventHookPhase.Post)
                    CaptureDiagnostic("build-post-retained-pre", diagnosticBuildPre == null ? (S3PrefabDiagnosticArgs?)null : BuildArgs(diagnosticBuildPre), skip: diagnosticBuildPre?.SkipOriginalFunction);
            }
            catch (Exception) { diagnosticFaults++; }
        }

        private static S3PrefabDiagnosticArgs BuildArgs(BuildStructureEventArgs args)
            => new S3PrefabDiagnosticArgs(args.PlayerId, args.TileX, args.TileY, (int)args.Mappers,
                args.BuildingScaleUnknown, args.Unknown1, args.IsFree);

        private void OnValidation(BuildingPlacementValidationEventArgs args)
        {
            if (!placing) return;
            if (args == null) { diagnosticFaults++; return; }
            try
            {
                if (args.Phase == EventHookPhase.Pre)
                {
                    if (diagnosticValidationPre != null) diagnosticFaults++;
                    else diagnosticValidationPre = args;
                }
                else if (args.Phase != EventHookPhase.Post) { diagnosticFaults++; return; }
                var retained = diagnosticValidationPre;
                S3PrefabDiagnosticArgs? effective = retained == null ? (S3PrefabDiagnosticArgs?)null :
                    new S3PrefabDiagnosticArgs(retained.PlayerId, retained.TileX, retained.TileY, (int)retained.Mappers,
                        retained.Unknown1, retained.Unknown2, false);
                CaptureDiagnostic(args.Phase == EventHookPhase.Pre ? "validation-pre-subscriber" : "validation-post-retained-pre",
                    effective, retained?.CustomValidationRules, retained?.ForceBlockPlacementState, retained?.SkipOriginalFunction);
            }
            catch (Exception) { diagnosticFaults++; }
        }

        private void CaptureDiagnostic(string point, S3PrefabDiagnosticArgs? args, bool? custom = null, bool? force = null, bool? skip = null)
        {
            if (diagnosticCount >= DiagnosticLimit) { diagnosticOverflow = true; return; }
            var value = new DiagnosticValue { Point = point, Thread = Environment.CurrentManagedThreadId,
                Sequence = diagnosticCount + 1, HasArgs = args.HasValue, Args = args.GetValueOrDefault(),
                CustomRules = custom, ForceBlock = force, SkipOriginal = skip };
            try
            {
                value.PublishedReceiver = SHCDESE.GameGlobals.GameGlobalsManager.Instance.GameTileManagerVA;
                var tileApi = GameTileManagerAPI.Instance;
                value.CachedViewReceiver = unchecked((ulong)tileApi.GetTileManager().ToInt64());
                if (value.PublishedReceiver == 0 || value.CachedViewReceiver != value.PublishedReceiver)
                    throw new InvalidOperationException("Published receiver and qualified cached typed view differ or are zero; no added native-memory getter read.");
                var tile = tileApi.TileManager;
                value.Blocked = tile.IsPlacementBlocked;
                value.OverrideEnabled = tile.UsePlacementBlockedOverride;
                value.OverrideValue = tile.PlacementBlockedOverrideValue;
                // The optional block cannot replace old scalar evidence or
                // escape into a producer callback / the single public call.
                try
                {
                    value.Inputs = diagnosticInputObserver.Capture(diagnosticCount,
                        point == "before-identical-call", value.Thread,
                        S3EconomicContract.TargetCellX, S3EconomicContract.TargetCellY,
                        value.PublishedReceiver, value.CachedViewReceiver,
                        () => S3EconomicContract.TargetCellInputBindingsQualified &&
                            typeof(GameTileManagerAPI).Module.ModuleVersionId.ToString("N") == S3EconomicContract.DiagnosticSeMvid,
                        () => unchecked((ulong)tileApi.MapRowLookupTable),
                        input => { input.FootprintCount = tile.BuildingFootprintCellCount; input.FootprintX = tile.BuildingFootprintCellOffsetX; input.FootprintY = tile.BuildingFootprintCellOffsetY; },
                        tileApi.GetTileId, id => unchecked((uint)tileApi.GetTilePropertyFlag(id)), tileApi.GetTileHeight,
                        () => SHCDESE.GameGlobals.GameGlobalsManager.Instance.GameTileManagerVA == value.PublishedReceiver &&
                            unchecked((ulong)tileApi.GetTileManager().ToInt64()) == value.CachedViewReceiver && ReferenceEquals(tileApi.TileManager, tile));
                    if (value.Inputs.Fault != null) diagnosticFaults++;
                }
                catch (Exception ex) { diagnosticFaults++; value.InputFault = ex.GetType().Name; }
            }
            catch (Exception ex) { diagnosticFaults++; value.Fault = ex.GetType().Name; }
            diagnostics[diagnosticCount++] = value;
        }

        private void WriteDiagnostic()
        {
            ulong before = 0, atPre = 0, after = 0;
            for (int i = 0; i < diagnosticCount; i++)
            {
                var d = diagnostics[i]; var a = d.Args; var input = d.Inputs;
                if (d.Point == "before-identical-call") before = d.PublishedReceiver;
                if (d.Point == "build-pre-subscriber") atPre = d.PublishedReceiver;
                if (d.Point == "after-identical-call-retained-build-pre") after = d.PublishedReceiver;
                run.Ev.Json("type", "s3-prefab-diagnostic", "sequence", d.Sequence, "point", d.Point,
                    "thread", d.Thread, "publishedTileManagerVA", d.PublishedReceiver,
                    "cachedTypedViewVA", d.CachedViewReceiver,
                    "publishedEqualsCachedNonzero", d.PublishedReceiver != 0 && d.PublishedReceiver == d.CachedViewReceiver,
                    "receiverScope", "public mutable field joined through qualified CreatePrefab IL; native argument not independently captured",
                    "blockedGetter", d.Blocked, "blockedGetterScope", "native Int32==1; false is not proof of raw zero",
                    "overrideEnabled", d.OverrideEnabled, "overrideValue", d.OverrideValue,
                    "customRules", d.CustomRules, "forceBlock", d.ForceBlock, "hasArgs", d.HasArgs,
                    "retainedPreSkipOriginalFunction", d.SkipOriginal,
                    "producerControlScope", "retained Pre control value only; exact producer IL determines whether honored; Original invocation not independently observed",
                    "player", a.Player, "x", a.X, "y", a.Y, "mapper", a.Mapper,
                    "scaleOrValidatorA6", a.Scale, "unknown1OrValidatorA7", a.Unknown1,
                    "isFree", d.Point.StartsWith("validation-", StringComparison.Ordinal) ? (object)null : a.IsFree,
                    "fault", d.Fault,
                    "targetX", S3EconomicContract.TargetCellX, "targetY", S3EconomicContract.TargetCellY,
                    "managedArgsTargetMatchesFixed", S3EconomicContract.FixedTargetMatches(d.HasArgs ? (S3PrefabDiagnosticArgs?)a : null),
                    "targetInputStatus", d.InputFault != null ? "fault" : input?.Status ?? "prior-receiver-unavailable", "targetInputFault", d.InputFault ?? input?.Fault,
                    "targetInputFaultStage", input?.FaultStage, "rowLutAddressBefore", input?.RowBefore, "rowLutAddressAfter", input?.RowAfter,
                    "rowLutElementIndex", input?.RowIndex, "targetTileId", input?.TileId, "derivedRowStart", input?.DerivedRowStart,
                    "targetLogicFlags", input?.Flags, "targetBorderBits", input != null && input.Flags.HasValue ? (object)(input.Flags.Value & S3EconomicContract.TargetBorderMask) : null,
                    "targetHeight", input?.Height, "fixtureHeight", fixtureHeight,
                    "footprintCount", input?.FootprintCount, "footprintOffsetX", input?.FootprintX, "footprintOffsetY", input?.FootprintY);
            }
            run.Ev.Json("type", "s3-prefab-diagnostic-boundary", "records", diagnosticCount,
                "limit", DiagnosticLimit, "overflow", diagnosticOverflow, "faults", diagnosticFaults,
                "publishedReceiverStable", S3EconomicContract.SamePublishedReceiver(before, atPre, after),
                "retainedBuildPreMatchesRequest", diagnosticBuildPre != null && BuildArgs(diagnosticBuildPre).Same(
                    new S3PrefabDiagnosticArgs(Owner, plan[cursor].X, plan[cursor].Y, (int)Buildings[cursor].Mapper, plan[cursor].Scale, 0, true)),
                "nativeGuardBranchObserved", false,
                "targetInputScope", "one fixed requested cell; sequential qualified public getter reads, not a full footprint, native domain byte, helper result, actual native receiver or branch trace",
                "limitReason", "typed validation Post subscriber precedes possible later subscribers; blocked getter/field snapshots alone are not a native branch trace");
            run.Ev.Json("type", "s3-prefab-mirror-observation", "point", "existing-high-pre-after-producer-mirror-branch",
                "setting", "SHCDESE.DebugMenu.DebugMenuManager._mirrorTool.BuildingMirrorEnabled",
                "enabledAtHighPre", diagnosticMirrorEnabled, "readFault", diagnosticMirrorFault,
                "managerIsValueCreatedBeforeValueRead", diagnosticManagerValueCreated,
                "publicCreatePrefabCallAttempted", diagnosticPublicCallAttempted,
                "observationComplete", S3EconomicContract.DiagnosticMirrorObservationComplete(diagnosticMirrorObservationAttempted, diagnosticManagerValueCreated == true, diagnosticMirrorFault == null, diagnosticMirrorEnabled),
                "scope", "producer Instance getter and mirror branch precede high Pre. Read existing value only; true/unknown do not reject or retry. Earlier mirrored Original activity remains unknown; no single-native-call or continuous writer exclusion claim");
        }

        private void ObserveExistingMirrorAtHighPre()
        {
            if (diagnosticMirrorObservationAttempted) { diagnosticFaults++; return; }
            diagnosticMirrorObservationAttempted = true;
            diagnosticMirrorEnabled = null; diagnosticManagerValueCreated = null; diagnosticMirrorFault = null;
            if (!tokenObservationsQualified)
            {
                diagnosticMirrorFault = "not qualified on this Script Extender: the mirror field tokens are pinned to exact5cb";
                return;
            }
            try
            {
                Type managerType = typeof(SHCDESE.DebugMenu.DebugMenuManager);
                Type mirrorType = typeof(SHCDESE.ImMenu.MapEditor.MirrorTool);
                if (managerType.Module.ModuleVersionId.ToString("N") != S3EconomicContract.DiagnosticSeMvid ||
                    mirrorType.Module != managerType.Module)
                    throw new InvalidOperationException("Mirror producer assembly identity differs from exact5cb.");
                FieldInfo holder = managerType.GetField("_mirrorTool", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
                FieldInfo enabled = mirrorType.GetField("BuildingMirrorEnabled", BindingFlags.Instance | BindingFlags.Public | BindingFlags.DeclaredOnly);
                FieldInfo lazyField = managerType.GetField("lazy", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
                if (holder == null || holder.MetadataToken != S3EconomicContract.DiagnosticMirrorObjectFieldToken ||
                    holder.FieldType != mirrorType || holder.IsPublic || holder.IsStatic || holder.IsInitOnly ||
                    enabled == null || enabled.MetadataToken != S3EconomicContract.DiagnosticMirrorEnabledFieldToken ||
                    enabled.FieldType != typeof(bool) || enabled.IsStatic || enabled.IsInitOnly ||
                    lazyField == null || lazyField.MetadataToken != S3EconomicContract.DiagnosticManagerLazyFieldToken ||
                    lazyField.FieldType != typeof(Lazy<SHCDESE.DebugMenu.DebugMenuManager>) || lazyField.IsPublic ||
                    !lazyField.IsStatic || !lazyField.IsInitOnly)
                    throw new InvalidOperationException("Exact named mirror fields differ; mirror state remains unknown.");
                // Exact producer IL00b4 obtains Instance before high Pre Raise
                // IL0115. Its lazy field initializer and Value have therefore
                // already completed on this producer path. Do not use this read
                // before the producer; require IsValueCreated before Value.
                var lazy = lazyField.GetValue(null) as Lazy<SHCDESE.DebugMenu.DebugMenuManager>;
                diagnosticManagerValueCreated = lazy?.IsValueCreated;
                if (diagnosticManagerValueCreated != true)
                    throw new InvalidOperationException("DebugMenuManager Lazy value is not already created; mirror state remains unknown without invoking its factory.");
                var mirror = holder.GetValue(lazy.Value) as SHCDESE.ImMenu.MapEditor.MirrorTool;
                if (mirror == null) throw new InvalidOperationException("Mirror producer object is unavailable.");
                diagnosticMirrorEnabled = mirror.BuildingMirrorEnabled;
            }
            catch (Exception ex) { diagnosticMirrorFault = ex.GetType().Name + ": " + ex.Message; }
        }

        private void OnSpawn(BuildingSpawnEventArgs args)
        {
            if (!CountEvent()) return;
            if (args == null) { nullEvents++; return; }
            if (args.Phase == EventHookPhase.Pre) { corePre++; return; }
            if (args.Phase != EventHookPhase.Post) { wrongPhase++; return; }
            corePost++;
            if (args.PlayerId != Owner) { wrongOwner++; return; }
            if (args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) { badReturn++; return; }
            if (captured.Count >= MaxCreated) { overflow = true; return; }
            captured.Add((int)args.ReturnValue);
        }

        private static S3TileCheck InspectTile(int x, int y)
        {
            var tiles = GameTileManagerAPI.Instance;
            if (!tiles.IsTileInsideMapBounds(x, y)) return new S3TileCheck("outside native map diamond", -1);
            int id = tiles.GetTileId(x, y);
            if (!tiles.IsValidTileId(id)) return new S3TileCheck("invalid native tile id " + id, -1);
            if (tiles.GetTileBuildingId(id) != 0) return new S3TileCheck("occupied native tile", -1);
            if (!tiles.IsTileWalkableAndUnoccupied(id)) return new S3TileCheck("native tile not walkable", -1);
            return new S3TileCheck(null, tiles.GetTileHeight(id));
        }

        private void PrepareBaseline()
        {
            var tiles = GameTileManagerAPI.Instance;
            int expectedSize = S3EconomicContract.ExpectedWorldSize(run.Decision.S3RetainedCargo), loadedSize = tiles.GetCurrentMapSize();
            if (loadedSize != expectedSize)
                throw new InvalidOperationException($"Native loaded world size {loadedSize} differs from the pinned map header's {expectedSize}.");
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
                throw new InvalidOperationException("Ordinary native player resources are unavailable.");
            if (player->r_KeepId > int.MaxValue) throw new InvalidOperationException("Native Keep slot is outside the managed slot range.");
            int keep = (int)player->r_KeepId;
            placeKeep = keep == 0;
            if (singleCall && !placeKeep)
                throw new InvalidOperationException("Diagnostic reproduction requires absent native Keep; no substitute existing-Keep/Hovel call admitted.");
            if (!placeKeep)
            {
                // 0.1.40: in the cargo skirmish the start builds the estate Keep; any Keep type is reused (recorded), size 7 kept.
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(keep, out GameBuilding* b) || b == null ||
                    b->r_GlobalId == 0 || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    !(b->r_BuildingType == eStructs.STRUCT_KEEP_ONE || (run.Decision.S3RetainedCargo && b->r_BuildingType.ToString().StartsWith("STRUCT_KEEP", StringComparison.Ordinal))) ||
                    b->r_OccupyTileGridSize != 7)
                    throw new InvalidOperationException($"Existing native Keep is not a live owned identity with the audited 7-tile Keep main footprint (type {(b == null ? "unreadable" : b->r_BuildingType.ToString())}, size {(b == null ? 0 : (int)b->r_OccupyTileGridSize)}); no replacement is attempted.");
                existingKeep = new Created { Slot = keep, Global = b->r_GlobalId, Type = b->r_BuildingType,
                    Footprint = new S3Footprint(b->r_TilePositionXBegin, b->r_TilePositionYBegin, (int)b->r_OccupyTileGridSize) };
                for (int y = existingKeep.Footprint.Y; y < existingKeep.Footprint.Y + 7; y++)
                    for (int x = existingKeep.Footprint.X; x < existingKeep.Footprint.X + 7; x++)
                        if (!tiles.IsTileInsideMapBounds(x, y) || !tiles.IsValidTileId(tiles.GetTileId(x, y)))
                            throw new InvalidOperationException("Existing native Keep main footprint includes an invalid map tile.");
                seedX = existingKeep.Footprint.X; seedY = existingKeep.Footprint.Y;
                cursor = 1;
            }
            run.Ev.Json("type", "s3-native-baseline", "scope", "player Keep main identity and native player counts; new reservations inspect actual occupied tiles",
                "keepSlot", keep, "keepGlobal", existingKeep?.Global ?? 0, "reuseKeep", !placeKeep, "mapSize", loadedSize,
                "keepType", existingKeep?.Type.ToString(), "keepX", existingKeep?.Footprint.X, "keepY", existingKeep?.Footprint.Y,
                "peasants", player->r_TotalPeasants, "ready", player->r_ReadyPeasants,
                "civilians", player->r_TotalCivilians, "housing", player->r_CivilianHousingSpace,
                "expectedNewPrefabs", placeKeep ? 5 : 4, "expectedCapturedParts", S3FixturePlan.ExpectedCreatedFor(placeKeep));
            scales = new int[Buildings.Length];
            for (int i = 0; i < scales.Length; i++)
            {
                if ((int)Buildings[i].Type != S3FixturePlan.ExpectedType(i)) throw new InvalidOperationException("S3 native primary type contract differs at index " + i);
                scales[i] = BuildingScales.GetScale(Buildings[i].Mapper);
            }
        }

        private void ValidateExistingKeep()
        {
            if (existingKeep == null) return;
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null || player->r_KeepId != existingKeep.Slot ||
                !GameBuildingManagerAPI.Instance.TryGetBuildingById(existingKeep.Slot, out GameBuilding* b) || b == null ||
                b->r_GlobalId != existingKeep.Global || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive || b->r_BuildingType != existingKeep.Type ||
                b->r_TilePositionXBegin != existingKeep.Footprint.X || b->r_TilePositionYBegin != existingKeep.Footprint.Y || b->r_OccupyTileGridSize != existingKeep.Footprint.Scale)
                throw new InvalidOperationException("Retained native Keep main identity changed; no replacement or rebind is attempted.");
        }

        private bool TryPlan()
        {
            ValidateExistingKeep();
            var candidate = S3FixturePlan.CreateCandidate(scales, searchAttempt++, seedX, seedY);
            lastSearchProblem = S3FixturePlan.ValidateActive(candidate, placeKeep, InspectTile, out int height);
            if (singleCall && (searchAttempt != 1 || lastSearchProblem != null))
                throw new InvalidOperationException("Diagnostic candidate0 reservation changed; no alternate search/call admitted: " + lastSearchProblem);
            if (lastSearchProblem != null) return false;
            plan = candidate; fixtureHeight = height;
            run.Ev.Json("type", "s3-fixture-plan", "mapSize", GameTileManagerAPI.Instance.GetCurrentMapSize(),
                "candidate", searchAttempt - 1, "candidateBound", S3FixturePlan.MaximumCandidates,
                "seedX", seedX, "seedY", seedY, "reuseKeep", !placeKeep,
                "cellPitch", S3FixturePlan.Pitch, "clearance", S3FixturePlan.Clearance, "height", fixtureHeight,
                "newEnvelopes", placeKeep ? 5 : 4, "maxTileChecksPerCandidate", S3FixturePlan.MaximumTileChecks);
            return true;
        }

        private void Place()
        {
            if (plan == null) throw new InvalidOperationException("Native placement has no admitted complete reservation.");
            var item = Buildings[cursor]; var area = plan[cursor];
            if (singleCall && !S3EconomicContract.IdenticalDiagnosticRequest(cursor, area.X, area.Y, area.Scale, placeKeep))
                throw new InvalidOperationException("Diagnostic reproduction differs from the frozen Keep request; no call admitted.");
            string problem = S3FixturePlan.ValidateOne(area, InspectTile, fixtureHeight, out _);
            if (problem != null) throw new InvalidOperationException("Next native prefab envelope changed before " + item.Mapper + ": " + problem);
            captured.Clear(); overflow = false;
            events = highPre = highPost = highFiltered = corePre = corePost = nullEvents = wrongPhase = wrongOwner = badReturn = 0;
            placing = true; long result = 0; string callError = null;
            diagnosticCount = diagnosticFaults = diagnosticEmissionFaults = 0; diagnosticOverflow = false;
            diagnosticInputObserver.Reset(Environment.CurrentManagedThreadId);
            diagnosticBuildPre = null; diagnosticValidationPre = null;
            diagnosticPublicCallAttempted = false;
            diagnosticMirrorObservationAttempted = false; diagnosticMirrorEnabled = null;
            diagnosticManagerValueCreated = null; diagnosticMirrorFault = null;
            S3PrefabObserverEmission.Try(() => CaptureDiagnostic("before-identical-call",
                new S3PrefabDiagnosticArgs(Owner, area.X, area.Y, (int)item.Mapper, area.Scale, 0, true)), ref diagnosticEmissionFaults);
            try
            {
                diagnosticPublicCallAttempted = true;
                result = GameBuildingManagerAPI.Instance.CreatePrefab(Owner, area.X, area.Y, item.Mapper, area.Scale, 0, true, false);
            }
            catch (Exception ex) { callError = ex.GetType().Name + ": " + ex.Message; throw; }
            finally
            {
                S3PrefabObserverEmission.Complete(
                    () =>
                    {
                        CaptureDiagnostic("after-identical-call-retained-build-pre", diagnosticBuildPre == null ? (S3PrefabDiagnosticArgs?)null : BuildArgs(diagnosticBuildPre), skip: diagnosticBuildPre?.SkipOriginalFunction);
                        placing = false;
                        WriteDiagnostic();
                    },
                    () => { placing = false; diagnosticBuildPre = null; diagnosticValidationPre = null; },
                    () => run.Ev.Json("type", "s3-prefab-events", "mapper", item.Mapper.ToString(), "x", area.X, "y", area.Y, "scale", area.Scale,
                        "opaqueReturn", result, "callError", callError, "events", events, "eventBound", MaxPlacementEvents, "overflow", overflow,
                        "highPre", highPre, "highPost", highPost, "highFiltered", highFiltered, "corePre", corePre, "corePost", corePost,
                        "null", nullEvents, "wrongPhase", wrongPhase, "wrongOwner", wrongOwner, "badReturn", badReturn, "acceptedPost", captured.Count,
                        "observerEmissionFaults", diagnosticEmissionFaults),
                    ref diagnosticEmissionFaults);
            }
            if (overflow || highFiltered != 0 || captured.Count == 0 || created.Count + captured.Count > MaxCreated)
                throw new InvalidOperationException($"CreatePrefab {item.Mapper} had changed request arguments, no accepted spawn or exceeded capture/event bounds: opaqueReturn={result}, acceptedPost={captured.Count}, highFiltered={highFiltered}, corePre={corePre}, corePost={corePost}, wrongOwner={wrongOwner}, badReturn={badReturn}, overflow={overflow}.");
            bool primary = false;
            var parts = new S3FixturePart[captured.Count]; int partIndex = 0;
            foreach (int slot in captured)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b) || b == null || b->r_GlobalId == 0 || b->r_PlayerIdOwner != Owner ||
                    (b->r_AliveState != AliveState.IsAlive && b->r_AliveState != AliveState.NeedsInit))
                    throw new InvalidOperationException("Spawned building identity is unavailable: " + slot);
                if (b->r_OccupyTileGridSize == 0 || b->r_OccupyTileGridSize > S3FixturePlan.MaximumScale)
                    throw new InvalidOperationException("Spawned building footprint exceeds its bounded native reservation: " + slot);
                var actual = new S3Footprint(b->r_TilePositionXBegin, b->r_TilePositionYBegin, (int)b->r_OccupyTileGridSize);
                if (!area.Contains(actual.X, actual.Y, actual.Scale))
                    throw new InvalidOperationException("Spawned footprint spills outside its reserved envelope: " + slot);
                foreach (var old in created)
                    if (old.Slot == slot || old.Global == b->r_GlobalId || old.Footprint.Overlaps(actual))
                        throw new InvalidOperationException("Duplicate or overlapping native fixture identity: " + slot);
                if (existingKeep != null && (existingKeep.Slot == slot || existingKeep.Global == b->r_GlobalId || existingKeep.Footprint.Overlaps(actual)))
                    throw new InvalidOperationException("New native capture overlaps/reuses the retained Keep main identity: " + slot);
                var tiles = GameTileManagerAPI.Instance;
                for (int y = actual.Y; y < actual.Y + actual.Scale; y++)
                    for (int x = actual.X; x < actual.X + actual.Scale; x++)
                        if (!tiles.IsTileInsideMapBounds(x, y) || !tiles.IsValidTileId(tiles.GetTileId(x, y)))
                            throw new InvalidOperationException("Spawned footprint includes an invalid native tile: " + slot + "@" + x + "," + y);
                bool isPrimary = b->r_BuildingType == item.Type;
                if (isPrimary && (actual.X != area.X || actual.Y != area.Y || actual.Scale != area.Scale || primary))
                    throw new InvalidOperationException("Requested primary native footprint differs or is duplicated: " + item.Mapper);
                created.Add(new Created { Slot = slot, Global = b->r_GlobalId, Type = b->r_BuildingType, Footprint = actual });
                primary |= isPrimary;
                parts[partIndex++] = new S3FixturePart((int)b->r_BuildingType, actual);
                run.Ev.Json("type", "s3-prefab", "mapper", item.Mapper.ToString(), "opaqueReturn", result, "slot", slot, "global", b->r_GlobalId,
                    "owner", b->r_PlayerIdOwner, "building", b->r_BuildingType.ToString(), "x", actual.X, "y", actual.Y, "scale", actual.Scale, "primary", isPrimary);
            }
            if (!primary) throw new InvalidOperationException("Native capture has no identity-validated requested primary building: " + item.Mapper);
            string topology = S3FixturePlan.ValidateParts(cursor, area, parts);
            if (topology != null) throw new InvalidOperationException("Native prefab topology differs for " + item.Mapper + ": " + topology);
            run.Ev.Json("type", "s3-prefab-topology", "mapper", item.Mapper.ToString(), "parts", parts.Length, "verified", true, "nativeFile", S3FixturePlan.NativeSha256);
        }

        private bool FixtureReady(out string detail)
        {
            ValidateExistingKeep();
            bool armory = false, workshop = false, keep = false;
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
            { detail = "native player resources unavailable"; return false; }
            keep = existingKeep != null && player->r_KeepId == existingKeep.Slot;
            foreach (var record in created)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    b->r_TilePositionXBegin != record.Footprint.X || b->r_TilePositionYBegin != record.Footprint.Y || b->r_OccupyTileGridSize != record.Footprint.Scale)
                { detail = "building not alive with its captured identity: " + record.Slot; return false; }
                keep |= player->r_KeepId == record.Slot;
                armory |= b->r_BuildingType == eStructs.STRUCT_ARMOURY;
                workshop |= b->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP;
            }
            detail = $"keep={keep}, housing={player->r_CivilianHousingSpace}, civilians={player->r_TotalCivilians}, armory={armory}, workshop={workshop}";
            return keep && player->r_CivilianHousingSpace > 0 && armory && workshop;
        }

        private void Supply()
        {
            var players = GamePlayerManagerAPI.Instance;
            players.SetRationsMode(Owner, RationsMode.Full);
            players.SetTaxesMode(Owner, TaxesMode.None);
            if (!players.SetPlayerPopularity(Owner, 10000) || !players.TryAddGood(Owner, eGoods.STORED_FOOD_BREAD, 100) || !players.TryAddGood(Owner, eGoods.STORED_IRON_INGOTS, 10) ||
                players.GetGoodAmount(Owner, eGoods.STORED_FOOD_BREAD) < 100 || players.GetGoodAmount(Owner, eGoods.STORED_IRON_INGOTS) < 10)
                throw new InvalidOperationException("Native popularity/food/iron setup failed; no population or worker link was fabricated.");
        }

        private bool Observe(float now, out string detail)
        {
            if (!FixtureReady(out detail)) throw new InvalidOperationException("Fixture identity changed: " + detail);
            var players = GamePlayerManagerAPI.Instance;
            if (!players.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
                throw new InvalidOperationException("Native player resources disappeared.");
            bool valid = false; int workerSlot = 0, state = -1; uint workerGlobal = 0, iron = 0, heavy = 0;
            foreach (var record in created)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    b->r_TilePositionXBegin != record.Footprint.X || b->r_TilePositionYBegin != record.Footprint.Y || b->r_OccupyTileGridSize != record.Footprint.Scale)
                    throw new InvalidOperationException("Building re-acquisition failed its captured identity: " + record.Slot);
                if (b->r_BuildingType != eStructs.STRUCT_ARMOURERS_WORKSHOP) continue;
                workerSlot = b->r_WorkerId_1; iron = b->r_IronIngotsAmount; heavy = b->r_ArmouryMetalArmorAmount;
                if (workerSlot > 0 && b->r_TotalCurrentWorkers > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(workerSlot, out GameUnit* u) && u != null)
                {
                    workerGlobal = u->r_GlobalId; state = u->r_AIState;
                    valid = workerGlobal != 0 && u->r_AliveState == AliveState.IsAlive && u->r_UnitChimp == eChimps.CHIMP_TYPE_ARMOURER && u->r_ControllableForPlayerId == Owner &&
                        u->r_LinkedProductionBuildingId == record.Slot && u->r_LinkedProductionBuildingGlobalId == record.Global;
                }
                break;
            }
            int tick = SelfTestDriver.Ticks;
            detail = $"worker={workerSlot}/{workerGlobal}, linked={valid}, AI={state}, workshopIron={iron}, workshopHeavy={heavy}, peasants={player->r_TotalPeasants}, ready={player->r_ReadyPeasants}, popularity={player->r_CurrentPopularity}, ticks={tick - startTicks}";
            if ((now >= nextSnapshot || valid) && snapshots < MaxSnapshots)
            {
                snapshots++; nextSnapshot = now + 5f;
                run.Ev.Json("type", "s3-employment", "sample", snapshots, "utc", Evidence.Utc(), "detail", detail, "playerIron", players.GetGoodAmount(Owner, eGoods.STORED_IRON_INGOTS), "playerHeavy", players.GetGoodAmount(Owner, eGoods.STORED_METAL_ARMOUR), "editorTimePaused", GameData.Instance.lastGameState?.editor_time_paused);
            }
            bool stable = valid && workerGlobal == firstWorkerGlobal && tick != firstWorkerTick;
            if (stable) employedWorkerSlot = workerSlot;
            if (!valid || workerGlobal != firstWorkerGlobal) { firstWorkerGlobal = valid ? workerGlobal : 0; firstWorkerTick = tick; }
            return stable;
        }

        public void Dispose()
        {
            placing = false;
            IDisposable oldSpawn = spawn, oldBuild = build, oldValidation = validation;
            spawn = build = validation = null;
            diagnosticBuildPre = null; diagnosticValidationPre = null;
            try { oldSpawn?.Dispose(); }
            finally { try { oldBuild?.Dispose(); } finally { oldValidation?.Dispose(); } }
        }
    }
}
