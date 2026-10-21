// PRIVATE SOURCE ONLY. Later execution tests the ACTUAL qualifier, not actual RedBird
// preparation/emission, NativeMemoryManager, VirtualQuery, hooks, callback execution or Enable.
using System;
using System.Collections.Generic;
using System.IO;
using Iced.Intel;
using Microsoft.Extensions.Logging;
using RedBird.Abstractions.Hooks;
using static Iced.Intel.AssemblerRegisters;

namespace ByzantineSelfTest.GuardTests
{
    internal static class S2PreparedStubQualifierTests
    {
        private const ulong Image = 0x180000000, Stub = 0x182000000, Callback = 0x183123450;
        private const string Name = "S2Cadence.Test";
        private const string Format = "[{Name}] compiled stub at 0x{AllocatedStubAddress:X16}, size: {StubCodeLength} bytes (target: 0x{TargetAddress:X16}).";
        private static int _passed, _failed;
        internal static (int Passed, int Failed) Run()
        {
            _passed = _failed = 0;
            EventAndJoinCases(); SyntheticEncodingCases();
            Console.WriteLine("S2PreparedStubQualifierTests: " + _passed + " PASS, " + _failed + " FAIL (synthetic/value boundaries; no actual native preparation)");
            return (_passed, _failed);
        }
        private static void T(string name, bool passed)
        { if (passed) _passed++; else _failed++; Console.WriteLine((passed ? "PASS " : "FAIL ") + "S2_PREPARED " + name); }
        private static List<KeyValuePair<string, object>> Fields()
        {
            return new List<KeyValuePair<string, object>> {
                new KeyValuePair<string, object>("Name", Name),
                new KeyValuePair<string, object>("AllocatedStubAddress", Stub),
                new KeyValuePair<string, object>("StubCodeLength", 512),
                new KeyValuePair<string, object>("TargetAddress", Image + 0x184229),
                new KeyValuePair<string, object>("{OriginalFormat}", Format) };
        }
        private static void Emit(S2PreparedStubQualifier q, object state, LogLevel level = LogLevel.Information,
            int id = 25, string eventName = "InlineHookStubCompiled", Exception exception = null, string category = "X64InlineHook")
        {
            // Formatter deliberately throws if called: public structured state is the only input.
            q.CreateLogger(category).Log(level, new EventId(id, eventName), state, exception,
                (value, error) => { throw new InvalidOperationException("formatter must remain unused"); });
        }
        private static bool Join(S2PreparedStubQualifier q, HookState state = HookState.Prepared, bool installed = false,
            ulong target = Image + 0x184229, ulong address = Stub, int displaced = 15)
        { int length; string why; return q.TryJoinPrepared(state, installed, target, address, displaced, out length, out why) && length == 512; }
        private static void BadField(string label, int index, string key, object value)
        {
            var q = new S2PreparedStubQualifier(Name, Image); var fields = Fields();
            fields[index] = new KeyValuePair<string, object>(key, value); Emit(q, fields);
            T(label, !Join(q));
        }
        private static void EventAndJoinCases()
        {
            var q = new S2PreparedStubQualifier(Name, Image);
            T("missing event refuses", !Join(q)); Emit(q, Fields());
            T("typed five-key event and Prepared identity join", Join(q));
            T("installed refuses", !Join(q, installed: true));
            T("wrong target refuses", !Join(q, target: Image + 0x184230));
            T("wrong public stub refuses", !Join(q, address: Stub + 16));
            T("wrong displaced TARGET byte count refuses", !Join(q, displaced: 14));
            T("nonprepared state refuses", !Join(q, state: HookState.Disposed));
            Emit(q, Fields()); T("duplicate event poisons join", !Join(q));
            BadField("wrong hook name", 0, "Name", "other");
            BadField("wrong target value", 3, "TargetAddress", Image + 0x184238);
            BadField("UInt32 address not UInt64", 1, "AllocatedStubAddress", (uint)1);
            BadField("Int64 length not Int32", 2, "StubCodeLength", (long)512);
            BadField("zero address", 1, "AllocatedStubAddress", (ulong)0);
            BadField("noncanonical/range address", 1, "AllocatedStubAddress", ulong.MaxValue);
            BadField("zero length", 2, "StubCodeLength", 0);
            BadField("length above64KiB", 2, "StubCodeLength", 65537);
            BadField("wrong format", 4, "{OriginalFormat}", "unrelated");
            BadField("duplicate field", 4, "Name", Name);
            BadField("unknown field", 4, "extra", true);
            q = new S2PreparedStubQualifier(Name, Image); var missing = Fields(); missing.RemoveAt(4); Emit(q, missing);
            T("missing original format refuses", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, Fields(), level: LogLevel.Warning); T("wrong event level refuses", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, Fields(), eventName: "other"); T("wrong event name refuses", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, Fields(), id: 26); T("other event ignored", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, Fields(), exception: new Exception("fixture")); T("exception event refuses", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, Fields(), category: "other"); T("wrong factory category ignored", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); Emit(q, new object()); T("untyped state refuses", !Join(q));
            q = new S2PreparedStubQualifier(Name, Image); var extra = Fields(); extra.Add(new KeyValuePair<string, object>("sixth", 0)); Emit(q, extra); T("sixth field refuses bounded state", !Join(q));
            S2PreparedStubReadout result; string reason;
            q = new S2PreparedStubQualifier(Name, Image);
            T("missing actual hook refuses without native read", !q.TryQualifyPrepared(null, out result, out reason) && reason == "prepared-missing");
            T("qualification attempt cannot retry", !q.TryQualifyPrepared(null, out result, out reason) && reason == "qualification-attempted");
        }

        private static bool Valid(byte[] bytes, ulong stub, out S2PreparedStubReadout result)
        { string why; return S2PreparedStubQualifier.TryValidateEncoding(bytes, stub, Image, out result, out why); }
        private static void SyntheticEncodingCases()
        {
            foreach (ulong origin in new[] { Stub, Image - 0x60000000UL, Image + 0x60000000UL })
            {
                var bytes = SyntheticWindowsAll(origin, 0); S2PreparedStubReadout result;
                bool valid = Valid(bytes, origin, out result);
                T("source-modeled synthetic encoding at " + origin.ToString("X"), valid && result.CallbackAddress == Callback &&
                    result.TakenTarget == Image + 0x184992 && result.NormalTarget == Image + 0x184238 &&
                    result.CodeLength == bytes.Length && result.CodeSHA256.Length == 64 && !result.CallbackExecutableMappingObserved);
            }
            string[] failures = { "save offset", "shadow space", "restore slot", "zero callback", "compare operand", "JGE instead of JLE", "normal tail", "missing POPFQ", "extra register write", "replay load offset", "wrong initial context size", "taken branch destination", "extra callback", "unexpected XMM operation" };
            for (int fault = 1; fault <= failures.Length; fault++)
            {
                S2PreparedStubReadout result;
                T("synthetic corruption: " + failures[fault - 1], !Valid(SyntheticWindowsAll(Stub, fault), Stub, out result));
            }
            var good = SyntheticWindowsAll(Stub, 0); S2PreparedStubReadout ignored;
            var truncated = new byte[good.Length - 1]; Array.Copy(good, truncated, truncated.Length);
            T("truncated final pointer refuses", !Valid(truncated, Stub, out ignored));
            var appended = new byte[good.Length + 1]; Array.Copy(good, appended, good.Length); appended[good.Length] = 0x90;
            T("trailing instruction refuses", !Valid(appended, Stub, out ignored));
            T("excessive readback refuses", !Valid(new byte[65537], Stub, out ignored));
            T("null bytes refuses", !Valid(null, Stub, out ignored));
            T("wrapped/invalid stub refuses", !Valid(good, ulong.MaxValue - 8, out ignored));
            T("decoded callback address is not claimed independent identity", !S2PreparedStubReadout.CallbackIdentityIndependentlyProven);
            T("one conservative code slab charged, runtime allocation unknown", S2PreparedStubReadout.NativeCodeReservationChargeBytes == 65536 && S2PreparedStubReadout.RuntimeThunkJitNativeBytes.StartsWith("UNKNOWN", StringComparison.Ordinal));
            // RawReadback is populated by the real native reader, which this suite does not run.
            var raw = new S2PreparedStubReadback(Stub, truncated);
            T("failure raw container has exact bytes/hash without invented resolved targets", raw.CodeBytes == truncated && raw.CodeLength == truncated.Length && raw.CodeSHA256.Length == 64);
        }

        // Independent SOURCE-MODELED fixture, assembled only by a later managed test.
        // It does NOT call ContextStub/Generate/PinDelegate/NativeMemoryManager or execute bytes.
        private static byte[] SyntheticWindowsAll(ulong origin, int fault)
        {
            var a = new Assembler(64);
            a.sub(rsp, fault == 11 ? 136 : 144);
            AssemblerRegister64[] low = { rax, rbx, rcx, rdx, rsi, rdi, rbp };
            for (int i = 0; i < low.Length; i++) a.mov(__qword_ptr[rsp + (fault == 1 && i == 1 ? 16 : i * 8)], low[i]);
            a.lea(rax, __qword_ptr[rsp + 144]); a.mov(__qword_ptr[rsp + 56], rax);
            AssemblerRegister64[] high = { r8, r9, r10, r11, r12, r13, r14, r15 };
            for (int i = 0; i < high.Length; i++) a.mov(__qword_ptr[rsp + 64 + i * 8], high[i]);
            a.pushfq(); a.pop(rax); a.mov(__qword_ptr[rsp + 128], rax); a.mov(rax, __qword_ptr[rsp]);
            a.mov(rax, rsp); a.mov(rcx, rax); a.and(rsp, -16); a.sub(rsp, 16); a.mov(__qword_ptr[rsp], rax);
            a.sub(rsp, fault == 2 ? 24 : 32); a.mov(rax, fault == 4 ? 0UL : Callback); a.call(rax); a.add(rsp, 32);
            if (fault == 13) a.call(rax);
            a.mov(rsp, __qword_ptr[rsp]); a.mov(rax, __qword_ptr[rsp + 128]); a.push(rax);
            if (fault != 8) a.popfq();
            for (int i = high.Length - 1; i >= 0; i--) a.mov(high[i], __qword_ptr[rsp + (fault == 3 && i == 7 ? 112 : 64 + i * 8)]);
            for (int i = low.Length - 1; i >= 0; i--) a.mov(low[i], __qword_ptr[rsp + i * 8]);
            a.add(rsp, 144);
            if (fault == 9) a.mov(rax, 123UL);
            if (fault == 14) a.pxor(xmm0, xmm0);
            a.mov(ecx, __dword_ptr[r8 + (fault == 10 ? 0x9ad : 0x9ac)]); a.cmp(edx, fault == 5 ? ecx : eax);
            if (fault == 6) a.jge(Image + 0x184992); else a.jle(Image + (fault == 12 ? 0x184993UL : 0x184992UL));
            a.db(new byte[] { 0xff, 0x25, 0, 0, 0, 0 }); a.dq(Image + (fault == 7 ? 0x184239UL : 0x184238UL));
            using (var stream = new MemoryStream())
            {
                string error; AssemblerResult result;
                if (!a.TryAssemble(new StreamCodeWriter(stream), origin, out error, out result)) throw new InvalidOperationException("synthetic fixture assembly: " + error);
                return stream.ToArray();
            }
        }
    }
}
