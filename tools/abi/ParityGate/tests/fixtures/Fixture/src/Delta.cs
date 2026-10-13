using System;
using System.Collections.Generic;

namespace ParityFixture
{
    public enum Mode
    {
        Off,
        Slow,
        Fast,
        Max,
    }

    public struct Pair
    {
        public int A;
        public int B;
    }

    // Exception clauses, a switch table, a string switch (<PrivateImplementationDetails>.ComputeStringHash),
    // a generic method with a constraint, a float constant, a nested type and an unsafe pointer.
    public static class Delta
    {
        public static int Guarded(string s, List<string> log)
        {
            try
            {
                return int.Parse(s);
            }
            catch (FormatException)
            {
                log.Add("format");
                return -1;
            }
            finally
            {
                log.Add("done");
            }
        }

        public static int Speed(Mode m)
        {
            switch (m)
            {
                case Mode.Off: return 0;
                case Mode.Slow: return 5;
                case Mode.Fast: return 9;
                default: return 12;
            }
        }

        public static int Named(string s)
        {
            switch (s)
            {
                case "alpha": return 1;
                case "beta": return 2;
                case "gamma": return 3;
                case "delta": return 4;
                case "epsilon": return 5;
                case "zeta": return 6;
                case "eta": return 7;
                default: return 0;
            }
        }

        public static T First<T>(IList<T> xs) where T : class => xs.Count > 0 ? xs[0] : null;

        public static float Ratio(float a) => a * 0.75f;

        public static unsafe int ReadFirst(int[] values)
        {
            fixed (int* p = values)
            {
                return values.Length == 0 ? 0 : *p;
            }
        }

        public sealed class Inner
        {
            public Pair P;

            public long Sum() => (long)P.A + P.B;
        }
    }
}
