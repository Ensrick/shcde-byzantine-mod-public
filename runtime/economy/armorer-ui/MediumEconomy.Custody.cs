// Custody observations run under the existing engine monitor. They neither advance
// native workers nor grant production, delivery or recruitment authority.
using System;
using System.Threading;
using SHCDESE.API;
using SHCDESE.GameGlobals;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineArmorerUI
{
    internal sealed unsafe partial class MediumEconomy
    {
        private MediumState State => shared.Actors;
        // Retain the audited companion's reflected metadata, but publish no worker
        // frame until a framework-owned production/adoption boundary is available.
        private sealed class Frame
        {
            internal int UnitSlot = 0, WorkshopSlot = 0;
            internal ArmorerIdentity Workshop = default;
            internal MediumBatch Batch = null;
            internal bool Completed = false, Picked = false;
            internal ushort BeforeState = 0;
        }
        [ThreadStatic] private static Frame current = null;
        private static ushort Carry(GameUnit* u) => *(ushort*)((byte*)u + 0x384);
        private bool Unit(int slot, uint global, int owner, out GameUnit* unit)
        {
            unit = null;
            return slot > 0 && slot <= 100000 && GameUnitManagerAPI.Instance != null && GameUnitManagerAPI.Instance.TryGetUnitById(slot, out unit) &&
                unit != null && (IntPtr)unit == IntPtr.Add(imageBase, 0x67E8400 + 0x65C + slot * 0x490) &&
                unit->r_GlobalId == global && global != 0 && unit->r_AliveState == AliveState.IsAlive && unit->r_ControllableForPlayerId == owner;
        }
        private MediumActorPresence WorkerPresence(MediumBatch batch) => ReadWorker(batch, out _);
        // Read custody under the engine gate without advancing the worker. A paused
        // exact armourer can still own FINAL carried output and take a checkpoint.
        // Publish the pointer only for positively observed custody; unknown reads
        // and confirmed identity/death loss must never supply a checkpoint buffer.
        private MediumActorPresence ReadWorker(MediumBatch batch, out GameUnit* unit)
        {
            unit = null;
            if (!Monitor.IsEntered(Gate) || batch == null || batch.WorkerSlot <= 0 || batch.WorkerSlot > 100000 ||
                batch.WorkerGlobal == 0 || !batch.Workshop.Valid || GameUnitManagerAPI.Instance == null ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(batch.WorkerSlot, out var found) || found == null ||
                (IntPtr)found != IntPtr.Add(imageBase, 0x67E8400 + 0x65C + batch.WorkerSlot * 0x490))
                return MediumActorPresence.Unknown;
            if (found->r_GlobalId != batch.WorkerGlobal || found->r_ControllableForPlayerId != batch.Workshop.Owner ||
                found->r_UnitChimp != eChimps.CHIMP_TYPE_ARMOURER)
                return MediumActorPresence.Lost;
            if ((found->r_AliveState == AliveState.IsAlive || found->r_AliveState == AliveState.Paused) &&
                found->r_IsKilledByProjectile == 0)
            { unit = found; return MediumActorPresence.Present; }
            if (found->r_AliveState == AliveState.MarkedForDeletion || found->r_IsKilledByProjectile == 1)
                return MediumActorPresence.Lost;
            return MediumActorPresence.Unknown;
        }
        private MediumActorPresence WorkshopPresence(MediumBatch batch)
        {
            if (!Monitor.IsEntered(Gate) || GameBuildingManagerAPI.Instance == null ||
                !GameBuildingManagerAPI.Instance.TryGetBuildingById(batch.WorkshopSlot, out var building) || building == null)
                return MediumActorPresence.Unknown;
            ulong manager = GameGlobalsManager.Instance.GameBuildingManagerVA;
            const ulong extent = 0x5C + 4000UL * 0x32C;
            if (batch.WorkshopSlot < 1 || batch.WorkshopSlot >= 4000 || manager == 0 ||
                manager > (ulong)long.MaxValue - extent ||
                (ulong)building != manager + 0x5C + (ulong)batch.WorkshopSlot * 0x32C)
                return MediumActorPresence.Unknown;
            if (building->r_GlobalId != batch.Workshop.Global || building->r_PlayerIdOwner != batch.Workshop.Owner ||
                building->r_BuildingType != eStructs.STRUCT_ARMOURERS_WORKSHOP)
                return MediumActorPresence.Lost;
            if (building->r_AliveState == AliveState.IsAlive) return MediumActorPresence.Present;
            if (building->r_AliveState == AliveState.MarkedForDeletion)
                return MediumActorPresence.Lost;
            return MediumActorPresence.Unknown;
        }
        private MediumActorPresence ActorPresence(MediumBatch batch)
        {
            // Ready belongs solely to the workshop: worker death/replacement does not
            // lose its BASE yield. Final Carrying belongs solely to the exact worker:
            // workshop destruction cannot discard its post-bonus quantity.
            if (batch.Phase == BatchPhase.Ready) return WorkshopPresence(batch);
            MediumActorPresence workerPresence = WorkerPresence(batch);
            if (batch.Phase == BatchPhase.Carrying) return workerPresence;
            MediumActorPresence workshopPresence = WorkshopPresence(batch);
            if (workerPresence == MediumActorPresence.Lost || workshopPresence == MediumActorPresence.Lost)
                return MediumActorPresence.Lost;
            return workerPresence == MediumActorPresence.Present && workshopPresence == MediumActorPresence.Present
                ? MediumActorPresence.Present : MediumActorPresence.Unknown;
        }
        private bool ObserveActors(MediumState candidate)
        {
            foreach (MediumBatch batch in candidate.Batches.Values)
                if (ActorPresence(batch) == MediumActorPresence.Unknown) return false;
            return true;
        }
        private bool ValidateActors(MediumState candidate)
        {
            foreach (MediumBatch batch in candidate.Batches.Values)
                if (ActorPresence(batch) != MediumActorPresence.Present) return false;
            return true;
        }
        private bool ReconcilePendingActors(MediumState candidate) =>
            candidate.ReconcileActors(ActorPresence, shared.DiscardPending);
        private bool CanCheckpoint()
        {
            if (current != null || !ValidateActors(State)) return false;
            foreach (var batch in State.Batches.Values)
                if (batch.Phase == BatchPhase.Carrying && (batch.CargoSequence == 0 ||
                    ReadWorker(batch, out var unit) != MediumActorPresence.Present || Carry(unit) != batch.Carried)) return false;
            return true;
        }
    }
}
