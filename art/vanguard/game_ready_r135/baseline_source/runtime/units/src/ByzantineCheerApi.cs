namespace ByzantineUnits
{
    /// <summary>Optional reflection bridge used by ByzantinePreview's old developer button.</summary>
    public static class ByzantineCheerApi
    {
        public static void Start() => UnitSprites.StartCheer();
        public static void Stop() => UnitSprites.StopCheer();
    }
}
