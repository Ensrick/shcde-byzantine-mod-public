namespace ParityFixture
{
    public sealed class Frame
    {
        public Frame(int slot)
        {
            Slot = slot;
        }

        public int Slot { get; }
    }

    public sealed class Marked
    {
    }
}
