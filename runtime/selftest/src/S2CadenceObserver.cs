// Test-only, default off. P2 lifetime: never release this owner after an Enable attempt.
// One observation point records the native cadence comparison, not displacement or writer history.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Assembly;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Context;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed class S2CadenceSubject
    {
        internal int UnitId, Chimp;
        internal uint Global;
        internal S2UnitInput Input;
    }

    internal sealed unsafe class S2CadenceObserver
    {
        internal const string SetupCheck = "S2 native cadence observer qualification and activation";
        private const int Site = 0x184229, Span = 15, MaxUnits = 32, PerUnit = 6000, PostGuardRva = 0x18421A;
        private const long PacketBudget = 24L * 1024 * 1024, NativeCodeBudget = 4L * 1024 * 1024, ExportBudget = 128L * 1024 * 1024;
        // Additional ceilings: managed bookkeeping/drain 4 MiB, owner native CODE reservations 4 MiB.
        // Runtime/Marshal thunk/JIT native costs are UNKNOWN and remain under the overall Job cap.
        private const string NativeSha = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private static readonly byte[] Original = { 0x41,0x8B,0x88,0xAC,0x09,0,0,0x3B,0xD0,0x0F,0x8E,0x5A,0x07,0,0 };
        private static readonly byte[] PreGuard = { 0x4C,0x63,0x0D,0xCB,0xC0,0x7A,0,0x4D,0x69,0xC1,0x90,0x04,0,0,0x4C,0x03,0xC3 };
        private static readonly byte[] PostGuard = { 0x03,0xC8,0x41,0x0F,0xBF,0x80,0x4C,0x07,0,0,0x41,0x2B,0xD2,0x03,0xC1,0x41,0x8B,0x88,0xAC,0x09,0,0,0x3B,0xD0,0x0F,0x8E,0x5A,0x07,0,0,0x41,0x89,0x88,0xA8,0x09,0,0 };
        private static int _claimed;
        private static S2CadenceObserver _processRoot; // Deliberately retained until this private process exits.
        private readonly object _gate, _sampleSync;
        private readonly SelfTestRun _run;
        private readonly S2CadenceSubject[] _subjects;
        private readonly GameUnitManagerAPI _units;
        private readonly string _hookName;
        private S2PreparedStubQualifier _qualifier;
        private S2PreparedStubReadout _preparedReadout;
        private ContextHookDelegate _callback;
        private HookHandle<X64InlineHook> _handle;
        private X64InlineHook _hook;
        private HookTransaction _transaction;
        private ScanRegion _region;
        private IntPtr _module;
        private byte[] _installed;
        private S2CadencePacket[] _packets;
        private int[] _byId, _counts;
        private bool[] _overflow;
        private volatile bool _capture;
        private int _depth, _faults, _firstFault, _leg = -1, _generation, _tick = -1, _simTick = -1;
        private long _sequence, _exportBytes;
        private bool _drained = true, _retired, _enableAttempted;
        internal bool Started { get; private set; }
        internal string Status { get; private set; } = "Constructed";
        internal string StartReason { get; private set; }
        internal bool QualificationNeeded { get; private set; }
        internal bool ExitRequested => Volatile.Read(ref _faults) != 0;

        private S2CadenceObserver(SelfTestRun run, object sampleSync, S2CadenceSubject[] subjects)
        {
            _run = run; _gate = run.EngineLock; _sampleSync = sampleSync; _subjects = subjects;
            _units = GameUnitManagerAPI.Instance;
            _hookName = "S2CadenceObserver." + run.Decision.RunId;
            _callback = ctx =>
            {
                int depth = Interlocked.Increment(ref _depth);
                try
                {
                    // Guard EVERY managed callback path before pointer access or selected/inert filtering.
                    if (!Monitor.IsEntered(_gate)) { Fault(2); return; }
                    if (depth != 1) { Fault(3); return; }
                    if (!_capture) return;
                    Observe(ctx.Pointer);
                }
                catch { Fault(8); } // Never format/log/throw through native.
                finally { if (Interlocked.Decrement(ref _depth) < 0) Fault(9); }
            };
        }

        internal static S2CadenceObserver Start(SelfTestRun run, object sampleSync, S2CadenceSubject[] subjects, out string why)
        {
            why = null;
            if (run.Decision.Mode != GuardMode.Active || !run.Decision.S2CadenceObserver ||
                run.Decision.Scenario != "S2" || run.Decision.GraphicsStartup || run.EngineLock == null)
            { why = "the complete guarded batch S2 opt-in and simulation lock are required"; return null; }
            lock (run.EngineLock)
            {
                if (Interlocked.CompareExchange(ref _claimed, 1, 0) != 0)
                { why = "this private process has already claimed its one observer attempt"; return null; }
                var owner = new S2CadenceObserver(run, sampleSync, subjects);
                _processRoot = owner; // Before any prepare/publication/Enable; includes failed owners.
                try
                {
                    owner.PrepareAndEnable();
                }
                catch (Exception ex)
                {
                    owner.StartReason = ex.GetType().Name + ": " + ex.Message;
                    owner.Fault(1);
                    owner.Status = owner._enableAttempted ? "UnknownActivationRetained" : "PreparationFaultRetained";
                    owner.CleanupBeforeEnable();
                }
                why = owner.StartReason;
                return owner;
            }
        }

        private void PrepareAndEnable()
        {
            if (!Monitor.IsEntered(_gate)) throw new InvalidOperationException("observer preparation without L");
            if (_subjects == null || _subjects.Length == 0 || _subjects.Length > MaxUnits)
                throw new InvalidOperationException("selected manifest must contain 1..32 subjects");
            if (!ScenarioS1.CheckLayout(out string layout)) throw new InvalidOperationException(layout);
            if (Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_PathPlanRelated1)).ToInt32() != 0xF0 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AliveTicks1)).ToInt32() != 0x34C ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AliveTicks2)).ToInt32() != 0x350)
                throw new InvalidOperationException("cadence named-field layout differs");
            string native = Path.Combine(_run.GameRoot, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            if (Evidence.Sha256File(native) != NativeSha) throw new InvalidOperationException("native FBCB fingerprint differs");
            RequireLoadedDependencies(); // Exact source/decoder/logger authority before any hook construction.
            long codeReservationCharge = S2PreparedStubReadout.NativeCodeReservationChargeBytes;
            if (codeReservationCharge <= 0 || codeReservationCharge > NativeCodeBudget)
                throw new InvalidOperationException("source-qualified owner code charge exceeds native-code allowance");

            long packetBytes = checked((long)Marshal.SizeOf(typeof(S2CadencePacket)) * _subjects.Length * PerUnit + 64);
            if (packetBytes > PacketBudget) throw new InvalidOperationException("packet storage exceeds admitted 24 MiB");
            _packets = new S2CadencePacket[checked(_subjects.Length * PerUnit)];
            _counts = new int[_subjects.Length]; _overflow = new bool[_subjects.Length];
            _byId = new int[ushort.MaxValue + 1];
            for (int i = 0; i < _byId.Length; i++) _byId[i] = -1;
            for (int i = 0; i < _subjects.Length; i++)
            {
                var s = _subjects[i];
                if (s.UnitId <= 0 || s.UnitId > ushort.MaxValue || s.Global == 0 || s.Input == null || _byId[s.UnitId] >= 0)
                    throw new InvalidOperationException("invalid or duplicate selected unit identity");
                _byId[s.UnitId] = i;
            }
            CrusaderLibrary.OnLibraryLoadedDelegate capture = context => _module = context.ModuleHandle;
            try { CrusaderLibrary.Instance.LibraryLoaded += capture; }
            finally { CrusaderLibrary.Instance.LibraryLoaded -= capture; }
            if (_module == IntPtr.Zero) throw new InvalidOperationException("public loaded module handle unavailable");
            _region = ScanRegion.FromModule(_module, "S2 temporary cadence observer (owned live region)");
            if (_region.BaseAddress != unchecked((ulong)_module.ToInt64()) || checked((ulong)_region.Length) < checked((ulong)PostGuardRva + (ulong)PostGuard.Length))
                throw new InvalidOperationException("owned module region differs");
            RequireLiveGuards();
            _handle = new HookHandle<X64InlineHook>();
            _qualifier = new S2PreparedStubQualifier(_hookName, _region.BaseAddress);
            _transaction = new HookTransaction(_region, _qualifier, new HookTransactionOptions
            {
                InstallOnCommit = false, OwnsHooks = true, FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }),
            });
            _transaction.AddContextHook(_handle, HookTarget.FromAddress(Address(Site)), _callback,
                new ContextHookOptions { HookSize = Span, Registers = X64SmartCPUContextRegs.All,
                    Placement = OverwrittenInstructionPlacement.AfterCallback, ErrorMode = CallbackErrorMode.LogAndContinue }, _hookName);
            CommitResult result = _transaction.Commit();
            if (!result.IsCompleteSuccess) throw new InvalidOperationException("context preparation incomplete: " + result);
            _hook = _handle.Require(); // Actual published context hook, not a typed detour Original.
            if (_hook == null || _handle.ResolvedAddress != Address(Site) ||
                _hook.DisplacedByteCount != Span || _handle.IsInstalled || _hook.State != HookState.Prepared)
                throw new InvalidOperationException("context preparation/publication differs: " + result);
            bool qualified = _qualifier.TryQualifyPrepared(_hook, out _preparedReadout, out string qualificationWhy);
            if (qualified && (_preparedReadout == null || !_preparedReadout.CallbackExecutableMappingObserved))
            { qualified = false; qualificationWhy = "actual callback executable mapping was not observed"; _preparedReadout = null; }
            SavePreparedReadout(qualified, qualificationWhy);
            if (!qualified)
            {
                QualificationNeeded = true; Status = "PreparedQualificationNeeded";
                StartReason = "actual prepared stub rejected: " + qualificationWhy;
                CleanupBeforeEnable();
                return;
            }
            _installed = ExpectedEntry(_hook.StubAddress); // Derive BEFORE Enable; never adopt arbitrary live bytes.
            RequireLiveGuards();
            _enableAttempted = true; // From this point NO Dispose/free/root release, including Enable throwing.
            _hook.Enable();
            if (!_handle.IsInstalled || _hook.DisplacedByteCount != Span || !Equal(ReadBytes(Site, Span), _installed))
                throw new InvalidOperationException("unknown context activation state");
            Started = true; Status = "InstalledCaptureOff";
        }

        // X64InlineHook.Enable in pinned e085b83b writes FF25+zero rel32+StubAddress64+NOP padding.
        private static byte[] ExpectedEntry(IntPtr stub)
        {
            ulong address = unchecked((ulong)stub.ToInt64());
            if (address == 0) throw new InvalidOperationException("prepared stub address is zero");
            var expected = new byte[Span]; expected[0] = 0xFF; expected[1] = 0x25; expected[14] = 0x90;
            for (int i = 0; i < 8; i++) expected[6 + i] = (byte)(address >> (8 * i));
            return expected;
        }

        private void RequireLoadedDependencies()
        {
            RequireLoaded(typeof(X64InlineHook), "RedBird.X64", "e085b83b2b87b5d2142c980090d8d9ec616a90a443bd125c17b41e0bb47a44eb");
            RequireLoaded(typeof(ScanRegion), "RedBird.Core", "ee4b036c486077f7d8898ae054f124edde73e6ae1a059e8991c361e2b720d29f");
            RequireLoaded(typeof(HookHandle<X64InlineHook>), "RedBird.Abstractions", "339cece116f66f59ecc7da5e9a5c0b2dfe24f4e7a5e7efc005864fa77c027a1e");
            RequireLoaded(typeof(NativeDetourBackend), "RedBird.Backends.NativeX64", "0843dd4c381a3e77dd6d8b51d5ccf95465b3fb49bfdf2980f39a212d774aadb0");
            RequireLoaded(typeof(Iced.Intel.Decoder), "Iced", "cc915d1c2e7be60933c5b129842ca3d08d1fe3cda6c6d6ade8824dcdde16191f");
            RequireLoaded(typeof(Microsoft.Extensions.Logging.ILoggerFactory), "Microsoft.Extensions.Logging.Abstractions", "2ffe4217a536b447ba35ca5b6ad79b3a43dd3041dab07b266615780786a33c17");
        }

        private void RequireLoaded(Type publicType, string name, string sha)
        {
            var assembly = publicType.Assembly;
            if (assembly.GetName().Name != name || string.IsNullOrEmpty(assembly.Location) || Evidence.Sha256File(assembly.Location) != sha)
                throw new InvalidOperationException("prepared-stub dependency source pin differs: " + name);
            _run.Ev.Json("type", "s2-prepared-dependency", "name", name, "sha256", sha);
        }

        private void SavePreparedReadout(bool qualified, string why)
        {
            var raw = _qualifier.RawReadback; // Available after bounded read even if final join/grammar rejects.
            if (raw != null)
            {
                byte[] bytes = raw.CodeBytes;
                if (bytes == null || bytes.Length <= 0 || bytes.Length > S2PreparedStubQualifier.MaxCodeBytes || _exportBytes + bytes.Length > ExportBudget)
                    throw new InvalidOperationException("prepared code evidence bound differs");
                string path = _run.Ev.PathOf("s2-cadence-prepared.bin");
                using (var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read))
                    stream.Write(bytes, 0, bytes.Length);
                _exportBytes += bytes.Length;
                if (Evidence.Sha256File(path) != raw.CodeSHA256)
                    throw new IOException("prepared raw evidence hash differs");
                _run.Ev.Json("type", "s2-prepared-stub", "qualified", qualified, "why", why,
                    "stub_address", raw.StubAddress, "code_length", raw.CodeLength, "code_sha256", raw.CodeSHA256,
                    "callback_identity_independently_proven", S2PreparedStubReadout.CallbackIdentityIndependentlyProven,
                    "owner_native_code_source_charge", S2PreparedStubReadout.NativeCodeReservationChargeBytes,
                    "runtime_thunk_jit_native_bytes", S2PreparedStubReadout.RuntimeThunkJitNativeBytes,
                    "expected_taken_target", Address(0x184992), "expected_normal_target", Address(0x184238));
            }
            else _run.Ev.Json("type", "s2-prepared-stub", "qualified", false, "why", why, "raw_readback_available", false);
            if (qualified)
            {
                if (raw == null || _preparedReadout == null || !ReferenceEquals(raw.CodeBytes, _preparedReadout.CodeBytes))
                    throw new InvalidOperationException("qualified readout does not join actual raw evidence");
                _run.Ev.Json("type", "s2-prepared-stub-resolved", "callback_address", _preparedReadout.CallbackAddress,
                    "taken_target", _preparedReadout.TakenTarget, "normal_target", _preparedReadout.NormalTarget,
                    "callback_executable_mapping_observed", _preparedReadout.CallbackExecutableMappingObserved,
                    "callback_identity", "source-backed guarded context delegate; not independently joined to user thunk");
            }
        }

        internal void Anchor(int tick, int simTick) { _tick = tick; _simTick = simTick; }

        internal void BeginLeg(int leg)
        {
            if (!Monitor.IsEntered(_gate)) throw new InvalidOperationException("cadence leg without L");
            if (!Started || _retired || ExitRequested || !_drained) throw new InvalidOperationException("cadence owner cannot arm this leg");
            Array.Clear(_counts, 0, _counts.Length); Array.Clear(_overflow, 0, _overflow.Length);
            _leg = leg; _generation++; _drained = false; _capture = true;
        }

        internal void StopCapture()
        {
            if (!Monitor.IsEntered(_gate)) throw new InvalidOperationException("cadence stop without L");
            _capture = false;
        }

        private void Observe(X64SmartCPUContext* context)
        {
            if (context == null) { Fault(4); return; }
            long slot = unchecked((long)context->R9);
            if (slot <= 0 || slot > ushort.MaxValue) { Fault(5); return; }
            int index = _byId[(int)slot];
            if (index < 0) return;
            var subject = _subjects[index];
            if (_units.GetCurrentContextUnitId() != slot || !_units.TryGetUnitById((int)slot, out GameUnit* unit) || unit == null ||
                context->R8 > ulong.MaxValue - 0x65C || unchecked((ulong)unit) != context->R8 + 0x65C ||
                unit->r_GlobalId != subject.Global || unit->r_AliveState != AliveState.IsAlive || (int)unit->r_UnitChimp != subject.Chimp)
            { Fault(6); return; }
            int count = _counts[index];
            if (count >= PerUnit) { _overflow[index] = true; Fault(7); return; }
            _packets[index * PerUnit + count] = new S2CadencePacket
            {
                Sequence = ++_sequence, Tick = _tick, SimTick = _simTick, Leg = _leg, Generation = _generation,
                UnitId = subject.UnitId, Global = subject.Global, D348 = unchecked((short)unit->r_CurrentSpeed),
                Delay = unchecked((short)unit->r_CurrentSpeed2), Bonus = unchecked((short)unit->r_SpeedBonus),
                PathTerm = unchecked((short)unit->r_PathPlanRelated1), Current = unchecked((int)unit->r_AliveTicks2),
                Prior = unchecked((int)unit->r_AliveTicks1), Threshold = unchecked((int)context->RAX), Elapsed = unchecked((int)context->RDX),
                Ai = unit->r_AIState, PathFlags = unit->r_PathPlanStateBitFlags, PathIdx = unit->r_CurrentPathPlanIndex,
                PathLen = unit->r_PathPlanLength, Substep = unit->r_MovementSubstep,
                TileX = unit->r_CurrentTilePositionX, TileY = unit->r_CurrentTilePositionY, Walk408 = ((byte*)unit)[0x408],
            };
            _counts[index] = count + 1;
        }

        private void Fault(int reason)
        {
            _capture = false;
            Interlocked.CompareExchange(ref _firstFault, reason, 0);
            // Saturating fault count; counters cannot wrap silently on an unexpected caller loop.
            int old;
            do { old = Volatile.Read(ref _faults); if (old == int.MaxValue) return; }
            while (Interlocked.CompareExchange(ref _faults, old + 1, old) != old);
        }

        internal void Drain(Evidence ev)
        {
            lock (_gate)
            lock (_sampleSync)
            {
                _capture = false;
                if (_drained || _packets == null) return;
                bool exported = false;
                try
                {
                    string path = ev.PathOf("s2-cadence-leg" + _leg.ToString(CultureInfo.InvariantCulture) + ".csv");
                    using (var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read))
                    using (var writer = new StreamWriter(stream, new UTF8Encoding(false), 4096) { NewLine = "\n" })
                    {
                        WriteLine(writer, S2CadenceAnalysis.CsvHeader);
                        var row = new StringBuilder(384);
                        for (int i = 0; i < _subjects.Length; i++)
                            for (int j = 0; j < _counts[i]; j++)
                            { row.Clear(); S2CadenceAnalysis.AppendCsv(row, _packets[i * PerUnit + j]); WriteLine(writer, row.ToString()); }
                    }
                    exported = true;
                }
                catch (Exception ex) { Fault(10); ev.Note("S2 native cadence export incomplete: " + ex.Message); }
                for (int i = 0; i < _subjects.Length; i++)
                {
                    var s = _subjects[i];
                    var result = S2CadenceAnalysis.Leg(_packets, i * PerUnit, _counts[i], s.UnitId, s.Global,
                        _leg, _generation, _overflow[i], Volatile.Read(ref _faults), exported);
                    s.Input.CadenceLegs.Add(result);
                    string check = "S2 consumed cadence observations u" + s.UnitId + " leg " + _leg;
                    if (result.Complete) ev.Pass(check, result.Detail);
                    else ev.Skip(check, result.Detail);
                    ev.BzQuiet("counter", "topic", "s2-native-cadence", "unit", s.UnitId, "global", s.Global,
                        "key", s.Input.Key ?? "stock", "leg", _leg, "generation", _generation, "decisions", result.Count,
                        "wait", result.Wait, "step_attempt_eligible", result.Eligible, "mismatches", result.Mismatches,
                        "counter_gaps", result.CounterGaps, "faults", _faults, "first_fault", _firstFault,
                        "overflow", result.Overflow, "export_complete", exported, "complete", result.Complete,
                        "claim", "observed cadence only; no displacement/writer-history/gait claim");
                }
                _drained = true;
            }
        }

        private void WriteLine(StreamWriter writer, string line)
        {
            int bytes = checked(Encoding.UTF8.GetByteCount(line) + 1);
            if (_exportBytes + bytes > ExportBudget) throw new IOException("128 MiB cadence disk cap reached");
            writer.WriteLine(line); _exportBytes += bytes;
        }

        internal void Retire(Evidence ev)
        {
            lock (_gate)
            {
                _capture = false;
                if (_retired) return;
                _retired = true;
                if (Volatile.Read(ref _depth) != 0) { Fault(11); Status = "RetiredBusyRetained"; }
                else if (_enableAttempted)
                {
                    try
                    {
                        if (Equal(ReadBytes(Site, Span), _installed)) _hook.Disable();
                        if (!Equal(ReadBytes(Site, Span), Original) || _hook.IsInstalled)
                        { Fault(12); Status = "RetiredUnknownEntryRetained"; }
                        else Status = "RetiredCaptureOffEntryRestoredRetained";
                    }
                    catch { Fault(13); Status = "RetiredDetachFaultRetained"; }
                    // No Dispose/free, even after verified Disable: an entrant may precede managed depth.
                }
                else CleanupBeforeEnable();
                Drain(ev);
                ev.BzQuiet("summary", "topic", "s2-native-cadence-retirement", "state", Status,
                    "enable_attempted", _enableAttempted, "faults", _faults, "first_fault", _firstFault,
                    "owner_rooted", ReferenceEquals(_processRoot, this),
                    "managed_depth", Volatile.Read(ref _depth), "process_lifetime_retained", true,
                    "quiescence_proven", false, "native_resources_disposed", false);
                if (ExitRequested) ev.Fail("S2 native cadence observer fault", "controlled private-run exit; state=" + Status + "; first fault=" + _firstFault);
            }
        }

        private void CleanupBeforeEnable()
        {
            if (_enableAttempted) return;
            try
            {
                if ((_hook != null && _hook.IsInstalled) || (_handle != null && _handle.IsInstalled))
                { Fault(14); Status = "UnexpectedPreparedInstallRetained"; return; }
                _transaction?.Dispose();
                if (_hook != null && _hook.State != HookState.Disposed) { Fault(15); Status = "PreparedCleanupUnknownRetained"; return; }
                _region?.Dispose(); // Only our region, only before any Enable attempt; no second attempt permitted.
                _qualifier?.Dispose(); // Managed capture only, also forbidden after any Enable attempt.
                if (!QualificationNeeded) Status = "PreparedOnlyCleanup";
            }
            catch { Fault(16); Status = "PreparedCleanupFaultRetained"; }
        }

        private ulong Address(int rva) => checked(unchecked((ulong)_module.ToInt64()) + (uint)rva);
        private byte[] ReadBytes(int rva, int count)
        {
            if (_region == null || rva < 0 || count < 0 ||
                checked((ulong)rva + (ulong)count) > checked((ulong)_region.Length))
                throw new InvalidOperationException("live cadence read lies outside owned module region");
            var bytes = new byte[count]; Marshal.Copy(new IntPtr(unchecked((long)Address(rva))), bytes, 0, count); return bytes;
        }
        private void RequireLiveGuards()
        {
            if (!Equal(ReadBytes(Site, Span), Original) || !Equal(ReadBytes(0x1841F2, PreGuard.Length), PreGuard) ||
                !Equal(ReadBytes(PostGuardRva, PostGuard.Length), PostGuard)) throw new InvalidOperationException("live cadence aperture/disjoint guards differ");
        }
        private static bool Equal(byte[] a, byte[] b)
        {
            if (a == null || b == null || a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }
    }
}
