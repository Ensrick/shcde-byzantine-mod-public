using System;
using System.Linq;
using System.Collections.Generic;
using ByzantineArmorerUI;

internal static class VisualChecks
{
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }
    internal static void Run()
    {
        Check(MediumVisualPlan.Racks(new int[8], 6).SequenceEqual(new[]{166,0,0,0}), "Six delivered Medium suits select their own six-garment rack.");
        Check(MediumVisualPlan.Racks(new int[8], 50).SequenceEqual(new[]{176,176,176,162}), "Full Armory distributes 50 suits across all four racks.");
        Check(MediumVisualPlan.Racks(new int[8], 0).All(i=>i==0), "Selling the last suit leaves no display.");
        Check(MediumVisualPlan.Racks(new[]{3,0,0,0,0,0,3,0},3).SequenceEqual(new[]{35,3,163,0}), "Mixed Heavy/Medium/bows preserve native tie priority and separate native appearance.");
        Check(MediumVisualPlan.Racks(new[]{0,0,0,0,0,0,0,7},3).SequenceEqual(new[]{135,163,0,0}), "Leather and Medium use separate piles and separate appearance.");
        Check(MediumVisualPlan.Racks(new[]{0,0,0,0,0,0,0,25},25).SequenceEqual(new[]{144,176,137,169}), "Mixed full Armory keeps all 25 Leather and 25 Medium in four distinct racks.");
        Check(MediumVisualPlan.Racks(new[]{0,0,0,0,0,0,0,16},16).SequenceEqual(new[]{144,176,0,0}), "Equal counts retain distinct sprite/cache identities.");
        for (int n=1;n<=50;n++)
        {
            int[] native=new int[8];var frames=MediumVisualPlan.Racks(native,n);
            Check(native.All(i=>i==0), "Display planning cannot create native goods.");
            Check(frames.Where(i=>i>0).Sum(i=>i-160)==n, "Medium-only visual count conserved.");
            Check(frames.All(i=>i==0 || (i>=161 && i<=176)), "Every display index exists in the native atlas.");
        }
        for (int leather=0;leather<=50;leather++) for (int medium=0;medium<=50-leather;medium++)
        {
            var native=new[]{0,0,0,0,0,0,0,leather};var frames=MediumVisualPlan.Racks(native,medium);
            int shownLeather=frames.Where(i=>i>=129 && i<=144).Sum(i=>i-128);
            int shownMedium=frames.Where(i=>i>=161 && i<=176).Sum(i=>i-160);
            bool allFit=(leather+15)/16+(medium+15)/16<=4;
            Check(shownLeather<=leather && (!allFit || shownLeather==leather),"Leather is never inflated; all visible when four rack slots suffice");
            Check(shownMedium<=medium && (!allFit || shownMedium==medium),"Medium is never inflated; all visible when four rack slots suffice");
            Check(native[7]==leather,"Visual planning never mutates actual Leather stock");
        }
        Check(MediumVisualPlan.Racks(new[]{0,0,0,0,0,0,0,1},49).SequenceEqual(new[]{176,176,176,129}),"Native four-rack budget and tie priority retained for five visual piles");
        for (int image=1;image<=192;image++)
        {
            Check(MediumVisualPlan.MediumRackIndex(28,image,false)==-1,"Outside an Armory every native goods sprite is untouched");
            Check(MediumVisualPlan.MediumRackIndex(104,image,true)==-1,"Native Heavy sprite family is untouched");
            Check((MediumVisualPlan.MediumRackIndex(28,image,true)>=0)==(image>=161 && image<=176),"Only the dedicated Medium display bank can be replaced");
        }
        foreach (int slot in new[]{1,38,3999}) for(int rack=1;rack<=4;rack++)
            Check(MediumVisualPlan.BuildingSlot(rack*4000+slot)==slot,"Native sub-animation ID decodes to actual Armory slot");
        foreach(int invalid in new[]{-1,0,38,4000,8000,20000,24038})
            Check(MediumVisualPlan.BuildingSlot(invalid)==0,"Non-rack/invalid object ID rejected");
        var indices=new HashSet<int>();
        for(int image=129;image<=256;image++) for(int alt=0;alt<2;alt++)
            Check(indices.Add(MediumVisualPlan.CarryIndex(image,alt!=0)), "Every primary/intermediate/facing frame has a unique atlas slot.");
        Check(indices.Count==256 && indices.Min()==0 && indices.Max()==255,"All carry frames reachable.");
        Check(MediumVisualPlan.CarryIndex(128,false)==-1 && MediumVisualPlan.CarryIndex(257,true)==-1,"Workbench and empty walk are excluded.");
        Console.WriteLine($"Medium visual plan checks passed: {checks}. Native placement/rendering still requires in-game review.");
    }
}
