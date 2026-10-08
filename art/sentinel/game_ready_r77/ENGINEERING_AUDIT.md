# R77 integration audit (self-audit: Sol)

The author approved R76 and requested installation on 2026-10-08. The earlier
reported firing reset, fast idle and front-only idle remain an OPEN live issue.
The preserved R73 incident and baseline evidence identify source/export/routing
defects; this document does not retrospectively certify the failed installation.
R75 step-out is superseded. Review/build/export/install/game acceptance are
separate stages.

Production path: the original SetBodySprite hook is forwarded once, then the
existing exact live tag is read. SentinelSlots and the approved R72 melee route
remain; R77 adds only a managed art selector. The existing held-image refresh
calls the same selector, so unchanged native images do not stop its clock or
lose facing. Binding state is private to the renderer/live global identity.
The native identity load/unload callbacks and placement disposal advance a new
managed atomic Sentinel epoch; the next paint resets cosmetic state even if
the renderer, global ID and monotonic tick survive unchanged. This does not
touch Unity objects off-thread or change save bytes. The compiled comparison
permits only those three appended ResetSession calls and compares each callback's
original instructions/locals/handlers unchanged. Ghosts bypass live state; cheers reset it.
Unchanged non-Sentinel branches and their compiled methods must compare equal.

The original locked SentinelAimBand target reader now also reports whether its
native target is alive, checking the exact live unit, global ID and Archer
carrier. There are no new native writes or detours. A stationary native idle can
hold ready only after a routed shot with this target flag. Movement, melee,
death, unrelated owner/slot, global identity change and clock rewind invalidate
ready. Missing assets return the original complete legacy route. Ordinary idle
uses 64 poses over 320 completed simulation ticks, retaining live facing.
Firing follows the protected native draw/release phase starts and leaves the
projectile event at release update 45. Repeated renders and paused ticks cannot
advance its pose.
The inherited generic remap logger keyed each slot delta; dense banks would
therefore create thousands of first-use lines. Sentinel now uses seven fixed
action diagnostics, after successful sprite/material assignment. Their finite
key set is checked against the actual compiled helper. Other unit logging and
existing bounded missing-frame/conflict/error diagnostics remain unchanged.

Candidate 1/2 compiled comparisons rejected changed generated save/static
callback names caused by adding a method to UnitPlacement. Those assemblies and
failure logs are preserved externally and never installed. The correction reuses
the existing locked reader with an out flag, preserving all unrelated callback
identities. New compiler constant blobs are permitted only when referenced by
the new selector initializer and exactly equal the two documented native phase
arrays. All original static data bytes remain compared. Candidate 3 passes
130,200 calls against the actual compiled plugin plus preservation of 829
unrelated methods. These checks do not execute Unity/native hooks.

Export uses the approved source recipe, original equipment, production 64 Cycles
samples, every height/pattern/facing and actual body/mask/shadow finishing.
Geometry reuse omits only a redundant pre-render pose pass for later patterns;
beauty/mask passes still evaluate and verify the actual protected pose. Shadow
reuse is content-addressed by every projected vertex/triangle and raster setting.
Later export jobs retain Cycles render data between frames. A production-64-sample
first/middle/final draw probe in different directions confirms all six colour/mask
pixel arrays equal the original renders exactly; PNG metadata differs. This is
a rendering cache option, not a motion, material, sample or camera change. The
initial jobs retain the uncached setting; their outputs stay preserved.
Every finished crop/mask/pivot must round-trip through the production atlas.
All R70 installed and R72 staged legacy pages/rows retain exact bytes/metadata.
Original fingers, planted soles, arm/body contacts, arrow placement/string length
and ready-to-next-draw joins are checked at all dense shot poses; self-audits are
sampled checks, not continuous anatomy or proof of live behavior.

Deployment uses a committed scoped delta over the actual latest installed source
snapshot. Complete staged and installed production checks, exact manifest/frame
hashes, other units/plugins/configuration and a rollback backup are mandatory.
Reject concurrent receipt/DLL/atlas changes or a running game; do not terminate
or launch the game. Preserve walking at crossbowman speed, 85% scale, axe kills,
placeholder dig/fill, withdrawn custom attack audio and unrelated unit fixes.

Author checks still required on the exact installed version: successive shots at
level/high/low targets without a relaxed reset, natural arrow/bow behavior,
inter-shot ready hold, direction changes, eight-second alert/relaxed idle, exit
to walking/melee/death, seven shields/eight colors, both faster axe swings and
save/load/ordinary carrier isolation. Keep whole-unit and issue acceptance OPEN.

Dependency review during export: another chat installed the complete official
SE 2.14 bundle. The initial R77/.56 rebuild failed on removed generated fields;
that candidate/log remain preserved and uninstalled. Read-only metadata finds
only the owner field and former 0x29c word changed among all GameUnit references.
The nine existing complete owner reads now use the equivalent UInt16 at 0x92;
three low-word reads use UInt16 at 0x29c. Four callers retaining old byte semantics
explicitly cast the owner to byte. One existing bounded Fire diagnostic prints
the complete owner word with its updated type. No native writes/detours change.
Compiled comparison checks exact recognized sequences, branch destinations,
locals, exception regions and all remaining fields/methods; it does not simply
exclude these methods. Exhaustive 16-bit values check the equivalent reads.
This compatibility audit is a Sol self-audit; it does not correct or certify
the separately failed Fire Siphoner startup/coexistence behavior.

Build and installer requery official stable SE currency and pin its hash, all
non-config official bundle files, supported BepInEx 5.4.23.4 and every compile
reference. The official SE 2.14 README explicitly targets BepInEx 5.4.23.4;
upstream 5.4.23.5 was reviewed separately. Runtime activation of the new dependency
stack remains pending the author's launch. A changed input invalidates staging.

The final 0.1.57 candidate uses committed source 13c8b865 over the exact installed
0.1.56 source snapshot. Its compiled checks pass 130,536 selector calls and verify
833 preserved methods: 818 exact methods, 12 narrowly equivalent SDK compatibility
methods, and three original lifecycle methods with the managed epoch call appended.
This supersedes the earlier candidate counts above. Builds and production checks
use warnings as errors. See compiled_check_receipt.json for the hashed assembly
and explicit boundary: these checks do not execute Unity or native hooks.

Pre-install refusal on 2026-10-08: while the art was exporting, the Icon Bearer
owner installed the complete official BepInEx 5.4.23.5 bundle. The dry run
reproduced the build-input mismatch at BepInEx.dll and refused before staging or
game writes. The earlier 13c8b865 build/plan is preserved externally, uninstalled.
The refreshed build pins all official SE and BepInEx executable members from a
fresh official archive/hash check. The only additional assembly-reference change
allowed is BepInEx 5.4.23.4 to the actual 5.4.23.5; the DLL's production IL and
original method-preservation checks still apply. No dependency swap is made by
this installer. The official release's LTS patch notes were reviewed:
https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.5

The shared-install procedure was strengthened during export. R77 now builds the
committed AbiCheck and lock API in its isolated export, checks the whole plugin
set with the candidate substituted before copying, and checks the actual whole
install afterward. Existing installed ByzantineUnits is the required ABI RED
case; the complete candidate set must have zero broken assemblies. Every write
holds the shared install lock, journals success/rollback, and keeps the original
receipt/DLL/atlas and dependency pin checks. Native shared-site warnings remain
reported separately; this offline gate does not resolve the inherited Fire
Siphoner coexistence incident or establish live Unity activation.

The refreshed staged production preflight then reproduced two obsolete metadata
assertions from the installed-source checks: they required N00000569 at 0x93 and
N0000019A at 0x29c, names removed by SE 2.14. The full failed preflight and a4081f5f
candidate are preserved externally; no game write occurred. The isolated recipe
now checks the exact UInt16 owner word at 0x92 (including the former byte at
0x93), the exact UInt16 projectile word at 0x29c, and all remaining original
native offsets/record size. Other production assertions remain unchanged. This
is an updated metadata contract, not removal of the offset/type checks or a
Fire gameplay correction. The existing exhaustive old/new read regression and
compiled-method/native-field audits remain required.

The first metadata-assertion adaptation (7b57282e) used Mono.Cecil's Fields
property against the production checker's System.Reflection.Metadata types;
the warnings-as-errors build correctly rejected it before staging. That build
and log are preserved. The correction uses the checker's existing GetFields,
MetadataReader and SignatureNames provider, requiring decoded UInt16 signatures
for both words. The candidate's runtime logic is unchanged by this test repair.

Final delivery self-audit (Sol, 2026-10-08): committed input d270e0d7 produces
the unchanged current-stack candidate DLL 887916911C05. Builds have zero warnings
and errors, compiled playback/lifecycle checks pass 130,536 calls, and all 833
protected method comparisons pass under the narrow compatibility contract.
The corrected full production preflight passes 407 checks; the installed copy
passes the same 407 checks. The installed whole-plugin/native-site ABI audit
passes 23 assemblies, zero broken references, with five existing warnings.
The approved R77 atlas manifest is 3F0AB43A098A, all 28,504 new crop/mask pairs
round-trip, and the recorded complete first-bank plus all-pattern/color/facing
inspection is in visual_review.json. The lock was held through all game writes,
the prior files/receipt were preserved, all other plugin/config files matched,
and the journal recorded the install. See install_receipt.json and
deployment_gate_receipt.json. No game launch/input or author verdict occurred;
whole-unit and failed live integration acceptance remain open.
