using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.Interop;

namespace ByzantineArmorerUI
{
    // Writes only the four native animation image fields. Valid GM28 frames 161..176
    // distinguish Medium in an Armory context; native Leather keeps 129..144.
    // No surrogate inventory, extra world objects or guessed placement coordinates.
    internal sealed unsafe class MediumRackRoute : IDisposable
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void UpdateArmory();
        private readonly DetourHandle<UpdateArmory> update = new DetourHandle<UpdateArmory>();
        private readonly ScanRegion region;
        private readonly HookTransaction hooks;
        private readonly MediumEconomy economy;
        private readonly IntPtr module;
        private readonly ManualLogSource log;
        private readonly Dictionary<uint, int> shown = new Dictionary<uint, int>();
        private bool warned, disposed;
        internal MediumRackRoute(MediumEconomy economy, IntPtr module, ReadOnlySpan<byte> image, ManualLogSource log)
        {
            this.economy = economy; this.module = module; this.log = log;
            EconomyNativeGuard.RequireImageBytes(image, 0xAF210, 0x80A,
                "c86f092a1020560493eaaf20762abc1376536b015e2b2828b52492b19ed6110a", "Armory update / four rack displays");
            byte[] entry = new byte[16]; Marshal.Copy(IntPtr.Add(module, 0xAF210), entry, 0, entry.Length);
            if (BitConverter.ToString(entry).Replace("-", "").ToLowerInvariant() != "48895c24205556574154415541564157")
                throw new InvalidOperationException("Armory display entry changed or already patched.");
            region = ScanRegion.FromModule(module, "CrusaderDE.dll (Medium rack displays)");
            hooks = new HookTransaction(region, null, new HookTransactionOptions {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true });
            try
            {
                hooks.AddDetour(update, HookTarget.FromRva(0xAF210), (UpdateArmory)Apply);
                if (!hooks.Commit().IsCompleteSuccess || !update.IsInstalled) throw new InvalidOperationException("Armory display hook failed.");
                log.LogInfo("Medium rack route ready: four native display fields; native positioning/visibility; inventory unchanged.");
            }
            catch { hooks.Dispose(); region.Dispose(); throw; }
        }
        // Startup rollback (FWP-D1-02): removes the Armory display detour.
        public void Dispose() { if (disposed) return; disposed = true; hooks.Dispose(); region.Dispose(); }
        private void Apply()
        {
            // Read the dispatch slot before the original can call other building helpers.
            int slot = Marshal.ReadInt32(IntPtr.Add(module, 0x8F9BE4));
            update.Original();
            try
            {
                if (!economy.Ready || !economy.SharedReady || !economy.WorldArtReady || !MediumEconomy.SinglePlayer) return;
                lock (economy.Gate)
                {
                    if (!economy.Rack(slot, out var rack)) return;
                    int medium = economy.RackCount(rack);
                    if (medium == 0 || !GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b)) return;
                    // Native stocks disappear when the native Armory visibility state is zero.
                    if (*(ushort*)((byte*)b + 0x9E) == 0) return;
                    uint* goods = (uint*)((byte*)b + 0x120);
                    int[] counts = new int[8]; int[] goodIds = { 17,18,19,20,21,22,24,23 };
                    for (int i = 0; i < counts.Length; i++) counts[i] = (int)Math.Min(1000000u, goods[goodIds[i]]);
                    int[] frames = MediumVisualPlan.Racks(counts, medium);
                    *(uint*)((byte*)b + 0x34) = 1;
                    int[] offsets = { 0x5C, 0x64, 0x7C, 0x84 };
                    for (int i = 0; i < 4; i++) *(uint*)((byte*)b + offsets[i]) = (uint)frames[i];
                    if (!shown.TryGetValue(rack.Identity.Global, out int old) || old != medium)
                    {
                        shown[rack.Identity.Global] = medium;
                        log.LogInfo($"Medium rack display: armory={rack.Identity.Global}, stock={medium}, native images={string.Join(",", frames)}.");
                    }
                }
            }
            catch (Exception ex) { if (!warned) { warned = true; log.LogError("Medium rack display: " + ex); } }
        }
    }
}
