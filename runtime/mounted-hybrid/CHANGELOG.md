# Changes

## 0.1.5 (2026-10-19)

PROPOSED, source correction only; not installed. Targets official Script Extender
2.14.3 and must ship with its coordinated dependent bundle. Only the earlier
2.14.2 update has author approval; this entry does not authorize an update.

SE 2.14.3 renamed GameUnit.N000001C2 to the public UInt32
r_AttackingUnitGlobalId at the same 0x033C offset. The native-melee diagnostic
now reads the named field. NativeLayoutContracts guards its exact offset,
instance-field shape and UInt32 type; the three remaining unnamed-field guards
are retained. Combat decisions, movement, targeting, damage and sound behavior
are unchanged. No raw-offset or old-name fallback was added. A hard BepInEx dependency requires
Script Extender 2.14.3, preventing this successor from loading on older versions.

The private versioned source candidate builds against the actual official
2.14.3 assembly and passes the maintained native checks: 132 plain, 135 with
coexistence, 22 synthetic. The three new checks verify the public field's actual
metadata, the dependency minimum on the emitted production DLL, and the
unchanged diagnostic target/global after real native contact.
Candidate ABI: zero errors, two existing shared-native warnings and the known
renamed-field layout notice. Old source reproduces CS1061 for the removed name.
These checks used explicit hosting/API doubles and do not establish live QA.

Version 0.1.5 is aligned in the plugin attribute, loaded/controller-installed
logs, csproj and info.json. A committed reproducible 0.1.5 build, complete
dependent-bundle compatibility, installation approval and author acceptance
remain pending. The installed 0.1.4 record below remains historical evidence.

## 0.1.4 (2026-10-11)

INSTALLED 2026-10-11 22:43, author verdict pending (receipt
runtime/abi/receipts/20261011-224322.json, replaced 0.1.2; FWP-U-36; Claude,
with the author's leave of 2026-10-11 to fix Byzantine-family bugs directly;
owner Sol). Contains 0.1.3 unchanged; supersedes the 0.1.3 stage, which was
never installed.

info.json named its key "Guid". The Script Extender reads info.json with
System.Text.Json defaults, which match property names case-sensitively, so
ModInfo.GUID stayed empty and SE refused the folder at every launch (SE
v2.14.1 GameAssetModManager.cs:433 and :449-453; LogOutput.log of 2026-10-11
21:28, written by the cdt-gh5 windowless self-test (install journal 21:28:49
to 21:41:04), line 36: "Mod at [...ByzantineMountedHybrid] declares no GUID
in its info.json and cannot be registered"). The key is now "GUID", matching the
BepInEx GUID. NetworkMode stays undeclared (Clientside, SE ModInfo.cs:74):
every simulation write of the controller is behind HybridController.Exact,
which returns false in a multiplayer game on each call
(src/HybridController.cs:122). Version 0.1.4 in info.json, the csproj, the
BepInPlugin attribute and both [HYBRID] log lines; no other change.

## 0.1.3 (2026-10-11)

PROPOSED, not installed (FWP-D2-01 and FWP-D2-02; Claude, with the author's
leave of 2026-10-11 to fix Byzantine-family bugs directly; owner Sol).

0.1.2 never started on SE 2.14.x: it compared all 0x114B live bytes of the
Horse Archer update with the disk image, and SE installs its engage-range
inline hooks inside that function (SE v2.14.1 Detours/BulkUnitDetours.cs:1136,
1153-1164). LogOutput.log of 2026-10-11 21:28 (the cdt-gh5 windowless
self-test, install journal 21:28:49 to 21:41:04), line 959: "startup
inactive: ... live controller conflict at RVA 16E62C".

The controller now verifies only the spans it owns: the 32-byte update entry
and the eight five-byte CALLs, each byte-identical to the disk image. Foreign
bytes elsewhere in the function are accepted. SE's published hook list
(BulkUnitDetours.UnitEngageRangedHooks, :1322) is read when present and any
declared span over an own span refuses even before its bytes change; without
the list, the live-versus-disk comparison is the guard. SE's three spans
(16E62C+16, 16E73F+15, 16E97A+15) end exactly at our CALLs 16E63C, 16E74E and
16E989. Any overlap still refuses before a caller is changed. This replaces
0.1.2's "unknown patch anywhere in the controller" rule.

The call-only targets 0xE2610 (region graph) and 0x1867A0 (enemy
eligibility) keep their disk pins but accept another owner's entry detour:
one unconditional jump to executable memory outside the function, filler up to
the next original instruction boundary, original bytes after it. A rewritten
body is still refused. A startup line "[HYBRID] controller coexistence: ..."
names the spans and call-only states found.

Checks: 132 with --coexistence (129 without, 22 --synthetic): the 99 retained
0.1.2 checks, 22 synthetic byte-image policy checks and 11 native fixture
checks (SE-style RedBird inline hooks at the three SE sites, a real entry
detour on 0xE2610 and an 18-byte inline hook on 0x1867A0, an overlapping hook
over CALL 16E945). The two coexistence probes are RED on the 0.1.2 sources and
GREEN here; see review_20261011/.

## 0.1.2 (2026-10-09)

Installed for a bounded author-QA trial; acceptance pending. Preserve safe
forwarding for callbacks already entered
during teardown. Install/detach is serialized with the simulation lock; caller
routes restore before the outer hook. A late callback uses the restored native
entry rather than the trampoline freed by PolyHook. Unknown replacement entry
bytes refuse destructive restoration. Retired callback targets and query/shot
forwarders remain rooted for process lifetime. The queued-callback regression
fails on committed0.1.1 and passes on the correction.

Reject an unknown patch anywhere in the complete live Horse Archer controller
before changing any caller. Keep one engagement generation per unit slot and
reject duplicate source IDs in saved engagements. Restore nested callback
scope under the simulation lock. Bound diagnostics, including observation of
native contact states 106/107 without dispatching an additional strike.

The 100-check development run includes the actual native contact victim,
pending movement boundary and path-completion edge in a sparse console fixture.
Path planning/traversal and host services remain doubles; this is not live-game
acceptance. Default enabled for the guarded author trial, respecting existing
disabled configurations. Independent final review and committed release build
passed before installation. Whole-install ABI: 26 assemblies, zero broken/errors,
five existing warnings. Only the new companion DLL/info were added; other art,
stats, configs and plugins were preserved. See INSTALLED.md and evidence.

## 0.1.1 (2026-10-09)

Uninstalled correction candidate. Replace conflicting shared query/shoot entry
detours with eight pinned Horse Archer caller patches. Respect the named Script
Extender move planner and its mutable observers; preserve exact identities,
attack commands, native path output and stock carrier behavior.

## 0.1.0 (2026-10-07)

Uninstalled, disabled source prototype for melee-first mounted hybrids. Its
shared target-query detour is incompatible with the installed Fire Siphoner
entry owner; preserved as failure evidence.
