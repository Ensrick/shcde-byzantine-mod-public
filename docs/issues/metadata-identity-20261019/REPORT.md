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
candidate JSON and tests property case/default behavior. The unchanged actual
public registration entry then passed 91 checks on both installed SE 2.14.2
and staged official 2.14.3. All nine GUID/name/version/Manifest/NetworkMode
values, directories and provider sets were read back; refusal, duplicate
handling and unload were exercised. These console fixtures use genuine
dependencies with the host's default BCL. They do not initialize a game,
bootstrapper, configuration or network session. Earlier private-host failures
remain preserved.

A separate fixture compiles the exact official legacy-hash method with
controlled catalogs and the genuine shipped XxHash64 implementation. It passes
52 checks: seven version replacements and two metadata additions change the
constructed catalog from 47 to 49 entries and its hash from
`134C538AD579A936` to `29F0191943CDEADA`. This is not a measured live lobby hash.
The method's signature, locals, instructions and exception handlers match in
the two exact SE releases. No claim of full network behavior follows.

`FROZEN_CURRENT_NINE_METADATA_SOURCE_AUDIT.json` pins the closed audit and
`source-data-proposal/release-source-map.current-installed-frozen.json` pins
the nine current proposals. They are explicitly nondeployable: the planned
2.14.3 migration also requires five DDS diagnostic helpers to be refreshed.
Their new DLL hashes and versions will invalidate five current overlays;
rebase the metadata against the final selected cohort before admission.

Existing ABI migration supports metadata files, prior-hash/absence checks,
locking and rollback. It does not enforce the proposal's extra DLL-binding map;
that binding must be checked explicitly before any future admission. Installed
SE 2.14.2 is the audit target. Official 2.14.3 has since released and requires
separate dependency qualification before promotion. Nothing here authorizes
changing live metadata, dependencies, configurations or network support.
