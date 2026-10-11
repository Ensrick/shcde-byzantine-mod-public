using System;
using ByzantineLivestock;

internal static class Program
{
    private static int checks;
    private static void Check(bool condition, string message)
    {
        checks++;
        if (!condition) throw new Exception(message);
    }

    private static AnimalCandidate Animal(long id, int owner, AnimalKind kind,
        bool mature = true, bool reserve = false, bool claimed = false)
    {
        return new AnimalCandidate { Id = id, Owner = owner, Kind = kind,
            Mature = mature, BreedingReserve = reserve, AlreadyReserved = claimed,
            ReadyOrder = id };
    }

    private static void Main()
    {
        AnimalCandidate[] herd = {
            Animal(1, 1, AnimalKind.Cow),
            Animal(2, 1, AnimalKind.Pig, reserve: true),
            Animal(3, 2, AnimalKind.Sheep),
            Animal(4, 1, AnimalKind.Sheep, mature: false),
            Animal(5, 1, AnimalKind.Pig),
            Animal(6, 1, AnimalKind.Sheep, claimed: true),
            Animal(0, 1, AnimalKind.Deer)
        };
        Check(LivestockPolicy.SelectButcherAnimal(herd, 1, false).Id == 5,
            "Butcher did not prefer eligible pasture to cow.");
        Check(LivestockPolicy.SelectButcherAnimal(herd, 1, true).Id == 5,
            "Cow toggle displaced an eligible pasture animal.");
        herd[4].AlreadyReserved = true;
        Check(LivestockPolicy.SelectButcherAnimal(herd, 1, false) == null,
            "Butcher took a cow without permission or a reserved/immature pasture animal.");
        Check(LivestockPolicy.SelectButcherAnimal(herd, 1, true).Id == 1,
            "Permitted cow fallback failed.");
        Check(LivestockPolicy.SelectTannerSource(herd, 1, true, 0).Source == TannerSource.Wait,
            "Tanner slaughtered while Butcher existed.");
        Check(LivestockPolicy.SelectTannerSource(herd, 1, true, 1).Source == TannerSource.StoredRawhide,
            "Tanner failed to take available Rawhide.");
        TannerChoice direct = LivestockPolicy.SelectTannerSource(herd, 1, false, 0);
        Check(direct.Source == TannerSource.DirectAnimal && direct.Animal.Id == 1,
            "No-Butcher Tanner failed to fall back to cow.");
        herd[4].AlreadyReserved = false;
        Check(LivestockPolicy.SelectTannerSource(herd, 1, false, 0).Animal.Id == 5,
            "No-Butcher Tanner failed to prefer pasture.");

        YieldProfile yields = new YieldProfile(3, 1, 1, 1);
        Check(yields.ButcherRawhide(AnimalKind.Cow) == 6,
            "Cow Butcher route must have twice native three-suit potential.");
        Check(yields.ButcherRawhide(AnimalKind.Pig) == 2 &&
              yields.ButcherRawhide(AnimalKind.Sheep) == 2,
            "Pasture Butcher route must double configured direct yield.");
        Check(yields.DeerHunterRawhide == 1, "Hunter hide parameter lost.");

        HarvestCargo hunter = new HarvestCargo(123, 4, yields.DeerHunterRawhide);
        Check(hunter.ConfirmRawhideDelivery(true) == 0,
            "Hunter delivered Rawhide before Meat.");
        Check(hunter.ConfirmMeatDelivery(false) == 0 && !hunter.MeatDelivered,
            "Full Granary consumed Meat entitlement.");
        Check(hunter.ConfirmMeatDelivery(true) == 4 &&
              hunter.ConfirmMeatDelivery(true) == 0,
            "Repeated Meat callback duplicated Meat.");
        HarvestCargo restored = new HarvestCargo(hunter.CarcassToken, hunter.MeatUnits,
            hunter.RawhideUnits, hunter.MeatDelivered, hunter.RawhideDelivered);
        Check(restored.ConfirmMeatDelivery(true) == 0,
            "Reload duplicated already delivered Meat.");
        Check(restored.ConfirmRawhideDelivery(false) == 0 && !restored.RawhideDelivered,
            "Full Stockpile consumed Rawhide entitlement.");
        Check(restored.ConfirmRawhideDelivery(true) == 1 &&
              restored.ConfirmRawhideDelivery(true) == 0,
            "Repeated Rawhide callback duplicated hide.");
        Console.WriteLine("PASS " + checks + " livestock policy assertions");
    }
}
