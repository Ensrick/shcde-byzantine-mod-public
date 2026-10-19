#nullable disable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using ByzantineSdk;
using SHCDESE.API;
using SHCDESE.Interop;
using StrongholdStaticPreview;

internal static unsafe class PitchContractChecks
{
    internal static (string Name, Action Body)[] Cases() => new (string,Action)[] {
        ("Pitch.OfferRequiresRawStockpileIdentity", OfferIdentity),
        ("Pitch.OtherSevenOffersAndGoldUnchanged", OtherOffers),
        ("Pitch.ActualSdkBillPreservesRawIdentity", BillIdentity),
        ("Pitch.RawOnlyReachesNativeQuery", RawOnly),
        ("Pitch.RefinedOnlyRejectedBeforeNative", RefinedOnly),
        ("Pitch.EmptyStockRejectedBeforeNative", Empty),
        ("Pitch.LowGoldRejectedBeforeGoodsOrNative", LowGold),
        ("Pitch.ActualReceiptAcceptsRawOnly", ReceiptRaw),
        ("Pitch.ActualReceiptRejectsRefinedOnly", ReceiptRefined),
        ("Pitch.ActualReceiptRejectsWrongCountExtraMediumHorse", ReceiptInvalid),
        ("Pitch.ActualScratchForwardsRawAndRestoresSuccess", ScratchSuccess),
        ("Pitch.ActualScratchRestoresOriginalException", ScratchThrow)
    };
    private static void Check(bool value,string message) { if(!value) throw new InvalidOperationException(message); }
    private static GarrisonRecruitment.Entry Fire => GarrisonRecruitment.Find("byzantine:fire_siphoner");
    private static int[] Goods(UnitGoodCosts g) => new[]{(int)g.cost1,(int)g.cost2,(int)g.cost3,(int)g.cost4};
    private static void OfferIdentity()
    {
        var e=Fire; Check(e!=null && e.Gold==350 && (int)e.Carrier==76 && (int)e.PaymentCarrier==22,"Fire fee/carriers changed.");
        Check(Goods(e.Goods).SequenceEqual(new[]{7,0,0,0}),"Fire must require exactly one raw stockpile pitch, not refined pitch.");
        Check(Goods(e.Offer.Goods).SequenceEqual(new[]{7,0,0,0}) && e.Offer.Gold==350,"Actual SDK offer lost the producer requirement.");
    }
    private static void OtherOffers()
    {
        var expected=new (string Key,int Carrier,int Gold,int[] Goods)[]{
            ("byzantine:hoplite",25,50,new[]{19,23,0,0}), ("byzantine:sentinel",22,20,new[]{17,23,0,0}),
            ("byzantine:vanguard",82,80,new[]{22,0,0,0}), ("byzantine:border_rider",74,140,new[]{19,17,0,0}),
            ("byzantine:cataphract",28,45,new[]{21,0,0,-1}), ("byzantine:varangian",27,250,new[]{0,0,0,0}),
            ("byzantine:icon_bearer",79,180,new[]{22,0,0,0}) };
        Check(GarrisonRecruitment.Entries.Length==8 && GarrisonRecruitment.Entries.Select(x=>x.Key).Distinct().Count()==8,"Offer membership changed.");
        foreach(var x in expected) { var e=GarrisonRecruitment.Find(x.Key); Check(e!=null && (int)e.Carrier==x.Carrier && e.Gold==x.Gold && Goods(e.Goods).SequenceEqual(x.Goods),"Unrelated offer changed: "+x.Key); }
        Check(Fire.Gold==350,"Fire gold fee changed.");
    }
    private static void BillIdentity()
    {
        var offer=new RecruitmentOffer("byzantine:fire_siphoner",eChimps.CHIMP_TYPE_ARAB_GRENADIER,350,
            new UnitGoodCosts(eGoods32.STORED_PITCH_RAW,eGoods32.STORED_NULL,eGoods32.STORED_NULL,eGoods32.STORED_NULL));
        var method=typeof(GameRecruitmentAPI).GetMethod("Bill",BindingFlags.NonPublic|BindingFlags.Static);
        Check(method!=null,"Actual SDK Bill method unavailable.");
        var bill=(Dictionary<eGoods,int>)method.Invoke(null,new object[]{offer});
        Check(bill.Count==1 && bill.TryGetValue(eGoods.STORED_PITCH_RAW,out int n) && n==1 && !bill.ContainsKey(eGoods.STORED_PITCH_REFINED),"Actual SDK Bill coerced raw identity.");
    }
    private sealed class QueryWorld : IDisposable
    {
        private readonly FieldInfo purchase=typeof(GameRecruitmentAPI).GetField("purchase",BindingFlags.NonPublic|BindingFlags.Static);
        private readonly object prior;
        internal readonly GameRecruitmentAPI.RecruitmentSession Session;
        internal QueryWorld(int raw,int refined,int gold)
        {
            Check(purchase!=null,"Actual SDK purchase boundary unavailable."); prior=purchase.GetValue(null);
            PitchBoundaryState.Enabled=true; PitchBoundaryState.Gold=gold; PitchBoundaryState.Stock.Clear(); PitchBoundaryState.ReadKeys.Clear();
            PitchBoundaryState.Stock[eGoods.STORED_PITCH_RAW]=raw; PitchBoundaryState.Stock[eGoods.STORED_PITCH_REFINED]=refined;
            PitchBoundaryState.NativeCalls=0; PitchBoundaryState.SeenGold=-1; PitchBoundaryState.SeenGoods=default;
            GameBuildingManagerAPI.Instance.PutRecruitmentOrigin();
            var callback=typeof(PitchBoundaryState).GetMethod("Purchase",BindingFlags.NonPublic|BindingFlags.Static);
            try
            {
                purchase.SetValue(null,Delegate.CreateDelegate(purchase.FieldType,callback));
                Session=GameRecruitmentAPI.CreateSession(id=>id==1,()=>true,_=>true,_=>throw new NotSupportedException("No reservation expected."));
            }
            catch { purchase.SetValue(null,prior); PitchBoundaryState.Enabled=false; throw; }
        }
        public void Dispose() { Session?.Dispose(); purchase.SetValue(null,prior); PitchBoundaryState.Enabled=false; }
    }
    private static void RawOnly()
    {
        using(var w=new QueryWorld(1,0,350))
        {
            Check(w.Session.CanRecruit(1,Fire.Offer),"Raw stockpile pitch must reach the native query boundary.");
            Check(PitchBoundaryState.NativeCalls==1 && PitchBoundaryState.SeenGold==350 && Goods(PitchBoundaryState.SeenGoods).SequenceEqual(new[]{7,0,0,0}),"Actual native scratch query did not receive raw7/unchanged350.");
            Check(PitchBoundaryState.ReadKeys.SequenceEqual(new[]{eGoods.STORED_PITCH_RAW}),"Query checked the wrong good identity.");
        }
    }
    private static void RefinedOnly()
    {
        using(var w=new QueryWorld(0,1,350))
        { Check(!w.Session.CanRecruit(1,Fire.Offer),"Refined-only stock must not satisfy raw pitch."); Check(PitchBoundaryState.NativeCalls==0,"Refined-only stock reached native purchase."); }
    }
    private static void Empty()
    {
        using(var w=new QueryWorld(0,0,350))
        { Check(!w.Session.CanRecruit(1,Fire.Offer) && PitchBoundaryState.NativeCalls==0,"Empty stock reached native purchase."); }
    }
    private static void LowGold()
    {
        using(var w=new QueryWorld(1,1,349))
        { Check(!w.Session.CanRecruit(1,Fire.Offer) && PitchBoundaryState.NativeCalls==0 && PitchBoundaryState.ReadKeys.Count==0,"Low gold bypassed unchanged350 gate."); }
    }
    private static bool Match(Dictionary<eGoods,int> p,int medium=0,bool horse=false) => ByzantineUnits.GarrisonEquipmentContract.Matches("byzantine:fire_siphoner",p,medium,horse);
    private static void ReceiptRaw() => Check(Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,1}}),"Actual receipt contract rejects raw pitch.");
    private static void ReceiptRefined() => Check(!Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_REFINED,1}}),"Actual receipt contract accepts refined-only payment.");
    private static void ReceiptInvalid()
    {
        Check(!Match(null) && !Match(new Dictionary<eGoods,int>()) && !Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,0}}) &&
            !Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,2}}) &&
            !Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,1},{eGoods.STORED_PITCH_REFINED,1}}) &&
            !Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,1}},1) && !Match(new Dictionary<eGoods,int>{{eGoods.STORED_PITCH_RAW,1}},0,true),"Actual receipt accepted wrong cardinality/Medium/horse.");
    }
    private static void Scratch(bool throws)
    {
        var gold=new int[30]; var goods=new UnitGoodCosts[7]; gold[22]=1234;
        goods[0]=new UnitGoodCosts(eGoods32.STORED_SWORDS,eGoods32.STORED_BOWS,eGoods32.STORED_NULL,eGoods32.STORED_NULL);
        var before=Goods(goods[0]); var raw=new UnitGoodCosts(eGoods32.STORED_PITCH_RAW,eGoods32.STORED_NULL,eGoods32.STORED_NULL,eGoods32.STORED_NULL);
        var sentinel=new InvalidOperationException("controlled scratch callback"); int calls=0; bool caught=false;
        fixed(int* gp=gold) fixed(UnitGoodCosts* cp=goods)
        {
            try
            {
                int value=NativeRecruitmentCosts.Run(gp,cp,eChimps.CHIMP_TYPE_ARCHER,350,raw,()=>{
                    calls++; Check(gold[22]==350 && Goods(goods[0]).SequenceEqual(new[]{7,0,0,0}),"Actual scratch writer altered raw request.");
                    if(throws) throw sentinel; return 41;
                });
                Check(!throws && value==41,"Scratch return changed.");
            }
            catch(InvalidOperationException error) { if(!ReferenceEquals(error,sentinel)) throw; caught=true; }
        }
        Check(calls==1 && caught==throws && gold[22]==1234 && Goods(goods[0]).SequenceEqual(before),"Actual scratch failed exact restoration/original exception.");
    }
    private static void ScratchSuccess() => Scratch(false);
    private static void ScratchThrow() => Scratch(true);
}
