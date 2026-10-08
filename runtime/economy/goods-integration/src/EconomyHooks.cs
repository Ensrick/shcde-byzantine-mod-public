using System;
using System.Collections.Generic;
using MonoMod.RuntimeDetour;
using SHCDESE.EventAPI.Buildings;

namespace ByzantineGoodsIntegration
{
    internal sealed class EconomyHooks : IDisposable
    {
        private delegate bool Availability(object self, out int owner, out string reason);
        private delegate bool Trade(object self, bool buy, int quantity, out string reason);
        private delegate bool Consume(object self, int owner, string key, uint global);
        private delegate void Worker(object self);
        private delegate void Add(object self, AddGoodToGoodsyardEventArgs args);
        private readonly List<Hook> hooks = new List<Hook>();
        private readonly ArmorerContract contract;
        private readonly MediumGoodsState state;
        private readonly object gate;
        private readonly Func<bool> allowed;
        private readonly Action<Exception> report;
        private Availability nativeAvailable;
        private Trade nativeTrade;
        private Consume nativeConsume;
        private Worker nativeWorker;
        private Add nativeAdd;
        [ThreadStatic] private static Observation observation;
        private sealed class Observation { internal object Batch; internal bool Completed, Picked; }

        internal EconomyHooks(ArmorerContract audited, MediumGoodsState store, object simulationGate,
            Func<bool> tradingAllowed, Func<int> localPlayer, Action<Exception> error)
        {
            contract = audited; state = store; gate = simulationGate;
            allowed = tradingAllowed; report = error;
            try
            {
                nativeAvailable = Attach("IsTradeAvailable", (Availability)Available, typeof(int).MakeByRefType(), typeof(string).MakeByRefType());
                nativeTrade = Attach("Trade", (Trade)ExecuteTrade, typeof(bool), typeof(int), typeof(string).MakeByRefType());
                nativeConsume = Attach("ConsumeReserved", (Consume)ExecuteConsume, typeof(int), typeof(string), typeof(uint));
                nativeAdd = Attach("OnAdd", (Add)AddGood, typeof(AddGoodToGoodsyardEventArgs));
                nativeWorker = Attach("UpdateWorker", (Worker)UpdateWorker);
            }
            catch { Dispose(); throw; }
        }
        private T Attach<T>(string method, T handler, params Type[] arguments) where T : Delegate
        {
            var hook = new Hook(contract.Method(method, handler.Method.ReturnType, arguments), handler);
            hooks.Add(hook); return hook.GenerateTrampoline<T>();
        }
        private bool Available(object self, out int owner, out string reason)
        {
            bool native = nativeAvailable(self, out owner, out reason);
            if (!native) return false;
            try
            {
                lock (gate) if (allowed()) return true;
                reason = "Medium armor trading is disabled for this scenario.";
            }
            catch (Exception ex) { report(ex); reason = "Medium armor scenario rules are unavailable."; }
            return false;
        }
        private bool ExecuteTrade(object self, bool buy, int quantity, out string reason)
        {
            lock (gate)
            {
                // Also enforce at the transaction boundary. UI availability alone
                // is not authorization; never forward a denied purchase to Heavy.
                if (!Available(self, out int owner, out reason)) return false;
                bool committed = nativeTrade(self, buy, quantity, out reason);
                if (committed) Credit(owner, buy ? MediumCounter.Bought : MediumCounter.Sold, quantity);
                return committed;
            }
        }
        private bool ExecuteConsume(object self, int owner, string key, uint global)
        {
            lock (gate)
            {
                bool committed = nativeConsume(self, owner, key, global);
                if (committed) Credit(owner, MediumCounter.Equipped, 1);
                return committed;
            }
        }
        private void AddGood(object self, AddGoodToGoodsyardEventArgs args)
        {
            object frame = null;
            bool completed = false, picked = false;
            try {
                frame = contract.Current.GetValue(null);
                completed = frame != null && (bool)contract.Completed.GetValue(frame);
                picked = frame != null && (bool)contract.Picked.GetValue(frame);
            } catch (Exception ex) { report(ex); }
            nativeAdd(self, args); // exactly one call, including unrelated/native goods
            try
            {
                if (frame == null) return;
                bool justCompleted = !completed && (bool)contract.Completed.GetValue(frame);
                bool justPicked = !picked && (bool)contract.Picked.GetValue(frame);
                if (!justCompleted && !justPicked) return;
                object batch = contract.Batch.GetValue(frame);
                if (batch == null) throw new InvalidOperationException("Medium output lost its batch identity.");
                if (observation == null) throw new InvalidOperationException("Medium output bypassed the registered worker observation.");
                if (observation.Batch != null && !ReferenceEquals(batch, observation.Batch))
                    throw new InvalidOperationException("Two Medium batch identities in one worker call.");
                observation.Batch = batch;
                observation.Completed |= justCompleted; observation.Picked |= justPicked;
            }
            catch (Exception ex) { report(ex); }
        }
        private void UpdateWorker(object self)
        {
            Observation prior = observation;
            var current = new Observation(); observation = current;
            try
            {
                nativeWorker(self);
                try {
                    if (current.Batch == null) return;
                    int phase = contract.BatchPhase(current.Batch);
                    int owner = contract.BatchOwner(current.Batch);
                    int baseYield = (int)contract.Yield.GetValue(current.Batch);
                // Credit only completed transitions, after the actual worker
                // commits them. A failed callback or merely selected recipe is not output.
                    if (current.Completed && phase == 2) Credit(owner, MediumCounter.Produced, baseYield);
                    if (current.Picked && phase == 3)
                    {
                        int bonus = (int)contract.Carried.GetValue(current.Batch) - baseYield;
                        if (bonus > 0) Credit(owner, MediumCounter.Produced, bonus);
                    }
                } catch (Exception ex) { report(ex); }
            }
            finally { observation = prior; }
        }
        private void Credit(int owner, MediumCounter counter, int quantity)
        { try { lock (gate) state.Credit(owner, counter, quantity); } catch (Exception ex) { report(ex); } }
        public void Dispose() { for (int i = hooks.Count - 1; i >= 0; i--) hooks[i].Dispose(); hooks.Clear(); }
    }
}
