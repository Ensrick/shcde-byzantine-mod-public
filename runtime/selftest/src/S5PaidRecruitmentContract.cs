using System;

namespace ByzantineSelfTest
{
    // A bounded observer for one Varangian purchase in the optional scripted
    // pressure role. No snapshot is guessed from the native carrier alone.
    internal static class S5PaidRecruitmentContract
    {
        internal const string Key = "byzantine:varangian";
        internal const int LocalOwner = 1, NativeCarrier = 27, Gold = 250;

        internal enum Result
        {
            Pass, InvalidAdmission, InsufficientPressure, WrongWorld, QueueNotAdmitted,
            ReceiptCountMismatch, WrongPayment, WrongOrigin, WrongUnit, WrongLoadout,
            UnitNotSettled, MissingGarrisonIdentity, MissingUnitIdentity
        }

        internal readonly struct World
        {
            internal readonly long Epoch;
            internal readonly int Owner, MilitaryAlive, Occupied, UnitCeiling;
            internal readonly bool AdmittedSinglePlayerSkirmish;

            internal World(long epoch, int owner, int militaryAlive, int occupied, int unitCeiling,
                bool admittedSinglePlayerSkirmish)
            {
                Epoch = epoch; Owner = owner; MilitaryAlive = militaryAlive;
                Occupied = occupied; UnitCeiling = unitCeiling; AdmittedSinglePlayerSkirmish = admittedSinglePlayerSkirmish;
            }
        }

        internal readonly struct Identity
        {
            internal readonly int Slot, Owner;
            internal readonly uint Global;

            internal Identity(int slot, uint global, int owner)
            {
                Slot = slot; Global = global; Owner = owner;
            }

            internal bool Valid => Slot > 0 && Global > 0 && Global <= int.MaxValue && Owner == LocalOwner;

            internal bool SameIdentity(Identity other) => Global == other.Global && Owner == other.Owner;

            internal bool SameRecord(Identity other) => SameIdentity(other) && Slot == other.Slot;
        }

        internal readonly struct Payment
        {
            internal readonly Identity Origin, Unit;
            internal readonly string UnitKey;
            internal readonly int Carrier, GoldPaid, GoodKinds, MediumPaid;
            internal readonly bool StableLinked;

            internal Payment(Identity origin, Identity unit, string key, int carrier, int goldPaid,
                int goodKinds, int mediumPaid, bool stableLinked)
            {
                Origin = origin; Unit = unit; UnitKey = key; Carrier = carrier;
                GoldPaid = goldPaid; GoodKinds = goodKinds; MediumPaid = mediumPaid; StableLinked = stableLinked;
            }

            // The SDK observer has no Medium field. Project zero for this
            // gold-only offer and still verify the separately published owner receipt.
            internal bool MatchesOffer => string.Equals(UnitKey, Key, StringComparison.Ordinal) &&
                Carrier == NativeCarrier && GoldPaid == Gold && GoodKinds == 0 && MediumPaid == 0 && !StableLinked;
        }

        internal readonly struct Settled
        {
            internal readonly Identity Unit, Origin;
            internal readonly bool Alive, LiveCustomOrigin;
            internal readonly int Carrier;
            internal readonly string GarrisonKey, UnitKey, Loadout;
            internal readonly uint GarrisonSavedOrigin;

            internal Settled(Identity unit, Identity origin, bool alive, bool liveCustomOrigin,
                int carrier, string garrisonKey, uint garrisonSavedOrigin, string unitKey, string loadout)
            {
                Unit = unit; Origin = origin; Alive = alive; LiveCustomOrigin = liveCustomOrigin;
                Carrier = carrier; GarrisonKey = garrisonKey; UnitKey = unitKey;
                GarrisonSavedOrigin = garrisonSavedOrigin; Loadout = loadout;
            }
        }

        internal static Result Admit(World world, int minimumMilitary)
        {
            if (!ValidWorld(world) || minimumMilitary <= 0 || minimumMilitary > world.UnitCeiling)
                return Result.InvalidAdmission;
            return world.MilitaryAlive < minimumMilitary ? Result.InsufficientPressure : Result.Pass;
        }

        internal static Result VerifyReservation(World requested, World reserved, int minimumMilitary, Identity exactOrigin,
            int requestedCount, int pendingBefore, bool queueAccepted, int receiptCount, Payment receipt, Payment sdkOrigin)
        {
            Result admission = Admit(requested, minimumMilitary);
            if (admission != Result.Pass) return admission;
            admission = Admit(reserved, minimumMilitary);
            if (admission != Result.Pass) return admission;
            if (requested.Epoch != reserved.Epoch || requested.UnitCeiling != reserved.UnitCeiling) return Result.WrongWorld;
            if (requestedCount != 1 || pendingBefore != 0 || !queueAccepted) return Result.QueueNotAdmitted;
            if (receiptCount != 1) return Result.ReceiptCountMismatch;
            if (!receipt.MatchesOffer || !sdkOrigin.MatchesOffer) return Result.WrongPayment;
            if (!exactOrigin.Valid || !exactOrigin.SameRecord(receipt.Origin) || !exactOrigin.SameRecord(sdkOrigin.Origin))
                return Result.WrongOrigin;
            if (!receipt.Unit.Valid || !receipt.Unit.SameRecord(sdkOrigin.Unit))
                return Result.WrongUnit;
            return Result.Pass;
        }

        internal static Result VerifySettled(World world, long expectedEpoch, Payment paid, Settled observation)
        {
            if (!ValidWorld(world) || world.Epoch != expectedEpoch) return Result.WrongWorld;
            if (!paid.MatchesOffer) return Result.WrongPayment;
            if (!observation.Unit.Valid || !paid.Unit.SameRecord(observation.Unit)) return Result.WrongUnit;
            if (!observation.Origin.Valid || !paid.Origin.SameRecord(observation.Origin) || !observation.LiveCustomOrigin)
                return Result.WrongOrigin;
            return VerifyTags(paid, observation);
        }

        // Slot remapping across load is legal. Find the new native slots by
        // global ID before taking this snapshot. The SDK's transient origin
        // cache clears on map load and is intentionally outside this boundary.
        internal static Result VerifyReload(World world, long originalEpoch, long expectedNewEpoch,
            Payment paid, Settled beforeSave, Settled loaded)
        {
            if (!ValidWorld(world) || originalEpoch <= 0 || expectedNewEpoch <= originalEpoch || world.Epoch != expectedNewEpoch)
                return Result.WrongWorld;
            if (!paid.MatchesOffer) return Result.WrongPayment;
            if (!loaded.Unit.Valid || !paid.Unit.SameIdentity(loaded.Unit)) return Result.WrongUnit;
            if (!loaded.Origin.Valid || !paid.Origin.SameIdentity(loaded.Origin) || !loaded.LiveCustomOrigin)
                return Result.WrongOrigin;
            Result before = VerifyTags(paid, beforeSave);
            if (before != Result.Pass) return before;
            if (!paid.Unit.SameRecord(beforeSave.Unit)) return Result.WrongUnit;
            if (!paid.Origin.SameRecord(beforeSave.Origin) || !beforeSave.LiveCustomOrigin) return Result.WrongOrigin;
            Result after = VerifyTags(paid, loaded);
            if (after != Result.Pass) return after;
            return string.Equals(beforeSave.Loadout, loaded.Loadout, StringComparison.Ordinal) ? Result.Pass : Result.WrongLoadout;
        }

        private static bool ValidWorld(World world) => world.AdmittedSinglePlayerSkirmish && world.Epoch > 0 &&
            world.Owner == LocalOwner && world.UnitCeiling > 0 && world.MilitaryAlive >= 0 &&
            world.MilitaryAlive <= world.Occupied && world.Occupied <= world.UnitCeiling;

        private static Result VerifyTags(Payment paid, Settled observation)
        {
            if (!observation.Alive || observation.Carrier != NativeCarrier) return Result.UnitNotSettled;
            if (!string.Equals(observation.GarrisonKey, Key, StringComparison.Ordinal) ||
                observation.GarrisonSavedOrigin != paid.Origin.Global) return Result.MissingGarrisonIdentity;
            if (!string.Equals(observation.UnitKey, Key, StringComparison.Ordinal)) return Result.MissingUnitIdentity;
            switch (observation.Loadout)
            {
                case "danish_axe":
                case "sword_shield":
                case "one_hand_axe":
                    return Result.Pass;
                default:
                    return Result.WrongLoadout;
            }
        }
    }
}
