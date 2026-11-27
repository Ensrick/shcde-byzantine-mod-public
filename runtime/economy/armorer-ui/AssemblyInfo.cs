using System.Runtime.CompilerServices;

// The shared-storage satellite (runtime/economy/armorer-ui-shared) implements ISharedMediumStore over
// MediumState, MediumArchive and MediumOwnerPolicy; it is the only assembly that names APIShared types.
[assembly: InternalsVisibleTo("ByzantineArmorerUI.SharedStorage")]
