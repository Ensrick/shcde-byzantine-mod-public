using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using ByzantineFlamePrototype;

internal static class Program
{
    private static void Require(bool value,string message) { if(!value) throw new Exception(message); }
    private static int Main(string[] args)
    {
        try { return Run(args); }
        catch(Exception ex) { Console.Error.WriteLine("FAIL: "+ex.Message);return 1; }
    }
    private static int Run(string[] args)
    {
        if(args.Length==2&&args[0]=="--world") { WorldChecks.Run(args[1]);return 0; }
        var p=new FlameProfile();var samples=new List<FlameParticle>();int max=0;
        for(int t=0;t<100;t++)
        {
            FlamePlan.Sample(p,t,1,0,samples);max=Math.Max(max,samples.Count);
            Require(samples.Count<=30,"Pool overflow");
            foreach(var item in samples) Require(item.Alpha>0 && item.Alpha<=1 && item.Sprite>=0 && item.Sprite<32,"Invalid particle");
            if(t>=66) Require(samples.Count==0,"Particles survive expired burst");
            if(t>=36) foreach(var item in samples) Require(item.Birth<36,"Emission continues after burst");
        }
        Require(max==30,"Actual budget changed");
        FlamePlan.Sample(p,12,1,0,samples);int pausedCount=samples.Count;double pausedX=samples[0].X;
        FlamePlan.Sample(p,12,1,0,samples);Require(samples.Count==pausedCount && samples[0].X==pausedX,"Repeated paused draw advances particles");
        FlamePlan.Sample(p,long.MaxValue,1,0,samples);Require(samples.Count==0,"Overflow at long elapsed time");
        FlamePlan.Sample(p,-1,1,0,samples);Require(samples.Count==0,"Negative tick");
        FlamePlan.Sample(p,10,0,0,samples);Require(samples.Count==0,"Undefined direction");
        FlamePlan.Sample(p,10,double.NaN,0,samples);Require(samples.Count==0,"Nonfinite direction");
        var bad=new FlameProfile { EmitEveryTicks=0 };bool rejected=false;
        try { bad.Validate(); } catch(ArgumentException) { rejected=true; }
        Require(rejected,"Zero emission interval accepted");
        if(args.Length==2)
        {
            using(var writer=new StreamWriter(args[1]))
            {
                foreach(string line in File.ReadAllLines(args[0]))
                {
                    var fields=line.Split('\t');int direction=int.Parse(fields[0],CultureInfo.InvariantCulture);
                    double x=double.Parse(fields[1],CultureInfo.InvariantCulture),y=double.Parse(fields[2],CultureInfo.InvariantCulture);
                    for(int tick=0;tick<84;tick+=2)
                    {
                        FlamePlan.Sample(p,tick-8,x,y,samples);
                        foreach(var item in samples)
                            writer.WriteLine(string.Join("\t",direction,tick,item.Birth+8,item.Age,item.Sprite,
                                item.X.ToString("R",CultureInfo.InvariantCulture),item.Y.ToString("R",CultureInfo.InvariantCulture),
                                item.Width.ToString("R",CultureInfo.InvariantCulture),item.Length.ToString("R",CultureInfo.InvariantCulture),
                                item.Alpha.ToString("R",CultureInfo.InvariantCulture)));
                    }
                }
            }
        }
        Console.WriteLine("PASS: emission cutoff, expiry, pause-stable tick sampling, finite directions and 30-particle maximum.");return 0;
    }
}
