using System;
using System.Collections.Generic;

namespace ParityFixture
{
    // Plain methods that the planted-change variants (tests/fixtures/variants/c*) edit one at a time.
    public static class Alpha
    {
        public const string Version = "1.2.3";
        public static readonly int[] Table = { 3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5, 8, 9, 7, 9, 3 };

        public static int Scale(int x)
        {
            return x * 37 + Table[x & 7];
        }

        public static string Describe(int x)
        {
            return "value=" + x.ToString() + " v" + Version;
        }

        public static int Pick(int a, int b)
        {
            return Math.Max(a, b) + 1;
        }

        public static int Added(int x)
        {
            return x + 1;
        }

        public static int Classify(int x, List<string> log)
        {
            if (x > 10)
            {
                log.Add("big");
                return 2;
            }
            else
            {
                log.Add("small");
                return 1;
            }
        }
    }
}
