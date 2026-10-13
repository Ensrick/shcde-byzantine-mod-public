using System.Collections.Generic;
using System.Linq;

namespace ParityFixture
{
    // Gamma is split over two files. Compiling the files in the other order (FixtureOrder=reverse)
    // swaps the two methods' ordinals and so the names of their lambdas.
    public partial class Gamma
    {
        public int CountBig(List<int> xs) => xs.Count(x => x > 100);
    }
}
