using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ParityFixture
{
    // Same members as Fixture/src/Beta.cs, declared in reverse order. Behaviour per owner method is
    // unchanged; every generated name (lambda, display class, state machine, cache field, anonymous type
    // position) gets a different ordinal. ParityGate must PASS.
    public sealed class Beta
    {
        public string Both(IEnumerable<string> names, string suffix)
        {
            var upper = names.Where(n => n.Length > 2).Select(n => n.ToUpperInvariant());
            return string.Join(",", upper.Select(n => n + suffix));
        }

        public object Anon(int x) => new { Value = x, Text = x.ToString() };

        public int Local(int x)
        {
            int Square(int y) => y * y;
            return Square(x) + Square(x + 1);
        }

        public async Task<int> SumAsync(int a, int b)
        {
            await Task.Yield();
            return a + b;
        }

        public IEnumerable<int> Evens(int n)
        {
            for (int i = 0; i < n; i++)
                if ((i & 1) == 0) yield return i;
        }

        public Func<int, int> Adder(int k)
        {
            int calls = 0;
            return x =>
            {
                calls++;
                return x + k + calls;
            };
        }

        public int[] Biased(IEnumerable<int> xs) => xs.Select(x => x + bias).ToArray();

        public int[] Doubled(IEnumerable<int> xs) => xs.Select(x => x * 2).ToArray();

        public int Bias
        {
            get { return bias; }
            set
            {
                bias = value;
                Changed?.Invoke(this, EventArgs.Empty);
            }
        }

        public event EventHandler Changed;

        int bias = 3;
    }
}
