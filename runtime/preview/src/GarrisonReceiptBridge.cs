using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Linq;
using System.Linq.Expressions;
using System.Reflection;

namespace ByzantinePreview
{
    /// <summary>
    /// Optional bridge from the Imperial Garrison's verified native purchase receipt to
    /// exact Byzantine unit identities. Reflection keeps editor-only ByzantinePreview usable when the
    /// separate structures add-on is absent. This listener never initiates a purchase or
    /// changes a native unit table.
    /// </summary>
    internal sealed class GarrisonReceiptBridge : IDisposable
    {
        private const string AssemblyName = "StrongholdStaticPreview";
        private const string EventTypeName = "StrongholdStaticPreview.GarrisonRecruitmentEvents";
        private const string EventName = "NativePurchaseReserved";
        private const string HopliteKey = "byzantine:hoplite";
        private const string BorderRiderKey = "byzantine:border_rider";

        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly BorderRiderPlacement riders;
        private EventInfo purchaseEvent;
        private Delegate callback;
        private bool warnedMalformed;

        internal GarrisonReceiptBridge(ManualLogSource log, HoplitePlacement hoplites,
            BorderRiderPlacement riders = null)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.hoplites = hoplites;
            this.riders = riders;
            if (hoplites == null && riders == null)
                throw new ArgumentException("At least one exact unit route is required.");
        }

        internal bool Install()
        {
            if (callback != null) throw new InvalidOperationException("Garrison receipt bridge is already installed.");
            Assembly assembly = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a =>
                string.Equals(a.GetName().Name, AssemblyName, StringComparison.Ordinal));
            if (assembly == null) return false;
            Type type = assembly.GetType(EventTypeName, throwOnError: false);
            EventInfo found = type?.GetEvent(EventName, BindingFlags.Public | BindingFlags.Static);
            MethodInfo invoke = found?.EventHandlerType?.GetMethod("Invoke");
            ParameterInfo[] parameters = invoke?.GetParameters();
            if (parameters == null || parameters.Length != 1 || invoke.ReturnType != typeof(void))
                throw new MissingMemberException("The Imperial Garrison purchase event has an unknown signature.");
            Type receiptType = parameters[0].ParameterType;
            foreach (string name in new[] { "UnitKey", "NativeCarrier", "UnitId", "UnitGlobalId",
                       "OwnerPlayerId", "GarrisonId", "GarrisonGlobalId", "GoldPaid" })
                if (receiptType.GetProperty(name, BindingFlags.Public | BindingFlags.Instance)?.CanRead != true)
                    throw new MissingMemberException(receiptType.FullName, name);

            ParameterExpression receipt = Expression.Parameter(receiptType, "receipt");
            MethodInfo handle = typeof(GarrisonReceiptBridge).GetMethod(nameof(Handle),
                BindingFlags.NonPublic | BindingFlags.Instance);
            callback = Expression.Lambda(found.EventHandlerType,
                Expression.Call(Expression.Constant(this), handle,
                    Expression.Convert(receipt, typeof(object))), receipt).Compile();
            try { found.AddEventHandler(null, callback); purchaseEvent = found; }
            catch { callback = null; throw; }
            log.LogInfo("Exact Byzantine unit receipt bridge attached to Imperial Garrison purchases.");
            return true;
        }

        private void Handle(object receipt)
        {
            try
            {
                if (receipt == null) return;
                Type type = receipt.GetType();
                string key = (string)type.GetProperty("UnitKey").GetValue(receipt, null);
                bool hoplite = string.Equals(key, HopliteKey, StringComparison.Ordinal);
                bool borderRider = string.Equals(key, BorderRiderKey, StringComparison.Ordinal);
                if (!hoplite && !borderRider) return;
                if ((hoplite && hoplites == null) || (borderRider && riders == null)) return;
                int carrier = Convert.ToInt32(type.GetProperty("NativeCarrier").GetValue(receipt, null));
                int unitId = Convert.ToInt32(type.GetProperty("UnitId").GetValue(receipt, null));
                int globalId = Convert.ToInt32(type.GetProperty("UnitGlobalId").GetValue(receipt, null));
                int owner = Convert.ToInt32(type.GetProperty("OwnerPlayerId").GetValue(receipt, null));
                int buildingId = Convert.ToInt32(type.GetProperty("GarrisonId").GetValue(receipt, null));
                int buildingGlobal = Convert.ToInt32(type.GetProperty("GarrisonGlobalId").GetValue(receipt, null));
                int goldPaid = Convert.ToInt32(type.GetProperty("GoldPaid").GetValue(receipt, null));
                if (goldPaid < 0 ||
                    (hoplite && (carrier != (int)eChimps.CHIMP_TYPE_PIKEMAN ||
                        !hoplites.TryTagPaidReservation(unitId, globalId, owner, buildingId, buildingGlobal))) ||
                    (borderRider && (carrier != (int)eChimps.CHIMP_TYPE_ARAB_HORSEMAN ||
                        !riders.TryTagPaidReservation(unitId, globalId, owner, buildingId, buildingGlobal))))
                    log.LogWarning("A claimed paid " + key + " receipt failed exact live-unit validation; stock behavior retained.");
            }
            catch (Exception ex)
            {
                if (!warnedMalformed)
                {
                    warnedMalformed = true;
                    log.LogWarning("Imperial Garrison receipt could not be read; stock behavior retained. " + ex.Message);
                }
            }
        }

        public void Dispose()
        {
            if (purchaseEvent != null && callback != null)
            {
                try { purchaseEvent.RemoveEventHandler(null, callback); }
                catch (Exception ex) { log.LogWarning("Garrison receipt listener could not unwind: " + ex.Message); }
            }
            purchaseEvent = null;
            callback = null;
        }
    }
}
