using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ParityFixture
{
    // Every kind of compiler-generated member: <>c lambdas and their cache fields, an instance lambda,
    // a display class (closure), an iterator and an async state machine, a local function and an
    // anonymous type. Their generated names carry the method's ordinal in this class, so the
    // d-ordinals variant (same methods, reversed order) renames all of them.
    public sealed class Beta
    {
        int bias = 3;

        public event EventHandler Changed;

        public int Bias
        {
            get { return bias; }
            set
            {
                bias = value;
                Changed?.Invoke(this, EventArgs.Empty);
            }
        }

        public int[] Doubled(IEnumerable<int> xs) => xs.Select(x => x * 2).ToArray();

        public int[] Biased(IEnumerable<int> xs) => xs.Select(x => x + bias).ToArray();

        public Func<int, int> Adder(int k)
        {
            int calls = 0;
            return x =>
            {
                calls++;
                return x + k + calls;
            };
        }

        public IEnumerable<int> Evens(int n)
        {
            for (int i = 0; i < n; i++)
                if ((i & 1) == 0) yield return i;
        }

        public async Task<int> SumAsync(int a, int b)
        {
            await Task.Yield();
            return a + b;
        }

        public int Local(int x)
        {
            int Square(int y) => y * y;
            return Square(x) + Square(x + 1);
        }

        public object Anon(int x) => new { Value = x, Text = x.ToString() };

        public string Both(IEnumerable<string> names, string suffix)
        {
            var upper = names.Where(n => n.Length > 2).Select(n => n.ToUpperInvariant());
            return string.Join(",", upper.Select(n => n + suffix));
        }
    }
}
