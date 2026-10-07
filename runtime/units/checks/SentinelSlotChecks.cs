using System;
using System.Linq;
using ByzantineUnits;

internal static class SentinelSlotChecks
{
    internal static void Check(Action<bool,string> report)
    {
        Func<int,bool> complete = s => s >= 0 && s <= SentinelSlots.MaxSlot && s % SentinelSlots.BankStride <= SentinelSlots.LastLocal;
        bool routes = true;
        foreach (int id in Enumerable.Range(1,1000))
        {
            int bank=SentinelSlots.Pattern(id)*SentinelSlots.BankStride;
            for(int phase=0;phase<16;phase++)
            {
                routes &= SentinelSlots.ArtSlot(688+phase,688+phase,8,0,id,false,complete)==bank+688+phase;
                routes &= SentinelSlots.ArtSlot(688+phase,688+phase,11,0,id,false,complete)==bank+1752+phase;
            }
            for(int phase=0;phase<64;phase++)
            {
                routes &= SentinelSlots.ArtSlot(256+phase,256+phase,4,1,id,false,complete)==bank+1768+phase;
                routes &= SentinelSlots.ArtSlot(256+phase,256+phase,4,-1,id,false,complete)==bank+1832+phase;
                routes &= SentinelSlots.ArtSlot(256+phase,256+phase,4,0,id,false,complete)==bank+256+phase;
            }
            routes &= SentinelSlots.ArtSlot(690,642,7,0,id,false,complete)==bank+642;
            routes &= SentinelSlots.ArtSlot(690,642,7,0,id,true,complete)==642;
        }
        report(routes,"Sentinel: 144,000 state/height routes preserve all seven banks, cheer collision and ghost identity");
        bool fallback=true;
        Func<int,bool> old=s=>s>=0&&s<=1751;
        for(int s=0;s<=1751;s++)
            fallback &= SentinelSlots.ArtSlot(s,s,11,1,99,false,old)==s;
        report(fallback,"Sentinel: every old carrier slot stays usable without private banks");
        report(Enumerable.Range(1,1000).Select(SentinelSlots.Pattern).Distinct().Count()==7 &&
            SentinelSlots.Pattern(int.MinValue)>=0 && SentinelSlots.Pattern(int.MaxValue)<7,
            "Sentinel: saved global IDs select every pattern consistently, including signed boundaries");
    }
}
