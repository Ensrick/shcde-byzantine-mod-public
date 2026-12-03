using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using static ByzantineSelfTest.S5PaidRecruitmentContract;

namespace ByzantineSelfTest
{
    /// <summary>
    /// Test-only adapter for one paid placement and reservation through installed
    /// production owners. All operations except disposal require the exact engine
    /// monitor. No direct native writes, queue edits or synthetic receipts.
    /// </summary>
    internal sealed unsafe class S5PaidRecruitmentOwners
    {
        private const string Data = "Stronghold Crusader Definitive Edition_Data/";
        private const BindingFlags Declared = BindingFlags.DeclaredOnly | BindingFlags.Instance |
            BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

        private readonly object engineLock;
        private readonly PlacementBinding placement;
        private readonly RecruitmentBinding recruitment;
        private readonly UnitBinding units;
        private bool placementRequested, recruitmentRequested, observationUsed;
        private Exception observerError;

        internal S5PaidRecruitmentOwners(SelfTestRun run)
        {
            engineLock = run.EngineLock;
            RequireMonitor();
            Module garrison = Pin(run.GameRoot, "StrongholdStaticPreview",
                "BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll",
                "b7704ffa9c96582ffc2f733d9a2a3f15850056c1c9e2e8cf96424a7585f4470b", "5f07fb85-9ad3-40b5-9ca9-0ffa2fc3b80f");
            Module sdk = Pin(run.GameRoot, "ByzantineSdk", "BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll",
                "ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0", "6fb29b13-3cf1-4fec-967a-f43968157a45");
            Module unitModule = Pin(run.GameRoot, "ByzantineUnits", "BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll",
                "85bdccda733d20dc21c2f64c2382a7ee0e8da4240ae788caec86c94b4b4bc24a", "1c9c7dab-bb99-4c22-94ff-aa429c4481f9");
            Module extender = PinProviderCohort(run);
            Module game = Pin(run.GameRoot, "Assembly-CSharp", Data + "Managed/Assembly-CSharp.dll",
                "bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789", "29ade4ef-f587-422f-a1eb-f81dff066e0a",
                allowLocationless: true);
            Require(typeof(GameUnitManagerAPI).Module == extender && typeof(global::EngineInterface).Module == game,
                "Typed engine or Script Extender owner differs");
            string native = Path.Combine(run.GameRoot, Data + "Plugins/x86_64/CrusaderDE.dll");
            Require(Evidence.Sha256File(native) == "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2",
                "Native game image differs");

            Type simulation = ExactType(sdk, "ByzantineSdk.GameSimulationAPI");
            var sync = Method(simulation, 0x060000cd, "get_SyncRoot", typeof(object), true, true);
            Require(ReferenceEquals(sync.Invoke(null, null), engineLock), "SDK engine monitor differs");
            placement = new PlacementBinding(garrison, sdk);
            recruitment = new RecruitmentBinding(garrison, sdk, placement);
            units = new UnitBinding(unitModule, engineLock);
        }

        internal bool PlacementQueueIsIdle
        {
            get { RequireMonitor(); return placement.QueueIsIdle; }
        }

        internal bool RecruitmentQueueIsIdle
        {
            get { RequireMonitor(); return recruitment.QueueIsIdle; }
        }

        internal int RecruitmentEpoch
        {
            get { RequireMonitor(); return recruitment.Epoch; }
        }

        internal Exception ReceiptObserverError
        {
            get { RequireMonitor(); return observerError; }
        }

        internal bool HasBuilding(int player)
        {
            RequireMonitor();
            return placement.HasBuilding(player);
        }

        internal bool CanPlace(int player)
        {
            RequireMonitor();
            return player == LocalOwner && placement.CanPlace(player);
        }

        internal bool RequestPlacement(int cursorX, int cursorY, int player)
        {
            RequireMonitor();
            Require(!placementRequested, "Paid Garrison placement was already attempted");
            placementRequested = true;
            return player == LocalOwner && placement.QueueIsIdle && !placement.HasBuilding(player) &&
                placement.Request(cursorX, cursorY, player);
        }

        internal bool IsCustomOrigin(int global, int player)
        {
            RequireMonitor();
            return player == LocalOwner && placement.IsCustomOrigin(global, player);
        }

        internal bool CanRecruit(int buildingId)
        {
            RequireMonitor();
            return placementRequested && TryReadOrigin(buildingId, out _) && recruitment.CanRecruit(buildingId);
        }

        internal bool RequestRecruitment(int buildingId)
        {
            RequireMonitor();
            Require(placementRequested && observationUsed && !recruitmentRequested,
                "Paid Garrison recruitment requires the placed origin and one observer");
            recruitmentRequested = true;
            return TryReadOrigin(buildingId, out _) && recruitment.QueueIsIdle && recruitment.Request(buildingId);
        }

        internal IDisposable ObserveReceipts(Action<Payment> observer)
        {
            RequireMonitor();
            if (observer == null) throw new ArgumentNullException(nameof(observer));
            Require(!observationUsed, "Paid Garrison receipt observer was already used");
            observationUsed = true;
            return recruitment.Observe(engineLock, value =>
            {
                try
                {
                    RequireMonitor();
                    observer(recruitment.CopyReceipt(value));
                }
                catch (Exception error)
                {
                    Interlocked.CompareExchange(ref observerError, error, null);
                }
            });
        }

        internal bool TryReadPayment(int unitSlot, out Payment payment)
        {
            RequireMonitor();
            return recruitment.TryReadPayment(unitSlot, out payment);
        }

        internal bool TryReadSettled(Identity unit, Identity origin, out Settled settled)
        {
            RequireMonitor();
            settled = default;
            if (!unit.Valid || !origin.Valid ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(unit.Slot, out GameUnit* live) || live == null ||
                live->r_AliveState != AliveState.IsAlive || live->r_GlobalId != unit.Global ||
                live->r_ControllableForPlayerId != unit.Owner || (int)live->r_UnitChimp != NativeCarrier) return false;

            bool liveOrigin = TryReadOrigin(origin.Slot, out uint global) && global == origin.Global;
            placement.ReadSavedIdentity((int)unit.Global, out string garrisonKey, out uint savedOrigin);
            units.ReadTag(unit, out string key, out string loadout);
            settled = new Settled(unit, origin, true, liveOrigin, (int)live->r_UnitChimp,
                garrisonKey, savedOrigin, key, loadout);
            return true;
        }

        private bool TryReadOrigin(int slot, out uint global)
        {
            global = 0;
            if (slot <= 0 || !GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* building) ||
                building == null || building->r_GlobalId == 0 || building->r_GlobalId > int.MaxValue ||
                building->r_AliveState != AliveState.IsAlive || building->r_PlayerIdOwner != LocalOwner ||
                building->r_BuildingType != eStructs.STRUCT_BARRACKS_STONE ||
                !placement.HasBuildingIdentity((int)building->r_GlobalId)) return false;
            global = building->r_GlobalId;
            return true;
        }

        private void RequireMonitor() =>
            Require(engineLock != null && Monitor.IsEntered(engineLock), "Paid Garrison operation left the admitted engine monitor");

        private static Module PinProviderCohort(SelfTestRun run)
        {
            const string extenderPath = "BepInEx/plugins/000shcdese/";
            string root = run.GameRoot;
            string sePath = InstalledPath(root, extenderPath + "SHCDESE.dll");
            string redBirdPath = InstalledPath(root, extenderPath + "RedBird.Core.dll");
            string r3Path = InstalledPath(root, extenderPath + "R3.dll");
            Module se = LoadedModule(sePath, "SHCDESE");
            Module redBird = LoadedModule(redBirdPath, "RedBird.Core");
            Module r3 = LoadedModule(r3Path, "R3");
            Require(typeof(R3.Observable<>).Module == r3, "Typed R3 owner differs");

            string preloaderPath = InstalledPath(root, "BepInEx/patchers/SHCDESE.KillSwitch/SHCDESE.KillSwitch.Preloader.dll");
            S4GarrisonCohort cohort;
            using (var file = Mono.Cecil.ModuleDefinition.ReadModule(preloaderPath))
            {
                var patcher = file.GetType("SHCDESE.KillSwitch.Preloader.KillSwitchPatcher");
                var patch = patcher?.Methods.SingleOrDefault(method =>
                    method.MetadataToken.ToInt32() == S4GarrisonCohort.PatchToken);
                bool emptyPatch = file.Assembly.Name.Name == "SHCDESE.KillSwitch.Preloader" &&
                    patch != null && patch.Name == "Patch" && patch.IsPublic && patch.IsStatic &&
                    patch.ReturnType.FullName == "System.Void" && patch.Parameters.Count == 1 &&
                    patch.Parameters[0].ParameterType.FullName == "Mono.Cecil.AssemblyDefinition" &&
                    patch.HasBody && patch.Body.Instructions.Count == 1 &&
                    patch.Body.Instructions[0].OpCode.Code == Mono.Cecil.Cil.Code.Ret;
                cohort = S5PaidRecruitmentCohort.Select(ReadDiskStamp(sePath, se), ReadDiskStamp(redBirdPath, redBird),
                    new S5PaidRecruitmentCohort.Stamp(Evidence.Sha256File(preloaderPath), file.Mvid),
                    ReadDiskStamp(r3Path, r3), emptyPatch);
            }

            run.Ev.Json("type", "s5-paid-reviewed-cohort", "name", cohort.Name, "se_sha256", cohort.SeSha,
                "redbird_sha256", cohort.RedBirdSha, "preloader_sha256", cohort.PreloaderSha,
                "r3_sha256", S5PaidRecruitmentCohort.R3Sha);
            return se;
        }

        private static S5PaidRecruitmentCohort.Stamp ReadDiskStamp(string path, Module loaded)
        {
            using (var disk = Mono.Cecil.ModuleDefinition.ReadModule(path))
            {
                Require(disk.Mvid == loaded.ModuleVersionId && disk.Assembly.Name.FullName == loaded.Assembly.FullName,
                    "Loaded assembly or disk metadata differs: " + loaded.Name);
                return new S5PaidRecruitmentCohort.Stamp(Evidence.Sha256File(path), disk.Mvid);
            }
        }

        private static string InstalledPath(string root, string relative) =>
            Path.GetFullPath(Path.Combine(root, relative));

        private static Module Pin(string root, string name, string relative, string sha, string mvid, bool allowLocationless = false)
        {
            string path = InstalledPath(root, relative);
            Module module = LoadedModule(path, name, allowLocationless);
            Require(module.ModuleVersionId == Guid.Parse(mvid) && Evidence.Sha256File(path) == sha,
                "Installed file hash or loaded MVID differs: " + name);
            return module;
        }

        private static Module LoadedModule(string path, string name, bool allowLocationless = false)
        {
            Assembly[] loaded = AppDomain.CurrentDomain.GetAssemblies()
                .Where(assembly => assembly.GetName().Name == name).ToArray();
            Require(loaded.Length == 1 && !loaded[0].IsDynamic, "Loaded owner is absent or ambiguous: " + name);
            string location = loaded[0].Location;
            Require((allowLocationless && string.IsNullOrEmpty(location)) ||
                (!string.IsNullOrEmpty(location) && string.Equals(Path.GetFullPath(location), path, StringComparison.OrdinalIgnoreCase)),
                "Loaded owner is outside the admitted install: " + name);
            return loaded[0].ManifestModule;
        }


        private static Type ExactType(Module module, string name)
        {
            Type type = module.GetType(name, true, false);
            Require(type.Module == module && type.FullName == name, "Declared owner type differs: " + name);
            return type;
        }

        private static FieldInfo Field(Type owner, int token, string name, Type result,
            bool isStatic = false, bool isReadonly = false, bool isPublic = false)
        {
            FieldInfo field = owner.Module.ResolveField(token);
            Require(field.DeclaringType == owner && field.Module == owner.Module && field.Name == name &&
                field.FieldType == result && field.IsStatic == isStatic && field.IsInitOnly == isReadonly &&
                field.IsPublic == isPublic, "Declared field differs: " + owner.FullName + "." + name);
            return field;
        }

        private static MethodInfo Method(Type owner, int token, string name, Type result, bool isStatic, bool isPublic,
            params Type[] arguments)
        {
            var method = owner.Module.ResolveMethod(token) as MethodInfo;
            Require(method != null && method.DeclaringType == owner && method.Module == owner.Module &&
                method.Name == name && method.ReturnType == result && method.IsStatic == isStatic &&
                method.IsPublic == isPublic && method.GetParameters().Select(p => p.ParameterType).SequenceEqual(arguments),
                "Declared method differs: " + owner.FullName + "." + name);
            return method;
        }

        private static object Read(FieldInfo field, object instance)
        {
            object value = field.GetValue(instance);
            Require(value != null && value.GetType() == field.FieldType, "Live field owner differs: " + field.Name);
            return value;
        }

        private static bool IsCallback(object value, MethodInfo method, object target) =>
            value is Delegate call && call.GetInvocationList().Length == 1 &&
            call.Method.Module == method.Module && call.Method.MetadataToken == method.MetadataToken &&
            ReferenceEquals(call.Target, target);

        private static void Require(bool ok, string message)
        {
            if (!ok) throw new InvalidOperationException(message);
        }

        private sealed class PlacementBinding
        {
            internal readonly object Store, Closure;
            internal readonly MethodInfo CanPlay, MatchesOrigin;
            private readonly object placement, button, action, variant;
            private readonly Delegate retainedTick;
            private readonly FieldInfo tick, capturedButton, capturedAction, buttonAction, actionPlacement, store,
                disposed, variantField, variantDisposed, pending;
            private readonly MethodInfo isAvailable, canPlace, place, hasBuilding, isCustom, isBuilding, tryGetUnit;

            internal PlacementBinding(Module garrison, Module sdk)
            {
                Type native = ExactType(garrison, "RangerPrototype.NativeRangerPlacement");
                Type type = ExactType(garrison, "StrongholdStaticPreview.StonePreviewPlugin");
                Type closureType = ExactType(garrison, type.FullName + "+<>c__DisplayClass4_0");
                Type driverType = ExactType(garrison, "StrongholdStaticPreview.StoneDriver");
                Type buttonType = ExactType(garrison, "StrongholdStaticPreview.GarrisonBuildButton");
                Type actionType = ExactType(garrison, "StrongholdStaticPreview.GarrisonPlacementAction");
                Type storeType = ExactType(garrison, "StrongholdStaticPreview.GarrisonIdentityStore");
                Type variantApi = ExactType(sdk, "ByzantineSdk.GameBarracksVariantAPI");
                Type variantType = ExactType(sdk, variantApi.FullName + "+VariantRegistration");
                Type requestType = ExactType(garrison, native.FullName + "+Request");

                tick = Field(driverType, 0x040000ad, "tick", typeof(Action), isStatic: true);
                retainedTick = (Delegate)Read(tick, null);
                Closure = retainedTick.Target;
                Require(Closure != null && Closure.GetType() == closureType &&
                    IsCallback(retainedTick, Method(closureType, 0x0600010d, "<Start>b__9", typeof(void), false, false), Closure),
                    "Production StoneDriver closure differs");
                capturedButton = Field(closureType, 0x0400010d, "garrisonButton", buttonType, isPublic: true);
                capturedAction = Field(closureType, 0x0400010e, "placementAction", actionType, isPublic: true);
                buttonAction = Field(buttonType, 0x0400003a, "placement", actionType, isReadonly: true);
                actionPlacement = Field(actionType, 0x04000056, "placement", native, isReadonly: true);
                store = Field(closureType, 0x04000109, "identities", storeType, isPublic: true);
                button = Read(capturedButton, Closure);
                action = Read(capturedAction, Closure);
                placement = Read(actionPlacement, action);
                Store = Read(store, Closure);

                CanPlay = Method(type, 0x060000d4, "<Start>g__CanPlay|4_6", typeof(bool), true, false);
                MatchesOrigin = Method(closureType, 0x0600010a, "<Start>g__IsGarrison|4", typeof(bool), false, false, typeof(int));
                isBuilding = Method(storeType, 0x06000044, "IsBuilding", typeof(bool), false, false, typeof(int));
                tryGetUnit = Method(storeType, 0x06000046, "TryGetUnit", typeof(bool), false, false,
                    typeof(int), typeof(string).MakeByRefType(), typeof(int).MakeByRefType());
                var saveOrigin = Method(closureType, 0x0600010c, "<Start>b__8", typeof(uint), false, false, typeof(uint));
                var onPlaced = Method(closureType, 0x0600010b, "<Start>b__7", typeof(void), false, false, typeof(int), typeof(int));
                Require(
                    IsCallback(Read(Field(native, 0x04000006, "canPlay", typeof(Func<bool>), isReadonly: true), placement), CanPlay, null) &&
                    IsCallback(Read(Field(native, 0x04000008, "isGarrison", typeof(Func<int, bool>), isReadonly: true), placement), MatchesOrigin, Closure) &&
                    IsCallback(Read(Field(native, 0x04000009, "hasLegacyBuildingIdentity", typeof(Func<int, bool>), isReadonly: true), placement), isBuilding, Store) &&
                    IsCallback(Read(Field(native, 0x0400000a, "savedUnitOrigin", typeof(Func<uint, uint>), isReadonly: true), placement), saveOrigin, Closure) &&
                    IsCallback(Read(Field(native, 0x0400000b, "onPlaced", typeof(Action<int, int>), isReadonly: true), placement), onPlaced, Closure),
                    "Paid placement delegates differ from the exact Garrison owner");

                isAvailable = Method(variantApi, 0x0600003e, "get_IsAvailable", typeof(bool), true, true);
                disposed = Field(native, 0x0400000f, "disposed", typeof(bool));
                variantField = Field(native, 0x0400000e, "variant", variantType);
                variant = Read(variantField, placement);
                variantDisposed = Field(variantType, 0x04000034, "disposed", typeof(bool));
                Require((string)Method(variantType, 0x06000061, "get_Key", typeof(string), false, true).Invoke(variant, null) ==
                    "byzantine:imperial_garrison" &&
                    IsCallback(Read(Field(variantType, 0x04000032, "Matches", typeof(Func<int, bool>), isReadonly: true), variant), MatchesOrigin, Closure) &&
                    IsCallback(Read(Field(variantType, 0x04000033, "UnitOrigin", typeof(Func<uint, uint>), isReadonly: true), variant), saveOrigin, Closure),
                    "Native Garrison placement variant differs");
                pending = Field(native, 0x0400000c, "pending", typeof(Queue<>).MakeGenericType(requestType), isReadonly: true);
                canPlace = Method(native, 0x0600000d, "CanAfford", typeof(bool), false, true, typeof(int));
                hasBuilding = Method(native, 0x06000011, "HasBuilding", typeof(bool), false, false, typeof(int));
                place = Method(native, 0x0600000e, "RequestPlacement", typeof(bool), false, true,
                    typeof(int), typeof(int), typeof(int));
                isCustom = Method(native, 0x0600000c, "IsLiveCustomOrigin", typeof(bool), false, false, typeof(int), typeof(int));
                VerifyOwner();
            }

            internal bool QueueIsIdle
            {
                get { VerifyOwner(); return ((ICollection)Read(pending, placement)).Count == 0; }
            }

            internal bool CanPlace(int player)
            {
                VerifyOwner();
                return (bool)canPlace.Invoke(placement, new object[] { player });
            }

            internal bool HasBuilding(int player)
            {
                VerifyOwner();
                return (bool)hasBuilding.Invoke(placement, new object[] { player });
            }

            internal bool Request(int x, int y, int player)
            {
                VerifyOwner();
                return (bool)place.Invoke(placement, new object[] { x, y, player });
            }

            internal bool IsCustomOrigin(int global, int player)
            {
                VerifyOwner();
                return (bool)isCustom.Invoke(placement, new object[] { global, player });
            }

            internal bool HasBuildingIdentity(int global)
            {
                VerifyOwner();
                return (bool)isBuilding.Invoke(Store, new object[] { global });
            }

            internal void ReadSavedIdentity(int unit, out string key, out uint origin)
            {
                VerifyOwner();
                object[] arguments = { unit, null, 0 };
                bool found = (bool)tryGetUnit.Invoke(Store, arguments);
                key = found ? (string)arguments[1] : null;
                origin = found ? checked((uint)(int)arguments[2]) : 0;
            }

            private void VerifyOwner() =>
                Require(ReferenceEquals(tick.GetValue(null), retainedTick) &&
                    ReferenceEquals(capturedButton.GetValue(Closure), button) &&
                    ReferenceEquals(capturedAction.GetValue(Closure), action) &&
                    ReferenceEquals(buttonAction.GetValue(button), action) &&
                    ReferenceEquals(actionPlacement.GetValue(action), placement) &&
                    ReferenceEquals(store.GetValue(Closure), Store) &&
                    ReferenceEquals(variantField.GetValue(placement), variant) &&
                    !(bool)disposed.GetValue(placement) && !(bool)variantDisposed.GetValue(variant) &&
                    (bool)isAvailable.Invoke(null, null), "Live paid Garrison placement owner changed");
        }

        private sealed class RecruitmentBinding
        {
            private readonly object owner, session, identityStore;
            private readonly FieldInfo sessions, epoch, ownerSession, ownerDisposed, ownerStore, sessionDisposed, pending;
            private readonly MethodInfo available, canRecruit, request, tryGetOrigin, addReceipt, removeReceipt;
            private readonly Type receiptType, sdkReceiptType;
            private readonly ReceiptReader receipt, sdkReceipt;
            private readonly MethodInfo reservationOffer, offerKey, offerCarrier;

            internal RecruitmentBinding(Module garrison, Module sdk, PlacementBinding placement)
            {
                Type garrisonType = ExactType(garrison, "StrongholdStaticPreview.GarrisonRecruitment");
                Type entryType = ExactType(garrison, garrisonType.FullName + "+Entry");
                Type sdkApi = ExactType(sdk, "ByzantineSdk.GameRecruitmentAPI");
                Type sessionType = ExactType(sdk, sdkApi.FullName + "+RecruitmentSession");
                Type requestType = ExactType(sdk, sessionType.FullName + "+Request");
                Type offerType = ExactType(sdk, "ByzantineSdk.RecruitmentOffer");
                sdkReceiptType = ExactType(sdk, "ByzantineSdk.RecruitmentReservation");
                receiptType = ExactType(garrison, "StrongholdStaticPreview.GarrisonRecruitmentReceipt");
                Type eventsType = ExactType(garrison, "StrongholdStaticPreview.GarrisonRecruitmentEvents");

                sessions = Field(sdkApi, 0x04000087, "sessions", typeof(List<>).MakeGenericType(sessionType), isStatic: true, isReadonly: true);
                epoch = Field(sdkApi, 0x04000086, "epoch", typeof(int), isStatic: true);
                available = Method(sdkApi, 0x060000ab, "get_IsAvailable", typeof(bool), true, true);
                var reserved = Field(sessionType, 0x04000093, "reserved", typeof(Action<>).MakeGenericType(sdkReceiptType), isReadonly: true);
                var matchField = Field(sessionType, 0x04000090, "matchesBuilding", typeof(Func<int, bool>), isReadonly: true);
                var playField = Field(sessionType, 0x04000091, "canPlay", typeof(Func<bool>), isReadonly: true);
                var provider = Field(sessionType, 0x04000092, "provider", typeof(Func<,>).MakeGenericType(offerType, typeof(bool)), isReadonly: true);
                var onReserved = Method(garrisonType, 0x0600007a, "OnReserved", typeof(void), false, false, sdkReceiptType);
                var match = Method(garrisonType, 0x06000075, "IsOrigin", typeof(bool), false, false, typeof(int));
                var ready = Method(garrisonType, 0x06000077, "OfferReady", typeof(bool), false, false, offerType);
                ownerSession = Field(garrisonType, 0x04000070, "session", sessionType);
                ownerDisposed = Field(garrisonType, 0x04000071, "disposed", typeof(bool));
                sessionDisposed = Field(sessionType, 0x04000095, "disposed", typeof(bool));
                ownerStore = Field(garrisonType, 0x0400006d, "identities", placement.Store.GetType(), isReadonly: true);
                identityStore = placement.Store;

                var registered = (IList)Read(sessions, null);
                Require(registered.Count <= 64, "Native recruitment session count exceeds the admitted bound");
                foreach (object candidate in registered)
                {
                    Require(candidate != null && candidate.GetType() == sessionType, "Unexpected native recruitment session type");
                    var callback = (Delegate)Read(reserved, candidate);
                    object target = callback.Target;
                    if (target == null || target.GetType() != garrisonType) continue;
                    Require(session == null && IsCallback(callback, onReserved, target), "Garrison recruitment callback owner is ambiguous");
                    session = candidate;
                    owner = target;
                }
                Require(owner != null &&
                    IsCallback(Read(matchField, session), match, owner) &&
                    IsCallback(Read(provider, session), ready, owner) &&
                    IsCallback(Read(playField, session), placement.CanPlay, null) &&
                    IsCallback(Read(Field(garrisonType, 0x0400006f, "canPlay", typeof(Func<bool>), isReadonly: true), owner), placement.CanPlay, null) &&
                    IsCallback(Read(Field(garrisonType, 0x0400006e, "isGarrison", typeof(Func<int, bool>), isReadonly: true), owner), placement.MatchesOrigin, placement.Closure),
                    "Live paid Garrison recruitment delegates differ");
                pending = Field(sessionType, 0x04000094, "pending", typeof(Queue<>).MakeGenericType(requestType), isReadonly: true);
                canRecruit = Method(garrisonType, 0x06000078, "CanRecruit", typeof(bool), false, false, typeof(int), typeof(string));
                request = Method(garrisonType, 0x06000079, "Request", typeof(bool), false, false, typeof(int), typeof(string), typeof(int));
                tryGetOrigin = Method(sdkApi, 0x060000ae, "TryGetOrigin", typeof(bool), true, true, typeof(int), sdkReceiptType.MakeByRefType());
                reservationOffer = Method(sdkReceiptType, 0x060000a1, "get_Offer", offerType, false, true);
                offerKey = Method(offerType, 0x0600009b, "get_Key", typeof(string), false, true);
                offerCarrier = Method(offerType, 0x0600009c, "get_Carrier", typeof(eChimps), false, true);
                VerifyOffer(garrisonType, entryType, offerType);
                receipt = new ReceiptReader(receiptType, isSdk: false);
                sdkReceipt = new ReceiptReader(sdkReceiptType, isSdk: true);
                Type observerType = typeof(Action<>).MakeGenericType(receiptType);
                addReceipt = Method(eventsType, 0x0600006f, "add_NativePurchaseReserved", typeof(void), true, true, observerType);
                removeReceipt = Method(eventsType, 0x06000070, "remove_NativePurchaseReserved", typeof(void), true, true, observerType);
                EventInfo notification = eventsType.GetEvent("NativePurchaseReserved", Declared);
                Require(notification != null && notification.EventHandlerType == observerType &&
                    Equals(notification.GetAddMethod(), addReceipt) && Equals(notification.GetRemoveMethod(), removeReceipt),
                    "Paid receipt event accessors differ");
                VerifyOwner();
            }

            internal int Epoch
            {
                get { VerifyOwner(); return (int)epoch.GetValue(null); }
            }

            internal bool QueueIsIdle
            {
                get { VerifyOwner(); return ((ICollection)Read(pending, session)).Count == 0; }
            }

            internal bool CanRecruit(int origin)
            {
                VerifyOwner();
                return (bool)canRecruit.Invoke(owner, new object[] { origin, Key });
            }

            internal bool Request(int origin)
            {
                VerifyOwner();
                return (bool)request.Invoke(owner, new object[] { origin, Key, 1 });
            }

            internal IDisposable Observe(object engineLock, Action<object> invoke)
            {
                VerifyOwner();
                Delegate callback = (Delegate)typeof(RecruitmentBinding).GetMethod(nameof(TypedObserver), Declared)
                    .MakeGenericMethod(receiptType).Invoke(null, new object[] { invoke });
                addReceipt.Invoke(null, new object[] { callback });
                return new Observer(engineLock, removeReceipt, callback);
            }

            internal Payment CopyReceipt(object value)
            {
                Require(value != null && value.GetType() == receiptType, "Garrison receipt type differs");
                return receipt.Read(value);
            }

            internal bool TryReadPayment(int slot, out Payment payment)
            {
                VerifyOwner();
                payment = default;
                object[] arguments = { slot, null };
                if (!(bool)tryGetOrigin.Invoke(null, arguments)) return false;
                object value = arguments[1];
                Require(value != null && value.GetType() == sdkReceiptType, "SDK reservation type differs");
                object offer = reservationOffer.Invoke(value, null);
                payment = sdkReceipt.Read(value, (string)offerKey.Invoke(offer, null), (int)(eChimps)offerCarrier.Invoke(offer, null));
                return payment.Unit.Slot == slot;
            }

            private static Action<T> TypedObserver<T>(Action<object> callback) where T : class => value => callback(value);

            private void VerifyOffer(Type garrisonType, Type entryType, Type offerType)
            {
                var find = Method(garrisonType, 0x06000076, "Find", entryType, true, false, typeof(string));
                object entry = find.Invoke(null, new object[] { Key });
                Require(entry != null && entry.GetType() == entryType, "Production Varangian offer is absent");
                object offer = Read(Field(entryType, 0x040000e6, "Offer", offerType, isReadonly: true), entry);
                Require((string)Field(entryType, 0x040000e0, "Key", typeof(string), isReadonly: true).GetValue(entry) == Key &&
                    (int)(eChimps)Field(entryType, 0x040000e2, "Carrier", typeof(eChimps), isReadonly: true).GetValue(entry) == NativeCarrier &&
                    (int)Field(entryType, 0x040000e4, "Gold", typeof(int), isReadonly: true).GetValue(entry) == Gold &&
                    HasNoGoods((UnitGoodCosts)Field(entryType, 0x040000e5, "Goods", typeof(UnitGoodCosts), isReadonly: true).GetValue(entry)) &&
                    !(bool)Method(entryType, 0x060000df, "get_UsesMedium", typeof(bool), false, false).Invoke(entry, null) &&
                    (string)offerKey.Invoke(offer, null) == Key && (int)(eChimps)offerCarrier.Invoke(offer, null) == NativeCarrier &&
                    (int)Method(offerType, 0x0600009e, "get_Gold", typeof(int), false, true).Invoke(offer, null) == Gold &&
                    HasNoGoods((UnitGoodCosts)Method(offerType, 0x0600009f, "get_Goods", typeof(UnitGoodCosts), false, true).Invoke(offer, null)),
                    "Production Varangian offer differs from the gold-only witness");
            }

            private static bool HasNoGoods(UnitGoodCosts cost) =>
                cost.cost1 == eGoods32.STORED_NULL && cost.cost2 == eGoods32.STORED_NULL &&
                cost.cost3 == eGoods32.STORED_NULL && cost.cost4 == eGoods32.STORED_NULL;

            private void VerifyOwner() =>
                Require(((IList)Read(sessions, null)).Contains(session) &&
                    ReferenceEquals(ownerSession.GetValue(owner), session) &&
                    ReferenceEquals(ownerStore.GetValue(owner), identityStore) &&
                    !(bool)ownerDisposed.GetValue(owner) && !(bool)sessionDisposed.GetValue(session) &&
                    (bool)available.Invoke(null, null), "Live paid Garrison recruitment owner changed");

            private sealed class Observer : IDisposable
            {
                private readonly object engineLock;
                private readonly MethodInfo remove;
                private Delegate callback;

                internal Observer(object engineLock, MethodInfo remove, Delegate callback)
                {
                    this.engineLock = engineLock;
                    this.remove = remove;
                    this.callback = callback;
                }

                public void Dispose()
                {
                    lock (engineLock)
                    {
                        if (callback == null) return;
                        remove.Invoke(null, new object[] { callback });
                        callback = null;
                    }
                }
            }
        }

        private sealed class ReceiptReader
        {
            private readonly bool isSdk;
            private readonly MethodInfo unit, unitGlobal, origin, originGlobal, player, gold, stable, key, carrier, medium, sdkGoods;
            private readonly FieldInfo goods;

            internal ReceiptReader(Type type, bool isSdk)
            {
                this.isSdk = isSdk;
                unit = Method(type, isSdk ? 0x060000a2 : 0x0600005e, "get_UnitId", typeof(int), false, true);
                Type globalType = isSdk ? typeof(uint) : typeof(int);
                unitGlobal = Method(type, isSdk ? 0x060000a3 : 0x06000060, "get_UnitGlobalId", globalType, false, true);
                origin = Method(type, isSdk ? 0x060000a4 : 0x06000064, isSdk ? "get_BuildingId" : "get_GarrisonId", typeof(int), false, true);
                originGlobal = Method(type, isSdk ? 0x060000a5 : 0x06000066,
                    isSdk ? "get_BuildingGlobalId" : "get_GarrisonGlobalId", globalType, false, true);
                player = Method(type, isSdk ? 0x060000a6 : 0x06000062, isSdk ? "get_PlayerId" : "get_OwnerPlayerId", typeof(int), false, true);
                gold = Method(type, isSdk ? 0x060000a7 : 0x06000068, "get_GoldPaid", typeof(int), false, true);
                stable = Method(type, isSdk ? 0x060000a9 : 0x0600006a, "get_StableLinked", typeof(bool), false, true);
                if (isSdk)
                    sdkGoods = Method(type, 0x060000a8, "get_GoodsPaid", typeof(IReadOnlyDictionary<eGoods, int>), false, true);
                else
                {
                    key = Method(type, 0x0600005a, "get_UnitKey", typeof(string), false, true);
                    carrier = Method(type, 0x0600005c, "get_NativeCarrier", typeof(eChimps), false, true);
                    medium = Method(type, 0x0600006c, "get_MediumArmorPaid", typeof(int), false, true);
                    goods = Field(type, 0x04000067, "GoodsPaid", typeof(Dictionary<eGoods, int>), isReadonly: true, isPublic: true);
                }
            }

            internal Payment Read(object value, string sdkKey = null, int sdkCarrier = 0)
            {
                int owner = (int)player.Invoke(value, null);
                var originId = new Identity((int)origin.Invoke(value, null), ReadGlobal(originGlobal, value), owner);
                var unitId = new Identity((int)unit.Invoke(value, null), ReadGlobal(unitGlobal, value), owner);
                var bill = (IReadOnlyDictionary<eGoods, int>)(isSdk ? sdkGoods.Invoke(value, null) : goods.GetValue(value));
                return new Payment(originId, unitId, isSdk ? sdkKey : (string)key.Invoke(value, null),
                    isSdk ? sdkCarrier : (int)(eChimps)carrier.Invoke(value, null),
                    (int)gold.Invoke(value, null), bill.Count, isSdk ? 0 : (int)medium.Invoke(value, null),
                    (bool)stable.Invoke(value, null));
            }

            private uint ReadGlobal(MethodInfo getter, object value) =>
                isSdk ? (uint)getter.Invoke(value, null) : checked((uint)(int)getter.Invoke(value, null));
        }

        private sealed class UnitBinding
        {
            private readonly object placement, bridge, engineLock;
            private readonly FieldInfo activePlacement, activeBridge, placementLock, saveRegistered, bridgePlacement, bridgeActive;
            private readonly MethodInfo tryReadTag, variantKey, variantCarrier, variantLoadout;
            private readonly Type variantType;

            internal UnitBinding(Module units, object engineLock)
            {
                this.engineLock = engineLock;
                Type plugin = ExactType(units, "ByzantineUnits.UnitsPlugin");
                Type placementType = ExactType(units, "ByzantineUnits.UnitPlacement");
                Type bridgeType = ExactType(units, "ByzantineUnits.GarrisonReceiptBridge");
                variantType = ExactType(units, "ByzantineUnits.UnitVariant");
                activePlacement = Field(plugin, 0x040003e1, "placement", placementType, isStatic: true);
                activeBridge = Field(plugin, 0x040003f1, "garrisonReceipts", bridgeType, isStatic: true);
                placement = Read(activePlacement, null);
                bridge = Read(activeBridge, null);
                placementLock = Field(placementType, 0x040003c0, "engineLock", typeof(object), isReadonly: true);
                saveRegistered = Field(placementType, 0x040003c6, "saveRegistered", typeof(bool));
                bridgePlacement = Field(bridgeType, 0x040002c6, "placement", placementType, isReadonly: true);
                bridgeActive = Field(bridgeType, 0x040002ce, "active", typeof(bool));
                tryReadTag = Method(placementType, 0x06000315, "TryReadTag", typeof(bool), false, false,
                    typeof(int), typeof(int).MakeByRefType(), variantType.MakeByRefType(),
                    typeof(int).MakeByRefType(), typeof(int).MakeByRefType());
                variantKey = Method(variantType, 0x060002f0, "get_Key", typeof(string), false, true);
                variantCarrier = Method(variantType, 0x060002f7, "get_Chimp", typeof(int), false, true);
                variantLoadout = Method(variantType, 0x060002f1, "get_Loadout", typeof(string), false, true);
                VerifyOwner();
            }

            internal void ReadTag(Identity unit, out string key, out string loadout)
            {
                VerifyOwner();
                key = loadout = null;
                object[] arguments = { unit.Slot, 0, null, 0, 0 };
                if (!(bool)tryReadTag.Invoke(placement, arguments)) return;
                object variant = arguments[2];
                Require(variant != null && variant.GetType() == variantType &&
                    (int)arguments[1] == unit.Global && (int)variantCarrier.Invoke(variant, null) == NativeCarrier,
                    "Actual Units tag does not match the native settled unit");
                key = (string)variantKey.Invoke(variant, null);
                loadout = (string)variantLoadout.Invoke(variant, null);
            }

            private void VerifyOwner() =>
                Require(ReferenceEquals(activePlacement.GetValue(null), placement) &&
                    ReferenceEquals(activeBridge.GetValue(null), bridge) &&
                    ReferenceEquals(placementLock.GetValue(placement), engineLock) &&
                    ReferenceEquals(bridgePlacement.GetValue(bridge), placement) &&
                    (bool)saveRegistered.GetValue(placement) && (bool)bridgeActive.GetValue(bridge),
                    "Live Units receipt and identity owners differ");
        }
    }
}
