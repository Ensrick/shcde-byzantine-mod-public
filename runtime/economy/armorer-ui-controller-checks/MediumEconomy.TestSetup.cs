// Fixture construction only. Policy, actor probes, current Frame and checkpoint
// predicate are compiled directly from ../armorer-ui/MediumEconomy.Custody.cs.
// This intentionally does not compile or qualify the native startup constructor.
using System;
namespace ByzantineArmorerUI
{
    internal sealed unsafe partial class MediumEconomy
    {
        internal readonly object Gate;
        private readonly MediumSharedStore shared;
        private readonly IntPtr imageBase;
        internal MediumEconomy(object gate, MediumSharedStore store, IntPtr module)
        { Gate = gate; shared = store; imageBase = module; }
    }
}
