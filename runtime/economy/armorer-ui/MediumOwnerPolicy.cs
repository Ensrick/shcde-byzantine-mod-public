namespace ByzantineArmorerUI
{
    // Who owns a world's Medium rack stock (SHARED_STORAGE_DUAL_PATH.md; lead decisions 2026-11-27).
    // The process mode is fixed at startup because APIShared NativeStorage and the private capacity
    // detours (0xC6EA0, 0xC6FC0) fail closed on each other; each load then maps its record to an owner.
    internal enum MediumStockOwner { Private, Shared, Passive }
    internal enum MediumLoadAction { None, RestoreShadow, ExportThenImport }

    internal readonly struct MediumOwnerDecision
    {
        internal readonly MediumStockOwner Owner;
        internal readonly MediumLoadAction Action;
        internal readonly string Reason;
        internal readonly bool Warn;
        internal MediumOwnerDecision(MediumStockOwner owner, MediumLoadAction action, string reason, bool warn)
        { Owner = owner; Action = action; Reason = reason; Warn = warn; }
    }

    internal static class MediumOwnerPolicy
    {
        // flag = [SharedStorage] Enabled; capable = the loaded APIShared provides NativeStorage registration
        // and import (probed without touching APIShared types). Shared mode needs both.
        internal static bool ProcessShared(bool flag, bool capable) => flag && capable;

        internal static MediumOwnerDecision Decide(bool flag, bool capable, MediumState.RecordKind record)
        {
            if (record == MediumState.RecordKind.Unknown)
                return new MediumOwnerDecision(MediumStockOwner.Passive, MediumLoadAction.None, "unknown-record", true);
            if (ProcessShared(flag, capable))
            {
                switch (record)
                {
                    case MediumState.RecordKind.Legacy:
                        return new MediumOwnerDecision(MediumStockOwner.Shared, MediumLoadAction.ExportThenImport, "legacy-world-switch", false);
                    case MediumState.RecordKind.Shared:
                        return new MediumOwnerDecision(MediumStockOwner.Shared, MediumLoadAction.None, "shared-world", false);
                    default:
                        return new MediumOwnerDecision(MediumStockOwner.Shared, MediumLoadAction.None, "new-world", false);
                }
            }
            string privateReason = flag ? "apishared-incapable" : "flag-off";
            if (record != MediumState.RecordKind.Shared)
                return new MediumOwnerDecision(MediumStockOwner.Private, MediumLoadAction.None, privateReason, false);
            // A shared world in a private process. While APIShared can still hold that world's stock,
            // restoring the shadow would count it twice and APIShared's unregistered record can block
            // saves (APIShared issue #136): stay passive. Without the capability the shadow is the stock.
            return capable
                ? new MediumOwnerDecision(MediumStockOwner.Passive, MediumLoadAction.None, "shared-world-flag-off", true)
                : new MediumOwnerDecision(MediumStockOwner.Private, MediumLoadAction.RestoreShadow, "shared-world-apishared-incapable", true);
        }

        // The export check required before a legacy world switches: the written bytes read back equal.
        internal static bool ExportVerified(byte[] legacy, byte[] readBack)
        {
            if (legacy == null || readBack == null || legacy.Length != readBack.Length) return false;
            for (int i = 0; i < legacy.Length; i++) if (legacy[i] != readBack[i]) return false;
            return true;
        }
    }
}
