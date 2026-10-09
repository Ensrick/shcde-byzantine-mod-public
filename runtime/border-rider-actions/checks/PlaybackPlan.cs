using ByzantineBorderRiderActions;
using System.Text.Json;
internal static class PlaybackPlan
{
 internal static void Write(string path)
 {
  var banks=new List<object>();
  void Add(string name,double milliseconds,List<object> frames)=>banks.Add(new{name,milliseconds,frames});
  object Frame(int h,int r,bool alt,bool selected,double rest,int band,double fraction)
  {
   var views=new List<object>();
   for(int facing=0;facing<8;facing++)
   {
    int hs=h+facing,rs=r+facing;
    if(!ActionRouter.Try(199,hs,rs,alt,selected,rest,band,out Draw lower,fraction)||!ActionRouter.Try(194,hs,rs,alt,selected,rest,band,out Draw upper,fraction))throw new Exception("Unknown preview slot");
    views.Add(new{facing,action=upper.Action,upper=upper.Phase,lower=lower.Phase});
   }
   return views;
  }
  foreach(bool selected in new[]{false,true})
   Add(selected?"spear_attentive":"spear_relaxed",1000.0/6,Enumerable.Range(0,64).Select(i=>Frame(1200,1200,false,selected,i/6.0+.000001,0,0)).ToList());
  Add("riding",25,Enumerable.Range(0,32).Select(i=>Frame(i/2*8,i/2*8,i%2!=0,false,0,0,0)).ToList());
  foreach(int band in new[]{-1,0,1})
   Add(band<0?"low":band>0?"high":"medium",25,Enumerable.Range(0,36).Select(i=>Frame(128+i/4*8,128+i/4*8,false,false,0,band,i%4/4.0)).ToList());
  foreach(int start in new[]{560,752})
   Add(start==560?"death":"arrow_death",25,Enumerable.Range(0,70).Select(i=>Frame(start+Math.Min(23,i/3)*8,start+Math.Min(23,i/3)*8,false,false,0,0,i%3/3.0)).Concat(Enumerable.Repeat(Frame(start+23*8,start+23*8,false,false,0,0,0),40)).ToList());
  int[] shot=Enumerable.Range(1,20).Concat(new[]{21,21,22,22,22,22}).Concat(Enumerable.Range(23,9)).Concat(new[]{32,32,32,32}).ToArray();
  foreach(bool moving in new[]{false,true})for(int aim=0;aim<8;aim++)
  {
   var frames=new List<object>();
   for(int i=0;i<shot.Length;i++)
   {
    var views=new List<object>();
    for(int f=0;f<8;f++)
    {
     int hs=moving?272+((i*2)%32)/2*8+f:944+(i/2%32)*8+f;
     int rs=272+(shot[i]-1)*8+((f-aim+8)&7);
     ActionRouter.Try(199,hs,rs,false,false,0,0,out Draw lower);ActionRouter.Try(194,hs,rs,false,false,0,0,out Draw upper);
     views.Add(new{facing=f,action=upper.Action,upper=upper.Phase,lower=lower.Phase});
    }
    frames.Add(views);
   }
   Add((moving?"moving_aim_":"standing_aim_")+aim,50,frames);
  }
  File.WriteAllText(path,JsonSerializer.Serialize(new{schema=1,boundary="Actual production ActionRouter, measured native clocks simulated; illustrative red palette, no live game/shader",banks},new JsonSerializerOptions{WriteIndented=true}));
  Console.WriteLine("WROTE production-selector playback plan "+banks.Count+" banks; no live game");
 }
}
