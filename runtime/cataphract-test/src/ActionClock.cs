using System;
namespace ByzantineCataphractTest
{
 internal readonly struct Draw
 {
  internal readonly string Action;internal readonly int Phase,Facing;
  internal Draw(string action,int phase,int facing){Action=action;Phase=phase;Facing=facing;}
 }
 internal sealed class ActionClock
 {
  private int kind=-1,lastSample=-1,window,lastTick=-1,entered,cheerEnd;
  internal Draw? Select(int slot,bool alternate,int tick,int weapon,int global,bool selected,bool cheer)
  {
   if(slot<0||slot>1823||tick<0||weapon<0||weapon>1||global<=0)return null;
   int f=slot&7,b=slot>=720&&slot<=1439?slot-720:slot;
   int next=slot>=1632?6:slot>=1440?5:b<128?1:b<256?2:b>=576&&b<720?4:b>=480&&b<576?3:b>=384&&b<480?0:-1;
   if(next<0)return null;int now=tick;
   if(tick<lastTick){kind=-1;lastSample=-1;window=0;cheerEnd=0;}
   lastTick=tick;
   if(cheer&&(next==0||next==3)){if(kind!=3)cheerEnd=now+180;next=3;}
   else if(kind==3&&next==0&&now<cheerEnd)next=3;
   if(next!=kind){entered=now;window=0;lastSample=-1;kind=next;if(next==5||next==6){int p=(slot-(next==5?1440:1632))/8;if(p>=23)entered-=192;}}
   int elapsed=Math.Max(0,now-entered);
   if(next==1||next==2)
   {
    int sample=((b-(next==2?128:0))/8)*2+(alternate?1:0);
    if(lastSample>=24&&sample<8)window=(window+1)&3;lastSample=sample;
    return new Draw(weapon==1?(next==1?"lance_walk":"lance_canter"):(next==1?"mace_walk":"mace_canter"),window*32+sample,f);
   }
   if(next==5||next==6)return new Draw(weapon==1?(next==6?"lance_arrow_death":"lance_death"):(next==6?"mace_arrow_death":"mace_death"),Math.Min(96,elapsed/2),f);
   if(next==3)return new Draw(weapon==1?"lance_cheer":"mace_cheer",Math.Min(89,elapsed/2),f);
   if(next==4)
   {
    int duration=weapon==1?100:72;int cycle=elapsed/duration,phase=(elapsed%duration)/2;
    return new Draw(weapon==1?((cycle&1)==0?"medium_lance":"downward_lance"):"mace_melee",Math.Min(weapon==1?49:35,phase),f);
   }
   int restCycle=elapsed/144;bool rare=!selected&&restCycle%5==4;
   return new Draw(weapon==1?(rare?"lance_rare_rest":"lance_rest"):(rare?"mace_rare_rest":"mace_rest"),Math.Min(71,(elapsed%144)/2),f);
  }
 }
}
