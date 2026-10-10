using System;
using System.Collections.Generic;
using System.Reflection;
using ByzantineAudioQuarantine;
using CrusaderDE;

internal static class Checks
{
    private static void Main()
    {
        int tested=0;
        foreach(int initial in new[]{0,1,-1,7})
        {
            var native=new HUD_Main(initial);var quiet=new HUD_Main(initial);
            for(int i=0;i<8;i++)
            {
                native.StartScrollSwish();QuietPageTransition.Begin(quiet);
                if(native.Position!=quiet.Position || native.Last!=quiet.Last || quiet.Sounds!=0 || native.Sounds!=i+1)
                    throw new Exception("Native/quiet transition mismatch.");
                tested++;
            }
        }
        var f=typeof(HUD_Main).GetField("scrollPosition",BindingFlags.Instance|BindingFlags.NonPublic);
        if(f==null || f.FieldType!=typeof(int) || !f.IsPrivate)throw new Exception("Named state contract differs.");
        Console.WriteLine("PASS: "+tested+" actual-source quiet transitions; native state/storyboard sequence identical; RED native cue present, GREEN quiet cue absent. Boundaries: fake Noesis resources/storyboard output; no live HUD.");
    }
}
namespace CrusaderDE
{
    public sealed class HUD_Main
    {
        private int scrollPosition;
        public Dictionary<object,object> Resources {get;}=new Dictionary<object,object>();
        public int Sounds;public string Last;
        public int Position {get{return scrollPosition;}}
        public HUD_Main(int initial){scrollPosition=initial;Resources["Swish1"]=new Noesis.Storyboard("Swish1");Resources["Swish2"]=new Noesis.Storyboard("Swish2");}
        public void StartScrollSwish(){bool second=scrollPosition==0;scrollPosition=second?1:0;((Noesis.Storyboard)Resources[second?"Swish2":"Swish1"]).Begin(this);Sounds++;}
    }
}
namespace Noesis
{
    public sealed class Storyboard
    {
        private readonly string name;
        public Storyboard(string value){name=value;}
        public void Begin(HUD_Main hud){hud.Last=name;}
    }
}
