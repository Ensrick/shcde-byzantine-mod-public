using System;
using System.Collections.Generic;
using System.Linq;
using ByzantineMountedHybrid;

// FWP-D2-01 / FWP-D2-02 (0.1.3): the production live-patch policy on synthetic byte images.
// No game, no native module: every byte here is written by this file.
internal static class PatchPolicyChecks
{
    private static string Refusal(Action action)
    {
        try { action(); return null; }
        catch (InvalidOperationException ex) { return ex.Message; }
    }

    // RedBird-style inline hook bytes (the shape SE's engage-range hooks write): an absolute
    // jmp [rip+0] with its 8-byte target, then NOP filler to the displaced length.
    private static byte[] Stub(byte[] source, int baseRva, int at, int length)
    {
        var live = (byte[])source.Clone(); int o = at - baseRva;
        live[o] = 0xFF; live[o + 1] = 0x25; for (int i = 2; i < 6; i++) live[o + i] = 0;
        for (int i = 0; i < 8; i++) live[o + 6 + i] = (byte)(0x11 * (i + 1));
        for (int i = 14; i < length; i++) live[o + i] = 0x90;
        return live;
    }

    internal static void Run(Action<bool, string> need)
    {
        Spans(need);
#if !RED_PROBE
        RealSpanTable(need); // reads the 0.1.3 production span table
#endif
        CallOnly(need);
    }

    private static void Spans(Action<bool, string> need)
    {
        const int Base = 0x1000;
        byte[] image = Enumerable.Repeat((byte)0x90, 0x100).ToArray();
        int[] calls = { 0x1040, 0x1080 };
        foreach (int c in calls) { image[c - Base] = 0xE8; BitConverter.GetBytes(0x1234).CopyTo(image, c - Base + 1); }
        var own = new List<CodeSpan> { new CodeSpan(Base, 32) };
        own.AddRange(calls.Select(c => new CodeSpan(c, 5)));
        var none = Array.Empty<CodeSpan>();

        byte[] adjacent = Stub(Stub(image, Base, 0x1030, 16), Base, 0x1085, 15);
        var declared = new[] { new CodeSpan(0x1030, 16), new CodeSpan(0x1085, 15) };
        OwnSpanReport report = null;
        string error = Refusal(() => report = LivePatchPolicy.RequireOwnSpans(adjacent, image, Base, own, declared, "synthetic SE list"));
        need(error == null && report.ForeignBytes == 28 && report.ForeignRuns == 2 && report.Declared.Count == 2,
            "synthetic: SE-style stubs ending exactly at one hybrid CALL and starting right after another pass (declared and live)" + (error == null ? "" : ": " + error));
        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(adjacent, image, Base, own, none, "live only"));
        need(error == null, "synthetic: the same adjacent stubs pass without SE's hook list (live-versus-disk only)");

        byte[] reaching = Stub(image, Base, 0x1031, 16);
        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(reaching, image, Base, own, none, "live only"));
        need(error != null && error.Contains("conflict at RVA 1040"), "synthetic: a stub whose displaced bytes reach one byte into a hybrid CALL is refused at that byte");

        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(image, image, Base, own, new[] { new CodeSpan(0x103C, 8) }, "synthetic SE list"));
        need(error != null && error.Contains("conflict at RVA 1040") && error.Contains("declared foreign span"),
            "synthetic: a declared foreign span over a hybrid CALL is refused even while its bytes still match the disk image");

        byte[] retargeted = (byte[])image.Clone(); retargeted[0x1042 - Base] ^= 1;
        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(retargeted, image, Base, own, none, "live only"));
        need(error != null && error.Contains("conflict at RVA 1042"), "synthetic: a retargeted hybrid CALL (one rel32 byte changed) is refused");

        byte[] entry = (byte[])image.Clone(); entry[5] = 0xCC;
        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(entry, image, Base, own, none, "live only"));
        need(error != null && error.Contains("conflict at RVA 1005"), "synthetic: a change inside the outer update entry span is refused");
    }

#if !RED_PROBE
    // The production span table on a synthetic image laid out at the real RVAs.
    private static void RealSpanTable(Action<bool, string> need)
    {
        int Base = HybridController.UpdateRva, length = NativeCallerRoutes.FunctionLength;
        var own = NativeCallerRoutes.OwnSpans();
        int[] sites = NativeCallerRoutes.QuerySites.Concat(NativeCallerRoutes.ShootSites).OrderBy(s => s).ToArray();
        need(own.Length == 9 && own[0].Start == Base && own[0].Length == NativeCallerRoutes.EntryLength &&
            own.Skip(1).Select(s => s.Start).SequenceEqual(sites) && own.Skip(1).All(s => s.Length == 5),
            "own spans are exactly the outer update entry and the eight five-byte CALL sites");
        byte[] image = Enumerable.Repeat((byte)0x90, length).ToArray();
        foreach (int s in sites) image[s - Base] = 0xE8;
        // SE 2.14.1 engage-range sites in this function and their displaced lengths
        // (CrusaderDE.dll at the pinned hash: cmp/jcc/mov/mov ending at the next CALL).
        var se = new[] { new CodeSpan(0x16E62C, 16), new CodeSpan(0x16E73F, 15), new CodeSpan(0x16E97A, 15) };
        byte[] live = image;
        foreach (var s in se) live = Stub(live, Base, s.Start, s.Length);
        need(se.All(s => sites.Contains(s.End)), "SE engage-range spans 16E62C+16, 16E73F+15 and 16E97A+15 end exactly at hybrid CALLs 16E63C, 16E74E and 16E989");
        string error = Refusal(() => LivePatchPolicy.RequireOwnSpans(live, image, Base, own, se, "synthetic SE list"));
        need(error == null, "synthetic image at the real RVAs: the three SE engage-range stubs pass beside the production span table" + (error == null ? "" : ": " + error));
        byte[] shifted = Stub(image, Base, 0x16E62D, 16);
        error = Refusal(() => LivePatchPolicy.RequireOwnSpans(shifted, image, Base, own, Array.Empty<CodeSpan>(), "live only"));
        need(error != null && error.Contains("conflict at RVA 16E63C"), "synthetic image at the real RVAs: the same stub one byte later overlaps CALL 16E63C and is refused");
    }

#endif

    private static void CallOnly(Action<bool, string> need)
    {
        const ulong Address = 0x7FF600001000UL, Code = 0x7FF610000000UL, Slot = 0x7FF600101000UL;
        const int Rva = 0x1000;
        // A hand-written prologue: mov [rsp+8],rbx; mov [rsp+10h],rsi; push rdi; sub rsp,20h;
        // mov edi,edx; mov rsi,rcx; xor eax,eax. Instruction boundaries 5,10,11,15,17,20,22.
        byte[] prologue = { 0x48, 0x89, 0x5C, 0x24, 0x08, 0x48, 0x89, 0x74, 0x24, 0x10, 0x57, 0x48, 0x83, 0xEC, 0x20,
            0x8B, 0xFA, 0x48, 0x8B, 0xF1, 0x33, 0xC0 };
        byte[] image = Enumerable.Repeat((byte)0x90, 64).ToArray(); prologue.CopyTo(image, 0);
        bool Executable(ulong a) => a >= Code && a < Code + 0x1000;
        var slots = new Dictionary<ulong, ulong> { [Slot] = Code + 0x80 };
        ulong? Pointer(ulong a) => slots.TryGetValue(a, out ulong v) ? v : (ulong?)null;
        CallableEntry state = CallableEntry.Pristine; string detail = null;
        string Classify(byte[] window)
        {
            state = CallableEntry.Pristine; detail = null;
            return Refusal(() => state = LivePatchPolicy.ClassifyCallable(window.AsSpan(0, 32), image, Address, Rva, Pointer, Executable, out detail));
        }
        byte[] Live() => image.Take(32).ToArray();
        byte[] Rel(ulong target) { var l = Live(); l[0] = 0xE9; BitConverter.GetBytes(checked((int)((long)target - (long)(Address + 5)))).CopyTo(l, 1); return l; }
        byte[] Absolute(byte filler) { var l = Live(); l[0] = 0xFF; l[1] = 0x25; for (int i = 2; i < 6; i++) l[i] = 0; BitConverter.GetBytes(Code + 0x40).CopyTo(l, 6); l[14] = filler; return l; }

        string error = Classify(Live());
        need(error == null && state == CallableEntry.Pristine, "synthetic call-only: a pristine entry passes");
        error = Classify(Rel(Code + 0x40));
        need(error == null && state == CallableEntry.ForeignDetour, "synthetic call-only: a five-byte jmp rel32 entry detour to executable memory passes" + (error == null ? "" : ": " + error));
        error = Classify(Absolute(0x90));
        need(error == null && state == CallableEntry.ForeignDetour && detail.Contains("displaced 15"),
            "synthetic call-only: an inline jmp [rip] absolute detour with NOP filler to the next boundary passes" + (error == null ? "" : ": " + error));
        error = Classify(Absolute(0xCC));
        need(error == null && state == CallableEntry.ForeignDetour, "synthetic call-only: the same detour with INT3 filler passes");
        var movJmp = Live(); movJmp[0] = 0x48; movJmp[1] = 0xB8; BitConverter.GetBytes(Code + 0x60).CopyTo(movJmp, 2); movJmp[10] = 0xFF; movJmp[11] = 0xE0;
        for (int i = 12; i < 15; i++) movJmp[i] = 0x90;
        error = Classify(movJmp);
        need(error == null && state == CallableEntry.ForeignDetour, "synthetic call-only: a mov rax,imm64; jmp rax entry detour passes" + (error == null ? "" : ": " + error));
        var indirect = Live(); indirect[0] = 0xFF; indirect[1] = 0x25; BitConverter.GetBytes(checked((int)((long)Slot - (long)(Address + 6)))).CopyTo(indirect, 2);
        for (int i = 6; i < 10; i++) indirect[i] = 0x90;
        error = Classify(indirect);
        need(error == null && state == CallableEntry.ForeignDetour && detail.Contains("0x" + (Code + 0x80).ToString("X")),
            "synthetic call-only: a jmp [rip+slot] detour through a readable pointer slot passes" + (error == null ? "" : ": " + error));
        slots.Clear();
        error = Classify(indirect);
        need(error != null && error.Contains("unreadable"), "synthetic call-only: a jmp [rip+slot] detour whose slot cannot be read is refused");

        error = Classify(Rel(Code + 0x2000));
        need(error != null && error.Contains("not executable"), "synthetic call-only: an entry jump to non-executable memory is refused");
        error = Classify(Rel(Address + 0x20));
        need(error != null && error.Contains("back into the function"), "synthetic call-only: an entry jump back into the function body is refused");
        var tail = Rel(Code + 0x40); tail[20] = 0x41;
        error = Classify(tail);
        need(error != null && error.Contains("+20"), "synthetic call-only: a detour that also rewrites bytes after the displaced entry is refused");
        error = Classify(Absolute(0x41));
        need(error != null && error.Contains("filler"), "synthetic call-only: non-NOP garbage between the detour and the next boundary is refused");
        var rewritten = Live(); rewritten[0] = 0x33; rewritten[1] = 0xC0; rewritten[2] = 0xC3;
        error = Classify(rewritten);
        need(error != null && error.Contains("conflict at RVA 1000"), "synthetic call-only: a rewritten entry that is not a detour (xor eax,eax; ret) is refused");
    }
}
