using System;
using System.Reflection;

namespace ByzantineArmorerUI
{
    // Does the loaded APIShared provide the storage contract the shared Medium path uses? Strings and
    // reflection only: this class names no APIShared type, so the private path JITs and runs on APIShared
    // 0.73.4 (no NativeStorageClient) or with no APIShared at all (SHARED_STORAGE_DUAL_PATH.md).
    // Contract: APIShared develop d2c9e9f src/Economy/Storage/NativeStorageContracts.cs:114-122,
    // NativeStorageImport.Contracts.cs:57-120, NativeStorageBatch.Contracts.cs:24-49,
    // src/Savegames/CriticalSaveContracts.cs:76 (RequiresNativeStorage).
    internal readonly struct SharedStorageCapability
    {
        internal readonly bool Capable;
        internal readonly string Version, Detail;
        internal SharedStorageCapability(bool capable, string version, string detail) { Capable = capable; Version = version; Detail = detail; }
    }

    internal static class SharedStorageProbe
    {
        internal const string AssemblyName = "APIShared";
        private static readonly string[][] Required =
        {
            new[] { "APIShared.Economy.NativeStorageClient", "TryRegisterGood", "TryObserve", "TryExchangeBatch", "TryPrepareImport", "TryCommitImport", "get_IsCurrentWorldReady" },
            new[] { "APIShared.Economy.NativeStoredGood", "TryGetQuantity", "TryGetStock", "TryGetLastSequence", "TryExchange" },
            new[] { "APIShared.Savegames.CriticalSaveOptions", "set_RequiresNativeStorage" },
            new[] { "APIShared.Savegames.CriticalSaveClient", "TryEnroll", "TryConfirmCreatedWorld" },
            new[] { "APIShared.Savegames.CriticalSaveParticipant", "TryReadPreparedProtection" },
            new[] { "APIShared.Savegames.VersionedSaveDataRegistration", "set_LegacyReader", "set_Prepared" },
            new[] { "APIShared.ModApiClient", "get_NativeStorage", "get_CriticalSaves", "TryGetMissionLifecycle", "WhenReady" },
            new[] { "APIShared.ApiShared", "ForMod" },
            new[] { "APIShared.Simulation.SimulationTickEvents", "TryRegister" },
        };

        // The APIShared assembly already loaded by BepInEx (it sorts before ByzantineArmorerUI); never loads one.
        internal static SharedStorageCapability Probe()
        {
            try
            {
                foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                    if (string.Equals(assembly.GetName().Name, AssemblyName, StringComparison.Ordinal)) return Inspect(assembly);
                return new SharedStorageCapability(false, "none", "apishared-absent");
            }
            catch (Exception ex) { return new SharedStorageCapability(false, "unknown", "probe-failed:" + ex.GetType().Name); }
        }

        internal static SharedStorageCapability Inspect(Assembly assembly)
        {
            string version = "unknown";
            try
            {
                version = assembly.GetName().Version?.ToString() ?? "unknown";
                foreach (string[] row in Required)
                {
                    Type type = assembly.GetType(row[0], false);
                    if (type == null) return new SharedStorageCapability(false, version, "missing-type:" + row[0]);
                    for (int i = 1; i < row.Length; i++)
                        if (!HasMethod(type, row[i])) return new SharedStorageCapability(false, version, "missing-member:" + row[0] + "." + row[i]);
                }
                return new SharedStorageCapability(true, version, "native-storage-contract");
            }
            catch (Exception ex) { return new SharedStorageCapability(false, version, "probe-failed:" + ex.GetType().Name); }
        }

        private static bool HasMethod(Type type, string name)
        {
            foreach (MethodInfo method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static))
                if (method.Name == name) return true;
            return false;
        }
    }
}
