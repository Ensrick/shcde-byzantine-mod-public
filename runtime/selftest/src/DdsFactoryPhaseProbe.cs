using System;
using System.Globalization;
using System.Reflection;
using MonoMod.RuntimeDetour;
using Pfim;
using UnityEngine;

namespace ByzantineSelfTest
{
    // PRIVATE, OFF BY DEFAULT. Merely constructing this object installs nothing.
    // TryInstall is a separate future native-admission operation, never a fixture.
    internal sealed class DdsFactoryPhaseProbe
    {
        internal const string RunToken = "BYZ_SELFTEST_DDS_PHASE_RUN";
        internal delegate Texture2D UploadOrig(byte[] data, int width, int height, string name);
        internal delegate Texture2D FactoryOrig(byte[] data);
        internal delegate Dds CreateOrig(byte[] data, PfimConfig config);
        internal delegate void RawOrig(Texture2D self, IntPtr data, int size);
        internal delegate void ApplyOrig(Texture2D self, bool updateMipmaps, bool makeNoLongerReadable);
        private delegate Texture2D UploadHook(UploadOrig orig, byte[] data, int width, int height, string name);
        private delegate Texture2D FactoryHook(FactoryOrig orig, byte[] data);
        private delegate Dds CreateHook(CreateOrig orig, byte[] data, PfimConfig config);
        private delegate void RawHook(RawOrig orig, Texture2D self, IntPtr data, int size);
        private delegate void ApplyHook(ApplyOrig orig, Texture2D self, bool updateMipmaps, bool makeNoLongerReadable);

        private static readonly object LifetimeGate = new object();
        private static DdsFactoryPhaseProbe processOwner;
        private readonly DdsFactoryPhaseState state;
        private readonly Action<string> sink;
        private readonly Hook[] heldHooks = new Hook[6];
        private readonly Delegate[] heldDelegates = new Delegate[6];
        private int publishedRecords;
        private bool terminalPublished;
        private long dispatchTicks;
        private bool dispatchClockValid = true;

        internal DdsFactoryPhaseProbe(DdsFactoryPhaseState phaseState, Action<string> lineSink)
        {
            state = phaseState ?? throw new ArgumentNullException(nameof(phaseState));
            sink = lineSink;
        }

        private void ObserverFault() { try { state.Fail(DdsProbeFault.Context); } catch (Exception) { } }
        private int BeginFactory(byte[] data)
        { try { return state.EnterFactory(data); } catch (Exception) { ObserverFault(); return -1; } }
        private int BeginLeaf(DdsLeaf phase, object argument)
        { try { return state.EnterLeaf(phase, argument); } catch (Exception) { ObserverFault(); return -1; } }
        private bool BeginOwner(int owner, byte[] data)
        { try { return state.EnterOwner(owner, data); } catch (Exception) { ObserverFault(); return false; } }

        internal Texture2D InvokeUnits(UploadOrig orig, byte[] data, int width, int height, string name)
        {
            bool entered = BeginOwner(1, data), returned = false;
            try { Texture2D result = orig(data, width, height, name); returned = true; return result; }
            finally
            {
                if (entered) { try { state.ExitOwner(returned); } catch (Exception) { ObserverFault(); } }
            }
        }

        internal Texture2D InvokePreview(UploadOrig orig, byte[] data, int width, int height, string name)
        {
            bool entered = BeginOwner(2, data), returned = false;
            try { Texture2D result = orig(data, width, height, name); returned = true; return result; }
            finally
            {
                if (entered) { try { state.ExitOwner(returned); } catch (Exception) { ObserverFault(); } }
            }
        }

        internal Texture2D InvokeFactory(FactoryOrig orig, byte[] data)
        {
            int ticket = BeginFactory(data); bool returned = false; Texture2D result = null;
            try { result = orig(data); returned = true; return result; }
            finally
            {
                try { state.ExitFactory(ticket, result, returned); } catch (Exception) { ObserverFault(); }
            }
        }

        internal Dds InvokeCreate(CreateOrig orig, byte[] data, PfimConfig config)
        {
            int ticket = BeginLeaf(DdsLeaf.Create, data); bool returned = false; Dds result = null;
            try { result = orig(data, config); returned = true; return result; }
            finally
            {
                try { state.ExitLeaf(ticket, DdsLeaf.Create, returned, returned && !ReferenceEquals(result, null)); }
                catch (Exception) { ObserverFault(); }
            }
        }

        internal void InvokeRaw(RawOrig orig, Texture2D self, IntPtr data, int size)
        {
            int ticket = BeginLeaf(DdsLeaf.Raw, self); bool returned = false;
            try { state.RawArguments(ticket, size); } catch (Exception) { ObserverFault(); }
            try { orig(self, data, size); returned = true; }
            finally
            {
                try { state.ExitLeaf(ticket, DdsLeaf.Raw, returned, returned); } catch (Exception) { ObserverFault(); }
            }
        }

        internal void InvokeApply(ApplyOrig orig, Texture2D self, bool updateMipmaps, bool makeNoLongerReadable)
        {
            int ticket = BeginLeaf(DdsLeaf.Apply, self); bool returned = false;
            try { state.ApplyArguments(ticket, updateMipmaps, makeNoLongerReadable); } catch (Exception) { ObserverFault(); }
            try { orig(self, updateMipmaps, makeNoLongerReadable); returned = true; }
            finally
            {
                try { state.ExitLeaf(ticket, DdsLeaf.Apply, returned, returned); } catch (Exception) { ObserverFault(); }
            }
        }

        // No logger/formatter/GC/native operation is called by the wrappers above.
        // StopAndFlush publishes only at harness Finish, outside the owner call.
        internal void Flush()
        {
            if (!state.CanFlush || publishedRecords >= state.Count) return;
            long start, end;
            bool valid = state.DispatchStamp(out start);
            try
            {
                while (publishedRecords < state.Count)
                {
                    DdsPhaseRecord r = state.Record(publishedRecords);
                    if (!r.Complete) break;
                    publishedRecords++; // publication failure is consumed, never replayed
                    EmitRecord(r, -1);
                    for (int leaf = 0; leaf < 3; leaf++) EmitRecord(r, leaf);
                }
            }
            finally
            {
                bool ended = state.DispatchStamp(out end);
                dispatchClockValid &= valid && ended && end >= start;
                if (!dispatchClockValid) state.Fail(DdsProbeFault.Clock);
                if (valid && ended && end >= start) dispatchTicks += end - start;
            }
        }

        private void EmitRecord(DdsPhaseRecord r, int leaf)
        {
            if (!state.ReserveRecordLine()) return;
            if (sink == null) { state.Fail(DdsProbeFault.Sink); return; }
            try
            {
                string prefix = "DDS_PHASE schema=1 kind=" + (leaf < 0 ? "factory" : "leaf") +
                    " seq=" + N(r.Sequence) + " owner=" + N(r.Owner) + " thread=" + N(r.ThreadId) +
                    " frequency=" + N(state.Frequency);
                if (leaf < 0)
                {
                    long children = 0;
                    for (int i = 0; i < 3; i++) children += r.LeafEnd[i] - r.LeafStart[i];
                    sink(prefix + " start_ticks=" + N(r.Start) + " end_ticks=" + N(r.End) +
                        " returned=" + B(r.Returned) + " nonnull=" + B(r.NonNull) +
                        " clock_valid=" + B(r.ClockValid) + " qualified=" + B(r.Qualified) +
                        " child_union_ticks=" + (r.Qualified ? N(children) : "unknown") +
                        " residual_ticks=" + (r.Qualified ? N(r.End - r.Start - children) : "unknown"));
                }
                else sink(prefix + " phase=" + ((DdsLeaf)leaf).ToString().ToLowerInvariant() +
                    " start_ticks=" + N(r.LeafStart[leaf]) + " end_ticks=" + N(r.LeafEnd[leaf]) +
                    " calls=" + N(r.LeafCalls[leaf]) + " returned=" + B(r.LeafReturned[leaf]) +
                    " succeeded=" + B(r.LeafSucceeded[leaf]) + " clock_valid=" + B(r.ClockValid) +
                    (leaf == 1 ? " bytes=" + N(r.RawBytes) : "") +
                    (leaf == 2 ? " update_mips=" + B(r.UpdateMips) + " make_nonreadable=" + B(r.MakeNonReadable) : ""));
            }
            catch (Exception) { state.Fail(DdsProbeFault.Sink); }
        }

        // Caller must consume this final status, not an earlier summary line:
        // a sink can fail after accepting that line. No publication is replayed.
        internal bool StopAndFlush()
        {
            state.Stop();
            if (!state.CanFlush) return false;
            if (terminalPublished) return CompleteResult();
            Flush();
            terminalPublished = true;
            EmitTerminal(0); EmitTerminal(1); EmitTerminal(2); EmitTerminal(3);
            return CompleteResult();
        }

        private bool CompleteResult()
        {
            return state.Faults == DdsProbeFault.None && dispatchClockValid && state.ContextClear &&
                state.Count > 0 && publishedRecords == state.Count && state.OwnerCalls == state.Count &&
                state.OwnerReturns == state.OwnerCalls && state.TerminalLines == DdsFactoryPhaseState.TerminalLineLimit;
        }

        private void EmitTerminal(int part)
        {
            if (!state.ReserveTerminalLine()) return;
            if (sink == null) { state.Fail(DdsProbeFault.Sink); return; }
            try
            {
                string line = "DDS_PHASE schema=1 kind=terminal part=" + N(part);
                if (part == 0) line += " samples=" + N(state.Count) + " faults=" + N((int)state.Faults) +
                    " owner_calls=" + N(state.OwnerCalls) + " owner_returns=" + N(state.OwnerReturns) +
                    " owner_failures=" + N(state.OwnerFailures) + " missing_factories=" + N(state.MissingFactories) +
                    " required_result=" + (state.Faults == DdsProbeFault.None && state.Count > 0 ? "pass" : "fail");
                if (part == 1) line += " dispatch_ticks=" + N(dispatchTicks) + " clock_valid=" + B(dispatchClockValid) + " frequency=" + N(state.Frequency);
                if (part == 2) line += " capacity=160 record_line_cap=640 terminal_line_cap=4 borrowed_refs_clear=" + B(state.ContextClear);
                if (part == 3) line += " gpu_completion=unobserved constructor=unattributed hook_jit_coldness_changed=true lifetime=contained_process_exit standing_candidate=excluded";
                sink(line);
            }
            catch (Exception) { state.Fail(DdsProbeFault.Sink); }
        }

        private static string N(long value) { return value.ToString(CultureInfo.InvariantCulture); }
        private static string B(bool value) { return value ? "1" : "0"; }

        internal static bool Activation(GuardDecision guard, string token)
        {
            return guard != null && guard.Mode == GuardMode.Active && !guard.GraphicsStartup &&
                guard.S1DdsFactoryProfile && !guard.S1DdsBodyPreflight &&
                string.Equals(guard.Scenario, "S1", StringComparison.Ordinal) && !string.IsNullOrEmpty(guard.RunId) &&
                string.Equals(token, guard.RunId, StringComparison.Ordinal);
        }

        // Native admission consumes the exact methods from the immediately preceding body gate.
        internal bool TryInstall(GuardDecision guard, Func<string, string> environment, DdsQualifiedTargets qualified, out string reason)
        {
            reason = "off";
            if (guard == null || guard.Mode != GuardMode.Active || guard.GraphicsStartup || guard.Scenario != "S1" ||
                !guard.S1DdsFactoryProfile || guard.S1DdsBodyPreflight) return false;
            string token;
            try { token = environment == null ? null : environment(RunToken); }
            catch (Exception) { state.Fail(DdsProbeFault.Setup); reason = "environment-read-failed"; return false; }
            if (!Activation(guard, token)) return false;
            lock (LifetimeGate)
            {
                if (processOwner != null) { state.Fail(DdsProbeFault.Setup); reason = "process-owner-already-held"; return false; }
                processOwner = this; // retain every returned Hook across later construction/application failure
                try
                {
                    MethodInfo[] methods;
                    try
                    {
                        if (qualified == null) throw new InvalidOperationException("Qualified DDS targets are required.");
                        methods = qualified.CopyMethods(guard);
                        RequireHookApi(qualified.HookAssembly);
                    }
                    catch (Exception)
                    {
                        state.Fail(DdsProbeFault.Setup); reason = "preflight-refused:assembly-target-or-metadata-api"; return false;
                    }
                    heldDelegates[0] = (UploadHook)InvokeUnits; heldDelegates[1] = (UploadHook)InvokePreview;
                    heldDelegates[2] = (FactoryHook)InvokeFactory; heldDelegates[3] = (CreateHook)InvokeCreate;
                    heldDelegates[4] = (RawHook)InvokeRaw; heldDelegates[5] = (ApplyHook)InvokeApply;
                    Type[] originals = { typeof(UploadOrig), typeof(UploadOrig), typeof(FactoryOrig), typeof(CreateOrig), typeof(RawOrig), typeof(ApplyOrig) };
                    for (int i = 0; i < methods.Length; i++) RequireDelegateShape(methods[i], heldDelegates[i].GetType(), originals[i]);
                    var config = new HookConfig { ManualApply = true, ID = "byzantine.selftest.dds-phase" };
                    // ManualApply avoids automatic Apply, not wrapper/JIT/pinning side effects.
                    for (int i = 0; i < methods.Length; i++) heldHooks[i] = new Hook(methods[i], heldDelegates[i], config);
                    for (int i = 0; i < heldHooks.Length; i++)
                    {
                        if (!heldHooks[i].IsValid || heldHooks[i].IsApplied) throw new InvalidOperationException("Unexpected pre-apply Hook state.");
                    }
                    for (int i = 0; i < heldHooks.Length; i++)
                    {
                        heldHooks[i].Apply();
                        if (!heldHooks[i].IsValid || !heldHooks[i].IsApplied) throw new InvalidOperationException("Hook Apply refused.");
                    }
                    state.Start();
                    if (!state.Enabled) throw new InvalidOperationException("Probe state refused activation.");
                    reason = "installed-process-held-coverage-unproved"; return true;
                }
                catch (Exception error)
                {
                    state.Fail(DdsProbeFault.Setup);
                    // Owner asks the maintained runner for bounded shutdown. Returned Hook
                    // objects stay strongly held/passthrough; no live Undo/Dispose retry.
                    reason = "setup-failed:" + error.GetType().Name; return false;
                }
            }
        }

        private static void RequireHookApi(Assembly admittedHookAssembly)
        {
            if (!ReferenceEquals(typeof(Hook).Assembly, admittedHookAssembly) ||
                !ReferenceEquals(typeof(HookConfig).Assembly, admittedHookAssembly))
                throw new InvalidOperationException("Typed Hook owner differs from the admitted owner.");
            ConstructorInfo ctor = typeof(Hook).GetConstructor(new[] { typeof(MethodBase), typeof(Delegate), typeof(HookConfig) });
            FieldInfo manual = typeof(HookConfig).GetField("ManualApply", BindingFlags.Public | BindingFlags.Instance);
            MethodInfo apply = typeof(Hook).GetMethod("Apply", Type.EmptyTypes);
            MethodInfo applied = typeof(Hook).GetProperty("IsApplied").GetGetMethod();
            MethodInfo valid = typeof(Hook).GetProperty("IsValid").GetGetMethod();
            if (ctor == null || ctor.MetadataToken != 0x06000087 || manual == null || manual.FieldType != typeof(bool) ||
                manual.MetadataToken != 0x04000038 || apply == null || apply.MetadataToken != 0x0600009b ||
                applied.MetadataToken != 0x0600007b || valid.MetadataToken != 0x0600007a)
                throw new InvalidOperationException("Exact ManualApply API differs.");
        }

        private static void RequireDelegateShape(MethodInfo target, Type handler, Type original)
        {
            MethodInfo oi = original.GetMethod("Invoke"), hi = handler.GetMethod("Invoke");
            ParameterInfo[] args = target.GetParameters(), op = oi.GetParameters(), hp = hi.GetParameters();
            int offset = target.IsStatic ? 0 : 1;
            if (oi.ReturnType != target.ReturnType || hi.ReturnType != target.ReturnType || op.Length != args.Length + offset ||
                hp.Length != op.Length + 1 || hp[0].ParameterType != original)
                throw new InvalidOperationException("Typed original return/arity differs.");
            if (offset != 0 && op[0].ParameterType != target.DeclaringType) throw new InvalidOperationException("Typed receiver differs.");
            for (int i = 0; i < args.Length; i++) if (op[i + offset].ParameterType != args[i].ParameterType) throw new InvalidOperationException("Typed original argument differs.");
            for (int i = 0; i < op.Length; i++) if (hp[i + 1].ParameterType != op[i].ParameterType) throw new InvalidOperationException("Typed handler argument differs.");
        }
    }
}
