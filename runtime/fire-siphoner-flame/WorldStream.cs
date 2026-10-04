using System;
using System.Collections.Generic;

namespace ByzantineFlamePrototype
{
    // Geometry uses one calibrated common distance unit on all three axes.
    // It must never receive raw native X/Y and native height mixed together.
    public readonly struct WorldPoint
    {
        public readonly double X,Y,Z;
        public WorldPoint(double x,double y,double z) { X=x;Y=y;Z=z; }
        public bool Finite => FlameProfile.Finite(X)&&FlameProfile.Finite(Y)&&FlameProfile.Finite(Z);
        public double Length => Math.Sqrt(X*X+Y*Y+Z*Z);
        public static WorldPoint operator +(WorldPoint a,WorldPoint b)=>new WorldPoint(a.X+b.X,a.Y+b.Y,a.Z+b.Z);
        public static WorldPoint operator -(WorldPoint a,WorldPoint b)=>new WorldPoint(a.X-b.X,a.Y-b.Y,a.Z-b.Z);
        public static WorldPoint operator *(WorldPoint a,double s)=>new WorldPoint(a.X*s,a.Y*s,a.Z*s);
    }
    public readonly struct WorldBox
    {
        public readonly WorldPoint Min,Max;
        public WorldBox(WorldPoint min,WorldPoint max)
        {
            if(!min.Finite||!max.Finite||min.X>max.X||min.Y>max.Y||min.Z>max.Z) throw new ArgumentException("Invalid blocker bounds.");
            Min=min;Max=max;
        }
    }
    public enum StreamSurfaceKind { Ground,Building }
    public sealed class StreamSolid
    {
        public readonly WorldBox Bounds;
        public readonly StreamSurfaceKind Kind;
        public readonly int StableId;
        public readonly bool CanIgnite;
        public StreamSolid(WorldBox bounds,StreamSurfaceKind kind,int stableId,bool canIgnite)
        { Bounds=bounds;Kind=kind;StableId=stableId;CanIgnite=canIgnite; }
    }
    public sealed class StreamCell
    {
        public readonly bool Known;
        public readonly IReadOnlyList<StreamSolid> Solids;
        public StreamCell(bool known,IReadOnlyList<StreamSolid> solids)
        { Known=known;Solids=solids??throw new ArgumentNullException(nameof(solids)); }
    }
    public interface IStreamMap
    {
        // Square cells in the calibrated collision basis, not guessed packed IDs.
        double CellSize { get; }
        StreamCell ReadCell(int x,int y);
    }
    public readonly struct StreamBody
    {
        // Vertical capsule: its axis runs from Bottom to Top, Radius rounds ends.
        public readonly int Slot,GlobalId,Owner;
        public readonly WorldPoint Bottom,Top;
        public readonly double Radius;
        public readonly bool AuthorizedDamageTarget;
        public StreamBody(int slot,int global,int owner,WorldPoint bottom,WorldPoint top,double radius,bool authorizedDamageTarget)
        {
            if(slot<=0||global<=0||!bottom.Finite||!top.Finite||bottom.X!=top.X||bottom.Y!=top.Y||bottom.Z>top.Z||
                !FlameProfile.Finite(radius)||radius<0) throw new ArgumentException("Invalid troop body.");
            Slot=slot;GlobalId=global;Owner=owner;Bottom=bottom;Top=top;Radius=radius;AuthorizedDamageTarget=authorizedDamageTarget;
        }
    }
    public sealed class StreamPath
    {
        public readonly WorldPoint Origin,Direction;
        public readonly double Range,RadiusStart,RadiusEnd;
        public StreamPath(WorldPoint origin,WorldPoint direction,double range,double radiusStart,double radiusEnd)
        {
            double n=direction.Length;
            if(!origin.Finite||!direction.Finite||n<1e-8||!FlameProfile.Finite(n)||!FlameProfile.Finite(range)||range<=0||
                !FlameProfile.Finite(radiusStart)||!FlameProfile.Finite(radiusEnd)||radiusStart<0||radiusEnd<radiusStart)
                throw new ArgumentException("Invalid height-aware stream.");
            Origin=origin;Direction=direction*(1/n);Range=range;RadiusStart=radiusStart;RadiusEnd=radiusEnd;
        }
        public WorldPoint At(double s)=>Origin+Direction*s;
        public double RadiusAt(double s)=>RadiusStart+(RadiusEnd-RadiusStart)*s/Range;
    }
    public sealed class StreamTrace
    {
        public double ClearDistance;
        public bool UnknownBlocked;
        public int CellsRead;
        public readonly List<StreamSolid> Contacts=new List<StreamSolid>();
    }
    public static class WorldStream
    {
        // Conservative tapered swept-box contact. Unlike a centerline-only ray,
        // it does not let the edge of a flame cone pass through a solid obstacle.
        // L-infinity envelope can stop slightly early at oblique corners.
        public static bool Contact(StreamPath p,WorldBox b,out double distance)
        {
            double lo=0,hi=p.Range,k=(p.RadiusEnd-p.RadiusStart)/p.Range;
            bool hit=Slab(p.Origin.X,p.Direction.X,b.Min.X,b.Max.X,p.RadiusStart,k,ref lo,ref hi)&&
                Slab(p.Origin.Y,p.Direction.Y,b.Min.Y,b.Max.Y,p.RadiusStart,k,ref lo,ref hi)&&
                Slab(p.Origin.Z,p.Direction.Z,b.Min.Z,b.Max.Z,p.RadiusStart,k,ref lo,ref hi);
            distance=lo;return hit&&lo<=hi;
        }
        private static bool Slab(double o,double d,double min,double max,double r,double k,ref double lo,ref double hi)
        {
            // o+d*s <= max+r+k*s; min-r-k*s <= o+d*s.
            return Less(d-k,max+r-o,ref lo,ref hi)&&Less(-d-k,o-min+r,ref lo,ref hi);
        }
        private static bool Less(double a,double b,ref double lo,ref double hi)
        {
            if(Math.Abs(a)<1e-12) return b>=0;
            if(a>0) hi=Math.Min(hi,b/a);else lo=Math.Max(lo,b/a);
            return lo<=hi;
        }
        public static StreamTrace Trace(StreamPath path,IStreamMap map)
        {
            if(path==null||map==null) throw new ArgumentNullException();
            double cell=map.CellSize;
            if(!FlameProfile.Finite(cell)||cell<=0||path.Range/cell>16||path.RadiusEnd/cell>1)
                throw new ArgumentException("Uncalibrated or over-budget trace scale.");
            WorldPoint end=path.At(path.Range);double r=path.RadiusEnd;
            int x0=Cell(Math.Min(path.Origin.X,end.X)-r,cell),x1=Cell(Math.Max(path.Origin.X,end.X)+r,cell);
            int y0=Cell(Math.Min(path.Origin.Y,end.Y)-r,cell),y1=Cell(Math.Max(path.Origin.Y,end.Y)+r,cell);
            if((long)(x1-x0+1)*(y1-y0+1)>1024) throw new ArgumentException("Trace exceeds cell budget.");
            var result=new StreamTrace { ClearDistance=path.Range };var all=new List<Tuple<double,StreamSolid>>();
            for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)
            {
                // Skip rectangular broad-phase corners the beam never enters.
                var column=new WorldBox(new WorldPoint(x*cell,y*cell,-1e6),new WorldPoint((x+1)*cell,(y+1)*cell,1e6));
                if(!Contact(path,column,out double entering)) continue;
                StreamCell sample=map.ReadCell(x,y);result.CellsRead++;
                if(sample==null||!sample.Known)
                {
                    if(entering<=result.ClearDistance) { result.ClearDistance=entering;result.UnknownBlocked=true; }
                    continue;
                }
                if(sample.Solids.Count>64) throw new ArgumentException("Cell exceeds solid budget.");
                foreach(StreamSolid solid in sample.Solids)
                {
                    if(solid==null) throw new ArgumentException("Null solid.");
                    if(!Contact(path,solid.Bounds,out double touching)) continue;
                    all.Add(Tuple.Create(touching,solid));
                    if(touching<result.ClearDistance) { result.ClearDistance=touching;result.UnknownBlocked=false; }
                }
            }
            foreach(var contact in all)
                if(Math.Abs(contact.Item1-result.ClearDistance)<1e-7&&!result.Contacts.Contains(contact.Item2)) result.Contacts.Add(contact.Item2);
            return result;
        }
        private static int Cell(double value,double size)
        {
            double cell=Math.Floor(value/size);
            if(!FlameProfile.Finite(cell)||cell < -1000000||cell>1000000) throw new ArgumentException("Invalid map coordinate.");
            return (int)cell;
        }
        // Distance-to-a-capsule-axis minus a linearly expanding radius is convex
        // along s. Find its minimum; a feet-only 2D test cannot do this correctly.
        public static bool Intersects(StreamPath path,StreamBody body,double activeStart,double activeEnd)
        {
            double lo=Math.Max(0,activeStart),hi=Math.Min(path.Range,activeEnd);
            if(!FlameProfile.Finite(lo)||!FlameProfile.Finite(hi)||lo>hi) return false;
            double endpoint=Math.Min(Clearance(path,body,lo),Clearance(path,body,hi));
            for(int i=0;i<56;i++)
            {
                double a=lo+(hi-lo)/3,b=hi-(hi-lo)/3;
                if(Clearance(path,body,a)<Clearance(path,body,b)) hi=b;else lo=a;
            }
            return Math.Min(endpoint,Clearance(path,body,(lo+hi)*.5))<=1e-8;
        }
        private static double Clearance(StreamPath path,StreamBody body,double s)
        {
            WorldPoint p=path.At(s);double dx=p.X-body.Bottom.X,dy=p.Y-body.Bottom.Y;
            double dz=p.Z-Math.Max(body.Bottom.Z,Math.Min(body.Top.Z,p.Z));
            return Math.Sqrt(dx*dx+dy*dy+dz*dz)-body.Radius-path.RadiusAt(s);
        }
    }
}
