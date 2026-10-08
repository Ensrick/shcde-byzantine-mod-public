# Fire Siphoner distance-dependent spread

Author request: “Can you make the flame effect and damage spread out the further
away from the target he is?” Implement a widening fan by distance from the nozzle,
so the footprint at a farther target is wider. No new damage falloff or boost.

## Contract and implementation

- Seven-tile maximum range. Full horizontal width grows linearly from **0.5 tile
  at the origin to 4 tiles at maximum range** (radius 2 to 16 native fine units).
- `FireStreamRule.Width` defines BOTH the hit radius and rendered fan width.
  `FireAimRule.ProjectedWidth` projects its lateral span through the current map
  basis, perpendicular to the actual visual ray. This retains isometric
  foreshortening in different facings; width is not a fixed screen-pixel setting.
- Guided particles stay centred on the actual target ray without independent
  sideways jitter. Width grows with each particle's travelled distance. Native
  fallback particles retain their original profile/jitter.
- Existing victim-by-victim native line-of-sight checks block fan edges behind
  walls. Existing centreline obstruction/travelling front/tail/height gates remain.
- Each eligible victim retains 75 raw damage every six ticks, before existing
  resistance/aura. No change to 90% Siphoner resistance, ignition opportunities,
  native burning deaths, acquisition cancellation or withdrawn attack sounds.
- Bounded `fire_visual` samples now include near/far fan radii, at most eight per
  map. No new per-hit sound or logging path.

Source model/sprites/voices, Sentinel R70, Garrison contracts and other units are
protected. The 0.1.50 baseline installed by the other chat is
`506F3F6BF45186C5476E18A096BC29CA71305301F99C32EB16C7318EEB575665`.
The previous 0.1.51 candidate was never installed; its receipt remains historical.

## Reproduction and verification

Before production edits, the new regression failed against the preserved actual
0.1.51 binary: `FAIL actual renderer and damage need a shared distance-dependent
fan width`. Its old hit radius grew only from 4 to 8 fine units and visual width
used an independent pixel profile. This was a requested extension, not proof of
the cause of the earlier direct-damage failure.

0.1.52 working candidate: **10,535** production binary/handoff and geometry
assertions, **404** production preflight checks; zero build warnings/errors.
Compiled audit preserves **739 unrelated methods and 158 type layouts**, including
the installed Sentinel delta. Native hook attach/detach IL and dependencies
are unchanged; forbidden custom attack-audio calls absent.

Checks cover lateral neighbours entering only the far fan, eight facings/four
rotations, obstruction-clipped ends, out-of-range victims, projection
foreshortening and invalid inputs. The actual compiled Draw calls the shared
projection and actual Hits calls Width; the real assembly's width endpoints are
executed. Earlier exact-aim, identity/token, cancellation and no-audio checks run
again. No game/Unity/native startup occurs in these offline checks.

Self-audit: Sol, against ENGINEERING_REVIEW/FAILED_CHANGE_REVIEW. New state is only
the captured projected lateral vector, on the existing Unity emitter; no new
native detour, memory write, save field, callback, thread or dependency. Existing
engine/Unity immutable aim handoff, map resets and capped emitter pools remain.
No unresolved new native ABI/identity/detour issue was found. This is a self-audit,
not an independent review or live acceptance.

## Deployment and author QA

Build from the committed scoped export over the exact installed source; validate
hashes and preservation before installation. Installer requires a closed game,
backs up DLL/info/receipt, replaces only DLL/info, and checks every other owned
asset plus other plugins/config. Never launch or close the game. The final
export and installation evidence belong in
`release-receipts/fire-stream-candidate-0.1.52/checks.json`.

Committed export `305e661291` rebuilt with the same 10,535/404 passes and
preservation audit, then **installed 0.1.52 at 19:11 America/Chicago** without
starting the game. All 404 checks passed again against installed assets. The
installed DLL equals committed candidate
`C2600B80C907E767D90247E2298C6AA96E6C81987CDC572D1DA202683C81DC28`.
Backup/rollback: `backups/20261007-191109-fire-stream-incident`. Other assets,
plugins and configuration passed the installer's unchanged-hash checks.
State: **INSTALLED / AUTHOR LIVE QA PENDING**, not accepted.

Author review: fire at a distant ordinary enemy with neighbours beside it, then
repeat closer to the nozzle. The far fan should hit more lateral neighbours.
Check all headings, elevated/walled targets, moving targets and stopping orders.
Check direct HP loss before ground fire starts; F-04/F-05 remain OPEN until the
author verifies aim and damage. Transparent native fire art, sprite overhang at
walls and the displayed nozzle versus native collision origin need live review;
mathematical projection does not prove pixel-perfect coverage.
