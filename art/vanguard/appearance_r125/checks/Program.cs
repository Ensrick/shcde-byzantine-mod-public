using ByzantineUnits;
int cases=0;
void Check(bool ok,string why){cases++;if(!ok)throw new Exception(why);}
bool Frame(int n)=>n>=0&&n<=4575;
// Original production route returns the carrier's sprint at normal delay.
int failedOld=VanguardAnimation.ArtSlot(256,256,101,0,0,-1,Frame,0);
Check(failedOld==256,"Actual previous route reproduces default sprint complaint");
for(int f=0;f<8;f++) for(int native=-1;native<=4576;native++)
for(int speed=-1;speed<=7;speed++)
{
    int got=VanguardMovement.ArtSlot(native,native,f,speed,2,Frame);
    if(native<0||native>511){Check(got==native,"Nonmovement remains exact");continue;}
    int bank=(speed>=0&&speed<2)?256:0;
    int want=bank+(native/128%2)*128+(native%128/8)*8+f;
    Check(got==want,"Facing, kit, phase, native delay and gait");
    Check(VanguardMovement.ArtSlot(native,native,f,speed,2,_=>false)==native,"Absent bank keeps carrier fallback");
    Check(VanguardMovement.ArtSlot(native,3200,f,speed,2,Frame)==3200,"Existing private action not replaced");
}
for(int native=0;native<512;native++) for(int delay=0;delay<=6;delay++)
for(int walking=0;walking<=6;walking++)
{
    int got=VanguardMovement.ArtSlot(native,native,native&7,delay,walking,Frame);
    Check((got>=256)==(delay<walking),"Live editor/crossbow baseline; lower native delay means faster");
}
foreach(int n in new[]{512,640,768,888,984,1240,3200,3328,3552,3808,4064,4320})
foreach(int state in new[]{7,8,11,104,106,107,108,124,125})
{
    int old=VanguardAnimation.ArtSlot(n,n,state,3,2,-1,Frame,65);
    int newer=VanguardAnimation.ArtSlot(n,VanguardMovement.ArtSlot(n,n,3,1,2,Frame),state,3,2,-1,Frame,65);
    Check(newer==old,"Attacks/Cheer/private idle/dig/death mapping preserved");
}
Check(VanguardMovement.ArtSlot(256,256,-1,2,2,Frame)==256,"Invalid facing unchanged");
Console.WriteLine($"PASS: {cases} Vanguard movement checks. Baseline normal sprint RED; candidate normal walk GREEN; faster delays sprint. No native physics/API/install test is implied.");
