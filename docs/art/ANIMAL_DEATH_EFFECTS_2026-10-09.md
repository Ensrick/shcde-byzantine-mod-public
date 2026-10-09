# Wildlife death effects and darker bear checkpoint

Author2026-10-09: reuse the ordinary death motion for arrow death with an arrow
embedded; add blood splatter to all deaths; make bear darker brown.

Companion authority:
`../shcde-landscape-themes/art/animals/death_effects_r1/README.md` and its exact
`REVIEW_RECEIPT.json`. Status **PROPOSED offline review; author verdict pending**.
Main C-LAND-03, companion L-28/L-28-ANIM remain open; no game installation.

Five separate candidates: wolf/deer/stag/bear/boar. Both routes select exactly
the same body/contact-root actions. Only the arrow visibility differs, with the
same ground blood on both. Original approved rests, original mesh/UV/skin/rest
bones and existing animation curves are protected; source files untouched.
Wolf tail settling and stag antler finish remain. Boar uses full Pig Death,
not `wound`; its public source-release restriction remains blocked.

Arrow geometry is original, rigid chest-bone bind attachment placed using actual
thorax raycasts and floor/contact trials. Blood is original procedural ground
pool/splatter with fall timing and final hold. Old wolf effects retained but
hidden in the new candidates; alive states must hide new effects. This is an
offline art-state contract, not implemented native wildlife routing.

Bear head/body fur materials multiply original albedo by linear RGB
(0.48,0.34,0.24). Source maps/normals/UVs/teeth/light/actions remain intact.
Matched current/darker comparison is included in the private Downloads review.

Complete reviews: Downloads / Byzantine Animal Deaths R1 / index.html.
Ten full two-angle death GIFs/five-phase boards plus matched bear comparison;
four-angle five-phase pilots and quarter-frame source preservation/floor/crop
evidence in the companion receipt. Source timing retained; boar60fps sampled
at30fps including terminal66, with labelled final presentation hold.

These checks do not certify anatomy, native state/cadence/shadow/alternate/fawn
coverage or acceptance. Boar attack, wolf upright sitting, young/sex/carrier
routing and production integration remain tracked in the animal checklist.
Source contact-bound failures from older batches stay visible. The first full
command omitted Blender's separator and stopped before loading; exact failed
log retained, unchanged recipe rerun with explicit separator. No source guard
or artwork failure was hidden to make the invocation succeed.

## Completed private evidence

Companion commit556fe101db:996 action phase/views plus8 matched-color renders, ten complete two-view death GIFs, ten four-view pilot sheets, exact committed recipe/registry/source/candidate/raw/output byte gate PASS.909 distinct quarter-frame phases checked per render round. Bear/boar approved rest source hashes independently rechecked against original R1 receipt; wolf/deer/stag approved rests are exact recorded source hashes. Author verdict and native/export/live requirements remain pending.
