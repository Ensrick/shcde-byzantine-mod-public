using System;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;
using ByzantineFlamePrototype;

internal static class WorldChecks
{
    private static int assertions;
    private static void Check(bool value,string name) { assertions++;if(!value)throw new Exception(name); }
    private sealed class FixtureMap : IStreamMap
    {
        public double CellSize=>1;
        public readonly List<StreamSolid> Extras=new List<StreamSolid>();
        public int UnknownX=int.MinValue;
        public StreamCell ReadCell(int x,int y)
        {
            if(x==UnknownX)return new StreamCell(false,Array.Empty<StreamSolid>());
            var solids=new List<StreamSolid> { Solid(x,y,-20,x+1,y+1,0,StreamSurfaceKind.Ground,10000+(x+10)+(y+10)*100,true) };
            foreach(var s in Extras)
                if(s.Bounds.Max.X>=x&&s.Bounds.Min.X<=x+1&&s.Bounds.Max.Y>=y&&s.Bounds.Min.Y<=y+1)solids.Add(s);
            return new StreamCell(true,solids);
        }
    }
    private static StreamSolid Solid(double x,double y,double z,double xx,double yy,double zz,StreamSurfaceKind kind,int id,bool ignite)=>
        new StreamSolid(new WorldBox(new WorldPoint(x,y,z),new WorldPoint(xx,yy,zz)),kind,id,ignite);
    private static StreamBody Body(int id,double x,double bottom,double top,int owner=2)=>
        new StreamBody(id,id,owner,new WorldPoint(x,.5,bottom),new WorldPoint(x,.5,top),.15,true);
    private static StreamPath Path(double z,double pitch=0)=>new StreamPath(new WorldPoint(.5,.5,z),new WorldPoint(1,0,pitch),4,.05,.24);
    private static object Point(WorldPoint p)=>new double[]{p.X,p.Y,p.Z};
    private static object Record(string name,StreamPath p,FixtureMap map,StreamBody[] bodies)
    {
        var trace=WorldStream.Trace(p,map);var bs=new List<object>();var ss=new List<object>();var contacts=new List<object>();
        foreach(var b in bodies)bs.Add(new { id=b.GlobalId,bottom=Point(b.Bottom),top=Point(b.Top),radius=b.Radius,hit=WorldStream.Intersects(p,b,0,trace.ClearDistance) });
        foreach(var s in map.Extras)ss.Add(new { min=Point(s.Bounds.Min),max=Point(s.Bounds.Max),s.CanIgnite });
        foreach(var s in trace.Contacts)contacts.Add(new { kind=s.Kind.ToString(),id=s.StableId,s.CanIgnite });
        return new { name,origin=Point(p.Origin),direction=Point(p.Direction),range=p.Range,clear=trace.ClearDistance,
            radiusStart=p.RadiusStart,radiusEnd=p.RadiusEnd,trace.UnknownBlocked,trace.CellsRead,bodies=bs,solids=ss,contacts };
    }
    public static void Run(string output)
    {
        var records=new List<object>();var flat=new FixtureMap();var p=Path(1.2);var near=Body(2,1.4,.2,1.6);
        var far=Body(3,3.7,.2,1.6);var high=Body(4,3.7,3,4.4);
        var trace=WorldStream.Trace(p,flat);Check(trace.ClearDistance==4,"Flat range");
        Check(WorldStream.Intersects(p,near,0,4)&&WorldStream.Intersects(p,far,0,4),"Multiple bodies in stream");
        Check(!WorldStream.Intersects(p,high,0,4),"Different elevation falsely hit");
        Check(trace.Contacts.Count==0,"Airborne stream ignites ground");records.Add(Record("Level: hits two troops, not elevated troop",p,flat,new[]{near,far,high}));

        var wall=new FixtureMap();wall.Extras.Add(Solid(2,0,0,3,1,3,StreamSurfaceKind.Building,11,false));
        trace=WorldStream.Trace(p,wall);Check(trace.ClearDistance<1.5,"Wall did not stop cone edge");
        Check(WorldStream.Intersects(p,near,0,trace.ClearDistance)&&!WorldStream.Intersects(p,far,0,trace.ClearDistance),"Blocked victim hit");
        records.Add(Record("Wall: nearer troop hit, far troop blocked",p,wall,new[]{near,far}));

        var up=Path(1.2,1.6);var roof=Body(5,2.2,3,4.2);var under=Body(6,2.2,.2,1.6);
        trace=WorldStream.Trace(up,wall);Check(trace.ClearDistance==4,"Exposed roof approach blocked");
        Check(WorldStream.Intersects(up,roof,0,4)&&!WorldStream.Intersects(up,under,0,4),"Elevated victim column splash");
        Check(trace.Contacts.Count==0,"Roof victim ignites supporting building");
        records.Add(Record("Upward: exposed wall troop, not troop below",up,wall,new[]{roof,under}));

        var down=new StreamPath(new WorldPoint(.5,.5,3.8),new WorldPoint(1,0,-1),6,.05,.24);
        var ledge=new FixtureMap();ledge.Extras.Add(Solid(0,0,0,1,1,3.1,StreamSurfaceKind.Building,12,false));
        var below=Body(7,3.4,.2,1.4);trace=WorldStream.Trace(down,ledge);
        Check(WorldStream.Intersects(down,below,0,trace.ClearDistance),"Downward firing from ledge fails");
        Check(trace.Contacts.Count>0&&trace.Contacts[0].Kind==StreamSurfaceKind.Ground,"Downward actual ground contact missing");
        records.Add(Record("Downward: troop below, actual ground contact",down,ledge,new[]{below}));

        var building=new FixtureMap();building.Extras.Add(Solid(2,0,0,3,1,2.5,StreamSurfaceKind.Building,13,true));
        trace=WorldStream.Trace(p,building);Check(trace.Contacts.Count==1&&trace.Contacts[0].Kind==StreamSurfaceKind.Building,"Building contact conflated with ground");
        records.Add(Record("Building: face contact, ground stays separate",p,building,new[]{far}));

        var unknown=new FixtureMap { UnknownX=2 };trace=WorldStream.Trace(p,unknown);
        Check(trace.UnknownBlocked&&trace.ClearDistance<1.5&&!WorldStream.Intersects(p,far,0,trace.ClearDistance),"Unknown cells fail open");
        records.Add(Record("Unknown map cell: stops rather than firing through",p,unknown,new[]{near,far}));

        var thin=new FixtureMap();thin.Extras.Add(Solid(1.93,0,0,1.97,1,3,StreamSurfaceKind.Building,14,false));
        Check(WorldStream.Trace(p,thin).ClearDistance<1.43,"Thin wall skipped between samples");
        var parapet=new FixtureMap();parapet.Extras.Add(Solid(.95,0,0,1.15,1,3.7,StreamSurfaceKind.Building,15,false));
        Check(!WorldStream.Intersects(down,below,0,WorldStream.Trace(down,parapet).ClearDistance),"Parapet not blocking downward shot");
        var offAxis=new StreamBody(9,9,2,new WorldPoint(1.5,1.1,.2),new WorldPoint(1.5,1.1,1.6),.15,true);
        Check(!WorldStream.Intersects(p,offAxis,0,4),"Off-axis victim hit");

        var controller=new StreamBurst(new StreamBurstProfile());
        Check(!controller.Begin("vanilla:fire_thrower",1,1,1,0,p),"Ordinary Fire Thrower accepted");
        Check(controller.Begin(StreamBurst.Identity,1,1,1,0,p),"Exact source refused");
        Check(!controller.Begin(StreamBurst.Identity,1,1,1,0,p),"Duplicate start accepted");
        var friendly=Body(8,1.4,.2,1.6,1);
        var allied=new StreamBody(18,18,3,near.Bottom,near.Top,.15,false);
        var victims=new[]{near,near,far,friendly,allied};
        var pulse=controller.Step(StreamBurst.Identity,1,1,0,true,true,true,flat,victims);
        Check(pulse.Hits.Count==0,"Instant full-range damage before front arrives");
        Check(controller.Step(StreamBurst.Identity,1,1,0,true,true,true,flat,victims)==null,"Same-tick render reapplies pulse");
        pulse=controller.Step(StreamBurst.Identity,1,1,12,true,true,true,flat,victims);
        Check(pulse.Hits.Count==1&&pulse.Hits[0].VictimGlobalId==near.GlobalId,"Duplicates or friendlies hit; propagation wrong");
        Check(controller.Step(StreamBurst.Identity,1,1,12,true,true,true,flat,victims)==null,"Paused tick damage repeats");
        pulse=controller.Step(StreamBurst.Identity,1,1,16,true,true,true,flat,new[]{far});
        Check(pulse!=null,"Original target death cancels committed direction");
        Check(controller.Step(StreamBurst.Identity,10,1,17,true,true,true,flat,victims)==null,"Recycled source slot keeps burst");
        Check(!controller.Begin(StreamBurst.Identity,1,1,1,18,p),"Canceled attack replay allowed");
        Check(controller.Begin(StreamBurst.Identity,1,1,2,18,p),"Fresh attack refused");
        Check(controller.Step(StreamBurst.Identity,1,2,19,true,true,true,flat,victims)==null,"Ownership loss did not cancel");
        Check(controller.Begin(StreamBurst.Identity,1,1,3,20,p),"New source attack refused");
        Check(controller.Step(StreamBurst.Identity,1,1,21,false,true,true,flat,victims)==null,"Death did not cancel");
        Check(controller.Begin(StreamBurst.Identity,1,1,4,22,p),"New attack refused");
        Check(controller.Step(StreamBurst.Identity,1,1,23,true,false,true,flat,victims)==null,"Order cancellation ignored");
        Check(controller.Begin(StreamBurst.Identity,1,1,5,24,p),"New attack refused");
        Check(controller.Step(StreamBurst.Identity,1,1,25,true,true,false,flat,victims)==null,"Movement keeps a stationary burst");

        var contactController=new StreamBurst(new StreamBurstProfile());Check(contactController.Begin(StreamBurst.Identity,1,1,7,0,p),"Contact burst start");
        int buildingCandidates=0;for(int t=0;t<66;t++)
        {
            pulse=contactController.Step(StreamBurst.Identity,1,1,t,true,true,true,building,Array.Empty<StreamBody>());
            if(pulse!=null)buildingCandidates+=pulse.IgnitionCandidates.Count;
        }
        Check(buildingCandidates==1,"Ignition rolled every tick instead of once per contact");
        Check(contactController.Step(StreamBurst.Identity,1,1,100,true,true,true,building,victims)==null,"Expired attack remains active");
        contactController.ResetForMap();Check(contactController.Begin(StreamBurst.Identity,1,1,1,0,p),"Map reset did not clear old token");

        Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(output)));
        var report=new { status="offline_world_geometry_and_intent_checks_pass",assertions,scenes=records,
            liveGame=false,damageApplied=false,ignitionApplied=false,
            limitations=new[]{"Synthetic normalized geometry, not calibrated native wall heights or hitboxes.",
                "Conservative swept-box blocker envelope may stop early at corners.","No native damage adapter, runtime subscriptions or install."} };
        File.WriteAllText(output,new JavaScriptSerializer().Serialize(report));
        Console.WriteLine("PASS: "+assertions+" world-stream geometry/lifecycle assertions; 6 review fixtures.");
    }
}
