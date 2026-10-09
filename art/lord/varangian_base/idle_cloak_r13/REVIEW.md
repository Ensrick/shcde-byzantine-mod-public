# Lord idle cape softness R13

Author report: **“Cape's a bit stiff”**, on the R12 two-angle 3D review.
R12 needs a softness correction; it is not an approved idle cloak.
Its original manifest, scenes, exact raw archive and video remain unchanged.
Source art commit: `b163de76`; tracking commit: `5ca5170b`.
R12 candidate SHA256:
`04a66d6d487596d05015993d2e3436c017db86efe3b4dbb6ccdad78c86d44a10`.
Neither this report nor the earlier numeric passes certify natural fabric.

Own this folder and the separate external `idle_cloak_r13` backup directory.
No sprites, installation, game launch or desktop control. Preserve the approved
body idle, original fists/mace, outfit/materials/rig/actions and the approved
R11 third attack. Death cloak remains a separate future action.

## Investigation and narrow trials

Observed R12 settings: air damping3, bending stiffness0.05, bending damping0.2.
The lower1089-vertex cape was simulated; the approved shoulder mantle is retained
and the rear hem joined through65 actual shared-edge triangles. The shoulder
region is still driven by the original body. Current hypothesis: the extra idle
drag and bending settings suppress the fabric's response. The quiet body input
and fitted shoulder mantle also limit movement; changing settings is not proof
that those causes are responsible.

`native_softness.py` performs two separate full native solves from the same
immutable approved source (`cloaked_r9/Lord_Alert_Idle.blend`, SHA256
`2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7`).
The frozen construction, collider setup,33 pins, three warmup loops,60Hz body
clock and rest pattern are identical. No wind/noise or procedural waving.

| Trial | Air damping | Bending stiffness | Bending damping | Purpose |
|---|---:|---:|---:|---|
| Retained R12 |3|0.05|0.2|Author's stiff baseline|
| `drag` |1|0.05|0.2|Isolate less drag|
| `soft` |1|0.0125|0.08|Compare more flexible bending at the same drag|

These are local trial values, not calibrated physical fabric properties. The
current Blender runtime and exact effective recipes are recorded with each
solve. Inspect actual raw samples, saved settings, whole-loop response and
matched material/camera proofs before selecting a candidate.

## Acceptance and audit

| Contract | Gate / remaining evidence |
|---|---|
| Softer, natural drape/response | Matched baseline/control/soft preview, full two-angle idle; author verdict |
| Preserve approved stance/grip/appearance | Reopened original meshes/materials/images/rig/actions, body/weapon comparison |
| Keep the shoulder join closed | Retain the R11 shared-edge recipe, topology and reproduced aperture-ray checks |
| No body intersections or bunching regression | Native diagnostics plus actual thick cape/bridge361 half-frame saved-scene checks and rear close-ups |
| Loop without a new jump | Retained native arrays; existing small idle-only position closure gates, no velocity/C1 claim |
| Keep other work untouched | Scoped files and commits; original/R11 source hashes unchanged |

Prior R12 contact/topology gates passed but they did not test the author's
softness preference. That is the verification gap. Do not relax those existing
contact/loop bounds to obtain a prettier candidate. Preserve any failed trial,
diagnose it and use a fresh candidate. A numeric movement increase alone is not
naturalness approval. Single-agent self-review, not independent inspection.

Rollback is the immutable approved body source or preserved R12 preview.
Live game files and logs are uninvolved; this is 3D-review feedback, not failed
installation. U-LORD-02/03 remain open until all required work is accepted.

The Blender4.4 online manual/API fetch returned402; no fetched page content
was used to justify trial settings. `measure_native.py` records the installed
Blender4.4 RNA descriptions for the three controls and verifies the actual
saved values. Lower bending resistance is a parameter change, not independent
proof of natural cloth. Current native measurements keep exact identical pins
and increase chest-relative maximum hem excursion from36.814mm to42.485mm;
RMS variation changes5.463mm to5.408mm. Thus movement is redistributed rather
than a uniform amplitude increase. Max frame step falls2.393mm to1.940mm.
The soft trial's raw endpoint discrepancy is0.452mm, within the unchanged small
idle-position correction limit. No large-frame reversals were recorded.

Execution failure retained: the first seam launch was scheduled while the
loop's saved-scene audit was still running. The seam wrapper refused the missing
`reopened_audit.json` before any output directory or scene mutation. Its exact
script/stdout/stderr are frozen in external `failed_precondition_v1`; both failed
change guides were reread. This was a dependency-ordering mistake, not a cloth
contact failure. Await the audit process's explicit successful completion and
matching receipt before a fresh `sewn_v2` run. Do not treat a running session,
an old log tail or a native result as the finished loop audit. No gate relaxed.

Storage failure: the loop audit then completed its geometry checks but could
not write its receipt (`OSError28`, D drive free0). The partial receipt is not
accepted. Frozen stdout/stderr/partial JSON are in `failed_storage_v1` on the
recovery drive. Complete native/loop files were copied to separate
`C:/CodexArtBackups/lord-varangian/idle_cloak_r13`, retaining exact bytes and
source references; originals on D were neither removed nor changed. The audit
is rerun against the copied, hash-verified scene before sewing. All subsequent
outputs use C. `preflight_space.py` provides a read-only2GiB reserve gate; it
does not certify write permission or artifact integrity. No claim of passed
audit can come from a failed receipt write. Both failed-change guides were
reread before recovery. No game files or another session's data were touched.

## Saved candidate result

Selected native trial: `soft`, after comparing its five matched raw proof poses
against `drag` and R12. Visible change is modest: finer vertical folds and hem
response, with the same overall cut/length. Native pins are identical. This is
not a claim that every part of the cape has gained motion; the original fitted
shoulder mantle remains body-driven. Body/fists/mace/appearance are preserved.

Successful recovered loop audit:361 half frames, no displayed2mm cape/body
crossings, original meshes/materials/images/rig/actions unchanged. Body/weapon
evaluation error relative to original1.377µm. The0.452mm position-only correction
retains all pins and earlier raw frames, closes position exactly, max step1.940mm
and boundary increment change below the native internal maximum. Not C1.

Sewn candidate in recovery `sewn_v2/Lord_Rest_Idle_Soft_R13.blend`, SHA256
`68d0168cf961e3589bb89bfb4911657a09ef0040ee08aa9165a61ab851e9bbd4`.
Connected65-triangle join, no unsewn/nonmanifold/winding defects;65/65 reproduced
aperture rays closed.361 base-bridge and actual thick-bridge/body samples clear.
Sewing body/weapon error0 relative to loop parent, replay error0.180µm. The
unchanged fitted mantle and two short outer sidewalls remain outside the thick
bridge test; no universal self-contact or continuous-time guarantee.

The original source and approved R11 attack hashes still match. No game files
were changed. Full Cycles motion/transport inspection and author softness verdict
are separate from numeric passing results; see the proposed manifest for the
exact reviewed transport and its stated coverage.

## Complete preview inspection

Inspected all ten contact pages covering every one of the181 rendered times
from both rear and front-quarter cameras, plus the matched full-cape480px
closed R12/R13 close-ups. No visible opening at the repaired shoulder seam,
body disappearance or sudden cape jump identified in these still sequences.
The change remains subtle at the240x320 per-view review scale; the lower cape
has finer folds and a less straight hem. This is the authoring agent's still
sequence inspection, not independent review or real-time playback approval.

Review movie: `Lord_Rest_R13_Softer_Cape.mp4` in Downloads,181 frames at60fps.
Decoded first/middle/last frames matched the unchanged montage with RGB mean
absolute errors1.106/1.006/1.312 on the0-255 scale, below the unchanged limit6.
Matched comparison: `Lord_Rest_R13_Softer_Cape.png` in Downloads. Complete
scenes, audits, contact pages and render frames are retained under the recovery
C backup root. Author softness verdict pending; no sprite export or install.
