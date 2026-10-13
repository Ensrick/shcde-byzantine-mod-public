using System.Collections.Generic;
using System.Linq;

namespace ParityFixture
{
    public partial class Gamma
    {
        public int CountSmall(List<int> xs) => xs.Count(x => x < 10);
    }
}
