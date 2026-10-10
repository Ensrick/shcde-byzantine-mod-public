# S-GARRISON-01 / G-01: editor click has no apparent effect

State: OPEN, author-reported failed live review; failed play version unknown.
0.5.5.3 is installed diagnostics, not a gameplay correction or acceptance.

## Author evidence

Author recalled being unable to place Imperial Garrison in the editor, initially
described the button as disabled, then clarified: “It didn't look disabled, it
just didn't do anything.” Ordinary buildings still worked: “Yes, ordinary buildings
worked.” Preserve the clarification rather than treating this as a greyed button
or editor affordability defect. Skirmish placement remains separately unaccepted.

## Preserved installation and log

The ignored `_work/garrison-editor-20261009/baseline` capture contains seven stable,
hash-matching files. Disk Garrison is BepInPlugin0.5.5.2 (assembly version0.5.5.0),
SHA256 ee6d75d6fe50a0de3f00250d74e381bbaf8005ff76554bde8a628709aca6dfc3.
SDK1.0.0 is fcfdaf11545500048af11db82a815113433ce59beb4edeaf69e8de1661db8471;
SE2.14.1 is b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780.
Plugin Enabled=true. Units0.1.60.2, bow rotation,10% hurt and all dialogue are retained.
The evidence inventory includes their exact hashes. Native ABI:26 targets,
0 broken/errors,5 existing warnings;370/370 SE patterns and56 plugin sites.
Fresh official SE currency check PASS. Actual SDK reflection/mapper event smoke:
8 PASS. Those checks do not establish GUI reachability or successful placement.

Captured log is the October9 20:09 launch, SHA256
a667ad2c930c0bf0e2a788a0ec7f1cca6fe7ba698f77e6478165f7626f177dc7. It loaded
Garrison0.5.5, before the later0.5.5.2 sound quarantine. It shows four build buttons
attached and editor shown=true/enabled=true at stone0/15. It contains no Garrison
cursor-start or committed-click trace. It is not the author's identified failed
attempt. Absence of that trace does not locate the failure. Raw logs and personal
paths stay ignored; stable file hashes and sanitized findings are durable evidence.

## Actual production audit / findings

1. **Observed symptom, unresolved:** editor click no-op while native buildings work.
   Failed session/version and earliest failed stage remain unknown. Do not rewrite
   stone checks, building identity or medium armor based on this recollection.
2. **Reproduced observability gap, medium severity, high confidence:** actual
   GarrisonBuildButton.Attach subscribes its Noesis Click delegate to Place, but
   Place silently returns for missing ViewModel, hidden state or IsEnabled=false.
   Its exact baseline body hash is
   06b479699d2f7a42683aa813f11f92d281deb2f18109a10d5151e28478ecce11.
   Existing checks could not distinguish a missed event from these rejections.
   Correct only this gap in0.5.5.3. Noesis event routing remains a live coverage gap.
3. **Existing managed native gate, not an assigned cause:** EditorDirector's
   placeBuildingInteraction returns when Director.Paused. Ordinary working
   buildings make a persistent shared pause blocker unlikely. Its getter is a
   pure Boolean field read, verified on the pinned managed game binary. Diagnostic
   context records it without changing the native gate.
4. **Audited native mapper87:** native DLL_StartMapAction forwards to the pinned
   native startMapAction function. Its existing-barracks branch centers the camera;
   it does not simply reject the mapper. No speculative registry fix is justified.
5. **Audited editor placement:** Begin arms mapper87 through actual SDK events,
   checks action5; committed-click interception then uses the SDK custom variant.
   Simulation/readiness/player/identity/prefab gates remain unchanged. No observed
   rejection at those gates exists. SDK event delivery passes offline; installed
   native detour initialization and live prefab placement remain unproven here.
6. **Source boundary:** latest sibling Garrison code contains later GUI/preview
   changes absent from the installed DLL. It is uncommitted and not the candidate's
   input. Preserve the exact installed0.5.5.2 including quiet page transitions.

## Acceptance matrix

| Requirement | Current evidence / required result |
|---|---|
| Button Click reaches handler | Unknown live; new bounded entry stage distinguishes reachability. |
| Existing custom gates explain rejection | Baseline RED diagnostic contract;16 actual-IL branch cases GREEN with modeled UI/native callees. |
| Native mapper starts / armed action5 | Existing logs plus new cursor-result stage; live author test pending. |
| Committed placement creates Garrison | Existing interception/prefab route preserved; live author test pending. |
| Ordinary buildings still place | Author reports prior native success; unchanged production methods, same-session comparison pending. |
| Editor placement free; Skirmish charges/rejects correctly | Preserved; neither mode accepted by this diagnostic. |
| Elevation / flatten / preview | Preserved; original placement-artwork requirements remain OPEN. |
| Recruitment / rally / equipment / saves | No methods changed; their separate unresolved acceptance remains. |
| No unrelated sound restoration |261 original methods/resources/configs retained; full protected install inventory required. |
| Log bounded / errors contained | Actual candidate helper:64 outputs for200 calls; missing/throwing logger contained. |
| ABI / dependency / rollback | Exact committed export, current SE, whole native ABI, protected inventory and previous-DLL backup required for installation. |
| User work uninterrupted | No game start, desktop input, focus or playback. |

## Review / handoff

Sol's technical self-review; no independent review is claimed. The delta adds
logging and reads a verified managed field; it adds no native hook, memory write,
identity change or save data. The actual Place instruction-stream fixture pins
gate order, Begin count and warning behavior but models Noesis/native callees.
Actual helper execution independently verifies its session budget and exceptions.
Exact-delta metadata/IL checks reject five corrupt candidates. Neither suite can
establish a live click or GUI outcome. No causal gameplay fix is promoted.

After installation, the author can click Garrison once, then select/place an
ordinary Barracks in the same editor session. Collect the existing log without
input or launch. Record loaded0.5.5.3 and the stage chain. If entry is absent,
investigate hit testing/routed-event delivery; if a reject gate appears, trace that
gate's actual state; if cursor-not-armed appears, inspect native/SDK startup and
mapper state. A successful cursor is still separate from actual building placement.
Keep this issue open until the cause is reproduced, corrected and accepted.

## Installation result

Installed0.5.5.3 at2026-10-09T22:37:39-05:00 from
`f91659331e4514b6743b17db38780549a4b3fc76`, SHA256
6e40723b1347a3d8a3f44c87157c63c25ed350a3cb07607060ebeb3b4f8b567c.
`INSTALL.json` preserves scope/tests/dependency currency and the original shared
installer receipt. Other4436 plugin/config files preserved; whole native ABI
PASS26/5. Previous DLL retained in
`BepInEx/plugins_archive/abi-migration-20261009-223713`; exact one-file rollback
dry-run PASS, no restore performed. Shared install lock released. No game start
or input. Loaded-version/click trace and author placement verdict remain pending.
