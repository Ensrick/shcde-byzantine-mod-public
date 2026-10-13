using SHCDESE.Interop;

namespace ParityOwner
{
    // AbiMigrate R1/R2 outputs (tools/abi/AbiMigrate/Program.cs): ldfld uint16 r_ControllableForPlayerId; conv.u1
    // and ldfld; ldc.i4 8; shr.un; conv.u1. C# with an explicit (byte)/(uint) cast compiles to the same IL.
    public static unsafe class Owners
    {
        public static bool Mine(GameUnit* u, int player)
        {
            return (byte)u->r_ControllableForPlayerId == player;
        }

        public static int High(GameUnit* u)
        {
            return (byte)((uint)u->r_ControllableForPlayerId >> 8);
        }
    }
}
