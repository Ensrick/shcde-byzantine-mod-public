using ByzantineBorderRiderActions;
internal static class R164Checks
{
 internal static void Run(string assets)
 {
  int count=0;var failures=new List<string>();
  void Check(bool p,string s){count++;if(!p)failures.Add(s);}
  using(var bank=new ArtBank(assets))
  {
   foreach(string name in new[]{"standing_aim_0","moving_aim_0"})
   {
    var loaded=bank.Get(name);int phase=0,other=1;
    var anchors=loaded.Track.Anchors[3];
    for(int i=1;i<anchors.Length;i++)if(Math.Abs(anchors[i].x-anchors[0].x)+Math.Abs(anchors[i].y-anchors[0].y)>Math.Abs(anchors[other].x-anchors[0].x)+Math.Abs(anchors[other].y-anchors[0].y))other=i;
    var ordinary=bank.Sprite(loaded,1,phase*8+3,phase);var corrected=bank.Sprite(loaded,1,phase*8+3,other);
    float dx=anchors[other].x-anchors[phase].x,dy=anchors[other].y-anchors[phase].y;
    Check(Math.Abs(corrected.pivot.x-(ordinary.pivot.x-dx/ordinary.rect.width))<.000001&&Math.Abs(corrected.pivot.y-(ordinary.pivot.y-dy/ordinary.rect.height))<.000001,name+": rider must remain attached at independent horse-idle/gait phases");
   }
  }
  int intermediate=0;
  for(int phase=1;phase<32;phase++)
  {
   ActionRouter.Try(194,944+3,272+(phase-1)*8+3,false,false,0,0,out Draw a,0);
   ActionRouter.Try(194,944+3,272+(phase-1)*8+3,false,false,0,0,out Draw b,.5);
   if(b.Phase!=a.Phase)intermediate++;
  }
  Check(intermediate>0,"upper shooting clock must advance independently between native rider keys");
  ActionRouter.Try(194,944+3,272+20*8+3,false,false,0,0,out Draw held,0);
  ActionRouter.Try(194,944+3,272+21*8+3,false,false,0,0,out Draw beforeRelease,0);
  Check(beforeRelease.Phase==held.Phase,"keep the nocked arrow until actual native phase22 second-entry release");
  foreach(string s in failures)Console.WriteLine("FAIL R164 "+s);
  Console.WriteLine($"R164 {count-failures.Count}/{count} focused production selector/pivot checks. Actual atlas tables/anchors; Unity texture loading is a stub.");
  if(failures.Count>0)throw new Exception("R164 production regression reproduced: "+failures.Count);
 }
}
