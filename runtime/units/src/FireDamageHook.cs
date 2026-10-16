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
using System.Linq;
using System.Runtime.InteropServices;

namespace ByzantineUnits
{
    /// <summary>
    /// Shared fire hook: applies exact Siphoner resistance/stream damage and lets the Icon Bearer's aura lower burns: the damage a unit takes from standing in fire (pitch,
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
    /// RBX + 0x65C and its HP at +0x3C4. The hook changes ECX for a scoped exact stream victim or a resistant exact Siphoner,
    /// then applies the optional IconBearerAura reduction. It does not overlap the Script Extender's patch (0x1924B0-0x1924BE) and uses the same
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
    /// unchanged. All three adjustments leave untagged ordinary units unchanged outside a stream or aura.
    /// </summary>
    internal sealed unsafe class FireDamageHook : IDisposable
    {
        internal const int FunctionRva = 0x192400, SiteRva = 0x1924DC, UnitManagerRva = 0x67E8400;
        internal const int UnitRecordSize = 0x490, UnitArrayOffset = 0x65C;
        internal const string FunctionSha256 = "e954995195301443ba16065da1cf36b207851e2b49ed8497c3cb0cd48fb24b1e";
        internal static readonly byte[] SiteBytes =
        {
            0x44, 0x8B, 0x83, 0x20, 0x0A, 0x00, 0x00, // mov r8d, [rbx+0xA20]   (unit HP)
            0x44, 0x2B, 0xC1,                         // sub r8d, ecx           (minus this burn)
            0x44, 0x89, 0x83, 0x20, 0x0A, 0x00, 0x00, // mov [rbx+0xA20], r8d
        };

        private readonly ManualLogSource log;
        private readonly IconBearerAura aura;
        private readonly UnitPlacement placement;
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate long BurnDelegate(IntPtr manager, int victim, int player, int half);
        private readonly BurnDelegate burn;
        [ThreadStatic] private static int streamVictim, streamGlobal, streamAmount;
        [ThreadStatic] private static int streamObservedAmount, streamObservedRoute;
        internal int LastStreamAmount { get; private set; }
        internal string LastStreamRoute { get; private set; }
        private readonly ulong manager;
        private readonly ContextHookDelegate callback;
        private readonly HookHandle<X64InlineHook> handle = new HookHandle<X64InlineHook>();
        private readonly ScanRegion region;
        private readonly HookTransaction transaction;
        private bool warned, disposed;

        internal FireDamageHook(ManualLogSource log, IconBearerAura aura, UnitPlacement placement, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.aura = aura;
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            NativeGuard.RequirePinnedDll(imageBase);
            NativeGuard.RequireImageBytes(image, FunctionRva, 256, FunctionSha256, "the fire routine");
            var live = new byte[SiteBytes.Length];
            Marshal.Copy(IntPtr.Add(imageBase, SiteRva), live, 0, live.Length);
            // Enumerable, as installed: LangVersion preview (FrameArt's field keyword) would bind MemoryExtensions.
            if (!Enumerable.SequenceEqual(live, SiteBytes))
                throw new InvalidOperationException("The fire damage site at 0x1924DC is not the unpatched native code.");
            manager = unchecked((ulong)imageBase.ToInt64()) + UnitManagerRva;
            burn = Marshal.GetDelegateForFunctionPointer<BurnDelegate>(IntPtr.Add(imageBase, FunctionRva));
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

        /// <summary>
        /// Engine thread, inside FUN_180192400, just before the HP subtraction. Returns with ECX
        /// unchanged unless every check passes; nothing it does can throw into the native routine.
        /// </summary>
        private void OnBurn(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                X64SmartCPUContext* registers = context.Pointer;
                if (registers == null) return;
                int amount = (int)(uint)registers->RCX;
                if (amount <= 0 && streamAmount <= 0) return;
                aura?.CountBurnChecked();
                ulong record = registers->RBX;
                if (record < manager || (record - manager) % UnitRecordSize != 0) { aura?.CountBurnRejected(); return; }
                ulong id = (record - manager) / UnitRecordSize;
                if (id < GameUnitManager.FirstLiveUnitId || id > GameUnitManager.LastLiveUnitId ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById((int)id, out GameUnit* unit) ||
                    (ulong)unit != record + UnitArrayOffset) { aura?.CountBurnRejected(); return; }
                bool exactStream = (int)id == streamVictim && unit->r_GlobalId == (uint)streamGlobal && streamAmount > 0;
                int scaled = FireStreamRule.ContactDamage(amount, exactStream, streamAmount);
                int route = exactStream ? 1 : 0;
                if (scaled <= 0) return;
                if (!GameNetworkAPI.IsMultiplayerGame() && placement.IsLiveFireSiphoner((int)id, (int)unit->r_GlobalId, out _))
                {
                    scaled = AuraRule.Scale(scaled, FireStreamRule.DamageTakenPercent);
                    route |= 2;
                }
                int beforeAura = scaled;
                aura?.TryScaleBurn((int)id, ref scaled);
                if (beforeAura != scaled) route |= 4;
                if (exactStream) { streamObservedAmount = scaled; streamObservedRoute = route; }
                if (scaled == amount) return;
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

        // Engine thread only. Calling the game's routine preserves fire deaths, attribution,
        // health bars and cleanup. A scoped override affects only this exact victim's subtraction.
        internal int ApplyStreamBurn(int victim, int global, int player, int amount)
        {
            LastStreamAmount = 0; LastStreamRoute = "identity_rejected";
            if (disposed || amount <= 0 || !GameUnitManagerAPI.Instance.TryGetUnitById(victim, out GameUnit* unit) ||
                unit == null || unit->r_GlobalId != (uint)global || unit->r_AliveState != SHCDESE.Interop.Enums.AliveState.IsAlive) return 0;
            uint healthBefore = unit->r_CurrentHealth;
            int oldVictim = streamVictim, oldGlobal = streamGlobal, oldAmount = streamAmount;
            int oldObserved = streamObservedAmount, oldRoute = streamObservedRoute;
            try
            {
                streamVictim = victim; streamGlobal = global; streamAmount = amount;
                streamObservedAmount = streamObservedRoute = 0;
                burn(new IntPtr(unchecked((long)manager)), victim, player, 0);
                LastStreamAmount = streamObservedAmount;
                LastStreamRoute = streamObservedRoute == 0 ? "native_skipped_or_hook_rejected" :
                    "exact" + ((streamObservedRoute & 2) != 0 ? "+siphoner_resistance" : "") +
                    ((streamObservedRoute & 4) != 0 ? "+icon_aura" : "");
                return unit->r_GlobalId == (uint)global && unit->r_CurrentHealth < healthBefore
                    ? checked((int)(healthBefore - unit->r_CurrentHealth)) : 0;
            }
            finally { streamVictim = oldVictim; streamGlobal = oldGlobal; streamAmount = oldAmount;
                streamObservedAmount = oldObserved; streamObservedRoute = oldRoute; }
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
