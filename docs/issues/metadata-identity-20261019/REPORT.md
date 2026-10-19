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
## Current C1 packaging decision, 2026-10-19

The current C1 emitted versions are Preview0.1.15, Units0.1.74,
Icon Bearer0.1.11 and Border Actions0.1.4. The earlier three-template numbers
and nine-overlay controls above remain historical. Exactly four registered
owners change in C1; Heraldry remains a library. The old overlay versions
must not be reused for these new DLL identities.

The four release projections update only the Version span in the exact
installed metadata and preserve every other property and omission. Border's
missing Manifest parses as0 in the actual registration controls; explicit1
differs and is rejected by the official .semod path. The collocated Border
template now preserves that omission. Its info.json is packaging-only,
outside the qualified200 recipe sources,209 compiler-source hashes,
212-file compiler export and361 selected dependencies. No DLL rebuild or
retargeted compiler/context receipt is implied.

Four exact DLL/GUID/version pairs, installed metadata preimages and inverse
version-span projections are retained in
_work/bc7-dds-20261012/owning5-fullyheld-c1-1/four-owner-metadata-semantics-1/:
READBACK dbad0aad and FOUR_BINDING_STAGE_PROPOSAL fb47edd0. Fresh projected
metadata registration and legacy-hash execution are not claimed. A private
stage must bind those exact artifacts explicitly; the coordinated dependency
bundle, SE3 approval, native/multiplayer and author gates remain open.
