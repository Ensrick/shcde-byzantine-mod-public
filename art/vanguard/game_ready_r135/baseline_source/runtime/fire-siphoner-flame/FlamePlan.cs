using System;
using System.Collections.Generic;

namespace ByzantineFlamePrototype
{
    /// <summary>Visual particles only. Tick input comes from simulation, not Unity time.</summary>
    public sealed class FlameProfile
    {
        public int Seed = 144118, SimulationHz = 40, BurstTicks = 36, EmitEveryTicks = 1,
            LifetimeTicks = 30, SourceFrames = 32;
        public double Speed = 3.2, WidthStartPixels = 6, WidthEndPixels = 30,
            LengthStartPixels = 22, LengthEndPixels = 50, Rise = .10, Spread = .08, PixelsPerUnit = 64;
        public void Validate()
        {
            if (SimulationHz <= 0 || BurstTicks <= 0 || EmitEveryTicks <= 0 || LifetimeTicks <= 0 ||
                LifetimeTicks > 80 || SourceFrames <= 0 || PixelsPerUnit <= 0 || Speed <= 0 ||
                WidthStartPixels <= 0 || WidthEndPixels <= 0 || LengthStartPixels <= 0 || LengthEndPixels <= 0 ||
                !Finite(Speed) || !Finite(WidthStartPixels) || !Finite(WidthEndPixels) ||
                !Finite(LengthStartPixels) || !Finite(LengthEndPixels) || !Finite(Rise) || !Finite(Spread) || !Finite(PixelsPerUnit))
                throw new ArgumentException("Invalid or unbounded flame visual profile.");
            if ((LifetimeTicks + EmitEveryTicks - 1) / EmitEveryTicks > 40)
                throw new ArgumentException("Prototype limits each unit to forty pooled particles.");
        }
        internal static bool Finite(double x) => !double.IsNaN(x) && !double.IsInfinity(x);
    }

    public readonly struct FlameParticle
    {
        public readonly int Birth, Age, Sprite;
        public readonly double X, Y, Width, Length, Alpha;
        public FlameParticle(int birth, int age, int sprite, double x, double y, double width, double length, double alpha)
        { Birth=birth; Age=age; Sprite=sprite; X=x; Y=y; Width=width; Length=length; Alpha=alpha; }
    }

    public static class FlamePlan
    {
        // Axis is the already-projected nozzle vector, not a normalized screen
        // direction. Its magnitude preserves isometric foreshortening/elevation.
        public static void Sample(FlameProfile p, long elapsedTicks, double axisX, double axisY, List<FlameParticle> output)
        {
            if (output == null) throw new ArgumentNullException(nameof(output));
            output.Clear(); p.Validate();
            double n=Math.Sqrt(axisX*axisX+axisY*axisY);
            if (!FlameProfile.Finite(n) || n < 1e-6 || elapsedTicks < 0 || elapsedTicks >= (long)p.BurstTicks+p.LifetimeTicks) return;
            long first=Math.Max(0,elapsedTicks-p.LifetimeTicks+1);
            long birth=((first+p.EmitEveryTicks-1)/p.EmitEveryTicks)*p.EmitEveryTicks;
            for (;birth<p.BurstTicks && birth<=elapsedTicks;birth+=p.EmitEveryTicks)
            {
                int age=(int)(elapsedTicks-birth);double u=(double)age/p.LifetimeTicks;
                // Exact same one-step LCG and seed as offline preview.py, with
                // its eight pre-burst ticks folded into the source frame/noise.
                int previewBirth=(int)birth+8;
                uint noise=unchecked(((uint)p.Seed+(uint)previewBirth)*1664525u+1013904223u);
                double lateral=((double)noise/uint.MaxValue*2-1)*p.Spread*u*u;
                double distance=p.Speed*age/p.SimulationHz;
                double x=axisX*distance-axisY/n*lateral;
                double y=axisY*distance+axisX/n*lateral+p.Rise*u*u;
                double alpha=Math.Min(1,(age+1)/2.0)*(u<.55?1:(1-u)/.45);
                output.Add(new FlameParticle((int)birth,age,(age/2+previewBirth*7)%p.SourceFrames,x,y,
                    p.WidthStartPixels+(p.WidthEndPixels-p.WidthStartPixels)*u,
                    p.LengthStartPixels+(p.LengthEndPixels-p.LengthStartPixels)*u,alpha));
            }
        }
    }
}
