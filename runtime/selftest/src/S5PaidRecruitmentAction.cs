using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using RecruitmentResult = ByzantineSelfTest.S5PaidRecruitmentContract.Result;
using static ByzantineSelfTest.S5PaidRecruitmentContract;

namespace ByzantineSelfTest
{
    internal sealed class S5PaidRecruitmentSpec
    {
        internal const string FileName = "s5-paid-recruitment.txt";
        internal const string MapSha = "4690e34c5dcafd5aaa181545c7bdedeb9167f14a2d3fcfacff2bee1717a39c37";
        internal const int Step = 2000, Floor = 1800;
        internal readonly bool Reload;
        internal readonly string Sha;

        private S5PaidRecruitmentSpec(bool reload, string sha) { Reload = reload; Sha = sha; }

        internal static S5PaidRecruitmentSpec Read(string path, string sha)
        {
            byte[] bytes;
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (stream.Length <= 0 || stream.Length > 256) throw new InvalidDataException("Paid recruitment spec length is outside 1..256 bytes.");
                bytes = new byte[(int)stream.Length];
                int offset = 0;
                while (offset < bytes.Length)
                {
                    int read = stream.Read(bytes, offset, bytes.Length - offset);
                    if (read == 0) throw new EndOfStreamException("Paid recruitment spec ended early.");
                    offset += read;
                }
            }
            using (var hash = SHA256.Create())
                if (!string.Equals(sha, BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant(), StringComparison.Ordinal))
                    throw new InvalidDataException("Paid recruitment spec hash differs from the admitted flag.");

            string text = new UTF8Encoding(false, true).GetString(bytes);
            var match = Regex.Match(text, @"\As5-paid-recruitment/1\r?\nstep=2000\r?\nminimum_military=1800\r?\nmap_sha256=" + MapSha +
                @"\r?\nreload=(true|false)\r?\n\z", RegexOptions.CultureInvariant);
            if (!match.Success) throw new InvalidDataException("Paid recruitment spec differs from the closed first Varangian role.");
            return new S5PaidRecruitmentSpec(match.Groups[1].Value == "true", sha);
        }
    }

    /// <summary>One fixture-owned purchase through the existing Garrison queues. The scenario
    /// guarantees exact admitted mode and owns every transition and deadline.</summary>
    internal sealed unsafe class S5PaidRecruitmentAction : IDisposable
    {
        internal const string CheckPurchase = "S5 genuine paid Varangian recruitment and custom identity under pressure";
        internal const string CheckReload = "S5 native reload preserved paid Varangian and custom origin identities";
        internal const string ResultFile = "s5-paid-recruitment-result.json";
        private const int MaxLocationAttempts = 192, MaxKeepRing = 24, CenterOffset = 2;
        private enum Stage { NotStarted, Place, AwaitOrigin, AwaitReceipt, AwaitSettled, Terminal }

        private readonly SelfTestRun run;
        private readonly S5PaidRecruitmentSpec spec;
        private readonly Func<int, bool> isMilitary;
        private readonly Func<string> readyProblem;
        private S5PaidRecruitmentOwners owners;
        private IDisposable receipts, unloadWatch, mapWatch, loadWatch;
        private float expires;
        private Stage stage;
        private World requestedWorld, receiptWorld;
        private Identity origin;
        private Payment receipt, sdkReceipt;
        private Settled settled, beforeSave, afterLoad;
        private int x, y, scanned, receiptCount, receiptTick, requestedSdkEpoch;
        private bool placementUnverified, recruitmentUnverified, purchased, reloadPassed, published, savedBaseline;
        private bool unexpectedWorldChange, loadArmed, sawUnload, sawLoadPre, sawLoadPost, affordingPlacement;
        private long worldEpoch = 1;
        private long nativeLoadReturn;
        private string expectedLoadPath, purchaseDetail, reloadDetail;

        internal S5PaidRecruitmentAction(SelfTestRun run, S5PaidRecruitmentSpec spec, Func<int, bool> isMilitary,
            Func<string> readyProblem)
        {
            this.run = run;
            this.spec = spec;
            this.isMilitary = isMilitary;
            this.readyProblem = readyProblem;
        }

        internal bool Started => stage != Stage.NotStarted;
        internal bool RequiresReload => spec.Reload;
        internal bool HasUnresolvedRequest => placementUnverified || recruitmentUnverified;

        internal void Begin(float now)
        {
            if (Started) throw new InvalidOperationException("The paid action has already started.");
            stage = Stage.Place;
            expires = now + 5f;
        }

        internal bool Tick(float now)
        {
            if (stage == Stage.Terminal) return true;
            try
            {
                lock (run.EngineLock)
                {
                    if (unexpectedWorldChange) return Fail("the admitted map changed during the purchase");
                    string problem = readyProblem();
                    if (problem != null) return Fail("skirmish no longer ready: " + problem);
                    if (now > expires) return Fail("deadline while " + stage);
                    switch (stage)
                    {
                        case Stage.Place: Place(now); break;
                        case Stage.AwaitOrigin: AwaitOrigin(now); break;
                        case Stage.AwaitReceipt: AwaitReceipt(now); break;
                        case Stage.AwaitSettled: AwaitSettled(); break;
                        default: return Fail("purchase phase was not armed");
                    }
                }
            }
            catch (Exception ex) { return Fail(ex.GetType().Name + ": " + ex.Message); }
            return stage == Stage.Terminal;
        }

        private void Place(float now)
        {
            if (run.SecondsLeft < 85f) { Fail("insufficient time before the existing S5 deadline"); return; }
            owners = new S5PaidRecruitmentOwners(run);
            InstallLifecycleObservers();
            if (Admit(ReadPressure(), S5PaidRecruitmentSpec.Floor) != RecruitmentResult.Pass) { Fail("actual initial military pressure is below the floor"); return; }
            if (!owners.PlacementQueueIsIdle || owners.HasBuilding(LocalOwner)) { Fail("preexisting or pending custom Garrison"); return; }
            affordingPlacement = owners.CanPlace(LocalOwner);
            if (!affordingPlacement) { Fail("native paid placement is unavailable or unaffordable"); return; }
            if (!TryFindFootprint(out x, out y) || !ClearFootprint(x, y)) { Fail("no verified nearby clear footprint within the sample limit"); return; }
            placementUnverified = true;
            if (!owners.RequestPlacement(x + CenterOffset, y + CenterOffset, LocalOwner))
            { placementUnverified = false; Fail("production placement queue rejected the request"); return; }
            stage = Stage.AwaitOrigin;
            expires = now + 5f;
        }

        private void AwaitOrigin(float now)
        {
            if (!owners.PlacementQueueIsIdle) return;
            if (!TryReadPlacedOrigin(out origin)) return;
            placementUnverified = false;
            requestedWorld = ReadPressure();
            RecruitmentResult admission = Admit(requestedWorld, S5PaidRecruitmentSpec.Floor);
            if (admission != RecruitmentResult.Pass) { Fail("native purchase pressure: " + admission); return; }
            if (!owners.RecruitmentQueueIsIdle || !owners.CanRecruit(origin.Slot))
            { Fail("native purchase unavailable, unaffordable, or queue not idle"); return; }

            requestedSdkEpoch = owners.RecruitmentEpoch;
            receipts = owners.ObserveReceipts(CaptureReceipt);
            recruitmentUnverified = true;
            if (!owners.RequestRecruitment(origin.Slot))
            { recruitmentUnverified = false; Fail("production recruitment queue rejected the request"); return; }
            stage = Stage.AwaitReceipt;
            expires = now + 5f;
        }

        private void CaptureReceipt(Payment payment)
        {
            // The exact production OnReserved delegate is invoked under EngineLock.
            if (receiptCount < 2) receiptCount++;
            if (receiptCount != 1) return;
            receipt = payment;
            receiptWorld = ReadPressure();
            receiptTick = SelfTestDriver.Ticks;
        }

        private void AwaitReceipt(float now)
        {
            if (!owners.RecruitmentQueueIsIdle) return;
            if (owners.ReceiptObserverError != null) { Fail("receipt observer: " + owners.ReceiptObserverError); return; }
            if (owners.RecruitmentEpoch != requestedSdkEpoch) { Fail("SDK reservation epoch changed"); return; }
            if (receiptCount != 1 || !owners.TryReadPayment(receipt.Unit.Slot, out sdkReceipt))
            { Fail("expected one production receipt corroborated by the SDK origin"); return; }
            RecruitmentResult result = VerifyReservation(requestedWorld, receiptWorld, S5PaidRecruitmentSpec.Floor,
                origin, 1, 0, true, receiptCount, receipt, sdkReceipt);
            if (result != RecruitmentResult.Pass) { Fail("native payment witness: " + result); return; }
            recruitmentUnverified = false;
            stage = Stage.AwaitSettled;
            expires = now + 30f;
        }

        private void AwaitSettled()
        {
            if (owners.ReceiptObserverError != null || receiptCount != 1)
            { Fail("unexpected additional or invalid native purchase receipt"); return; }
            if (!owners.TryReadSettled(receipt.Unit, origin, out Settled observed)) return;
            if (!observed.Alive || observed.Carrier != NativeCarrier) return;
            RecruitmentResult result = VerifySettled(StillAdmitted(requestedWorld), requestedWorld.Epoch, receipt, observed);
            if (result != RecruitmentResult.Pass) { Fail("settled unit witness: " + result); return; }
            settled = observed;
            purchased = true;
            purchaseDetail = "exact native Varangian payment and both settled identities observed";
            stage = Stage.Terminal;
            DisposeReceipt();
        }

        private World StillAdmitted(World world) =>
            new World(worldEpoch, world.Owner, world.MilitaryAlive, world.Occupied, world.UnitCeiling, !unexpectedWorldChange);

        private World ReadPressure()
        {
            var api = GameUnitManagerAPI.Instance;
            int span = api.GetUnitArray().Length;
            int military = 0, occupied = 0;
            for (int id = 1; id <= span; id++)
            {
                if (!api.TryGetUnitById(id, out GameUnit* unit) || unit == null || (int)unit->r_AliveState == 0) continue;
                occupied++;
                if (unit->r_AliveState == AliveState.IsAlive && isMilitary((int)unit->r_UnitChimp)) military++;
            }
            var data = global::GameData.Instance;
            int ceiling = S5Pool.Ceiling(data?.lastGameState?.chimps_limit ?? -1, span);
            bool sameSkirmish = !unexpectedWorldChange && data?.game_type == 3 && !GameNetworkAPI.IsMultiplayerGame();
            return new World(worldEpoch, GamePlayerManagerAPI.Instance.GetLocalPlayerId(), military, occupied, ceiling, sameSkirmish);
        }

        private bool TryFindFootprint(out int tx, out int ty)
        {
            tx = ty = 0;
            var buildings = GameBuildingManagerAPI.Instance;
            var tiles = GameTileManagerAPI.Instance;
            int keepId = GamePlayerManagerAPI.Instance.GetPlayerKeepId(LocalOwner);
            if (keepId <= 0 || !buildings.TryGetBuildingById(keepId, out GameBuilding* keep) || keep == null ||
                keep->r_AliveState != AliveState.IsAlive || keep->r_PlayerIdOwner != LocalOwner ||
                !keep->r_BuildingType.ToString().StartsWith("STRUCT_KEEP_", StringComparison.Ordinal)) return false;
            int range = buildings.GetKeepProximityRange(tiles.GetCurrentMapSize());
            int limit = Math.Min(MaxKeepRing, range / 2);
            int kx = keep->r_TilePositionXBegin, ky = keep->r_TilePositionYBegin;
            uint keepSize = keep->r_OccupyTileGridSize;
            if (keepSize == 0 || keepSize > MaxKeepRing * 2) return false;
            int half = (int)(keepSize / 2);
            for (int radius = half + 4; radius <= limit; radius++)
                for (int column = -radius; column <= radius; column++)
                    for (int row = -radius; row <= radius; row++)
                    {
                        if (Math.Max(Math.Abs(column), Math.Abs(row)) != radius) continue;
                        if (scanned == MaxLocationAttempts) return false;
                        scanned++;
                        int candidateX = kx + half + column - CenterOffset;
                        int candidateY = ky + half + row - CenterOffset;
                        if (!ClearFootprint(candidateX, candidateY)) continue;
                        tx = candidateX; ty = candidateY;
                        return true;
                    }
            return false;
        }

        private static bool ClearFootprint(int tx, int ty)
        {
            var tiles = GameTileManagerAPI.Instance;
            var organisms = tiles.GetOrganismLayer();
            int height = -1;
            // Cover the 5x5 grounds plus one tile of conservative clearance.
            for (int dx = -1; dx <= 5; dx++)
                for (int dy = -1; dy <= 5; dy++)
                {
                    int cx = tx + dx, cy = ty + dy;
                    if (!tiles.IsTileInsideMapBounds(cx, cy)) return false;
                    int id = tiles.GetTileId(cx, cy);
                    if (!tiles.IsValidTileId(id) || id >= organisms.Length || organisms[id] != 0 ||
                        !tiles.IsTileWalkableAndUnoccupied(id) || tiles.GetTileUnitId(id) != 0) return false;
                    int current = tiles.GetTileHeight(id);
                    if (height < 0) height = current;
                    else if (current != height) return false;
                }
            return true;
        }

        private bool TryReadPlacedOrigin(out Identity result)
        {
            result = default;
            var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
            for (int i = 0; i < buildings.Length; i++)
            {
                ref var building = ref buildings[i];
                if (building.r_BuildingType != eStructs.STRUCT_BARRACKS_STONE || building.r_PlayerIdOwner != LocalOwner ||
                    building.r_TilePositionXBegin != x || building.r_TilePositionYBegin != y ||
                    building.r_AliveState != AliveState.IsAlive) continue;
                var candidate = new Identity(i + 1, building.r_GlobalId, LocalOwner);
                if (!candidate.Valid || !owners.IsCustomOrigin((int)candidate.Global, LocalOwner)) continue;
                if (result.Valid) throw new InvalidOperationException("More than one matching custom origin is alive.");
                result = candidate;
            }
            return result.Valid;
        }

        private static Identity FindLoadedUnit(Identity expected)
        {
            var units = GameUnitManagerAPI.Instance;
            int count = units.GetUnitArray().Length;
            for (int id = 1; id <= count; id++)
                if (units.TryGetUnitById(id, out GameUnit* unit) && unit != null &&
                    unit->r_GlobalId == expected.Global && unit->r_AliveState == AliveState.IsAlive)
                    return new Identity(id, unit->r_GlobalId, unit->r_ControllableForPlayerId);
            return default;
        }

        private static Identity FindLoadedOrigin(Identity expected)
        {
            var buildings = GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
            for (int i = 0; i < buildings.Length; i++)
            {
                ref var building = ref buildings[i];
                if (building.r_GlobalId == expected.Global && building.r_AliveState == AliveState.IsAlive)
                    return new Identity(i + 1, building.r_GlobalId, building.r_PlayerIdOwner);
            }
            return default;
        }

        private void InstallLifecycleObservers()
        {
            unloadWatch = MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(args =>
            {
                if (args.Phase != EventHookPhase.Pre) return;
                lock (run.EngineLock)
                {
                    if (loadArmed && !sawLoadPost) sawUnload = true;
                    else unexpectedWorldChange = true;
                }
            });
            mapWatch = MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(args =>
            {
                if (args.Phase != EventHookPhase.Pre) return;
                lock (run.EngineLock) if (!loadArmed) unexpectedWorldChange = true;
            });
            loadWatch = MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(args =>
            {
                lock (run.EngineLock)
                {
                    if (!loadArmed || args.LoadingEditorMap || !IsExpectedSave(args.FileName))
                    { unexpectedWorldChange = true; return; }
                    if (args.Phase == EventHookPhase.Pre && !sawLoadPre && !sawLoadPost) sawLoadPre = true;
                    else if (args.Phase == EventHookPhase.Post && sawLoadPre && !sawLoadPost)
                    {
                        sawLoadPost = true;
                        nativeLoadReturn = args.ReturnValue;
                    }
                    else unexpectedWorldChange = true;
                }
            });
        }

        private bool IsExpectedSave(string filename)
        {
            if (string.IsNullOrEmpty(filename)) return false;
            try { return Path.IsPathRooted(filename) && string.Equals(Path.GetFullPath(filename), expectedLoadPath, StringComparison.OrdinalIgnoreCase); }
            catch (ArgumentException) { return false; }
            catch (NotSupportedException) { return false; }
        }

        internal void BeforeSave()
        {
            if (!purchased || !spec.Reload) return;
            try
            {
                lock (run.EngineLock)
                {
                    if (unexpectedWorldChange || !owners.TryReadSettled(settled.Unit, settled.Origin, out beforeSave) ||
                        VerifySettled(StillAdmitted(requestedWorld), requestedWorld.Epoch, receipt, beforeSave) != RecruitmentResult.Pass)
                    { reloadDetail = "paid unit and origin did not both survive in the pre-save snapshot"; return; }
                    savedBaseline = true;
                }
            }
            catch (Exception ex) { reloadDetail = "pre-save snapshot: " + ex.GetType().Name + ": " + ex.Message; }
        }

        internal void BeforeLoad(string savedPath)
        {
            if (!savedBaseline || reloadDetail != null) return;
            lock (run.EngineLock)
            {
                if (unexpectedWorldChange) { reloadDetail = "map changed before the stock load"; return; }
                expectedLoadPath = new FileInfo(savedPath).FullName;
                loadArmed = true;
            }
        }

        internal void AfterLoad(string stockProblem)
        {
            if (!purchased || !spec.Reload || reloadDetail != null) return;
            try
            {
                lock (run.EngineLock)
                {
                    loadArmed = false;
                    if (!savedBaseline || stockProblem != null || unexpectedWorldChange || !sawUnload || !sawLoadPre || !sawLoadPost)
                    { reloadDetail = "matching native world replacement was not confirmed" + (stockProblem == null ? "" : ": " + stockProblem); return; }
                    worldEpoch++;
                    Identity newUnit = FindLoadedUnit(settled.Unit), newOrigin = FindLoadedOrigin(settled.Origin);
                    if (!newUnit.Valid || !newOrigin.Valid || !owners.TryReadSettled(newUnit, newOrigin, out afterLoad))
                    { reloadDetail = "the saved live unit or origin was not found in the new world"; return; }
                    RecruitmentResult result = VerifyReload(ReadPressure(), requestedWorld.Epoch, worldEpoch, receipt, beforeSave, afterLoad);
                    reloadPassed = result == RecruitmentResult.Pass;
                    reloadDetail = reloadPassed ? "same live owner, native carrier, Garrison origin and exact picked loadout on the loaded world" : result.ToString();
                }
            }
            catch (Exception ex) { reloadDetail = "post-load snapshot: " + ex.GetType().Name + ": " + ex.Message; }
        }

        private bool Fail(string problem)
        {
            purchaseDetail = problem;
            stage = Stage.Terminal;
            DisposeReceipt();
            return true;
        }

        private void DisposeReceipt()
        {
            var subscription = receipts;
            receipts = null;
            subscription?.Dispose();
        }

        internal void Seal(string reason)
        {
            if (published) return;
            published = true;
            lock (run.EngineLock)
            {
                loadArmed = false;
                DisposeReceipt();
                unloadWatch?.Dispose();
                mapWatch?.Dispose();
                loadWatch?.Dispose();
                unloadWatch = mapWatch = loadWatch = null;
            }
            purchaseDetail = purchaseDetail ?? reason;
            reloadDetail = reloadDetail ?? reason;
            string evidenceDetail;
            try
            {
                string path = run.Ev.PathOf(ResultFile);
                var witness = new S5Obj().Add("schema", "byz-s5-paid-recruitment/1")
                    .Add("run", run.Ev.RunId).Add("spec_sha256", spec.Sha).Add("map_sha256", S5PaidRecruitmentSpec.MapSha)
                    .Add("step", S5PaidRecruitmentSpec.Step).Add("pressure_floor", S5PaidRecruitmentSpec.Floor)
                    .Add("purchase_passed", purchased).Add("purchase_detail", purchaseDetail)
                    .Add("reload_requested", spec.Reload).Add("reload_passed", spec.Reload ? (object)reloadPassed : null)
                    .Add("reload_detail", spec.Reload ? reloadDetail : null)
                    .Add("unresolved_request", HasUnresolvedRequest).Add("placement_affordable", affordingPlacement)
                    .Add("location_samples", scanned).Add("x", x).Add("y", y)
                    .Add("origin", Id(origin)).Add("receipt_count", receiptCount).Add("harness_tick_read_at_receipt", receiptTick)
                    .Add("requested", Pressure(requestedWorld)).Add("reserved", Pressure(receiptWorld))
                    .Add("receipt", PaymentRecord(receipt)).Add("sdk_receipt", PaymentRecord(sdkReceipt))
                    .Add("settled", SettledRecord(settled)).Add("before_save", SettledRecord(beforeSave))
                    .Add("after_load", SettledRecord(afterLoad)).Add("confirmed_world_epoch", worldEpoch)
                    .Add("native_unload_observed", sawUnload).Add("native_load_pre", sawLoadPre).Add("native_load_post", sawLoadPost)
                    .Add("native_load_return", sawLoadPost ? (object)nativeLoadReturn : null);
                File.WriteAllText(path + ".tmp", S5JsonOut.Write(witness), new UTF8Encoding(false));
                if (File.Exists(path)) File.Replace(path + ".tmp", path, null); else File.Move(path + ".tmp", path);
                evidenceDetail = " (witness sha256 " + Evidence.Sha256File(path) + ")";
            }
            catch (Exception ex)
            {
                evidenceDetail = " (witness write failed: " + ex.Message + ")";
                purchased = reloadPassed = false;
            }
            if (purchased) run.Ev.Pass(CheckPurchase, purchaseDetail + evidenceDetail);
            else run.Ev.Fail(CheckPurchase, purchaseDetail + evidenceDetail);
            if (spec.Reload)
            {
                if (reloadPassed) run.Ev.Pass(CheckReload, reloadDetail + evidenceDetail);
                else run.Ev.Fail(CheckReload, reloadDetail + evidenceDetail);
            }
        }

        public void Dispose() => Seal("paid recruitment did not reach the requested proof before scenario close");

        private static S5Obj Id(Identity id) => new S5Obj().Add("slot", id.Slot).Add("global", (long)id.Global).Add("owner", id.Owner);
        private static S5Obj Pressure(World world) => new S5Obj().Add("epoch", world.Epoch).Add("owner", world.Owner)
            .Add("military_alive", world.MilitaryAlive).Add("occupied", world.Occupied).Add("ceiling", world.UnitCeiling);
        private static S5Obj PaymentRecord(Payment payment) => new S5Obj().Add("unit", Id(payment.Unit)).Add("origin", Id(payment.Origin))
            .Add("key", payment.UnitKey).Add("carrier", payment.Carrier).Add("gold", payment.GoldPaid)
            .Add("good_kinds", payment.GoodKinds).Add("medium", payment.MediumPaid).Add("stable", payment.StableLinked);
        private static S5Obj SettledRecord(Settled proof) => new S5Obj().Add("unit", Id(proof.Unit)).Add("origin", Id(proof.Origin))
            .Add("alive", proof.Alive).Add("carrier", proof.Carrier).Add("custom_origin", proof.LiveCustomOrigin)
            .Add("garrison_key", proof.GarrisonKey).Add("garrison_saved_origin", (long)proof.GarrisonSavedOrigin)
            .Add("unit_key", proof.UnitKey).Add("loadout", proof.Loadout);
    }
}
