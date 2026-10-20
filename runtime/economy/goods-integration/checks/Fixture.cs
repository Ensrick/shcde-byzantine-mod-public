using System;
using System.Runtime.CompilerServices;
using SHCDESE.EventAPI.Buildings;

// Only the native/GUI boundary is replaced. Tests execute the production
// EconomyHooks, ArmorerContract and saved policy/counter implementation.
namespace ByzantineArmorerUI
{
    internal enum BatchPhase : byte { Forging = 1, Ready = 2, Carrying = 3 }
    internal readonly struct ArmorerIdentity { internal readonly byte Owner; internal ArmorerIdentity(byte owner) { Owner = owner; } }
    internal sealed class MediumBatch
    {
        internal BatchPhase Phase = BatchPhase.Forging;
        internal int Yield = 2, Carried;
        internal ArmorerIdentity Workshop = new ArmorerIdentity(1);
    }
    internal sealed class MediumEconomy
    {
        private sealed class Frame { internal MediumBatch Batch; internal bool Completed, Picked; }
        [ThreadStatic] private static Frame current;
        internal readonly MediumBatch TestBatch = new MediumBatch();
        internal int AvailableCalls, TradeCalls, ConsumeCalls, WorkerCalls, AddCalls, Stock = 10;
        internal bool NativeAvailable = true, RejectTrade, Finish, Pick, FailOutput, ThrowWorker;
        internal Action Nested;
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal bool IsTradeAvailable(out int owner, out string reason)
        { AvailableCalls++; owner = 1; reason = NativeAvailable ? "" : "Native unavailable"; return NativeAvailable; }
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal bool Trade(bool buy, int quantity, out string reason)
        {
            TradeCalls++;
            if (!IsTradeAvailable(out _, out reason) || RejectTrade || (!buy && Stock < quantity)) return false;
            Stock += buy ? quantity : -quantity; return true;
        }
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal bool ConsumeReserved(int owner, string key, uint global)
        { ConsumeCalls++; if (owner != 1 || global == 0 || Stock <= 0) return false; Stock--; return true; }
        [MethodImpl(MethodImplOptions.NoInlining)]
        private void OnAdd(AddGoodToGoodsyardEventArgs args)
        {
            AddCalls++;
            if (current == null) return;
            if (Finish && current.Batch.Phase == BatchPhase.Forging) current.Completed = true;
            if (Pick && current.Batch.Phase == BatchPhase.Ready) current.Picked = true;
        }
        [MethodImpl(MethodImplOptions.NoInlining)]
        private void UpdateWorker()
        {
            WorkerCalls++;
            var prior = current; current = new Frame { Batch = TestBatch };
            try
            {
                Nested?.Invoke(); OnAdd(null);
                if (ThrowWorker) throw new InvalidOperationException("Injected native worker failure.");
                if (FailOutput) return;
                if (current.Completed) TestBatch.Phase = BatchPhase.Ready;
                if (current.Picked) { TestBatch.Phase = BatchPhase.Carrying; TestBatch.Carried = TestBatch.Yield + 1; }
            }
            finally { current = prior; }
        }
        [MethodImpl(MethodImplOptions.NoInlining)] internal void WorkerStep() => UpdateWorker();
        [MethodImpl(MethodImplOptions.NoInlining)] internal void UnrelatedAdd() => OnAdd(null);
    }
}

// Controlled managed boundary for the production published-instance reader only.
// The test assembly does not reference Assembly-CSharp, Noesis or Unity.
namespace CrusaderDE
{
    internal sealed class MainViewModel
    {
        private static MainViewModel instance;
        public static bool viewModelLoaded;
        internal static int ConstructorCalls, GetterCalls;
        internal static bool ThrowOnConstruction, ThrowOnGetter;
        internal static Action DuringConstruction;

        internal MainViewModel()
        {
            ConstructorCalls++;
            viewModelLoaded = true;
            DuringConstruction?.Invoke();
            if (ThrowOnConstruction) throw new InvalidOperationException("Injected VM constructor failure.");
        }
        public static MainViewModel Instance
        {
            get
            {
                GetterCalls++;
                if (ThrowOnGetter) throw new InvalidOperationException("Injected lazy getter failure.");
                if (instance == null) instance = new MainViewModel();
                return instance;
            }
        }
        internal static void Publish(MainViewModel value) => instance = value;
        internal static void Reset()
        {
            instance = null; viewModelLoaded = false;
            ConstructorCalls = GetterCalls = 0;
            ThrowOnConstruction = ThrowOnGetter = false;
            DuringConstruction = null;
        }
    }
    internal static class PublishedViewModelLookalike
    {
        private static MainViewModel instance = null;
        internal static MainViewModel Read() => instance;
    }
}
