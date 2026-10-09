using System;
using System.Threading;

namespace ByzantineUnits
{
    /// <summary>Explicit optional logistics ABI. No provider means existing unlimited behavior.
    /// A registered provider failing denies supply; it must never silently restore unlimited fire.</summary>
    public static class ByzantineSupplyApi
    {
        public const int CapabilityVersion = 1;
        private sealed class Provider : IDisposable
        {
            internal readonly Func<int, uint, bool> MayFire, Spend;
            internal readonly Action<int, uint> Refund;
            internal Provider(Func<int, uint, bool> mayFire, Func<int, uint, bool> spend, Action<int, uint> refund)
            { MayFire = mayFire; Spend = spend; Refund = refund; }
            public void Dispose() { Interlocked.CompareExchange(ref provider, null, this); }
        }
        private static Provider provider;
        private static int fireBackendReady;
        public static bool FireBackendAvailable => Volatile.Read(ref fireBackendReady) != 0;
        public static bool HasProvider => Volatile.Read(ref provider) != null;
        internal static void SetFireBackendReady(bool ready) => Volatile.Write(ref fireBackendReady, ready ? 1 : 0);
        public static IDisposable Register(Func<int, uint, bool> mayFire, Func<int, uint, bool> spend, Action<int, uint> refund)
        {
            if (mayFire == null || spend == null || refund == null) throw new ArgumentNullException(nameof(mayFire));
            var next = new Provider(mayFire, spend, refund);
            if (Interlocked.CompareExchange(ref provider, next, null) != null) throw new InvalidOperationException("Supply provider already registered.");
            return next;
        }
        public static bool MayFire(int slot, uint global)
        { var p = Volatile.Read(ref provider); if (p == null) return true; try { return p.MayFire(slot, global); } catch { return false; } }
        public static bool SpendFire(int slot, uint global)
        { var p = Volatile.Read(ref provider); if (p == null) return true; try { return p.Spend(slot, global); } catch { return false; } }
        public static void RefundRejectedFire(int slot, uint global)
        { var p = Volatile.Read(ref provider); if (p != null) p.Refund(slot, global); }
    }
}
