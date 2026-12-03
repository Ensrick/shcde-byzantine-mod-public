using System;
using System.Collections.Generic;

namespace StrongholdStaticPreview
{
    /// <summary>
    /// A paid Garrison command is available only while its exact-unit consumer
    /// can tag and render the native reservation. Registration never changes a
    /// native troop or its costs; GarrisonRecruitment checks this before payment.
    /// </summary>
    public static class GarrisonRecruitmentProviderApi
    {
        private sealed class Provider
        {
            internal readonly int Carrier;
            internal readonly Func<bool> Ready;
            internal readonly int EquipmentVersion;
            internal Provider(int carrier, Func<bool> ready, int version) { Carrier = carrier; Ready = ready; EquipmentVersion = version; }
        }

        private static readonly object Gate = new object();
        private static readonly Dictionary<string, Provider> Providers =
            new Dictionary<string, Provider>(StringComparer.Ordinal);

        public static bool TryRegister(string key, int nativeCarrier, Func<bool> ready,
            out string diagnostic)
            => Register(key, nativeCarrier, ready, 1, out diagnostic);

        // V2 consumers verify MediumArmorPaid and no longer expect Heavy for Cataphracts.
        public static bool TryRegisterEquipmentV2(string key, int nativeCarrier, Func<bool> ready,
            out string diagnostic) => Register(key, nativeCarrier, ready, 2, out diagnostic);

        private static bool Register(string key, int nativeCarrier, Func<bool> ready, int version,
            out string diagnostic)
        {
            diagnostic = null;
            if (string.IsNullOrWhiteSpace(key) || ready == null)
            {
                diagnostic = "Key and readiness callback are required.";
                return false;
            }
            GarrisonRecruitment.Entry entry = GarrisonRecruitment.Find(key);
            if (entry == null || (int)entry.Carrier != nativeCarrier)
            {
                diagnostic = "The key or carrier is not a Garrison recruitment entry.";
                return false;
            }
            lock (Gate)
            {
                if (Providers.TryGetValue(key, out Provider previous))
                {
                    if (previous.Carrier == nativeCarrier && previous.Ready.Equals(ready) && previous.EquipmentVersion == version) return true;
                    diagnostic = "A different exact-unit provider already owns this key.";
                    return false;
                }
                Providers.Add(key, new Provider(nativeCarrier, ready, version));
                return true;
            }
        }

        /// <summary>Check the current exact-unit provider without holding its registry lock across callbacks.</summary>
        /// <remarks>A true callback authorizes this read only while that same registration is still current.
        /// Unregistering/replacing it during the callback refuses this read; idempotent registration is unchanged.
        /// This snapshot check is not a lease across a later query, purchase or native callback.</remarks>
        public static bool IsReady(string key, int nativeCarrier)
        {
            Provider provider;
            lock (Gate)
            {
                if (!Providers.TryGetValue(key, out provider) || provider.Carrier != nativeCarrier)
                    return false;
                if (GarrisonRecruitment.Find(key)?.UsesMedium == true && provider.EquipmentVersion < 2) return false;
            }
            bool ready;
            try { ready = provider.Ready(); }
            catch { return false; }
            if (!ready) return false;
            lock (Gate)
                return Providers.TryGetValue(key, out Provider current) && ReferenceEquals(current, provider);
        }

        public static bool Unregister(string key, int nativeCarrier, Func<bool> ready)
        {
            lock (Gate)
            {
                if (!Providers.TryGetValue(key, out Provider previous) ||
                    previous.Carrier != nativeCarrier || !previous.Ready.Equals(ready)) return false;
                Providers.Remove(key);
                return true;
            }
        }
    }
}
