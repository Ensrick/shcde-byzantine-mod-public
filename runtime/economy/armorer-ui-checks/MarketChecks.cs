using System;
using System.Linq;
using ByzantineArmorerUI;

internal static class MarketChecks
{
    private static int checks;
    private static void Check(bool ok, string why) { if (!ok) throw new Exception(why); checks++; }
    internal static void Run()
    {
        const int medium = MediumTradeNavigation.Medium;
        Func<int,bool> all = _ => true;
        Check(MediumTradeNavigation.Next(23,true,all,true)==medium, "Leather -> Medium");
        Check(MediumTradeNavigation.Next(medium,true,all,true)==24, "Medium -> Heavy");
        Check(MediumTradeNavigation.Next(24,false,all,true)==medium, "Heavy -> Medium");
        Check(MediumTradeNavigation.Next(medium,false,all,true)==23, "Medium -> Leather");
        Check(MediumTradeNavigation.Next(24,true,all,true)==12, "Native Heavy -> Apples wrap preserved");
        Check(MediumTradeNavigation.Next(12,false,all,true)==24, "Native Apples -> Heavy wrap preserved");
        Check(MediumTradeNavigation.Next(23,true,all,false)==24, "Disabled Medium skipped");
        Check(MediumTradeNavigation.Next(24,false,all,false)==23, "Disabled Medium reverse skipped");
        Check(MediumTradeNavigation.Next(22,true,g=>g!=23,true)==medium, "Leather unavailable does not hide Medium");
        Check(MediumTradeNavigation.Next(12,false,g=>g!=24,true)==medium, "Heavy unavailable does not hide Medium");
        Check(MediumTradeNavigation.Next(medium,false,g=>g!=23,true)==22, "Medium -> Swords when Leather unavailable");
        Check(MediumTradeNavigation.Next(medium,true,g=>g!=24,true)==12, "Medium -> Apples when Heavy unavailable");
        Check(MediumTradeNavigation.Next(medium,true,_=>false,true)==medium, "Only Medium available: no invalid index");
        Check(MediumTradeNavigation.Next(medium,false,_=>false,true)==medium, "Only Medium reverse");
        Check(MediumTradeNavigation.Quantity(false)==5 && MediumTradeNavigation.Quantity(true)==25, "Native 5 / Shift 25 increments");
        Check(MediumMarketArt.Fit(75,73,100).SequenceEqual(new[]{70,73}), "Trade crop fits native Heavy bounds instead of a padded 100px inventory canvas");
        Check(MediumMarketArt.Fit(75,73,50).SequenceEqual(new[]{35,36}), "Neighbor icon uses native half-size integer scaling");
        // Restricted missions: visiting every enabled good exactly once, inverse arrows, no native sentinel.
        var random = new Random(20261003);
        int[] native = {12,11,13,3,14,9,16,10,2,4,6,7,17,19,21,18,20,22,23,24};
        for (int scenario=0;scenario<512;scenario++)
        {
            var available = native.Where(_=>random.Next(2)==1).ToHashSet();
            foreach (int good in available.Append(medium))
            {
                int next=MediumTradeNavigation.Next(good,true,available.Contains,true);
                Check(next==medium || available.Contains(next), "Never visit a mission-disabled native good");
                Check(MediumTradeNavigation.Next(next,false,available.Contains,true)==good,"Both arrows are inverses");
            }
            int cursor=medium, count=0;
            do { cursor=MediumTradeNavigation.Next(cursor,true,available.Contains,true);count++;Check(count<=21,"Cycle terminates"); } while(cursor!=medium);
            Check(count==available.Count+1,"Complete cycle includes Medium exactly once");
        }
        var session=new MediumTradeSession();
        session.Begin(1,24);
        Check(session.Selected && !session.Ready,"Entry waits for actual native panel");
        Check(!session.Observe(true,false,1,9,900,23) && session.Selected,"Armory-to-market snapshot delay");
        Check(!session.Observe(true,true,1,9,900,23),"Wrong native anchor cannot trade");
        Check(session.Observe(true,true,1,9,900,24),"Matching native panel binds identity");
        Check(session.Observe(true,true,1,9,900,24),"Same frame context remains valid");
        Check(!session.Observe(true,true,1,9,901,24) && !session.Selected,"Reused building slot cancels virtual selection");
        foreach(int change in Enumerable.Range(0,5))
        {
            session.Begin(1,23);session.Observe(true,true,1,9,900,23);
            bool valid=session.Observe(change!=0,change!=1,change==2?2:1,change==3?10:9,900,change==4?24:23);
            Check(!valid && !session.Selected,"Map/panel/player/building/native selection change closes Medium");
        }
        session.Begin(1,24);
        for(int n=0;n<120;n++)session.Observe(true,false,1,9,900,24);
        Check(!session.Selected,"Failed navigation expires");
        session.Begin(1,24);session.Clear();Check(!session.Selected && !session.Ready,"Native entry/back clears selection");
        // Use actual ledger with the UI lot sizes; unsuccessful purchases/sales must be atomic.
        var state=new MediumState();var rack=new RackSpace(9,new ArmorerIdentity(900,1),0);var racks=new[]{rack};int gold=1000;
        Check(state.Trade(1,true,MediumTradeNavigation.Quantity(false),30,ref gold,racks,out _) && gold==850 && state.Count(rack)==5,"Buy button debits 150 for 5 suits");
        Check(state.Trade(1,false,MediumTradeNavigation.Quantity(false),15,ref gold,racks,out _) && gold==925 && state.Count(rack)==0,"Sell button credits 75 for 5 suits");
        Check(!state.Trade(1,false,5,15,ref gold,racks,out _) && gold==925 && state.Count(rack)==0,"Empty sale changes nothing");
        Check(state.Trade(1,true,25,30,ref gold,racks,out _) && gold==175 && state.Count(rack)==25,"Shift purchase debits 750 for 25");
        Check(!state.Trade(1,true,25,30,ref gold,racks,out _) && gold==175 && state.Count(rack)==25,"Insufficient gold has no partial transaction");
        state.Set(rack,4);
        Check(!state.Trade(1,false,5,15,ref gold,racks,out _) && gold==175 && state.Count(rack)==4,"Four suits cannot be sold as a partial five-unit lot");
        Console.WriteLine($"Market navigation, lifecycle and five-unit transaction checks passed: {checks}.");
    }
}
