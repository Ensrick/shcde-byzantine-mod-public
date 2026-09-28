using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Assembly;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Context;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

namespace ByzantineUnits
{
    /// <summary>
    /// Lets the Icon Bearer's aura lower burns: the damage a unit takes from standing in fire (pitch,
    /// burning ground, spreading fire, the Fire Thrower's and our Fire Siphoner's flames, oil fires,
    /// burning-building embers). Every burn goes through one native routine, FUN_180192400: the fire
    /// object's tick FUN_180099420 calls FUN_18009e030, which calls it once per unit on the burning
    /// tile. The Script Extender's hook in it (BulkUnitDetours.c_game_unit_take_fire_damage, RVA
    /// 0x1924B0) sets the amount per unit TYPE and raises no event, so no plugin can tell the victim.
    ///
    /// This is a RedBird context hook of our own, a few instructions later at RVA 0x1924DC, the HP
    /// subtraction itself: "mov r8d, [rbx+0xA20]; sub r8d, ecx; mov [rbx+0xA20], r8d". There ECX is
    /// the final amount of this burn (after the Script Extender's table and the native half-damage
    /// flag) and RBX is the unit manager plus 0x490 times the unit ID, so the unit's record is at
    /// RBX + 0x65C and its HP at +0x3C4. The hook lowers ECX when IconBearerAura says the unit is in
    /// an aura. It does not overlap the Script Extender's patch (0x1924B0-0x1924BE) and uses the same
    /// public RedBird API the Script Extender uses for its own context hooks (DetourManager.cs:35-66).
    ///
    /// Guards, each failing closed so every burn stays stock: the loaded CrusaderDE.dll file must
    /// have the SHA-256 of the build this was read from (FBCB9319...), the fire routine's first 256
    /// bytes in the load-time image must hash as in that build (no base relocation falls in them, so
    /// the hash does not depend on where the DLL loads), the 17 live bytes at the site must still be
    /// the unpatched instructions, and each call's unit must resolve through the Script Extender's
    /// own TryGetUnitById to exactly RBX + 0x65C.
    ///
    /// The callback never throws into native code: it catches everything and then returns with ECX
    /// unchanged. While no tagged Icon Bearer is on the map it returns after one check.
    /// </summary>
    internal sealed unsafe class FireDamageHook : IDisposable
    {
        internal const int FunctionRva = 0x192400, SiteRva = 0x1924DC, UnitManagerRva = 0x67E8400;
        internal const int UnitRecordSize = 0x490, UnitArrayOffset = 0x65C;
        internal const string DllSha256 = "FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2";
        internal const string FunctionSha256 = "e954995195301443ba16065da1cf36b207851e2b49ed8497c3cb0cd48fb24b1e";
        internal static readonly byte[] SiteBytes =
        {
            0x44, 0x8B, 0x83, 0x20, 0x0A, 0x00, 0x00, // mov r8d, [rbx+0xA20]   (unit HP)
            0x44, 0x2B, 0xC1,                         // sub r8d, ecx           (minus this burn)
            0x44, 0x89, 0x83, 0x20, 0x0A, 0x00, 0x00, // mov [rbx+0xA20], r8d
        };

        private readonly ManualLogSource log;
        private readonly IconBearerAura aura;
        private readonly ulong manager;
        private readonly ContextHookDelegate callback;
        private readonly HookHandle<X64InlineHook> handle = new HookHandle<X64InlineHook>();
        private readonly ScanRegion region;
        private readonly HookTransaction transaction;
        private bool warned, disposed;

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern uint GetModuleFileNameW(IntPtr module, StringBuilder path, uint size);

        internal FireDamageHook(ManualLogSource log, IconBearerAura aura, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.aura = aura ?? throw new ArgumentNullException(nameof(aura));
            if (imageBase == IntPtr.Zero) throw new InvalidOperationException("CrusaderDE.dll is unavailable.");
            if (image.Length < FunctionRva + 256) throw new InvalidOperationException("Incomplete CrusaderDE.dll image.");
            string dllHash = FileSha256(ModulePath(imageBase));
            if (!string.Equals(dllHash, DllSha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException($"CrusaderDE.dll is another build (SHA-256 {dllHash.Substring(0, 12)}..., " +
                    $"the hook was made for {DllSha256.Substring(0, 12)}...).");
            string hash;
            using (var sha = SHA256.Create())
                hash = BitConverter.ToString(sha.ComputeHash(image.Slice(FunctionRva, 256).ToArray())).Replace("-", "").ToLowerInvariant();
            if (hash != FunctionSha256)
                throw new InvalidOperationException("Unknown CrusaderDE.dll build at the fire routine (0x192400).");
            var live = new byte[SiteBytes.Length];
            Marshal.Copy(IntPtr.Add(imageBase, SiteRva), live, 0, live.Length);
            if (!live.SequenceEqual(SiteBytes))
                throw new InvalidOperationException("The fire damage site at 0x1924DC is not the unpatched native code.");
            manager = unchecked((ulong)imageBase.ToInt64()) + UnitManagerRva;
            callback = OnBurn;
            region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (ByzantineUnits fire aura)");
            transaction = new HookTransaction(region, null, new HookTransactionOptions
            {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }),
                OwnsHooks = true,
            });
            try
            {
                transaction.AddContextHook(handle, HookTarget.FromRva(SiteRva), callback, new ContextHookOptions
                {
                    Registers = X64SmartCPUContextRegs.Volatile | X64SmartCPUContextRegs.RBX,
                    ErrorMode = CallbackErrorMode.LogAndContinue,
                });
                CommitResult result = transaction.Commit();
                if (!result.IsCompleteSuccess || !handle.IsInstalled ||
                    handle.ResolvedAddress != unchecked((ulong)imageBase.ToInt64()) + SiteRva)
                    throw new InvalidOperationException("The fire damage hook did not install: " + result);
            }
            catch
            {
                Dispose();
                throw;
            }
        }

        private static string ModulePath(IntPtr module)
        {
            var path = new StringBuilder(1024);
            uint length = GetModuleFileNameW(module, path, (uint)path.Capacity);
            if (length == 0 || length >= path.Capacity) throw new InvalidOperationException("The CrusaderDE.dll path is unavailable.");
            return path.ToString();
        }

        private static string FileSha256(string path)
        {
            using (var sha = SHA256.Create())
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
        }

        /// <summary>
        /// Engine thread, inside FUN_180192400, just before the HP subtraction. Returns with ECX
        /// unchanged unless every check passes; nothing it does can throw into the native routine.
        /// </summary>
        private void OnBurn(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                X64SmartCPUContext* registers = context.Pointer;
                if (registers == null || !aura.HasSources) return; // the cached bearer list first
                int amount = (int)(uint)registers->RCX;
                if (amount <= 0) return;
                aura.CountBurnChecked();
                ulong record = registers->RBX;
                if (record < manager || (record - manager) % UnitRecordSize != 0) { aura.CountBurnRejected(); return; }
                ulong id = (record - manager) / UnitRecordSize;
                if (id < GameUnitManager.FirstLiveUnitId || id > GameUnitManager.LastLiveUnitId ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById((int)id, out GameUnit* unit) ||
                    (ulong)unit != record + UnitArrayOffset) { aura.CountBurnRejected(); return; }
                int scaled = amount;
                if (!aura.TryScaleBurn((int)id, ref scaled) || scaled == amount) return;
                registers->RCX = (uint)scaled;
            }
            catch (Exception ex)
            {
                try
                {
                    if (warned) return;
                    warned = true;
                    log.LogWarning("Icon Bearer aura: a burn could not be checked; that burn keeps its damage. " + ex);
                }
                catch { /* Nothing may reach the native routine. */ }
            }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            try { transaction?.Dispose(); }
            catch (Exception ex) { log.LogWarning("Icon Bearer aura: the fire damage hook could not be removed. " + ex); }
            region?.Dispose();
        }
    }
}
