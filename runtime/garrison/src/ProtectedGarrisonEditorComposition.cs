using BepInEx.Logging;
using RangerPrototype;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using ByzantineSdk;

namespace StrongholdStaticPreview
{
    // Consumer composition only; owns no lifecycle, identity store or native hook.
    // The same retained coordinator is the only identity reader and writer.
    internal static class ProtectedGarrisonEditorComposition
    {
        internal static bool TryCreate(ManualLogSource log, ProtectedIdentitySaveCoordinator identities,
            out NativeRangerPlacement placement, out string reason)
        {
            placement = null;
            if (identities == null || !identities.HasRegisteredParticipants)
            { reason = "Both protected identity participants must enroll before selecting placement."; return false; }
            if (log == null) throw new ArgumentNullException(nameof(log));
            if (!GameBarracksVariantAPI.IsAvailable || !GameMapperAPI.IsAvailable)
            { reason = "The existing SDK building and mapper owners are unavailable."; return false; }
            var candidate = new NativeRangerPlacement(log, PaidPlacementHeld, LegacyWriterUnused,
                () => CanEdit(identities), id => IsGarrison(identities, id), identities.IsBuilding, null, identities, createdEditorOnly: true);
            try { candidate.InitializeExistingSdk(); }
            catch
            {
                // Cleanup must not replace the original SDK registration failure.
                try { candidate.Dispose(); } catch { }
                throw;
            }
            placement = candidate; reason = string.Empty; return true;
        }

        internal static bool CanEdit(ProtectedIdentitySaveCoordinator identities)
        {
            // Fail before Director/ViewModel access when metadata/session is held.
            if (identities == null || !identities.CanPlaceCreatedEditorBuilding) return false;
            return global::Director.instance?.SimRunning == true &&
                CrusaderDE.MainViewModel.Instance?.IsMapEditorMode == true;
        }

        private static unsafe bool IsGarrison(ProtectedIdentitySaveCoordinator identities, int id) =>
            GameBuildingManagerAPI.Instance != null &&
            GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) &&
            building != null && building->r_GlobalId <= int.MaxValue && identities.IsBuilding((int)building->r_GlobalId);

        private static bool PaidPlacementHeld() => false;
        private static void LegacyWriterUnused(int id, int global) { }
    }
}
