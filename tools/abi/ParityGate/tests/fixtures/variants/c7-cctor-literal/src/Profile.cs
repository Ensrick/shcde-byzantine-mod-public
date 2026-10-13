namespace ParityFixture
{
    // Shaped like StatProfile in runtime/shared/ExactUnitStatsRuntime.cs: a static table whose
    // constants live in the static constructor (the W1 / A4 waiver case).
    public sealed class Profile
    {
        public static readonly string Name = "Sentinel";
        public static readonly Profile Sentinel = new Profile(15000, 14, 12);
        public static readonly Profile Vanguard = new Profile(12000, 10, 9);

        public readonly int Hp;
        public readonly int Light;
        public readonly int Heavy;

        public Profile(int hp, int light, int heavy)
        {
            Hp = hp;
            Light = light;
            Heavy = heavy;
        }
    }
}
