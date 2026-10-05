using System;
using System.IO;
using HospitallerTest;

static class AppearanceTests
{
    internal static void Run(Action<bool,string> check)
    {
        for(int flags=0;flags<8;flags++)
            check(AppearancePolicy.ShowOptions((flags&1)!=0,(flags&2)!=0,(flags&4)!=0)==(flags==3),"appearance menu only on offline Player Options");
        check(AppearancePolicy.Resolve(Outfit.Templar,false)==Outfit.Hospitaller,"missing Templar bank retains original");
        check(AppearancePolicy.Resolve(Outfit.Templar,true)==Outfit.Templar,"complete Templar bank selectable");
        check(AppearancePolicy.Resolve(Outfit.Hospitaller,true)==Outfit.Hospitaller,"Hospitaller retained independently");
        check(AppearancePolicy.Resolve((Outfit)123,true)==Outfit.Hospitaller,"invalid external preference fails closed");
        check(AppearancePolicy.NativeBlack(.435f,.435f,.435f),"native remapped black recognized");
        check(AppearancePolicy.NativeBlack(.435294f,.435294f,.435294f),"byte-encoded native black recognized");
        check(!AppearancePolicy.NativeBlack(.8f,.109f,.219f),"native red is not black");
        check(!AppearancePolicy.NativeBlack(.435f,.435f,.44f),"nearby tint does not choose black dye");

        Manifest Fixture() => new Manifest { schema=1,pages=new Page[0], clips=new[] {
            new Clip { key="ready",count=1,seconds=2,loop=true,cells=new[] { new Cell { page=0,x=0,y=0,w=40,h=60,pivotX=20,pivotY=10 } } } } };
        Manifest baseline=Fixture(), next=Fixture();
        next.clips[0].cells[0].page=3; next.clips[0].cells[0].x=52;
        AppearancePolicy.RequireCompatible(baseline,next); check(true,"outfits may repack identical cells");
        void Reject(Action<Manifest> change,string message)
        {
            Manifest candidate=Fixture(); change(candidate);
            bool refused=false;
            try { AppearancePolicy.RequireCompatible(baseline,candidate); }
            catch(InvalidDataException) { refused=true; }
            check(refused,message);
        }
        Reject(m=>m.clips=new Clip[0],"partial action bank rejected");
        Reject(m=>m.clips[0].key="wrong","unknown action rejected");
        Reject(m=>m.clips[0].count=2,"frame count changes rejected");
        Reject(m=>m.clips[0].seconds=3,"timing changes rejected");
        Reject(m=>m.clips[0].loop=false,"loop changes rejected");
        Reject(m=>m.clips[0].cells=new Cell[0],"missing facings rejected");
        Reject(m=>m.clips[0].cells[0].w=45,"width changes rejected");
        Reject(m=>m.clips[0].cells[0].h=65,"height changes rejected");
        Reject(m=>m.clips[0].cells[0].pivotX=21,"horizontal anchor changes rejected");
        Reject(m=>m.clips[0].cells[0].pivotY=11,"vertical anchor changes rejected");
    }
}
