using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Linq.Expressions;
using System.Reflection;

namespace ByzantineUnits
{
    /// <summary>
    /// Optional, exact-key consumer of the Imperial Garrison's verified paid native reservations.
    /// The structure add-on owns the payment. We register readiness only after the identity and
    /// sprite routes exist, and independently recheck its receipt against the live unit/building.
    /// No native carrier table is left modified or used as an identity. Reflection avoids a hard
    /// dependency on StrongholdStaticPreview when the user only wants the Map Editor.
    /// </summary>
    internal sealed class GarrisonReceiptBridge : IDisposable
    {
        private const string AssemblyName = "StrongholdStaticPreview";
        private const string EventsTypeName = "StrongholdStaticPreview.GarrisonRecruitmentEvents";
        private const string ReceiptTypeName = "StrongholdStaticPreview.GarrisonRecruitmentReceipt";
        private const string ProviderTypeName = "StrongholdStaticPreview.GarrisonRecruitmentProviderApi";
        private const string EventName = "NativePurchaseReserved";
        private const string BagSaveKey = "ByzantineUnits.VarangianRecruitmentOrder";

        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly VarangianRecruitmentOrder bag = new VarangianRecruitmentOrder();
        private readonly List<Registration> registrations = new List<Registration>();
        private EventInfo purchaseEvent;
        private Delegate callback;
        private MethodInfo unregister;
        private bool bagRegistered, warnedReceipt;
        private volatile bool active;

        internal GarrisonReceiptBridge(ManualLogSource log, UnitPlacement placement)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
        }

        internal bool IsInstalled => active;

        /// <summary>False only when the optional structure assembly has not been loaded yet.</summary>
        internal bool Install()
        {
            if (active) return true;
            Assembly assembly = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a =>
                string.Equals(a.GetName().Name, AssemblyName, StringComparison.Ordinal));
            if (assembly == null) return false;
            Type eventType = assembly.GetType(EventsTypeName, throwOnError: false);
            Type receiptType = assembly.GetType(ReceiptTypeName, throwOnError: false);
            Type providerType = assembly.GetType(ProviderTypeName, throwOnError: false);
            EventInfo found = eventType?.GetEvent(EventName, BindingFlags.Public | BindingFlags.Static);
            MethodInfo invoke = found?.EventHandlerType?.GetMethod("Invoke");
            ParameterInfo[] parameters = invoke?.GetParameters();
            MethodInfo register = providerType?.GetMethod("TryRegister", BindingFlags.Public | BindingFlags.Static,
                null, new[] { typeof(string), typeof(int), typeof(Func<bool>), typeof(string).MakeByRefType() }, null);
            unregister = providerType?.GetMethod("Unregister", BindingFlags.Public | BindingFlags.Static,
                null, new[] { typeof(string), typeof(int), typeof(Func<bool>) }, null);
            if (receiptType == null || parameters == null || parameters.Length != 1 ||
                parameters[0].ParameterType != receiptType || invoke.ReturnType != typeof(void) ||
                register == null || register.ReturnType != typeof(bool) ||
                unregister == null || unregister.ReturnType != typeof(bool))
                throw new MissingMemberException("The Imperial Garrison paid receipt/provider ABI differs from the verified contract.");
            RequireProperty(receiptType, "UnitKey", typeof(string));
            RequireProperty(receiptType, "NativeCarrier", typeof(eChimps));
            foreach (string name in new[] { "UnitId", "UnitGlobalId", "OwnerPlayerId", "GarrisonId", "GarrisonGlobalId", "GoldPaid" })
                RequireProperty(receiptType, name, typeof(int));
            RequireProperty(receiptType, "StableLinked", typeof(bool));
            FieldInfo goods = receiptType.GetField("GoodsPaid", BindingFlags.Public | BindingFlags.Instance);
            if (goods?.FieldType != typeof(Dictionary<eGoods, int>))
                throw new MissingFieldException(ReceiptTypeName, "GoodsPaid: Dictionary<eGoods,int>");

            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(BagSaveKey,
                context => bag.Save(),
                (bytes, context) =>
                {
                    try { bag.Load(bytes); }
                    catch (Exception ex) { bag.Clear(); log.LogWarning("Varangian purchase order was rejected; a fresh order will start. " + ex.Message); }
                },
                () => bag.Clear()))
                throw new InvalidOperationException("Varangian purchase order save handler is already registered.");
            bagRegistered = true;
            try
            {
                ParameterExpression receipt = Expression.Parameter(receiptType, "receipt");
                MethodInfo handle = typeof(GarrisonReceiptBridge).GetMethod(nameof(Handle), BindingFlags.Instance | BindingFlags.NonPublic);
                callback = Expression.Lambda(found.EventHandlerType,
                    Expression.Call(Expression.Constant(this), handle, Expression.Convert(receipt, typeof(object))), receipt).Compile();
                found.AddEventHandler(null, callback);
                purchaseEvent = found;

                // Registration is intentionally last: building-side affordability and payment are
                // blocked until a ready provider exists, and Ready remains false until all six keys
                // have been accepted and this exact receipt listener is installed.
                foreach (IGrouping<string, UnitVariant> group in UnitCatalog.Variants.GroupBy(v => v.Key))
                {
                    string key = group.Key;
                    int carrier = group.First().Chimp;
                    if (group.Any(v => v.Chimp != carrier))
                        throw new InvalidOperationException("One Byzantine key maps to multiple native carriers: " + key);
                    Func<bool> ready = () => IsReady(key, carrier);
                    object[] args = { key, carrier, ready, null };
                    if (!(bool)register.Invoke(null, args))
                        throw new InvalidOperationException("Garrison refused Byzantine provider " + key + ": " + args[3]);
                    registrations.Add(new Registration(key, carrier, ready));
                    if (!string.IsNullOrEmpty(args[3] as string))
                        log.LogInfo("Garrison provider " + key + ": " + args[3]);
                }
                active = true;
                log.LogInfo("Six exact Byzantine Garrison unit providers and paid receipt listener are ready; missing art keeps its unit disabled.");
                return true;
            }
            catch { Dispose(); throw; }
        }

        private static void RequireProperty(Type type, string name, Type expected)
        {
            PropertyInfo property = type.GetProperty(name, BindingFlags.Public | BindingFlags.Instance);
            if (property?.CanRead != true || property.PropertyType != expected)
                throw new MissingMemberException(type.FullName, name + ": " + expected.Name);
        }

        private bool IsReady(string key, int carrier)
        {
            if (!active || !placement.IsReady || GameNetworkAPI.IsMultiplayerGame()) return false;
            UnitVariant[] choices = UnitCatalog.Variants.Where(v => v.Key == key).ToArray();
            // All three Varangian loadouts must exist before its button can recruit; no silent
            // fallback to another loadout or a stock Swordsman after purchase.
            return choices.Length == (key == "byzantine:varangian" ? 3 : 1) &&
                choices.All(v => v.Chimp == carrier && UnitSprites.Covers(v));
        }

        private void Handle(object receipt)
        {
            try
            {
                if (receipt == null) return;
                Type type = receipt.GetType();
                string key = (string)type.GetProperty("UnitKey").GetValue(receipt, null);
                UnitVariant baseVariant = UnitCatalog.Variants.FirstOrDefault(v => v.Key == key);
                if (baseVariant == null) return; // Hoplite and Border Rider belong to ByzantinePreview.
                int carrier = (int)(eChimps)type.GetProperty("NativeCarrier").GetValue(receipt, null);
                if (carrier != baseVariant.Chimp || !IsReady(key, carrier))
                    throw new InvalidOperationException("Registered unit/provider is unavailable or native carrier differs.");
                int unitId = (int)type.GetProperty("UnitId").GetValue(receipt, null);
                int globalId = (int)type.GetProperty("UnitGlobalId").GetValue(receipt, null);
                int owner = (int)type.GetProperty("OwnerPlayerId").GetValue(receipt, null);
                int garrisonId = (int)type.GetProperty("GarrisonId").GetValue(receipt, null);
                int garrisonGlobal = (int)type.GetProperty("GarrisonGlobalId").GetValue(receipt, null);
                int goldPaid = (int)type.GetProperty("GoldPaid").GetValue(receipt, null);
                bool stableLinked = (bool)type.GetProperty("StableLinked").GetValue(receipt, null);
                var goodsPaid = (Dictionary<eGoods, int>)type.GetField("GoodsPaid").GetValue(receipt);
                if (goldPaid < 0 || !GoodsMatch(key, goodsPaid) ||
                    stableLinked != (key == "byzantine:cataphract"))
                    throw new InvalidOperationException("Payment or horse evidence does not match the Byzantine unit contract.");

                UnitVariant variant = key == "byzantine:varangian" ? bag.Peek(owner) : baseVariant;
                if (!placement.TryTagPaidReservation(unitId, globalId, owner, garrisonId, garrisonGlobal, variant))
                    throw new InvalidOperationException("Paid receipt did not match the live unit and Garrison identity.");
                if (key == "byzantine:varangian") bag.Commit(owner, variant);
            }
            catch (Exception ex)
            {
                if (!warnedReceipt)
                {
                    warnedReceipt = true;
                    log.LogWarning("An Imperial Garrison receipt could not be tagged; the unit retains stock behavior. " + ex.Message);
                }
            }
        }

        private static bool GoodsMatch(string key, IDictionary<eGoods, int> paid)
        {
            if (paid == null) return false;
            var expected = new Dictionary<eGoods, int>();
            switch (key)
            {
                case "byzantine:sentinel": expected[eGoods.STORED_BOWS] = 1; break;
                case "byzantine:vanguard": expected[eGoods.STORED_SWORDS] = 1; break;
                case "byzantine:cataphract":
                    expected[eGoods.STORED_MACES] = 1;
                    expected[eGoods.STORED_METAL_ARMOUR] = 1;
                    break;
                case "byzantine:icon_bearer": expected[eGoods.STORED_SWORDS] = 1; break;
                case "byzantine:fire_siphoner": expected[eGoods.STORED_PITCH_REFINED] = 1; break;
                case "byzantine:varangian": break;
                default: return false;
            }
            return paid.Count == expected.Count && expected.All(pair =>
                paid.TryGetValue(pair.Key, out int amount) && amount == pair.Value);
        }

        public void Dispose()
        {
            active = false;
            for (int i = registrations.Count - 1; i >= 0; i--)
            {
                Registration registration = registrations[i];
                try { unregister?.Invoke(null, new object[] { registration.Key, registration.Carrier, registration.Ready }); }
                catch (Exception ex) { log.LogWarning("Garrison provider could not unregister: " + ex.Message); }
            }
            registrations.Clear();
            if (purchaseEvent != null && callback != null)
            {
                try { purchaseEvent.RemoveEventHandler(null, callback); }
                catch (Exception ex) { log.LogWarning("Garrison receipt listener could not unwind: " + ex.Message); }
            }
            purchaseEvent = null;
            callback = null;
            if (bagRegistered)
            {
                bagRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(BagSaveKey); }
                catch (Exception ex) { log.LogWarning("Varangian bag save handler could not unwind: " + ex.Message); }
            }
        }

        private sealed class Registration
        {
            internal readonly string Key;
            internal readonly int Carrier;
            internal readonly Func<bool> Ready;
            internal Registration(string key, int carrier, Func<bool> ready)
            {
                Key = key; Carrier = carrier; Ready = ready;
            }
        }
    }
}
