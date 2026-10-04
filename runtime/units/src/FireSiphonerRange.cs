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
    // Exact-ID range at target acquisition and at the native target-in-range test.
    // Does not set the shared Fire Thrower range table or SE's per-carrier override.
    internal sealed unsafe class FireSiphonerRange : IDisposable
    {
        internal const int SearchSiteRva = 0x18EB2F, RangeRva = 0x19B630;
        internal const string SearchSha256 = "7a5ae86f16bdebfb87417e8d3586f771b2dbe6e83982307eca9e8321e3e815dd";
        internal const string RangeSha256 = "09ca73a0cf65832151f0b031eeaed1ad3ceb2e0ffba8c6ec77b1e6e84a47bf60";
        internal static readonly byte[] SearchBytes = { 0x0F,0xAF,0xC0,0x89,0x44,0x24,0x54,0x42,0x0F,0xB7,0x84,0x06,0xF4,0x09,0x00,0x00 };
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate byte RangeDelegate(IntPtr manager, int source, int target);
        private readonly UnitPlacement placement;
        private readonly ManualLogSource log;
        private readonly IntPtr manager;
        private readonly HookHandle<X64InlineHook> search = new HookHandle<X64InlineHook>();
        private readonly DetourHandle<RangeDelegate> range = new DetourHandle<RangeDelegate>();
        private readonly ContextHookDelegate searchCallback;
        private readonly RangeDelegate rangeCallback;
        private readonly ScanRegion region;
        private readonly HookTransaction transaction;
        private bool disposed, warned;

        internal FireSiphonerRange(ManualLogSource log, UnitPlacement placement, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log; this.placement = placement;
            manager = IntPtr.Add(imageBase, FireDamageHook.UnitManagerRva);
            NativeGuard.RequirePinnedDll(imageBase);
            NativeGuard.RequireImageBytes(image, SearchSiteRva, 16, SearchSha256, "post-SE target-search radius");
            NativeGuard.RequireImageBytes(image, RangeRva, 64, RangeSha256, "ranged target distance test");
            var live = new byte[SearchBytes.Length]; Marshal.Copy(IntPtr.Add(imageBase, SearchSiteRva), live, 0, live.Length);
            if (!live.SequenceEqual(SearchBytes)) throw new InvalidOperationException("Fire Siphoner range site already changed; refusing overlapping patch.");
            searchCallback = OnSearch; rangeCallback = InRange;
            region = ScanRegion.FromModule(imageBase, "CrusaderDE.dll (Fire Siphoner exact range)");
            transaction = new HookTransaction(region, null, new HookTransactionOptions
            {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true,
            });
            try
            {
                transaction.AddContextHook(search, HookTarget.FromRva(SearchSiteRva), searchCallback,
                    new ContextHookOptions { Registers = X64SmartCPUContextRegs.Volatile, ErrorMode = CallbackErrorMode.LogAndContinue });
                transaction.AddDetour(range, HookTarget.FromRva(RangeRva), rangeCallback);
                if (!transaction.Commit().IsCompleteSuccess || !search.IsInstalled || !range.IsInstalled)
                    throw new InvalidOperationException("Fire Siphoner range hooks did not install.");
            }
            catch { Dispose(); throw; }
        }

        private bool ExactSource(int id) => !disposed && placement.IsReady && !GameNetworkAPI.IsMultiplayerGame() &&
            placement.TryReadTag(id, out int global, out UnitVariant variant, out _, out _) &&
            variant.Key == FireSiphonerFlames.Key && placement.IsLiveFireSiphoner(id, global, out _);

        private void OnSearch(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                var registers = context.Pointer;
                // RDX is the source ID throughout this block (saved in R15 at entry).
                // EAX is radius after SE's optional per-type override, before imul eax,eax.
                if (registers != null && registers->R8 == unchecked((ulong)manager.ToInt64()) &&
                    ExactSource((int)registers->RDX)) registers->RAX = FireStreamRule.RangeTiles;
            }
            catch (Exception ex) { Warn(ex); }
        }
        private byte InRange(IntPtr manager, int source, int target)
        {
            try
            {
                if (manager == this.manager && ExactSource(source) && GameUnitManagerAPI.Instance.TryGetUnitById(source, out GameUnit* a) && a != null &&
                    GameUnitManagerAPI.Instance.TryGetUnitById(target, out GameUnit* b) && b != null)
                {
                    int dx = a->r_CurrentWorldPositionX / 8 - b->r_CurrentWorldPositionX / 8;
                    int dy = a->r_CurrentWorldPositionY / 8 - b->r_CurrentWorldPositionY / 8;
                    return dx * dx + dy * dy <= FireStreamRule.RangeTiles * FireStreamRule.RangeTiles ? (byte)1 : (byte)0;
                }
            }
            catch (Exception ex) { Warn(ex); }
            return range.Original(manager, source, target);
        }
        private void Warn(Exception ex)
        {
            if (warned) return; warned = true;
            try { log.LogWarning("Fire Siphoner exact-range check failed; this check remains native. " + ex); } catch { }
        }
        public void Dispose()
        {
            if (disposed) return; disposed = true;
            try { transaction?.Dispose(); } finally { region?.Dispose(); }
        }
    }
}
