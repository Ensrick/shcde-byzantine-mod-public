// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
using Iced.Intel;
using RedBird.X64.Extensions;
using RedBird.X64.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.X64.Hooks.Transaction;
using System;
using System.Runtime.InteropServices;
using static Iced.Intel.AssemblerRegisters;

namespace ByzantineSdk;

// Keep the native finder and all of its loop branches together. An inline
// 14-byte patch at BD35A destroys BD35F, which three earlier branches target.
internal static class NativeBarracksFinderHook
{
    internal const int EntryRva = 0xBD320;
    internal const int ComparisonOffset = 0x3A;
    internal const int FunctionLength = 0x58;
    internal const string EntryPattern = "4C 63 59 50 41 BA 01 00 00 00 4D 3B DA 7E 42 45 8B CA 48 81 C1 5E 04 00 00";

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int Candidate(int nativeType, int requestedType, int buildingId);

    internal static void RegisterHook(HookTransaction transaction, HookHandle<X64FunctionCloneHook> handle,
        ulong entry, Func<int, bool> isVariant, Action<Exception> onError)
    {
        transaction.AddCloneHook(handle, EntryPattern, [CreatePatch(entry, isVariant, onError)],
            "ordinary_barracks_candidate");
    }

    internal static FunctionClonePatch CreatePatch(ulong entry,
        Func<int, bool> isVariant, Action<Exception> onError)
    {
        Candidate callback = (type, requested, id) =>
        {
            try { return requested == 9 && isVariant(id) ? 0 : type; }
            catch (Exception ex) { onError(ex); return type; }
        };
        return new FunctionClonePatch {
            Name = "ordinary_barracks_candidate",
            Predicate = instruction => instruction.IP == entry + ComparisonOffset &&
                instruction.Mnemonic == Mnemonic.Cmp && instruction.Op0Register == Register.EAX && instruction.Op1Register == Register.R8D,
            Generator = (Assembler asm, Instruction original, ref bool suppress) => {
                // The clone retains its patches, and this generator retains the
                // callback for the same lifetime. The transaction's HookHandle
                // is populated only AFTER Compile/Install; never dereference it
                // here during Prepare. No process-wide delegate pool is needed.
                ulong pointer = unchecked((ulong)Marshal.GetFunctionPointerForDelegate(callback).ToInt64());
                asm.X64FastcallSafe(pointer, 3, a => {
                    a.mov(ecx, eax); a.mov(edx, r8d); a.mov(r8d, r10d);
                }, preserveRAX: false, preserveXMM: true);
            }
        };
    }
}
