using ByzantineBorderRiderActions;
using System.Text.Json;
internal static class R164Playback
{
 internal static void Write(string path)
 {
  int[] entries=Enumerable.Range(1,20).Concat(new[]{21,21,22,22,22,22}).Concat(Enumerable.Range(23,9)).Concat(new[]{32,32,32,32}).ToArray();
  var banks=new List<object>();
  foreach(bool moving in new[]{true,false})foreach(int offset in new[]{0,7,17})
  {
   var frames=new List<object>();int previous=-1,changed=0;
   for(int tick=0;tick<entries.Length*2;tick++)
   {
    int rider=entries[tick/2];if(rider!=previous){previous=rider;changed=tick;}
    int length=rider==21?4:rider==22||rider==32?8:2;double fraction=(tick-changed)/(double)length;
    var views=new List<object>();
    foreach(int facing in Enumerable.Range(0,8))
    {
     int gait=(tick+offset)%32,horse=moving?272+gait/2*8+facing:944+((tick+offset)/4%32)*8+facing;
     int relative=moving?0:3,target=(facing-relative+8)&7,top=272+(rider-1)*8+target;
     if(!ActionRouter.Try(199,horse,top,gait%2!=0,false,0,0,out Draw lower,moving?0:(tick+offset)%4/4.0,64)||!ActionRouter.Try(194,horse,top,gait%2!=0,false,0,0,out Draw upper,fraction,64))throw new Exception("Unmapped production pilot request");
     views.Add(new{facing,action=upper.Action,upper=upper.Phase,lower=lower.Phase,nativeHorse=horse,nativeRider=top,alternate=moving&&gait%2!=0});
    }
    frames.Add(new{tick,riderPhase=rider,riderFraction=fraction,views});
   }
   banks.Add(new{action=moving?"moving_aim_0":"standing_aim_3",horseOffsetTicks=offset,tick_ms=25,frames});
  }
  File.WriteAllText(path,JsonSerializer.Serialize(new{schema="r164-production-counter-playback/1",boundary="Actual ActionRouter at64 source samples; measured native40Hz counter tables simulated, not live engine or shader",banks},new JsonSerializerOptions{WriteIndented=true}));
  Console.WriteLine("WROTE6 independent shot/gait pilot plans,78 simulation ticks each; production router, no game launch.");
 }
}
