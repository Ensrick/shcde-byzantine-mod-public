using System;
using System.Diagnostics;
using System.Threading;

namespace ByzantineSelfTest
{
    internal interface IDdsPhaseClock
    {
        long Timestamp { get; }
        long Frequency { get; }
        int ThreadId { get; }
    }

    internal sealed class DdsPhaseClock : IDdsPhaseClock
    {
        public long Timestamp { get { return Stopwatch.GetTimestamp(); } }
        public long Frequency { get { return Stopwatch.Frequency; } }
        public int ThreadId { get { return Thread.CurrentThread.ManagedThreadId; } }
    }

    internal enum DdsLeaf { Create = 0, Raw = 1, Apply = 2 }

    [Flags]
    internal enum DdsProbeFault
    {
        None = 0, Clock = 1, NestedOwner = 2, Input = 4, NestedFactory = 8,
        Capacity = 16, StageOrder = 32, Receiver = 64, FactoryFailed = 128,
        LeafFailed = 256, Context = 512, Sink = 1024, Setup = 2048
    }

    // Fixed scalar record; borrowed input/receiver references live only in state,
    // never here. Leaf intervals are children of the factory interval.
    internal sealed class DdsPhaseRecord
    {
        internal int Sequence, Owner, ThreadId, Calls, NextLeaf, RawBytes;
        internal long Start, End;
        internal readonly long[] LeafStart = new long[3], LeafEnd = new long[3];
        internal readonly int[] LeafCalls = new int[3];
        internal readonly bool[] LeafReturned = new bool[3], LeafSucceeded = new bool[3];
        internal bool ClockValid = true, Complete, Returned, NonNull, Qualified, UpdateMips, MakeNonReadable;
    }

    // Deliberately specific to six DDS probe wrappers, not a general profiler.
    internal sealed class DdsFactoryPhaseState
    {
        internal const int Capacity = 160, RecordLineLimit = 640, TerminalLineLimit = 4;
        [ThreadStatic] private static DdsFactoryPhaseState enteredOwner;
        private readonly IDdsPhaseClock clock;
        private readonly DdsPhaseRecord[] records = new DdsPhaseRecord[Capacity];
        private readonly int ownerThread;
        private readonly long frequency;
        private int enabled, faults, count, active = -1, leaf = -1, owner, ownerFactories;
        private int recordLines, terminalLines;
        private int ownerCalls, ownerReturns, ownerFailures, missingFactories;
        private object input, receiver;
        private bool ownerEntered;

        internal DdsFactoryPhaseState(IDdsPhaseClock source)
        {
            clock = source ?? throw new ArgumentNullException(nameof(source));
            for (int i = 0; i < records.Length; i++) records[i] = new DdsPhaseRecord();
            try
            {
                frequency = clock.Frequency; ownerThread = clock.ThreadId;
                if (frequency <= 0 || ownerThread <= 0) Fail(DdsProbeFault.Clock);
            }
            catch (Exception) { Fail(DdsProbeFault.Clock); }
        }

        internal bool Enabled { get { return Volatile.Read(ref enabled) != 0; } }
        internal DdsProbeFault Faults { get { return (DdsProbeFault)Volatile.Read(ref faults); } }
        internal int Count { get { return count; } }
        internal int RecordLines { get { return recordLines; } }
        internal int TerminalLines { get { return terminalLines; } }
        internal int OwnerCalls { get { return ownerCalls; } }
        internal int OwnerReturns { get { return ownerReturns; } }
        internal int OwnerFailures { get { return ownerFailures; } }
        internal int MissingFactories { get { return missingFactories; } }
        internal long Frequency { get { return frequency; } }
        internal bool ContextClear { get { return !ownerEntered && active < 0 && leaf < 0 && input == null && receiver == null; } }
        internal bool CanFlush { get { return !ownerEntered && active < 0; } }
        internal DdsPhaseRecord Record(int index) { return records[index]; }
        internal void Start() { if (Faults == DdsProbeFault.None) Volatile.Write(ref enabled, 1); }
        internal void Stop() { Volatile.Write(ref enabled, 0); }

        internal void Fail(DdsProbeFault fault)
        {
            Volatile.Write(ref enabled, 0);
            int before;
            do { before = Volatile.Read(ref faults); }
            while (Interlocked.CompareExchange(ref faults, before | (int)fault, before) != before);
        }

        private bool SameThread()
        {
            try { return clock.ThreadId == ownerThread; }
            catch (Exception) { Fail(DdsProbeFault.Clock); return false; }
        }

        private bool Stamp(out long timestamp)
        {
            timestamp = 0;
            try { timestamp = clock.Timestamp; return true; }
            catch (Exception) { Fail(DdsProbeFault.Clock); return false; }
        }

        internal bool EnterOwner(int exactOwner, object originalInput)
        {
            // Disabled/exhausted admission precedes clocks and context work.
            if (!Enabled) return false;
            if (count >= Capacity) { Fail(DdsProbeFault.Capacity); return false; }
            if (!SameThread()) return false; // unrelated worker calls are passthrough
            if (ownerEntered || enteredOwner != null) { Fail(DdsProbeFault.NestedOwner); return false; }
            if ((exactOwner != 1 && exactOwner != 2) || originalInput == null) { Fail(DdsProbeFault.Input); return false; }
            ownerEntered = true; owner = exactOwner; input = originalInput; ownerFactories = 0;
            ownerCalls++;
            enteredOwner = this;
            return true;
        }

        internal void ExitOwner(bool originalReturned)
        {
            try
            {
                if (!ownerEntered || !ReferenceEquals(enteredOwner, this)) { Fail(DdsProbeFault.Context); return; }
                if (active >= 0 || leaf >= 0) Fail(DdsProbeFault.Context);
                if (ownerFactories != 1) { missingFactories++; Fail(DdsProbeFault.Context); }
                if (originalReturned) ownerReturns++;
                else { ownerFailures++; Fail(DdsProbeFault.FactoryFailed); }
            }
            finally
            {
                input = null; receiver = null; ownerEntered = false; active = -1; leaf = -1; owner = 0;
                if (ReferenceEquals(enteredOwner, this)) enteredOwner = null;
            }
        }

        internal int EnterFactory(object originalInput)
        {
            if (!Enabled) return -1;
            if (!ReferenceEquals(enteredOwner, this) || !ownerEntered || !SameThread()) return -1;
            if (!ReferenceEquals(input, originalInput)) { Fail(DdsProbeFault.Input); return -1; }
            if (active >= 0) { Fail(DdsProbeFault.NestedFactory); return -1; }
            if (ownerFactories != 0) { Fail(DdsProbeFault.StageOrder); return -1; }
            if (count >= Capacity) { Fail(DdsProbeFault.Capacity); return -1; }
            int ticket = count++; ownerFactories++; active = ticket;
            DdsPhaseRecord r = records[ticket];
            r.Sequence = ticket + 1; r.Owner = owner; r.ThreadId = ownerThread;
            r.ClockValid = Stamp(out r.Start);
            return ticket;
        }

        internal void ExitFactory(int ticket, object result, bool originalReturned)
        {
            if (ticket < 0) return;
            try
            {
                DdsPhaseRecord r = records[ticket];
                bool clockOk = Stamp(out r.End);
                r.ClockValid &= clockOk && r.End >= r.Start;
                r.Returned = originalReturned; r.NonNull = result != null;
                r.Qualified = active == ticket && leaf < 0 && r.ClockValid && originalReturned && result != null &&
                    ReferenceEquals(receiver, result) && r.NextLeaf == 3 &&
                    r.LeafCalls[0] == 1 && r.LeafCalls[1] == 1 && r.LeafCalls[2] == 1 &&
                    r.LeafReturned[0] && r.LeafReturned[1] && r.LeafReturned[2] &&
                    r.LeafSucceeded[0] && r.LeafSucceeded[1] && r.LeafSucceeded[2] &&
                    r.RawBytes > 0 && !r.UpdateMips && r.MakeNonReadable &&
                    r.Start <= r.LeafStart[0] && r.LeafEnd[0] <= r.LeafStart[1] &&
                    r.LeafEnd[1] <= r.LeafStart[2] && r.LeafEnd[2] <= r.End &&
                    Faults == DdsProbeFault.None;
                if (!r.ClockValid) Fail(DdsProbeFault.Clock);
                if (!r.Qualified) Fail(DdsProbeFault.FactoryFailed);
                r.Complete = true;
            }
            finally { active = -1; leaf = -1; receiver = null; }
        }

        internal int EnterLeaf(DdsLeaf stage, object argument)
        {
            if (!Enabled) return -1;
            if (!ReferenceEquals(enteredOwner, this) || active < 0 || !SameThread()) return -1;
            DdsPhaseRecord r = records[active];
            int n = (int)stage;
            if (leaf >= 0 || r.NextLeaf != n || r.LeafCalls[n] != 0) { Fail(DdsProbeFault.StageOrder); return -1; }
            if (stage == DdsLeaf.Create && !ReferenceEquals(input, argument)) { Fail(DdsProbeFault.Input); return -1; }
            if (stage == DdsLeaf.Raw)
            {
                if (argument == null) { Fail(DdsProbeFault.Receiver); return -1; }
                receiver = argument;
            }
            if (stage == DdsLeaf.Apply && !ReferenceEquals(receiver, argument)) { Fail(DdsProbeFault.Receiver); return -1; }
            leaf = n; r.LeafCalls[n]++; r.Calls++;
            bool clockOk = Stamp(out r.LeafStart[n]); r.ClockValid &= clockOk;
            return active;
        }

        internal void ExitLeaf(int ticket, DdsLeaf stage, bool originalReturned, bool success)
        {
            if (ticket < 0) return;
            DdsPhaseRecord r = records[ticket]; int n = (int)stage;
            bool clockOk = Stamp(out r.LeafEnd[n]);
            r.ClockValid &= clockOk && r.LeafEnd[n] >= r.LeafStart[n];
            r.LeafReturned[n] = originalReturned; r.LeafSucceeded[n] = success;
            if (active != ticket || leaf != n) Fail(DdsProbeFault.Context);
            leaf = -1; r.NextLeaf = n + 1;
            if (!r.ClockValid) Fail(DdsProbeFault.Clock);
            if (!success) Fail(DdsProbeFault.LeafFailed);
        }

        internal void RawArguments(int ticket, int bytes)
        { if (ticket >= 0) records[ticket].RawBytes = bytes; }
        internal void ApplyArguments(int ticket, bool updateMips, bool makeNonReadable)
        { if (ticket >= 0) { records[ticket].UpdateMips = updateMips; records[ticket].MakeNonReadable = makeNonReadable; } }

        internal bool ReserveRecordLine()
        {
            if (recordLines >= RecordLineLimit) return false;
            recordLines++; return true;
        }
        internal bool ReserveTerminalLine()
        {
            if (terminalLines >= TerminalLineLimit) return false;
            terminalLines++; return true;
        }
        internal bool DispatchStamp(out long value) { return Stamp(out value); }
    }
}
