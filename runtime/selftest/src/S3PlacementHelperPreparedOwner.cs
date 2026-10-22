using System;
using System.IO;
using System.Threading;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API.LowLevel;

namespace ByzantineSelfTest
{
    // SOURCE PROPOSAL ONLY. It can prepare an inactive detour, but has NO Enable path.
    // Exact installed metadata establishes prepared Original availability. Actual native identity,
    // roundtrip, relocation and coexistence qualification remain pending; nothing is invoked here.
    internal sealed class S3PlacementHelperPreparedOwner
    {
        internal const int EntryRva = 0x7B060;
        private const string NativeSha = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private static readonly byte[] Entry = { 0x40,0x53,0x55,0x56,0x57,0x41,0x56,0x48,0x83,0xEC,0x40,0x33,0xC0,0x49,0x63,0xE8 };
        private static int claimed;
        private static S3PlacementHelperPreparedOwner processRoot;
        private readonly SelfTestRun run;
        private readonly Func<bool> ownershipIsCurrent;
        private readonly bool identityOnly;
        private readonly S3RejectingPlacementScalars rejectingSource;
        private int identityCallbackAttempted;
        private bool identityPointerProbeAttempted; // One bounded diagnostic attempt, including failure.
        internal bool IdentityOnly => identityOnly;
        internal bool IdentityNoCallsOrReads => identityOnly && rejectingSource != null && rejectingSource.Attempts == 0 &&
            System.Threading.Volatile.Read(ref identityCallbackAttempted) == 0 && Forwarder.Calls == 0 &&
            Forwarder.Samples == 0 && Forwarder.FirstNonzero == null && Forwarder.OriginalExceptions == 0;
        internal bool OriginalFactoryDelegateIdentityQualified { get; private set; }
        private readonly DetourHandle<S3PlacementCellNative> handle = new DetourHandle<S3PlacementCellNative>();
        private readonly S3PlacementCellNative callback;
        private HookTransaction transaction;
        private ScanRegion region;
        private NativeDetourBackend backend;
        private NativeDetour<S3PlacementCellNative> nativeHook;
        private S3PlacementCellNative preparedOriginal; // Assigned once; retained, never invoked during preparation.
        internal bool HasCachedPreparedOriginal => preparedOriginal != null; // Not a lifetime/installation assertion.
        internal IntPtr PreparedCallbackEntry { get; private set; }
        internal IntPtr PreparedCallbackPointer { get; private set; }
        internal IntPtr PreparedOriginalEntry { get; private set; }
        internal IntPtr PreparedTrampoline { get; private set; }
        internal int PreparedTrampolineSize { get; private set; }
        internal int PreparedDisplacedByteCount { get; private set; }
        internal DetourScheme PreparedScheme { get; private set; }
        internal IntPtr PreparedPointerSlot { get; private set; }
        internal int PreparedChainDepth { get; private set; }
        internal S3PlacementHelperForwarder Forwarder { get; }
        internal string Status { get; private set; } = "ConstructedInactive";

        private S3PlacementHelperPreparedOwner(SelfTestRun run, IS3PlacementScalarSource bindings,
            Func<bool> receiverLifetimeIsCurrent, Func<bool> ownershipIsCurrent, bool identityOnly)
        {
            this.run = run; this.ownershipIsCurrent = ownershipIsCurrent;
            this.identityOnly = identityOnly; rejectingSource = identityOnly ? (S3RejectingPlacementScalars)bindings : null;
            Forwarder = new S3PlacementHelperForwarder(CallOriginal, bindings, run.EngineLock, receiverLifetimeIsCurrent);
            callback = Forwarder.Forward;
        }

        // ownershipIsCurrent MUST be backed by a separately reviewed live-site/cohort proof.
        // Unknown ownership is refusal; this source does not manufacture that proof from file bytes.
        internal static S3PlacementHelperPreparedOwner PrepareOnly(SelfTestRun run,
            S3PlacementScalarBindings bindings, Func<bool> receiverLifetimeIsCurrent, Func<bool> ownershipIsCurrent)
        {
            if (run == null || run.EngineLock == null || !Monitor.IsEntered(run.EngineLock) ||
                run.Decision.Mode != GuardMode.Active || run.Decision.Scenario != "S3" ||
                run.Decision.GraphicsStartup || !S3EconomicContract.PrefabDiagnosticSingleCall ||
                bindings == null || receiverLifetimeIsCurrent == null || !receiverLifetimeIsCurrent() ||
                ownershipIsCurrent == null || !ownershipIsCurrent())
                throw new InvalidOperationException("The owned diagnostic S3 boundary and current site ownership are required.");
            return PrepareOwned(run, bindings, receiverLifetimeIsCurrent, ownershipIsCurrent, false);
        }

        // Separate boot-only identity admission. It cannot resolve a getter or admit capture.
        internal static S3PlacementHelperPreparedOwner PrepareIdentityOnly(SelfTestRun run, S3PreparedIdentityAuthority authority)
        {
            if (run == null || run.EngineLock == null || !Monitor.IsEntered(run.EngineLock) ||
                run.Decision.Mode != GuardMode.Active || run.Decision.Scenario != "S0" ||
                run.Decision.GraphicsStartup || !run.Decision.S3PreparedProbe || authority == null || !authority.Owns(run) || !authority.IsCurrent())
                throw new InvalidOperationException("The exact guarded prepare-only cohort and preimage are required.");
            return PrepareOwned(run, new S3RejectingPlacementScalars(), S3RejectingPlacementScalars.NeverRead, authority.IsCurrent, true);
        }

        private static S3PlacementHelperPreparedOwner PrepareOwned(SelfTestRun run, IS3PlacementScalarSource bindings,
            Func<bool> receiverLifetimeIsCurrent, Func<bool> ownershipIsCurrent, bool identityOnly)
        {
            if (Interlocked.CompareExchange(ref claimed, 1, 0) != 0)
                throw new InvalidOperationException("This private process already claimed its one helper observer preparation.");
            var owner = new S3PlacementHelperPreparedOwner(run, bindings, receiverLifetimeIsCurrent, ownershipIsCurrent, identityOnly);
            processRoot = owner; // Before native preparation; failed and prepared owners stay rooted until process exit.
            try { owner.Prepare(); }
            catch { owner.Status = "PreparationFaultRetainedInactive"; throw; }
            return owner;
        }

        private void Prepare()
        {
            string native = Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            if (Evidence.Sha256File(native) != NativeSha) throw new InvalidOperationException("Audited native image differs.");
            RequireLoaded(typeof(HookTransaction), "RedBird.X64", "e085b83b2b87b5d2142c980090d8d9ec616a90a443bd125c17b41e0bb47a44eb");
            RequireLoaded(typeof(ScanRegion), "RedBird.Core", "ee4b036c486077f7d8898ae054f124edde73e6ae1a059e8991c361e2b720d29f");
            RequireLoaded(typeof(DetourHandle<S3PlacementCellNative>), "RedBird.Abstractions", "339cece116f66f59ecc7da5e9a5c0b2dfe24f4e7a5e7efc005864fa77c027a1e");
            RequireLoaded(typeof(NativeDetourBackend), "RedBird.Backends.NativeX64", "0843dd4c381a3e77dd6d8b51d5ccf95465b3fb49bfdf2980f39a212d774aadb0");
            IntPtr module = IntPtr.Zero;
            CrusaderLibrary.OnLibraryLoadedDelegate capture = c => module = c.ModuleHandle;
            try { CrusaderLibrary.Instance.LibraryLoaded += capture; }
            finally { CrusaderLibrary.Instance.LibraryLoaded -= capture; }
            if (module == IntPtr.Zero) throw new InvalidOperationException("Qualified loaded native module is unavailable.");
            region = ScanRegion.FromModule(module, "S3 helper observer prepared-only");
            ulong address = checked(unchecked((ulong)module.ToInt64()) + EntryRva);
            if (region.BaseAddress != unchecked((ulong)module.ToInt64()) ||
                checked((ulong)region.Length) < checked((ulong)EntryRva + (ulong)Entry.Length))
                throw new InvalidOperationException("Native module region differs.");
            RequireEntry(address);
            backend = new NativeDetourBackend(new NativeDetourOptions
            {
                SuspendThreadsDuringPatch = false, Chaining = HookChainingPolicy.Refuse,
                FollowJumps = false, FollowCalls = false,
            });
            transaction = new HookTransaction(region, null, new HookTransactionOptions
            {
                InstallOnCommit = false, OwnsHooks = true, FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = backend,
            });
            transaction.AddDetour(handle, HookTarget.FromAddress(address), callback,
                "S3PlacementHelperObserver.PreparedOnly");
            CommitResult result = transaction.Commit();
            if (!result.IsCompleteSuccess || result.Failures.Count != 0)
                throw new InvalidOperationException("Helper detour preparation had a failure.");
            CapturePreparedOriginal(address);
            RequireEntry(address);
            // No Original invocation or Enable/Disable/Dispose/free path is part of this proposal.
            Status = "PreparedInactiveOriginalCachedNativeIdentityStillUnqualified";
        }

        private void CapturePreparedOriginal(ulong address)
        {
            if (preparedOriginal != null || nativeHook != null)
                throw new InvalidOperationException("Prepared Original may be captured only once.");
            var published = handle.Require();
            if (backend == null || backend.GetType() != typeof(NativeDetourBackend) ||
                published == null || published.GetType() != typeof(NativeDetour<S3PlacementCellNative>))
                throw new InvalidOperationException("Unexpected concrete native detour backend or hook.");
            var concrete = (NativeDetour<S3PlacementCellNative>)published;
            RequirePreparedPublication(concrete, address);
            if (!handle.TryGetOriginal(out S3PlacementCellNative candidate) || candidate == null)
                throw new InvalidOperationException("Prepared typed Original was not published.");
            S3PlacementCellNative fromHandle = handle.Original;
            S3PlacementCellNative fromNative = concrete.Original;
            if (!ReferenceEquals(candidate, fromHandle) || !ReferenceEquals(fromHandle, fromNative))
                throw new InvalidOperationException("Prepared Original caches do not identify the same delegate.");

            // The four-argument registration leaves the intermediary null; use only audited PUBLIC relationships.
            IntPtr callbackEntry = System.Runtime.InteropServices.Marshal.GetFunctionPointerForDelegate(callback);
            IntPtr hookEntry = concrete.HookEntryPointAddress;
            IntPtr originalEntry = concrete.OriginalEntryPointAddress;
            IntPtr trampoline = concrete.TrampolineAddress;
            int trampolineSize = concrete.TrampolineSize, displaced = concrete.DisplacedByteCount;
            DetourScheme scheme = concrete.Scheme;
            IntPtr pointerSlot = concrete.PointerSlot;
            int chainDepth = concrete.ChainDepth;
            if (callbackEntry == IntPtr.Zero || hookEntry != callbackEntry || originalEntry == IntPtr.Zero ||
                trampoline == IntPtr.Zero || originalEntry != trampoline || originalEntry == callbackEntry ||
                trampolineSize <= 0 || displaced <= 0)
                throw new InvalidOperationException("Null-intermediary callback/Original/trampoline relationships differ.");
            RequirePreparedPublication(concrete, address);
            if (concrete.HookEntryPointAddress != hookEntry || concrete.OriginalEntryPointAddress != originalEntry ||
                concrete.TrampolineAddress != trampoline || concrete.TrampolineSize != trampolineSize ||
                concrete.DisplacedByteCount != displaced || concrete.Scheme != scheme ||
                concrete.PointerSlot != pointerSlot || concrete.ChainDepth != chainDepth)
                throw new InvalidOperationException("Prepared public-property readback changed.");

            nativeHook = concrete;
            preparedOriginal = candidate; // The sole assignment; no handle/cache lookup on the forwarding path.
            PreparedCallbackEntry = hookEntry; PreparedOriginalEntry = originalEntry; PreparedTrampoline = trampoline;
            PreparedCallbackPointer = callbackEntry;
            PreparedTrampolineSize = trampolineSize; PreparedDisplacedByteCount = displaced;
            PreparedScheme = scheme; PreparedPointerSlot = pointerSlot; PreparedChainDepth = chainDepth;
            // No GetFunctionPointerForDelegate(candidate), invocation, mapping or relocation claim.
        }

        private void RequirePreparedPublication(NativeDetour<S3PlacementCellNative> concrete, ulong address)
        {
            if (!Monitor.IsEntered(run.EngineLock) || !ownershipIsCurrent() || !handle.Success || handle.Failure != null ||
                !ReferenceEquals(handle.Hook, concrete) || !ReferenceEquals(handle.Require(), concrete) ||
                concrete.State != HookState.Prepared || concrete.IsInstalled || handle.IsInstalled ||
                handle.ResolvedAddress != address || concrete.TargetAddress != address)
                throw new InvalidOperationException("Prepared publication/state/target identity is stale or unknown.");
        }

        private void RequireEntry(ulong address)
        {
            if (!Monitor.IsEntered(run.EngineLock) || !ownershipIsCurrent())
                throw new InvalidOperationException("Helper site ownership changed or is unknown.");
            var live = new byte[Entry.Length];
            System.Runtime.InteropServices.Marshal.Copy(new IntPtr(unchecked((long)address)), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++) if (live[i] != Entry[i])
                throw new InvalidOperationException("Helper entry already changed; no hook chaining or adoption permitted.");
        }

        private static void RequireLoaded(Type type, string name, string hash)
        {
            var assembly = type.Assembly;
            if (assembly.GetName().Name != name || string.IsNullOrEmpty(assembly.Location) || Evidence.Sha256File(assembly.Location) != hash)
                throw new InvalidOperationException("Prepared observer dependency differs: " + name);
        }

        internal void QualifyIdentityOnlyDelegateFactory()
        {
            if (!identityOnly || preparedOriginal == null || nativeHook == null || OriginalFactoryDelegateIdentityQualified || identityPointerProbeAttempted)
                throw new InvalidOperationException("A fresh prepare-only owner is required for pointer qualification.");
            RequirePreparedPublication(nativeHook, nativeHook.TargetAddress);
            identityPointerProbeAttempted = true;
            IntPtr first = System.Runtime.InteropServices.Marshal.GetFunctionPointerForDelegate(preparedOriginal);
            var roundtrip = System.Runtime.InteropServices.Marshal.GetDelegateForFunctionPointer<S3PlacementCellNative>(PreparedOriginalEntry);
            IntPtr second = System.Runtime.InteropServices.Marshal.GetFunctionPointerForDelegate(roundtrip);
            // Exact pinned RedBird construction made cached Original from this public entry;
            // make a fresh public factory request. Compare delegate semantics, never
            // reinterpret a Mono unmanaged-callable wrapper address as the native trampoline.
            bool factoryIdentity = S3PreparedIdentityPolicy.SameSingleCastDelegate(typeof(S3PlacementCellNative), preparedOriginal, roundtrip);
            run.Ev.Json("type", "s3-original-pointer-roundtrip", "attempt", 1,
                "native_original_entry", PointerHex(PreparedOriginalEntry), "trampoline", PointerHex(PreparedTrampoline),
                "callback_entry", PointerHex(PreparedCallbackEntry), "cached_delegate_marshal_entry", PointerHex(first),
                "fresh_delegate_marshal_entry", PointerHex(second), "cached_matches_native", first == PreparedOriginalEntry,
                "fresh_matches_native", second == PreparedOriginalEntry, "marshal_entries_equal", first == second,
                "delegate_reference_equal", ReferenceEquals(preparedOriginal, roundtrip),
                "delegate_value_equal", preparedOriginal.Equals(roundtrip),
                "method_value_equal", preparedOriginal.Method.Equals(roundtrip.Method),
                "target_reference_equal", ReferenceEquals(preparedOriginal.Target, roundtrip.Target),
                "cached_invocation_count", preparedOriginal.GetInvocationList().Length,
                "fresh_invocation_count", roundtrip.GetInvocationList().Length,
                "factory_delegate_identity_qualified", factoryIdentity, "reverse_pointer_native_identity_claimed", false,
                "cached_delegate_identity", DescribeDelegate(preparedOriginal), "fresh_delegate_identity", DescribeDelegate(roundtrip),
                "no_calls_or_reads", IdentityNoCallsOrReads, "qualification_contract", "pinned-factory-and-singlecast-public-delegate-identity");
            if (!factoryIdentity || !IdentityNoCallsOrReads)
                throw new InvalidOperationException("Actual Mono prepared Original factory delegate identity differs.");
            RequirePreparedPublication(nativeHook, nativeHook.TargetAddress);
            OriginalFactoryDelegateIdentityQualified = true;
            GC.KeepAlive(roundtrip); // No invocation of either delegate.
        }

        private static string PointerHex(IntPtr pointer) => unchecked((ulong)pointer.ToInt64()).ToString("x");

        private static string DescribeDelegate(Delegate value)
        {
            // Public metadata only: never obtain a MethodHandle function pointer, invoke the
            // delegate/target, read private Mono fields, or inspect code at an unqualified address.
            try
            {
                var method = value.Method;
                string identity = value.GetType().AssemblyQualifiedName + "|method=" + method.Name +
                    "|declaring=" + method.DeclaringType?.FullName + "|module=" + method.Module.Name +
                    "|mvid=" + method.Module.ModuleVersionId + "|static=" + method.IsStatic +
                    "|target=" + (value.Target == null ? "null" : value.Target.GetType().FullName);
                return identity.Length <= 1024 ? identity : identity.Substring(0, 1024);
            }
            catch (Exception ex) { return "public_metadata_unavailable:" + ex.GetType().Name; }
        }

        internal void RequireIdentityStillPrepared()
        {
            if (!identityOnly || nativeHook == null || !IdentityNoCallsOrReads || !OriginalFactoryDelegateIdentityQualified)
                throw new InvalidOperationException("Prepared identity-only readback is incomplete.");
            RequirePreparedPublication(nativeHook, checked(region.BaseAddress + EntryRva));
            if (nativeHook.HookEntryPointAddress != PreparedCallbackEntry || nativeHook.OriginalEntryPointAddress != PreparedOriginalEntry ||
                nativeHook.TrampolineAddress != PreparedTrampoline || nativeHook.TrampolineSize != PreparedTrampolineSize ||
                nativeHook.DisplacedByteCount != PreparedDisplacedByteCount || nativeHook.ChainDepth != PreparedChainDepth ||
                nativeHook.Scheme != PreparedScheme || nativeHook.PointerSlot != PreparedPointerSlot)
                throw new InvalidOperationException("Prepared public identity changed after mapping readback.");
        }

        private int CallOriginal(IntPtr receiver, int id, int player, int mapper, int argument5)
        {
            if (identityOnly)
            {
                Interlocked.Exchange(ref identityCallbackAttempted, 1);
                throw new InvalidOperationException("A prepare-only callback must never run; Original is not invoked.");
            }
            S3PlacementCellNative call = preparedOriginal;
            if (call == null) throw new InvalidOperationException("Prepared Original has not been captured.");
            return call(receiver, id, player, mapper, argument5);
        }

        internal void RetireCapture()
        {
            if (!Monitor.IsEntered(run.EngineLock)) throw new InvalidOperationException("Retirement needs the owned boundary.");
            Forwarder.Stop();
            Status = "CaptureOffPreparedOwnerRetainedUntilProcessExit";
            // Managed depth0 would not prove native quiescence. Retain callback/handle/region/transaction.
        }
    }
}
