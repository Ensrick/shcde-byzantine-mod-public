using System;

namespace BepInEx
{
    // Self-test stand-in for BepInEx.dll: only the two attributes A1 cares about, same constructors.
    [AttributeUsage(AttributeTargets.Class, AllowMultiple = false)]
    public sealed class BepInPlugin : Attribute
    {
        public readonly string GUID, Name, Version;

        public BepInPlugin(string guid, string name, string version)
        {
            GUID = guid;
            Name = name;
            Version = version;
        }
    }

    [AttributeUsage(AttributeTargets.Class, AllowMultiple = true)]
    public sealed class BepInDependency : Attribute
    {
        public readonly string DependencyGUID, MinimumVersion;

        public BepInDependency(string guid, string minimumVersion)
        {
            DependencyGUID = guid;
            MinimumVersion = minimumVersion;
        }
    }
}
