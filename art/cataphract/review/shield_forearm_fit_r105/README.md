# R105: shield on the preserved forearm through the lance attacks

The author rejected the overnight R103/R104 fit: the long shield was twisted
with its bottom penetrating the horse's head. Those rounds copied a walking
mount and stopped at diagnostics instead of correcting the attack attachment.
Their failed scenes/logs remain unchanged and neither was installed.

This round makes a concrete, separate correction to the white-chevron teardrop
shield on two exact approved scale-armor action sources:

| Action | Native corrected scene | Change |
| --- | --- | --- |
| Downward thrust | `_work/Cataphract_Downward_Shield_Forearm_R105C.blend` | Board aligned upright in the original left-forearm frame; existing rear grip fitted to the original fist, rear leather loops extended while their board feet remain fixed. |
| Forward thrust | `_work/Cataphract_Medium_Shield_Forearm_R105D.blend` | Same physical fitting, plus a separate R79-style route for the shield-side loose rein's middle span. |

The rider's arms/fists, both skeletons, spear, horse animation, outfit, textures,
UVs, cape and plume samples remain the approved source. No new wrist pose,
fingers, animation timing, armor finish, sprites, atlas or runtime change.

The board is displaced outward 160mm relative to the original shallow grip
geometry, with the rear grip fixed to the original hand target. Its fit is a
proposal: the board-to-arm spacing and long leather loops need the author's
visual verdict. Intended rear leather/pad contacts with the glove and bracer
are recorded separately, not claimed as general collision-free hardware.

`fit_c_checks.json` and `medium_d_checks.json` check the complete saved actions
at 201 integer/half-frame phases, including preparation and recovery. Each
compares protected native evaluated actor/weapon/cloth signatures to its own
approved source, rather than inheriting another action's clearance result.
The hard board, metal rim and painted surface have no measured crossings with
the 33 visible native body/equipment surfaces. The forward rein's opposite
side and endpoint rings are checked against the original evaluated coordinates;
its moved middle span is checked against the remaining visible actor/horse.
These are sampled finite-surface checks, not continuous/contained collision
proof, universal anatomy limits or in-game acceptance.

`downward_attack.mp4` and `forward_attack.mp4` play the complete original 100
frames at 40fps (2.5 seconds). GIFs are presentation copies at 20fps. Native
side/rear phase sheets include the recovery endpoint; forearm closeups and
matched before/after images show the actual attachment. All raw native images,
earlier rejected A/B and intermediate C candidates remain in `_work`.

Only this representative shield/action combination is proposed here. The nine
teardrop paint variants still need final propagation checks; small rounds and
other actions retain their prior sources. Nothing in this round approves the
complete shield catalog, declares the Cataphract finished, or replaces any
approved scene. Gentle/rare rest fitting, secondary-motion loop cadence and
production bank/mask/variant routing remain separate open preparation work.

Reproduction: preserve this round rather than rerunning over its outputs.
Read `INCIDENT.md` and `FITTING_PROCESS.md`; run `fit_c.py` / `fit_medium.py`
against the pinned R94/R93 sources into fresh candidate/log paths. R105D adds
`build_medium_d.py` after `probe_medium_rein.py`. Fresh native checks are
`check_fit_c.py` / `check_medium_d.py`. Render with `render_action_c.py`,
`render_medium_d.py`, `render_medium_close.py` and `render_comparison.py` using
the bounded headless runner. `finish.py` assembles actual rendered frames and
decodes both full-speed movies. Paths and hashes are in the receipts and the
verified external backup; no game launch or deployment is required.

Status: **PROPOSED — author visual review pending, not installed.**

Next after this fit is reviewed: propagate the accepted attachment to the
remaining teardrop patterns/action sources with their own checks, finish the
current-outfit gentle rest/rare head-shake fitting and secondary motion, then
complete upright-lance gaits and resolve one-gait cape/plume continuity for
production sprites. These are actual remaining animation/export tasks, not
reasons to repeat unchanged diagnostic or armor-color previews.
