namespace SHCDESE.Interop
{
    // Self-test stand-in for the Script Extender's GameUnit (SE 2.14: r_ControllableForPlayerId is 16-bit).
    public struct GameUnit
    {
        public ushort r_ControllableForPlayerId;
        public ushort r_CurrentTilePositionX;
        public ushort r_CurrentTilePositionY;
    }
}
