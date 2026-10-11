using System;
using System.Collections.Generic;

namespace ByzantineLivestock
{
    // Pure policy prototype. No native hook or storage mutation is performed here.
    public enum AnimalKind { Pig, Sheep, Cow, Deer }
    public enum TannerSource { Wait, StoredRawhide, DirectAnimal }

    public sealed class AnimalCandidate
    {
        public long Id;
        public int Owner;
        public AnimalKind Kind;
        public bool Mature;
        public bool BreedingReserve;
        public bool AlreadyReserved;
        public long ReadyOrder;
    }

    public sealed class TannerChoice
    {
        public TannerSource Source;
        public AnimalCandidate Animal;
        public TannerChoice(TannerSource source, AnimalCandidate animal)
        {
            Source = source;
            Animal = animal;
        }
    }

    public sealed class YieldProfile
    {
        public int CowDirectLeather { get; private set; }
        public int PigDirectLeather { get; private set; }
        public int SheepDirectLeather { get; private set; }
        public int DeerHunterRawhide { get; private set; }

        public YieldProfile(int cowDirectLeather, int pigDirectLeather,
            int sheepDirectLeather, int deerHunterRawhide)
        {
            if (cowDirectLeather <= 0 || pigDirectLeather <= 0 ||
                sheepDirectLeather <= 0 || deerHunterRawhide < 0)
                throw new ArgumentOutOfRangeException("Yields must be positive except optional deer hide.");
            CowDirectLeather = cowDirectLeather;
            PigDirectLeather = pigDirectLeather;
            SheepDirectLeather = sheepDirectLeather;
            DeerHunterRawhide = deerHunterRawhide;
        }

        public int DirectLeather(AnimalKind kind)
        {
            switch (kind)
            {
                case AnimalKind.Cow: return CowDirectLeather;
                case AnimalKind.Pig: return PigDirectLeather;
                case AnimalKind.Sheep: return SheepDirectLeather;
                default: throw new ArgumentException("Deer do not enter the direct Tanner route.");
            }
        }

        public int ButcherRawhide(AnimalKind kind)
        {
            // This is potential leather, not Tanner production speed.
            return checked(2 * DirectLeather(kind));
        }
    }

    public static class LivestockPolicy
    {
        private static bool Eligible(AnimalCandidate animal, int owner)
        {
            return animal != null && animal.Owner == owner && animal.Mature &&
                   !animal.BreedingReserve && !animal.AlreadyReserved;
        }

        private static AnimalCandidate OldestEligible(IEnumerable<AnimalCandidate> animals,
            int owner, bool pasture)
        {
            AnimalCandidate chosen = null;
            foreach (AnimalCandidate candidate in animals)
            {
                if (!Eligible(candidate, owner)) continue;
                bool isPasture = candidate.Kind == AnimalKind.Pig || candidate.Kind == AnimalKind.Sheep;
                if (pasture ? !isPasture : candidate.Kind != AnimalKind.Cow) continue;
                if (chosen == null || candidate.ReadyOrder < chosen.ReadyOrder ||
                    candidate.ReadyOrder == chosen.ReadyOrder && candidate.Id < chosen.Id)
                    chosen = candidate;
            }
            return chosen;
        }

        public static AnimalCandidate SelectButcherAnimal(IEnumerable<AnimalCandidate> animals,
            int owner, bool allowDairyCattle)
        {
            AnimalCandidate pasture = OldestEligible(animals, owner, true);
            return pasture ?? (allowDairyCattle ? OldestEligible(animals, owner, false) : null);
        }

        public static TannerChoice SelectTannerSource(IEnumerable<AnimalCandidate> animals,
            int owner, bool butcherPresent, int storedRawhide)
        {
            if (storedRawhide < 0) throw new ArgumentOutOfRangeException("storedRawhide");
            if (storedRawhide > 0)
                return new TannerChoice(TannerSource.StoredRawhide, null);
            if (butcherPresent)
                return new TannerChoice(TannerSource.Wait, null);
            AnimalCandidate animal = OldestEligible(animals, owner, true) ??
                                     OldestEligible(animals, owner, false);
            return animal == null ? new TannerChoice(TannerSource.Wait, null) :
                new TannerChoice(TannerSource.DirectAnimal, animal);
        }
    }

    // One saved job per uniquely identified carcass. The host must commit each
    // accepted delivery and native stock change in one guarded transaction.
    public sealed class HarvestCargo
    {
        public long CarcassToken { get; private set; }
        public int MeatUnits { get; private set; }
        public int RawhideUnits { get; private set; }
        public bool MeatDelivered { get; private set; }
        public bool RawhideDelivered { get; private set; }

        public HarvestCargo(long carcassToken, int meatUnits, int rawhideUnits,
            bool meatDelivered = false, bool rawhideDelivered = false)
        {
            if (carcassToken <= 0 || meatUnits < 0 || rawhideUnits < 0 ||
                rawhideDelivered && !meatDelivered)
                throw new ArgumentException("Invalid harvest cargo or delivery order.");
            CarcassToken = carcassToken;
            MeatUnits = meatUnits;
            RawhideUnits = rawhideUnits;
            MeatDelivered = meatDelivered;
            RawhideDelivered = rawhideDelivered;
        }

        public int ConfirmMeatDelivery(bool storageAccepted)
        {
            if (!storageAccepted || MeatDelivered) return 0;
            MeatDelivered = true;
            return MeatUnits;
        }

        public int ConfirmRawhideDelivery(bool storageAccepted)
        {
            if (!storageAccepted || !MeatDelivered || RawhideDelivered) return 0;
            RawhideDelivered = true;
            return RawhideUnits;
        }
    }
}
