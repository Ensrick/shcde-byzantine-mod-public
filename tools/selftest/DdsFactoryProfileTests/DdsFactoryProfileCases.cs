using System;
using System.Collections.Generic;

namespace ByzantineSelfTest
{
    // Link this source with the actual DdsProfileSession.cs and DdsFactoryPhaseState.cs.
    // Only the clock, counter source, installer, stop/flush and output are substituted.
    // This file does not reference Unity, Pfim, Hook or the native runtime.
    internal static partial class DdsFactoryProfileCases
    {
        private static int passed, failed;

        private static int Main(string[] args)
        {
            Check(args != null && args.Length == 1, "one fresh owned filesystem directory argument required");
            Case("snapshot_clones_and_rejects_bad_shape_or_negative", SnapshotContract);
            Case("start_success_is_once_and_writes_nothing", StartOnce);
            Case("start_first_counter_throw_refuses_before_install", () => StartReadFault(1, false));
            Case("start_first_counter_null_refuses_before_install", () => StartReadFault(1, true));
            Case("start_second_counter_throw_refuses_after_install", () => StartReadFault(2, false));
            Case("start_second_counter_null_refuses_after_install", () => StartReadFault(2, true));
            Case("start_installer_false_is_not_retried", () => InstallFault(false));
            Case("start_installer_throw_is_not_retried", () => InstallFault(true));
            Case("start_each_owner_counter_setup_drift_refuses", SetupDrift);
            Case("start_installer_must_enable_real_state", SetupDisabled);
            Case("start_preexisting_state_fault_refuses", SetupFault);
            Case("start_installer_record_refuses", SetupRecord);
            Case("start_installer_open_context_refuses", SetupContext);
            Case("finish_before_start_refuses_without_stop", FinishBeforeStart);
            Case("finish_one_owner_and_zero_other_owner_refuses", OneOwner);
            Case("finish_two_owners_have_independent_counts", TwoOwners);
            Case("finish_zero_samples_refuses", ZeroSamples);
            Case("finish_cross_owner_cancellation_refuses", CrossOwnerCancellation);
            Case("finish_upload_delta_mismatch_each_owner_refuses", () => DeltaMismatch(true));
            Case("finish_created_delta_mismatch_each_owner_refuses", () => DeltaMismatch(false));
            Case("finish_each_counter_reset_refuses", CounterReset);
            Case("finish_64bit_counter_delta_cannot_truncate_to_record_count", HugeDelta);
            Case("finish_counter_overflow_exception_refuses", CounterOverflow);
            Case("finish_failure_delta_each_owner_refuses", FailureDelta);
            Case("finish_unqualified_real_record_refuses", BadRecord);
            Case("finish_invalid_record_metadata_refuses", InvalidRecordMetadata);
            Case("finish_later_owner_missing_factory_refuses", MissingFactory);
            Case("finish_exact_capacity_passes_with_bounded_lines", ExactCapacity);
            Case("finish_capacity_plus_one_refuses", ExcessCapacity);
            Case("finish_open_window_refuses_without_flush", OpenWindow);
            Case("finish_open_owner_context_refuses_without_flush", () => OpenContext(false));
            Case("finish_open_factory_context_refuses_without_flush", () => OpenContext(true));
            Case("finish_false_probe_terminal_overrides_complete_rows", StopFalse);
            Case("finish_stop_exception_refuses", StopThrows);
            Case("finish_final_counter_throw_refuses", () => FinalReadFault(false));
            Case("finish_final_counter_null_refuses", () => FinalReadFault(true));
            Case("finish_record_sink_failure_refuses", () => SinkFailure(1));
            Case("finish_last_terminal_sink_failure_refuses", () => SinkFailure(12));
            Case("finish_missing_line_close_refuses", MissingLine);
            Case("finish_close_exception_refuses", CloseFailure);
            Case("finish_status_exception_refuses_after_close", StatusFailure);
            Case("finish_abort_exception_stays_false_and_once", AbortFailure);
            Case("finish_success_is_cached_without_reflush", FinishOnceSuccess);
            Case("finish_failure_is_cached_without_reflush", FinishOnceFailure);
            Case("start_after_finish_before_start_refuses", StartAfterUnstartedFinish);
            Case("start_after_successful_finish_refuses", () => StartAfterStartedFinish(true));
            Case("start_after_failed_finish_refuses", () => StartAfterStartedFinish(false));
            Case("finish_status_persists_pass_then_throws_stays_false", PersistStatusThenThrow);
            Case("finish_counter_c_precedes_flush", CounterBeforeFlush);
            RunActivationCases();
            RunFileCases(args[0]);
            Console.WriteLine("DDS_PROFILE_FIXTURE_SUMMARY cases=" + (passed + failed) +
                " passed=" + passed + " failed=" + failed +
                " boundary=production_session_and_state_with_fake_boundaries hooks=0 native_calls=0");
            return failed == 0 && passed == 73 ? 0 : 1;
        }

        private static void Case(string name, Action body)
        {
            try { body(); passed++; Console.WriteLine("DDS_PROFILE_FIXTURE case=" + name + " result=PASS"); }
            catch (Exception ex)
            {
                failed++;
                // Fixed case names and exception type only; no arbitrary exception text.
                Console.WriteLine("DDS_PROFILE_FIXTURE case=" + name + " result=FAIL type=" + ex.GetType().FullName);
            }
        }

        private static void Check(bool value, string message)
        { if (!value) throw new InvalidOperationException(message); }

        private static void MustThrow(Action action)
        {
            bool threw = false;
            try { action(); } catch (Exception) { threw = true; }
            Check(threw, "expected rejection");
        }

        private static DdsProfileSnapshot Snapshot(long u0 = 0, long u1 = 0, long c0 = 0,
            long c1 = 0, long f0 = 0, long f1 = 0)
        { return new DdsProfileSnapshot(new[] { u0, u1 }, new[] { c0, c1 }, new[] { f0, f1 }); }

        private sealed class Clock : IDdsPhaseClock
        {
            private long tick = 100;
            public long Timestamp { get { return ++tick; } }
            public long Frequency { get { return 1000; } }
            public int ThreadId { get { return 1; } }
        }

        private sealed class Output : IDdsProfileOutput
        {
            internal readonly List<string> Lines = new List<string>();
            internal int LineCalls, CompleteCalls, StatusCalls, AbortCalls, ExpectedLines;
            internal int ThrowLineAt;
            internal bool ThrowComplete, ThrowStatus, ThrowAbort, ThrowAfterStatus;
            internal string CommittedStatus;

            public void WriteLine(string line)
            {
                LineCalls++;
                if (LineCalls == ThrowLineAt) throw new InvalidOperationException("fixture sink");
                Check(line != null && line.Length <= 4096, "unbounded fixture row");
                Lines.Add(line);
            }

            public void Complete(int expectedLines)
            {
                CompleteCalls++; ExpectedLines = expectedLines;
                if (ThrowComplete || Lines.Count != expectedLines)
                    throw new InvalidOperationException("fixture close");
            }

            public void WriteStatus(string status)
            {
                StatusCalls++;
                Check(status != null && status.Length <= 4096 && status.StartsWith("{") && status.EndsWith("}"),
                    "status must be bounded JSON object text");
                if (ThrowStatus) throw new InvalidOperationException("fixture status");
                CommittedStatus = status;
                if (ThrowAfterStatus) throw new InvalidOperationException("fixture status after persistence");
            }

            public void Abort()
            {
                AbortCalls++;
                if (ThrowAbort) throw new InvalidOperationException("fixture abort");
            }

            internal string Calls()
            { return LineCalls + "/" + CompleteCalls + "/" + StatusCalls + "/" + AbortCalls; }
        }

        private sealed class Fixture : IDisposable
        {
            internal readonly DdsFactoryPhaseState State = new DdsFactoryPhaseState(new Clock());
            internal readonly Output Output = new Output();
            internal readonly DdsProfileSession Session;
            internal DdsProfileSnapshot Initial = Snapshot(), Baseline = Snapshot(), Final = Snapshot();
            internal int Reads, Installs, Stops, ThrowReadAt, NullReadAt;
            internal bool InstallResult = true, StopResult = true, ThrowInstall, ThrowStop;
            internal bool EnableOnInstall = true, DropLastLine;
            internal Exception ReadException = new InvalidOperationException("fixture counter");
            internal Action DuringInstall, DuringStop;

            internal Fixture()
            { Session = new DdsProfileSession(State, Read, Output, Install, Stop); }

            private DdsProfileSnapshot Read()
            {
                Reads++;
                if (Reads == ThrowReadAt) throw ReadException;
                if (Reads == NullReadAt) return null;
                if (Reads == 1) return Initial;
                if (Reads == 2) return Baseline;
                if (Reads == 3)
                {
                    Check(Stops == 0 && !State.Enabled && State.ContextClear, "counter C must follow stop-admission and precede flush");
                    return Final;
                }
                throw new InvalidOperationException("unexpected counter reread");
            }

            private bool Install()
            {
                Installs++;
                if (EnableOnInstall) State.Start();
                if (DuringInstall != null) DuringInstall();
                if (ThrowInstall) throw new InvalidOperationException("fixture install");
                return InstallResult;
            }

            private bool Stop()
            {
                Stops++;
                Check(!State.Enabled && State.ContextClear, "session must stop and clear context before flush");
                Check(Reads == 3, "flush preceded counter C");
                if (ThrowStop) throw new InvalidOperationException("fixture stop");
                if (DuringStop != null) DuringStop();
                int expected = checked(4 * State.Count + DdsFactoryPhaseState.TerminalLineLimit);
                int emitted = DropLastLine ? expected - 1 : expected;
                for (int i = 0; i < emitted; i++)
                {
                    bool reserved = i < 4 * State.Count ? State.ReserveRecordLine() : State.ReserveTerminalLine();
                    Check(reserved, "fixture exceeded real state line budget");
                    Output.WriteLine("{\"fixture_flush_row\":true}");
                }
                return StopResult;
            }

            internal void Start()
            { Check(Session.Start(), "fixture start refused"); }

            internal void Sample(int owner, bool rawSucceeded = true)
            {
                object input = new object(), receiver = new object();
                Check(State.EnterOwner(owner, input), "owner admission");
                try
                {
                    int factory = State.EnterFactory(input);
                    Check(factory >= 0, "factory admission");
                    int create = State.EnterLeaf(DdsLeaf.Create, input);
                    Check(create == factory, "Create ticket");
                    State.ExitLeaf(create, DdsLeaf.Create, true, true);
                    int raw = State.EnterLeaf(DdsLeaf.Raw, receiver);
                    Check(raw == factory, "Raw ticket");
                    State.RawArguments(raw, 64);
                    State.ExitLeaf(raw, DdsLeaf.Raw, true, rawSucceeded);
                    if (rawSucceeded)
                    {
                        int apply = State.EnterLeaf(DdsLeaf.Apply, receiver);
                        Check(apply == factory, "Apply ticket");
                        State.ApplyArguments(apply, false, true);
                        State.ExitLeaf(apply, DdsLeaf.Apply, true, true);
                    }
                    State.ExitFactory(factory, receiver, true);
                }
                finally { State.ExitOwner(true); }
            }

            internal void ReadyOne(int owner = 1)
            {
                Start(); Sample(owner);
                Final = owner == 1 ? Snapshot(1, 0, 1, 0) : Snapshot(0, 1, 0, 1);
            }

            internal void ReadyBoth()
            {
                Start(); Sample(1); Sample(2); Final = Snapshot(1, 1, 1, 1);
            }

            internal bool Finish(bool windowClosed = true) { return Session.Finish(windowClosed); }

            public void Dispose()
            {
                // Open-context cases deliberately refuse before flushing. Release their actual
                // state TLS context after the assertion so another case cannot inherit it.
                State.Stop();
                if (!State.ContextClear) State.ExitOwner(false);
            }
        }

        private static void Status(Fixture f, bool expected)
        {
            Check(f.Output.StatusCalls == 1 && f.Output.CommittedStatus != null, "one durable fake status");
            Check(f.Output.CommittedStatus.Contains("\"passed\":" + (expected ? "true" : "false")), "status result");
            Check(!string.IsNullOrEmpty(f.Session.Reason), "bounded outcome reason");
            Check(!f.State.Enabled, "state must finish disabled");
        }

        private static void RefusedStart(Fixture f, int reads, int installs)
        {
            Check(!f.Session.Start(), "start must refuse");
            Check(!f.Session.Start(), "refused start cannot retry");
            Check(f.Reads == reads && f.Installs == installs && !f.State.Enabled, "start side effects repeated");
            Check(!f.Finish(), "failed setup cannot finish successfully");
            Check(f.Stops == 0 && f.Reads == reads && f.Output.CompleteCalls == 0, "failed setup flushed or reread");
            Status(f, false);
        }

        private static void SnapshotContract()
        {
            long[] u = { 1, 2 }, c = { 3, 4 }, e = { 5, 6 };
            DdsProfileSnapshot s = new DdsProfileSnapshot(u, c, e);
            u[0] = 99; c[0] = 99; e[0] = 99;
            Check(s.Uploads[0] == 1 && s.Created[0] == 3 && s.Failures[0] == 5, "snapshot aliases reader arrays");
            MustThrow(() => new DdsProfileSnapshot(null, c, e));
            MustThrow(() => new DdsProfileSnapshot(new long[1], c, e));
            MustThrow(() => new DdsProfileSnapshot(u, new long[3], e));
            MustThrow(() => new DdsProfileSnapshot(u, c, new long[0]));
            for (int field = 0; field < 3; field++)
                for (int owner = 0; owner < 2; owner++)
                {
                    long[][] values = { new long[2], new long[2], new long[2] };
                    values[field][owner] = -1;
                    MustThrow(() => new DdsProfileSnapshot(values[0], values[1], values[2]));
                }
        }

        private static void StartOnce()
        {
            using (Fixture f = new Fixture())
            {
                f.Start(); Check(f.Session.Start() && f.Session.Start(), "successful start result must be cached");
                Check(f.Reads == 2 && f.Installs == 1 && f.Stops == 0 && f.Output.Calls() == "0/0/0/0", "start repeated or output early");
            }
        }

        private static void StartReadFault(int at, bool nullResult)
        {
            using (Fixture f = new Fixture())
            {
                if (nullResult) f.NullReadAt = at; else f.ThrowReadAt = at;
                RefusedStart(f, at, at == 1 ? 0 : 1);
            }
        }

        private static void InstallFault(bool throws)
        {
            using (Fixture f = new Fixture())
            { f.ThrowInstall = throws; f.InstallResult = false; RefusedStart(f, 1, 1); }
        }

        private static void SetupDrift()
        {
            for (int field = 0; field < 3; field++)
                for (int owner = 0; owner < 2; owner++)
                    using (Fixture f = new Fixture())
                    {
                        long[][] v = { new long[2], new long[2], new long[2] }; v[field][owner] = 1;
                        f.Baseline = new DdsProfileSnapshot(v[0], v[1], v[2]);
                        RefusedStart(f, 2, 1);
                    }
        }

        private static void SetupDisabled()
        { using (Fixture f = new Fixture()) { f.EnableOnInstall = false; RefusedStart(f, 2, 1); } }
        private static void SetupFault()
        { using (Fixture f = new Fixture()) { f.State.Fail(DdsProbeFault.Setup); RefusedStart(f, 2, 1); } }
        private static void SetupRecord()
        { using (Fixture f = new Fixture()) { f.DuringInstall = () => f.Sample(1); RefusedStart(f, 2, 1); } }
        private static void SetupContext()
        {
            using (Fixture f = new Fixture())
            { f.DuringInstall = () => Check(f.State.EnterOwner(1, new object()), "setup owner"); RefusedStart(f, 2, 1); }
        }

        private static void FinishBeforeStart()
        {
            using (Fixture f = new Fixture())
            { Check(!f.Finish(), "unstarted finish"); Check(f.Reads == 0 && f.Installs == 0 && f.Stops == 0, "unstarted work"); Status(f, false); }
        }

        private static void OneOwner()
        {
            for (int owner = 1; owner <= 2; owner++)
                using (Fixture f = new Fixture())
                {
                    f.ReadyOne(owner); Check(!f.Finish(), "missing owner must refuse"); Status(f, false);
                    Check(f.Session.OwnerRecords[owner - 1] == 1 && f.Session.OwnerRecords[2 - owner] == 0, "one-owner record attribution");
                    Check(f.Stops == 1 && f.Reads == 3 && f.Output.ExpectedLines == 8 && f.Output.Lines.Count == 8, "one-owner close");
                }
        }

        private static void TwoOwners()
        {
            using (Fixture f = new Fixture())
            {
                f.Start(); f.Sample(1); f.Sample(2); f.Sample(1); f.Final = Snapshot(2, 1, 2, 1);
                Check(f.Finish(), "two-owner coverage"); Status(f, true);
                Check(f.Session.OwnerRecords[0] == 2 && f.Session.OwnerRecords[1] == 1 && f.Output.ExpectedLines == 16, "two-owner close");
            }
        }

        private static void ZeroSamples()
        { using (Fixture f = new Fixture()) { f.Start(); Check(!f.Finish(), "zero records"); Status(f, false); } }
        private static void CrossOwnerCancellation()
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); f.Final = Snapshot(0, 2, 0, 2); Check(!f.Finish(), "aggregate counts hid wrong owner"); Status(f, false); }
        }

        private static void DeltaMismatch(bool uploads)
        {
            for (int owner = 1; owner <= 2; owner++)
                using (Fixture f = new Fixture())
                {
                    f.ReadyBoth();
                    f.Final = uploads ? Snapshot(owner == 1 ? 0 : 1, owner == 2 ? 0 : 1, 1, 1) :
                        Snapshot(1, 1, owner == 1 ? 0 : 1, owner == 2 ? 0 : 1);
                    Check(!f.Finish(), "counter/record mismatch"); Status(f, false);
                }
        }

        private static void CounterReset()
        {
            for (int field = 0; field < 3; field++)
                for (int owner = 0; owner < 2; owner++)
                    using (Fixture f = new Fixture())
                    {
                        f.Initial = f.Baseline = Snapshot(10, 10, 10, 10, 10, 10); f.Start(); f.Sample(1); f.Sample(2);
                        long[][] v = { new long[] { 11, 11 }, new long[] { 11, 11 }, new long[] { 10, 10 } };
                        v[field][owner] = 9; f.Final = new DdsProfileSnapshot(v[0], v[1], v[2]);
                        Check(!f.Finish(), "counter reset"); Status(f, false);
                    }
        }

        private static void HugeDelta()
        {
            for (int field = 0; field < 2; field++)
                for (int owner = 0; owner < 2; owner++)
                    using (Fixture f = new Fixture())
                    {
                        f.ReadyBoth(); long[] uploads = { 1, 1 }, created = { 1, 1 };
                        (field == 0 ? uploads : created)[owner] = 4294967297L;
                        f.Final = new DdsProfileSnapshot(uploads, created, new long[2]);
                        Check(!f.Finish(), "single 64-bit owner counter truncated to one"); Status(f, false);
                    }
        }
        private static void CounterOverflow()
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); f.ThrowReadAt = 3; f.ReadException = new OverflowException(); Check(!f.Finish(), "counter overflow"); Status(f, false); }
        }
        private static void FailureDelta()
        {
            for (int owner = 0; owner < 2; owner++)
                using (Fixture f = new Fixture())
                { f.ReadyBoth(); f.Final = Snapshot(1, 1, 1, 1, owner == 0 ? 1 : 0, owner == 1 ? 1 : 0); Check(!f.Finish(), "failure counter delta"); Status(f, false); }
        }

        private static void BadRecord()
        {
            using (Fixture f = new Fixture())
            { f.Start(); f.Sample(1, false); f.Final = Snapshot(1, 0, 1, 0); Check(!f.Finish(), "unqualified real record"); Status(f, false); }
        }
        private static void InvalidRecordMetadata()
        {
            for (int field = 0; field < 3; field++)
                using (Fixture f = new Fixture())
                {
                    f.ReadyBoth();
                    if (field == 0) f.State.Record(0).Complete = false;
                    else if (field == 1) f.State.Record(0).Qualified = false;
                    else f.State.Record(0).Owner = 0;
                    Check(!f.Finish(), "invalid record metadata"); Status(f, false);
                }
        }
        private static void MissingFactory()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); Check(f.State.EnterOwner(2, new object()), "later owner"); f.State.ExitOwner(true);
                Check(!f.Finish(), "later missing factory hidden by earlier sample"); Status(f, false);
            }
        }

        private static void FillCapacity(Fixture f)
        {
            f.Start();
            for (int i = 0; i < DdsFactoryPhaseState.Capacity; i++) f.Sample(1 + (i % 2));
            int n = DdsFactoryPhaseState.Capacity / 2; f.Final = Snapshot(n, n, n, n);
        }
        private static void ExactCapacity()
        {
            using (Fixture f = new Fixture())
            {
                FillCapacity(f); Check(f.Finish(), "exact capacity"); Status(f, true);
                Check(f.State.Count == 160 && f.State.RecordLines == 640 && f.State.TerminalLines == 4 &&
                    f.Output.ExpectedLines == 644 && f.Output.Lines.Count == 644, "capacity/line bounds");
            }
        }
        private static void ExcessCapacity()
        {
            using (Fixture f = new Fixture())
            {
                FillCapacity(f); Check(!f.State.EnterOwner(1, new object()), "161st owner admission");
                Check((f.State.Faults & DdsProbeFault.Capacity) != 0 && f.State.Count == 160, "capacity sticky fault");
                Check(!f.Finish(), "overflowed capacity"); Status(f, false);
            }
        }

        private static void OpenWindow()
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); Check(!f.Finish(false), "open window"); Check(f.Stops == 0 && f.Reads == 2 && f.Output.LineCalls == 0, "open window flushed"); Status(f, false); }
        }
        private static void OpenContext(bool factory)
        {
            using (Fixture f = new Fixture())
            {
                f.Start(); object input = new object(); Check(f.State.EnterOwner(1, input), "open owner");
                if (factory) Check(f.State.EnterFactory(input) >= 0, "open factory");
                Check(!f.Finish(), "open context");
                Check(f.Stops == 0 && f.Reads == 2 && f.Output.LineCalls == 0, "open context flushed"); Status(f, false);
            }
        }

        private static void StopFalse()
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); f.StopResult = false; Check(!f.Finish(), "false probe terminal"); Check(f.Output.Lines.Count == 12 && f.Output.CompleteCalls == 1, "terminal false fixture did not close complete rows"); Status(f, false); }
        }
        private static void StopThrows()
        { using (Fixture f = new Fixture()) { f.ReadyBoth(); f.ThrowStop = true; Check(!f.Finish(), "stop throw"); Check(f.Stops == 1 && f.Reads == 3, "counter C must precede failed stop"); Status(f, false); } }
        private static void FinalReadFault(bool nullResult)
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); if (nullResult) f.NullReadAt = 3; else f.ThrowReadAt = 3; Check(!f.Finish(), "final counter unavailable"); Check(f.Stops == 0 && f.Output.CompleteCalls == 0, "counter failure flushed or completed output"); Status(f, false); }
        }
        private static void SinkFailure(int at)
        {
            using (Fixture f = new Fixture())
            { f.ReadyBoth(); f.Output.ThrowLineAt = at; Check(!f.Finish(), "sink fault"); Check(f.Output.LineCalls == at && f.Output.CompleteCalls == 0, "sink retried or completed"); Status(f, false); }
        }
        private static void MissingLine()
        { using (Fixture f = new Fixture()) { f.ReadyBoth(); f.DropLastLine = true; Check(!f.Finish(), "missing terminal row"); Check(f.Output.ExpectedLines == 12 && f.Output.Lines.Count == 11, "missing row fixture"); Status(f, false); } }
        private static void CloseFailure()
        { using (Fixture f = new Fixture()) { f.ReadyBoth(); f.Output.ThrowComplete = true; Check(!f.Finish(), "output close"); Check(f.Output.CompleteCalls == 1 && f.Output.AbortCalls > 0, "close failure not aborted"); Status(f, false); } }
        private static void StatusFailure()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); f.Output.ThrowStatus = true; Check(!f.Finish(), "status write");
                Check(f.Output.CompleteCalls == 1 && f.Output.StatusCalls == 1 && f.Output.CommittedStatus == null &&
                    f.Output.AbortCalls > 0 && !f.State.Enabled, "status failure accepted or not aborted");
            }
        }
        private static void AbortFailure()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); f.Output.ThrowAbort = true; Check(!f.Finish(false), "abort throw escaped refusal");
                string calls = f.Output.Calls(); Check(!f.Finish(true), "abort failure replay passed");
                Check(f.Output.Calls() == calls && f.Stops == 0 && f.Reads == 2, "abort failure replayed"); Status(f, false);
            }
        }
        private static void FinishOnceSuccess()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); Check(f.Finish(), "first finish"); string calls = f.Output.Calls(); string reason = f.Session.Reason;
                Check(f.Finish(false) && f.Finish(), "successful result changed");
                Check(f.Output.Calls() == calls && f.Stops == 1 && f.Reads == 3 && f.Session.Reason == reason &&
                    f.Session.OwnerRecords[0] == 1, "success replayed external work or accumulated owner records"); Status(f, true);
            }
        }
        private static void FinishOnceFailure()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); f.StopResult = false; Check(!f.Finish(), "first refusal"); string calls = f.Output.Calls(); string reason = f.Session.Reason;
                f.StopResult = true; Check(!f.Finish() && !f.Finish(false), "refused result changed");
                Check(f.Output.Calls() == calls && f.Stops == 1 && f.Reads == 3 && f.Session.Reason == reason &&
                    f.Session.OwnerRecords[0] == 1, "refusal retried or accumulated owner records"); Status(f, false);
            }
        }

        private static void StartAfterUnstartedFinish()
        {
            using (Fixture f = new Fixture())
            {
                Check(!f.Finish(), "unstarted finish"); string calls = f.Output.Calls();
                Check(!f.Session.Start() && !f.Session.Start() && !f.Finish(), "terminal unstarted session revived");
                Check(f.Reads == 0 && f.Installs == 0 && f.Stops == 0 && f.Output.Calls() == calls && !f.State.Enabled, "terminal start did work");
                Status(f, false);
            }
        }

        private static void StartAfterStartedFinish(bool success)
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); f.StopResult = success; Check(f.Finish() == success, "first terminal result");
                string calls = f.Output.Calls(), reason = f.Session.Reason;
                Check(!f.Session.Start() && !f.Session.Start(), "terminal cached start returned true");
                Check(f.Finish() == success && f.Reads == 3 && f.Installs == 1 && f.Stops == 1 &&
                    f.Output.Calls() == calls && f.Session.Reason == reason && !f.State.Enabled, "terminal start replayed work");
                Status(f, success);
            }
        }

        private static void PersistStatusThenThrow()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth(); f.Output.ThrowAfterStatus = true;
                Check(!f.Finish(), "late status failure returned PASS");
                Check(f.Output.CommittedStatus != null && f.Output.CommittedStatus.Contains("\"passed\":true"), "fixture did not persist preliminary PASS");
                Check(f.Session.Reason == "profile-refused:status-output" && f.Output.CompleteCalls == 1 && f.Output.AbortCalls > 0, "late status failure not authoritative");
                string calls = f.Output.Calls();
                Check(!f.Finish() && !f.Session.Start() && f.Output.Calls() == calls && !f.State.Enabled, "late status failure was retried");
                // A stale sidecar PASS is deliberately preserved. Only checked Finish + outer END can qualify.
            }
        }

        private static void CounterBeforeFlush()
        {
            using (Fixture f = new Fixture())
            {
                f.ReadyBoth();
                f.DuringStop = () => { Check(f.Reads == 3, "C not captured before stop"); f.Final = Snapshot(9, 9, 9, 9); };
                Check(f.Finish(), "post-C flush boundary affected captured counters"); Status(f, true);
                Check(f.Reads == 3 && f.Stops == 1 && f.Output.CommittedStatus.Contains("\"final\":[{\"owner\":1,\"uploads\":1,\"created\":1"), "C was reread after flush");
            }
        }
    }
}
