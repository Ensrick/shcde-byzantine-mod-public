using Iced.Intel;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace ByzantineMountedHybrid
{
    // A half-open native code range [Start, Start + Length), in RVAs of CrusaderDE.dll.
    internal readonly struct CodeSpan
    {
        internal readonly int Start, Length;
        internal CodeSpan(int start, int length)
        {
            if (length <= 0) throw new ArgumentOutOfRangeException(nameof(length));
            Start = start; Length = length;
        }
        internal int End => Start + Length;
        internal bool Contains(int rva) => rva >= Start && rva < End;
        internal bool Overlaps(CodeSpan other) => Start < other.End && other.Start < End;
        public override string ToString() => Start.ToString("X") + "+" + Length;
    }

    internal sealed class OwnSpanReport
    {
        internal int OwnSpans, ForeignBytes, ForeignRuns;
        internal IReadOnlyList<CodeSpan> Declared = Array.Empty<CodeSpan>();
        internal string DeclaredSource = "";
        public override string ToString() =>
            "own spans pristine=" + OwnSpans + " foreign bytes outside own spans=" + ForeignBytes + " in " + ForeignRuns +
            " runs; declared SE spans=" + Declared.Count + (Declared.Count == 0 ? "" : " (" + string.Join(", ", Declared.Select(s => s.ToString())) + ")") +
            " source=" + DeclaredSource;
    }

    internal enum CallableEntry { Pristine, ForeignDetour }

    // FWP-D2-01 / FWP-D2-02 (0.1.3). The hybrid verifies the bytes it owns, not whole functions.
    // Pure functions over byte windows so the policy is testable on synthetic images.
    internal static class LivePatchPolicy
    {
        internal const string ConflictPrefix = "Mounted hybrid live controller conflict at RVA ";

        // Every own span must be byte-identical to the disk image. Other live differences
        // (Script Extender inline stubs, another mod's hook) are accepted when they do not
        // overlap an own span. Declared foreign spans (SE's published hook list) must not
        // overlap an own span either, even where their bytes happen to match. Fail closed.
        internal static OwnSpanReport RequireOwnSpans(ReadOnlySpan<byte> live, ReadOnlySpan<byte> image, int baseRva,
            IReadOnlyList<CodeSpan> own, IReadOnlyList<CodeSpan> declared, string declaredSource)
        {
            if (live.Length != image.Length || live.Length == 0) throw new ArgumentException("Live and image windows must have the same nonzero length.");
            var window = new CodeSpan(baseRva, live.Length);
            foreach (var o in own)
                if (o.Start < window.Start || o.End > window.End) throw new ArgumentException("Own span " + o + " lies outside the checked window " + window + ".");
            foreach (var d in declared)
                foreach (var o in own)
                    if (d.Overlaps(o))
                        throw new InvalidOperationException(ConflictPrefix + Math.Max(d.Start, o.Start).ToString("X") +
                            ": declared foreign span " + d + " (" + declaredSource + ") overlaps own span " + o + "; existing hook retained.");
            var report = new OwnSpanReport { OwnSpans = own.Count, Declared = declared, DeclaredSource = declaredSource };
            bool inRun = false;
            for (int n = 0; n < live.Length; n++)
            {
                if (live[n] == image[n]) { inRun = false; continue; }
                int rva = baseRva + n;
                foreach (var o in own)
                    if (o.Contains(rva))
                        throw new InvalidOperationException(ConflictPrefix + rva.ToString("X") + ": live bytes differ inside own span " + o + "; existing patch retained.");
                report.ForeignBytes++;
                if (!inRun) { report.ForeignRuns++; inRun = true; }
            }
            return report;
        }

        // For a function the hybrid only calls (it never patches it). Its disk bytes are pinned
        // separately. Live, the entry may be pristine or carry another owner's entry detour: one
        // unconditional jump (rel32/rel8, RIP-indirect, or mov r64,imm64 + jmp r64) to executable
        // memory outside the pinned window, then NOP/INT3/original filler up to the next original
        // instruction boundary, then the original bytes. Anything else is refused.
        internal static CallableEntry ClassifyCallable(ReadOnlySpan<byte> live, ReadOnlySpan<byte> image, ulong address, int rva,
            Func<ulong, ulong?> readPointer, Func<ulong, bool> isExecutable, out string detail)
        {
            if (live.Length == 0 || image.Length < live.Length) throw new ArgumentException("The pinned image window must cover the live window.");
            if (live.SequenceEqual(image.Slice(0, live.Length))) { detail = "pristine"; return CallableEntry.Pristine; }
            byte[] liveBytes = live.ToArray();
            var decoder = Decoder.Create(64, new ByteArrayCodeReader(liveBytes), address);
            Instruction first = decoder.Decode();
            if (first.IsInvalid) throw Refuse(rva, "entry bytes do not decode");
            ulong target; int prefix; string kind;
            if (first.Mnemonic == Mnemonic.Jmp && (first.Op0Kind == OpKind.NearBranch64 || first.Op0Kind == OpKind.NearBranch32))
            {
                target = first.NearBranchTarget; prefix = first.Length; kind = "jmp rel";
            }
            else if (first.Mnemonic == Mnemonic.Jmp && first.Op0Kind == OpKind.Memory && first.IsIPRelativeMemoryOperand)
            {
                ulong slot = first.IPRelativeMemoryAddress;
                if (slot == address + (ulong)first.Length && first.Length + 8 <= liveBytes.Length)
                {
                    target = BitConverter.ToUInt64(liveBytes, first.Length); prefix = first.Length + 8; kind = "jmp [rip] inline absolute";
                }
                else if (slot >= address && slot < address + (ulong)image.Length)
                    throw Refuse(rva, "indirect jump slot lies inside the function");
                else
                {
                    target = readPointer(slot) ?? throw Refuse(rva, "indirect jump slot 0x" + slot.ToString("X") + " is unreadable");
                    prefix = first.Length; kind = "jmp [rip] slot";
                }
            }
            else if (first.Mnemonic == Mnemonic.Mov && first.Op0Kind == OpKind.Register && first.Op0Register.IsGPR64() &&
                first.Op1Kind == OpKind.Immediate64)
            {
                Instruction second = decoder.Decode();
                if (second.IsInvalid || second.Mnemonic != Mnemonic.Jmp || second.Op0Kind != OpKind.Register || second.Op0Register != first.Op0Register)
                    throw Refuse(rva, "entry rewritten without a recognizable detour jump");
                target = first.Immediate64; prefix = first.Length + second.Length; kind = "mov reg,imm64; jmp reg";
            }
            else throw Refuse(rva, "entry rewritten without a recognizable detour jump");
            if (prefix > liveBytes.Length) throw Refuse(rva, "detour jump is longer than the checked window");
            if (target >= address && target < address + (ulong)image.Length) throw Refuse(rva, "detour jumps back into the function");
            if (!isExecutable(target)) throw Refuse(rva, "detour target 0x" + target.ToString("X") + " is not executable memory");
            var original = Decoder.Create(64, new ByteArrayCodeReader(image.ToArray()), address);
            int boundary = 0;
            while (boundary < prefix)
            {
                Instruction i = original.Decode();
                if (i.IsInvalid) throw Refuse(rva, "pinned entry does not decode");
                boundary += i.Length;
            }
            for (int n = prefix; n < Math.Min(boundary, liveBytes.Length); n++)
                if (liveBytes[n] != 0x90 && liveBytes[n] != 0xCC && liveBytes[n] != image[n])
                    throw Refuse(rva, "displaced filler at +" + n + " is neither NOP, INT3 nor original");
            for (int n = boundary; n < liveBytes.Length; n++)
                if (liveBytes[n] != image[n]) throw Refuse(rva, "bytes after the displaced entry differ at +" + n);
            detail = "foreign entry detour (" + kind + " -> 0x" + target.ToString("X") + ", displaced " + boundary + " bytes)";
            return CallableEntry.ForeignDetour;
        }

        private static InvalidOperationException Refuse(int rva, string why) =>
            new InvalidOperationException("Mounted hybrid conflict at RVA " + rva.ToString("X") + ": " + why + "; existing detour retained.");
    }

    // Read-only queries of the live process; used only by production glue.
    internal static class LiveMemory
    {
        [StructLayout(LayoutKind.Sequential)]
        private struct MemoryBasicInformation
        {
            public IntPtr BaseAddress, AllocationBase;
            public uint AllocationProtect, PartitionId;
            public UIntPtr RegionSize;
            public uint State, Protect, Type, Alignment;
        }
        [DllImport("kernel32.dll")] private static extern UIntPtr VirtualQuery(IntPtr address, out MemoryBasicInformation info, UIntPtr length);
        private const uint Commit = 0x1000, Guard = 0x100, Execute = 0x10 | 0x20 | 0x40 | 0x80, Readable = 0x02 | 0x04 | 0x08 | 0x20 | 0x40 | 0x80;
        private static bool Protection(ulong address, uint mask)
        {
            if (VirtualQuery(new IntPtr(unchecked((long)address)), out var info, (UIntPtr)(ulong)Marshal.SizeOf<MemoryBasicInformation>()) == UIntPtr.Zero) return false;
            return info.State == Commit && (info.Protect & Guard) == 0 && (info.Protect & mask) != 0;
        }
        internal static bool IsExecutable(ulong address) => address != 0 && Protection(address, Execute);
        internal static ulong? ReadPointer(ulong address) =>
            address != 0 && Protection(address, Readable) && Protection(address + 7, Readable)
                ? unchecked((ulong)Marshal.ReadInt64(new IntPtr(unchecked((long)address)))) : (ulong?)null;
    }

    // Script Extender 2.14 publishes its engage-range inline hooks, including the ones inside
    // the Horse Archer update (SE v2.14.1 Detours/BulkUnitDetours.cs:1136, 1153-1164, 1322).
    // An SE without that list leaves the live-versus-disk comparison as the only guard.
    internal static class SeEngageSpans
    {
        internal static IReadOnlyList<CodeSpan> Read(IntPtr module, CodeSpan window, out string source)
        {
            try
            {
                var spans = ReadCore(module, window);
                source = "SE BulkUnitDetours.UnitEngageRangedHooks";
                return spans;
            }
            catch (MissingMemberException ex) { source = "SE engage-hook list unavailable (" + ex.GetType().Name + "); live bytes only"; }
            catch (TypeLoadException ex) { source = "SE engage-hook list unavailable (" + ex.GetType().Name + "); live bytes only"; }
            return Array.Empty<CodeSpan>();
        }

        [MethodImpl(MethodImplOptions.NoInlining)]
        private static IReadOnlyList<CodeSpan> ReadCore(IntPtr module, CodeSpan window)
        {
            ulong imageBase = unchecked((ulong)module.ToInt64());
            var spans = new List<CodeSpan>();
            var seen = new HashSet<ulong>();
            foreach (var handles in SHCDESE.Detours.BulkUnitDetours.UnitEngageRangedHooks.Values)
            {
                if (handles == null) continue;
                foreach (var handle in handles)
                {
                    var hook = handle?.Hook;
                    if (hook == null || !hook.IsInstalled || hook.TargetAddress < imageBase || !seen.Add(hook.TargetAddress)) continue;
                    ulong offset = hook.TargetAddress - imageBase;
                    if (offset > int.MaxValue) continue;
                    // An inline hook always displaces at least its 14-byte absolute jump.
                    var span = new CodeSpan((int)offset, Math.Max(14, hook.DisplacedByteCount));
                    if (span.Overlaps(window)) spans.Add(span);
                }
            }
            spans.Sort((a, b) => a.Start.CompareTo(b.Start));
            return spans;
        }
    }
}
