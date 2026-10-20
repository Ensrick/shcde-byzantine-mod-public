using ByzantineStats;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

// Actual production controller and actual SDK record type. The four SDK access
// operations and native continuation are explicit controlled boundaries. This
// does not simulate pathfinding/cadence or establish actual native travel.
internal static unsafe class Program
{
    private static int checks;
    private const long ReturnBits = unchecked((long)0xFEDCBA9876543210UL);
    private static void Must(bool value, string message)
    { checks++; if (!value) throw new Exception(message); }

    private static void Main()
    {
        VanguardMovementController.RequireLayout();
        Eligible(); Refusals(); PreparationFaults(); NativeException();
        PostIdentityChanges(); NestingAndContext(); Disposal(); LoggingBounds(); WarmAllocations();
        Console.WriteLine("PASS " + checks + " Vanguard wrapper assertions; controlled SDK access/native continuation only; native travel unverified.");
    }

    private static void Eligible()
    {
        foreach (ushort state in new ushort[] { 2, 101, 123 })
        foreach (ushort path in new ushort[] { 2, 4 })
        foreach (ushort delay in new ushort[] { 2, 3 })
        foreach (byte walk in new byte[] { 0, 1, 0x7E })
        using (var f = new Fixture())
        {
            f.A.Unit->r_AIState = state; f.A.Unit->r_PathPlanStateBitFlags = path;
            f.A.Unit->r_CurrentSpeed = delay; f.A.Unit->N000000D4 = 0xC3B2A100U | walk;
            int calls = 0;
            long result = f.Run(() => {
                calls++; Must(f.A.Unit->N000000D4 == 0xC3B2A101U, "only guarded low walk byte is forced");
                f.A.Unit->r_SpeedBonus = 0; // controlled native output, not an emulated movement calculation
                return ReturnBits;
            });
            Must(calls == 1 && result == ReturnBits, "native continuation once; Int64 bits unchanged");
            Must(f.A.Unit->N000000D4 == (0xC3B2A100U | walk), "original byte and neighbors restored");
            Must(f.A.Unit->r_SpeedBonus == 0, "native-derived bonus is retained for later common cadence");
            Must(f.C.WalkApplications == 1 && f.C.RestorationSkips == 0, "one owned application and restoration");
        }
        foreach (long bits in new long[] { 0, 1, -1, long.MinValue, ReturnBits })
        using (var f = new Fixture()) Must(f.Run(() => bits) == bits, "all return-bit controls preserved");
    }

    private static void Refusals()
    {
        Action<Fixture>[] cases = {
            f => f.A.Context = 0, f => f.A.Missing = true,
            f => f.A.Unit->r_GlobalId = 0, f => f.A.Unit->r_AliveState = (AliveState)0,
            f => f.A.Unit->r_UnitChimp = eChimps.CHIMP_TYPE_ARCHER,
            f => f.Key = null, f => f.Key = "byzantine:sentinel", f => f.Ready = false,
            f => f.A.Multi = true, f => f.A.Unit->r_ControllableForPlayerId = 0,
            f => f.A.Unit->r_ControllableForPlayerId = 9,
            f => f.A.Unit->r_CurrentSpeed = 1, f => f.A.Unit->r_CurrentSpeed = 7,
            f => f.A.Unit->r_SpeedBonus = 2, f => f.A.Unit->r_SpeedBonus = ushort.MaxValue,
            f => f.A.Reference = -1, f => f.A.Reference = 7,
            f => f.A.Unit->r_PathPlanStateBitFlags = 0,
            f => f.A.Unit->r_CurrentPathPlanIndex = f.A.Unit->r_PathPlanLength,
            f => f.A.Unit->r_PathPlanLength = 0,
            f => f.A.Unit->r_AIState = 105, f => f.A.Unit->r_AIState = 122,
            f => f.A.Unit->r_AIState = 104, f => f.A.Unit->r_AIState = 106,
            f => f.A.Unit->r_AIState = 130,
            f => f.OnResolve = () => f.A.Unit->r_GlobalId++,
            f => f.OnResolve = () => f.A.Unit->r_ControllableForPlayerId++,
            f => f.OnResolve = () => f.Ready = false
        };
        foreach (var arrange in cases)
        using (var f = new Fixture())
        {
            arrange(f); int calls = 0;
            byte[] before = Snapshot(f.A.Unit);
            long result = f.Run(() => { calls++; Must((f.A.Unit->N000000D4 & 255) == 0, "refused mutation leaves flag untouched"); return ReturnBits; });
            Must(result == ReturnBits && calls == 1 && f.C.WalkApplications == 0, "each refusal forwards once without a write");
            if (f.OnResolve == null) Must(before.AsSpan().SequenceEqual(Snapshot(f.A.Unit)), "refused native record remains byte exact");
        }
        using (var f = new Fixture())
        {
            int calls = 0;
            long result = f.C.Update(() => { calls++; return ReturnBits; }); // intentionally outside L
            Must(result == ReturnBits && calls == 1 && f.C.WalkApplications == 0, "foreign unlocked entry forwards unchanged");
        }
    }

    private static void PreparationFaults()
    {
        foreach (int fault in new[] { 1, 2, 3, 4, 5, 6 })
        using (var f = new Fixture())
        {
            f.A.Fault = fault;
            if (fault == 5) f.ThrowReady = true;
            if (fault == 6) f.OnResolve = () => throw new InvalidOperationException("controlled identity failure");
            int calls = 0;
            Must(f.Run(() => { calls++; return ReturnBits; }) == ReturnBits && calls == 1,
                "each preparation failure forwards once");
            Must(f.A.Unit->N000000D4 == 0xC3B2A100U && f.C.WalkApplications == 0, "preparation failure never writes");
        }
    }

    private static void NativeException()
    {
        using var f = new Fixture();
        var expected = new InvalidOperationException("controlled native continuation exception");
        Exception caught = null; int calls = 0;
        try { f.Run(() => { calls++; throw expected; }); } catch (Exception ex) { caught = ex; }
        Must(ReferenceEquals(caught, expected) && calls == 1, "original exception preserved; no retry");
        Must(f.A.Unit->N000000D4 == 0xC3B2A100U, "finally restores after original exception");
    }

    private static void PostIdentityChanges()
    {
        Action<Fixture>[] changes = {
            f => f.A.Unit->r_GlobalId++, f => f.A.Unit->r_ControllableForPlayerId++,
            f => f.A.Unit->r_UnitChimp = eChimps.CHIMP_TYPE_ARCHER,
            f => f.A.Unit->r_AliveState = (AliveState)0,
            f => f.A.Missing = true, f => f.A.Replace = true
        };
        foreach (var change in changes)
        using (var f = new Fixture())
        {
            Must(f.Run(() => { change(f); return ReturnBits; }) == ReturnBits, "changed identity preserves native return");
            Must(f.A.Unit->N000000D4 == 0xC3B2A101U && f.C.RestorationSkips == 1,
                "dead/changed allocation is deliberately not restored through captured pointer");
            Must(f.A.Second->N000000D4 == 0xC3B2A17EU, "replacement pointer stays byte exact");
        }
        using (var f = new Fixture())
        {
            f.Run(() => { *((byte*)f.A.Unit + 0x408) = 7; return 0; });
            Must((f.A.Unit->N000000D4 & 255) == 7 && f.C.RestorationSkips == 1, "independent byte change is not overwritten");
        }
        using (var f = new Fixture())
        {
            f.Run(() => { f.Ready = false; return 0; });
            Must(f.A.Unit->N000000D4 == 0xC3B2A100U, "readiness loss does not strand the owned byte");
        }
    }

    private static void NestingAndContext()
    {
        using (var f = new Fixture())
        {
            int calls = 0;
            Must(f.Run(() => {
                calls++;
                long inner = f.Run(() => { calls++; Must((f.A.Unit->N000000D4 & 255) == 1, "nested same-unit flag"); return 11; });
                Must(inner == 11 && (f.A.Unit->N000000D4 & 255) == 1, "inner restores outer temporary byte");
                return ReturnBits;
            }) == ReturnBits, "nested return bits");
            Must(calls == 2 && f.A.Unit->N000000D4 == 0xC3B2A100U, "outer finally restores original byte");
        }
        using (var f = new Fixture())
        {
            f.Run(() => {
                f.A.Context = 2;
                f.Run(() => { Must((f.A.Second->N000000D4 & 255) == 1, "nested different unit gets own input"); return 1; });
                Must((f.A.Second->N000000D4 & 255) == 0x7E, "inner restores second unit");
                return 0;
            });
            Must(f.A.Unit->N000000D4 == 0xC3B2A100U, "changed current context cannot redirect outer restoration");
        }
    }

    private static void Disposal()
    {
        foreach (bool eligible in new[] { true, false })
        using (var f = new Fixture())
        {
            if (!eligible) f.Key = null;
            f.Run(() => {
                bool refused = false;
                try { f.C.Dispose(); } catch (InvalidOperationException) { refused = true; }
                Must(refused, "in-flight disposal refused even for pass-through callbacks"); return 0;
            });
            Must(f.A.Unit->N000000D4 == 0xC3B2A100U, "refused disposal preserves outer finally");
            bool lockRefused = false;
            try { f.C.Dispose(); } catch (InvalidOperationException) { lockRefused = true; }
            Must(lockRefused, "external dispose must own L");
            lock (f.Gate) { f.C.Dispose(); f.C.Dispose(); }
            long previous = f.C.WalkApplications;
            Must(f.Run(() => ReturnBits) == ReturnBits && f.C.WalkApplications == previous, "stopped controller forwards without writes");
        }
    }

    private static void LoggingBounds()
    {
        using var f = new Fixture();
        for (int i = 0; i < 50; i++) f.Run(() => 0);
        Must(f.Notes.Count == 30, "readback sampling is bounded per unit");
        f.ThrowNote = true;
        f.A.Unit->r_GlobalId++;
        Must(f.Run(() => ReturnBits) == ReturnBits && f.A.Unit->N000000D4 == 0xC3B2A100U, "logger failure cannot lose native result or restoration");
    }

    private static void WarmAllocations()
    {
        using var f = new Fixture();
        VanguardNativeUpdate native = () => ReturnBits;
        for (int i = 0; i < 100; i++) f.Run(native);
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 10000; i++) f.Run(native);
        long allocated = GC.GetAllocatedBytesForCurrentThread() - before;
        Must(allocated == 0, "warmed actual wrapper adds no per-update managed allocation after bounded diagnostics");
        before = GC.GetAllocatedBytesForCurrentThread();
        byte[] positive = new byte[4096];
        long control = GC.GetAllocatedBytesForCurrentThread() - before;
        GC.KeepAlive(positive);
        Must(control >= 4096, "allocation meter has a measured positive control");
        Console.WriteLine("NET wrapper warm10000 allocation=" + allocated + "B; positive=" + control + "B; controlled records/continuation, not native or Mono.");
    }

    private static byte[] Snapshot(GameUnit* unit) => new ReadOnlySpan<byte>(unit, sizeof(GameUnit)).ToArray();

    private sealed class Fixture : IDisposable
    {
        internal readonly object Gate = new object();
        internal readonly Access A = new Access();
        internal readonly List<string> Notes = new List<string>();
        internal readonly VanguardMovementController C;
        internal string Key = "byzantine:vanguard";
        internal bool Ready = true, ThrowReady, ThrowNote;
        internal Action OnResolve;
        internal Fixture()
        {
            C = new VanguardMovementController(Gate, A, _ => { OnResolve?.Invoke(); return Key; },
                () => ThrowReady ? throw new InvalidOperationException("controlled readiness failure") : Ready,
                text => { if (ThrowNote) throw new InvalidOperationException("controlled logger failure"); Notes.Add(text); });
        }
        internal long Run(VanguardNativeUpdate continuation) { lock (Gate) return C.Update(continuation); }
        public void Dispose() { lock (Gate) C.Dispose(); A.Dispose(); }
    }

    private sealed class Access : VanguardMovementAccess, IDisposable
    {
        internal readonly GameUnit* Unit, Second;
        internal int Context = 1, Reference = 2, Fault;
        internal bool Missing, Replace, Multi;
        private int lookups;
        internal Access()
        {
            Unit = (GameUnit*)Marshal.AllocHGlobal(sizeof(GameUnit));
            Second = (GameUnit*)Marshal.AllocHGlobal(sizeof(GameUnit));
            *Unit = NewUnit(101, 0); *Second = NewUnit(102, 0x7E);
        }
        private static GameUnit NewUnit(uint global, byte walk) => new GameUnit {
            r_GlobalId = global, r_ControllableForPlayerId = 1, r_AliveState = AliveState.IsAlive,
            r_UnitChimp = eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER, r_AIState = 101,
            r_CurrentSpeed = 2, r_CurrentSpeed2 = 2, r_SpeedBonus = 1,
            r_PathPlanStateBitFlags = 2, r_CurrentPathPlanIndex = 0, r_PathPlanLength = 20,
            N000000D4 = 0xC3B2A100U | walk };
        internal override int CurrentSlot() => Fault == 1 ? throw new InvalidOperationException("controlled context failure") : Context;
        internal override bool Multiplayer() => Fault == 2 ? throw new InvalidOperationException("controlled multiplayer failure") : Multi;
        internal override int CrossbowmanDelay() => Fault == 3 ? throw new InvalidOperationException("controlled default failure") : Reference;
        internal override bool TryGetUnit(int slot, out GameUnit* unit)
        {
            if (Fault == 4 && ++lookups == 2) throw new InvalidOperationException("controlled reacquisition failure");
            unit = Missing ? null : slot == 1 ? (Replace ? Second : Unit) : slot == 2 ? Second : null;
            return unit != null;
        }
        public void Dispose() { Marshal.FreeHGlobal((IntPtr)Unit); Marshal.FreeHGlobal((IntPtr)Second); }
    }
}
