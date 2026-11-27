using System;
using System.Collections.Generic;

namespace ByzantineArmorerUI
{
    // The shared rack store as the rest of the plugin sees it. No member mentions an APIShared type, so
    // MediumEconomy, Plugin and the private path never load one (JIT isolation; checked in the built IL
    // by armorer-ui-checks IlIsolationChecks). The implementation is MediumSharedStore.
    internal interface ISharedMediumStore : IMediumRackStore, IDisposable
    {
        // The loaded world's Medium record could not be certified (unknown, too new, damaged, failed
        // export or import); the economy is off for that world and the record's bytes are kept.
        bool Passive { get; }
        // Under the engine lock: true once the current world's shared stock is published and ready.
        bool TryActivate();
        void Enable();
        string Describe();
    }

    // What the shared store needs from the plugin. Implemented by MediumEconomy; the controller checks
    // supply a fixture host.
    internal interface IMediumSharedHost
    {
        object Gate { get; }
        MediumState State { get; }
        string ExportDirectory { get; }
        // Live Armories with their exact identity (engine lock held). Used for the shadow and its check.
        IEnumerable<RackSpace> LiveArmories();
        // False while a native worker frame is open (a deposit may be pending) or a native read fails.
        bool CanCheckpoint();
        void Info(string line);
        void Warn(string line);
        // One BZSTAT schema=1 line (CONVENTIONS.md section 9) with the plugin's evidence identity.
        void Evidence(string kind, string text, bool warn);
    }
}
