using System;

namespace ParityFixture.CompilerMetadata
{
    // Shaped like the compiler-support attributes the startup-art and startup-hash injectors copy into a
    // plugin under "<ns>.CompilerMetadata" (runtime/startup-art-20261012/Program.cs, Declare). Nothing
    // outside this namespace uses them; a from-source build does not have them (A5).
    [Embedded]
    [AttributeUsage(AttributeTargets.All, Inherited = false)]
    internal sealed class EmbeddedAttribute : Attribute
    {
    }

    [Embedded]
    [AttributeUsage(AttributeTargets.Module, AllowMultiple = false, Inherited = false)]
    internal sealed class RefSafetyRulesAttribute : Attribute
    {
        public readonly int Version;

        public RefSafetyRulesAttribute(int version)
        {
            Version = version;
        }
    }
}

namespace ParityFixture
{
    // A get-only auto-property: its getter carries [CompilerGenerated] and its backing field is initonly.
    // The startup-art patch left that shape on FrameArt.get_Sprite; a C# 'field' getter has neither (A5).
    public sealed class Frame
    {
        public Frame(int slot)
        {
            Slot = slot;
        }

        public int Slot { get; }
    }

    [CompilerMetadata.Embedded]
    public sealed class Marked
    {
    }
}
