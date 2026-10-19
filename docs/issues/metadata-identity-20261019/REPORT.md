<!-- byzantine-defect: FWP-U-36 -->
# Source and installed metadata identities

State: source-template correction committed separately from any installed update.
FWP-U-36 and D-01 remain open.

Three maintained `info.json` templates lag their owning source's BepInPlugin
version. Align Preview to 0.1.15, Units to 0.1.74 and Icon Bearer to 0.1.9.
Only the Version value changes; GUID, Manifest, NetworkMode, other properties
and existing line endings are preserved. These are source identities. They
must not replace the differently versioned, installed DDS binaries' metadata.

The installed audit covers 32 DLLs, 26 BepInPlugin nodes and 21 metadata files.
It proposes seven installed version-only corrections and two missing plugin
metadata additions, each bound to the actual DLL hash and prior metadata hash
or required absence. TeamHeraldry is a library, so it does not gain a fake
plugin GUID. No proposed overlay has been installed.

Registration is not merely cosmetic: official SE 2.14.2 includes metadata
GUID/version entries in its legacy active-mod hash. Version refreshes and new
registration can therefore alter that legacy identity even when a detailed
network list classification is preserved. Missing NetworkMode defaults to
Clientside for registered metadata; bare BepInEx plugins are classified
conservatively. The two proposed additions explicitly use Networked, preserving
their detailed-list classification. This does not prove multiplayer safety.

Evidence resides in
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/metadata-audit/`.
`CANONICAL_SOURCE_THREE_VERSION_ALIGNMENT.json` pins all three exact forward
and inverse source edits. The existing deserialization probe accepts all
candidate JSON and tests property case/default behavior. Actual full
registration and legacy-hash qualification remain separate work; failed private
host attempts are preserved rather than reported as registration passes.

Existing ABI migration supports metadata files, prior-hash/absence checks,
locking and rollback. It does not enforce the proposal's extra DLL-binding map;
that binding must be checked explicitly before any future admission. Installed
SE 2.14.2 is the audit target. Official 2.14.3 has since released and requires
separate dependency qualification before promotion. Nothing here authorizes
changing live metadata, dependencies, configurations or network support.
