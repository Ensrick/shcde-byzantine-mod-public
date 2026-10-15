using System;
namespace ByzantineBorderRiderActions
{
 // Native slot decoding is separate from identity and texture loading so exhaustive tests
 // exercise the production selector. No writes to native state, stats or damage clocks.
 internal readonly struct Draw
 {
  internal readonly string Action; internal readonly int Phase, Facing;
  internal Draw(string action,int phase,int facing){Action=action;Phase=phase;Facing=facing;}
  internal int Slot => Phase*8+Facing;
 }
 internal static class ActionRouter
 {
  internal static int GaitSample(int nativeSlot,bool alternate,int samples=32)
  {
   if(samples!=32&&samples!=64)throw new ArgumentOutOfRangeException(nameof(samples));
   // The four-second source has five complete0.8s horse cycles. Invert that
   // permutation at the bank's actual resolution, rather than assuming32.
   int gait=(nativeSlot%128)/8*2+(alternate?1:0);
   return gait*(samples==64?26:13)%samples;
  }
  // R79 continuous full-body keys: native phases 1..32 map to source key times.
  // Native phase22 is the release; sample18 no longer contains a nocked arrow.
  private static readonly int[] KeyPhases={1,4,9,12,18,21,22,26,28,32};
  private static readonly double[] KeyTimes={0,.27,.66,.82,1.82,2.05,2.20,3.0,3.18,3.875};
  internal static int ShotSample(int phase,double fraction=0,int samples=32)
  {
   phase=Math.Max(1,Math.Min(32,phase));fraction=Math.Max(0,Math.Min(.999,fraction));
   double p=phase+fraction,t;
   // Native aim21 is held.22 is repeated four times; the projectile is created
   // at its second entry, two of its eight ticks after the phase first appears.
   // Keep the nocked source frame until then instead of losing it50ms early.
   if(phase==21||phase==22&&fraction<.25)t=2.05;
   else if(phase==22)t=2.20+.20*(fraction-.25)/.75;
   else if(phase==32)t=3.875+.125*fraction;
   else
   {
    int i=0;while(i<KeyPhases.Length-2 && p>KeyPhases[i+1])i++;
    t=KeyTimes[i]+(KeyTimes[i+1]-KeyTimes[i])*(p-KeyPhases[i])/(KeyPhases[i+1]-KeyPhases[i]);
   }
   return Math.Max(0,Math.Min(samples-1,(int)Math.Round(t*samples/4)));
  }
  internal static bool Try(int file,int horseSlot,int riderSlot,bool alternate,bool selected,double idleSeconds,int aimBand,out Draw draw,double nativeFraction=0,int shotSamples=32)
  {
   draw=default;if(file!=199 && file!=194 || horseSlot<0 || horseSlot>1455)return false;
   int facing=horseSlot&7;
   if(riderSlot>=272 && riderSlot<=527 && (horseSlot>=272 && horseSlot<=399 || horseSlot>=944 && horseSlot<=1199))
   {
    // Source aim1 is front-right (+45degrees in model Z); native facing
    // numbers run the other way. E.g. horse3(front), target2(front-right) =>1.
    bool moving=horseSlot<400;int relative=(facing-(riderSlot&7)+8)&7;
    int sample=file==194?ShotSample((riderSlot-272)/8+1,nativeFraction,shotSamples):moving?GaitSample(horseSlot-272,alternate,shotSamples):Math.Min(shotSamples-1,(int)Math.Floor(((horseSlot-944)/8+Math.Max(0,Math.Min(.999,nativeFraction)))*shotSamples/32));
    draw=new Draw((moving?"moving_aim_":"standing_aim_")+relative,sample,facing);return true;
   }
   if(horseSlot<128)
   {
    int sample=(horseSlot/8*2+(alternate?1:0))%32;
    draw=new Draw("riding",sample,facing);return true;
   }
   if(horseSlot>=128 && horseSlot<=271)
   {
    // Two native contacts per1.8s loop become two complete0.9s lance attacks.
    double phase=((horseSlot-128)/8)%9+Math.Max(0,Math.Min(.999,nativeFraction));
    // Preserve the approved full action's uniform clock, including recovery.
    // Hurt-audio counters7/16 are not collision/DPS events; forcing the tip's
    // apex onto those counters would cram >half the recovery into0.2s.
    int sample=Math.Min(39,(int)Math.Floor(phase*40/9));
    draw=new Draw(aimBand>0?"high":aimBand<0?"low":"medium",sample,facing);return true;
   }
   if(horseSlot>=560 && horseSlot<=943)
   {
    bool arrow=horseSlot>=752;int phase=(horseSlot-(arrow?752:560))/8;
    // Native fall phases advance every75ms, then hold the final corpse.
    // The driver presents the intervening approved frames without changing
    // native death/fade state or delaying that held grounded ending.
    int sample=phase==23?63:(int)Math.Floor((phase+Math.Max(0,Math.Min(.999,nativeFraction)))*63/23);
    draw=new Draw(arrow?"arrow_death":"death",sample,facing);return true;
   }
   if(horseSlot>=1200 && horseSlot<=1455)
   {
    int phase=(int)Math.Floor((idleSeconds% (32.0/3))*6);phase=Math.Max(0,Math.Min(63,phase));
    draw=new Draw(selected?"spear_attentive":"spear_relaxed",phase,facing);return true;
   }
   return false;
  }
  // Source tip apex17(high)/18(medium,low) is measured in attack-contact.json;
  // native swish/clash/hurt audio is forwarded unchanged, not retimed as damage.
 }
}
