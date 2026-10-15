# R111 — complete melee on both finished outfits

Author request2026-10-15: “Do it, get the saber cuts and lance thrusts ready for
both armor types and show me previews.” Eight actions: descending/upward saber
cuts, forward/downward lance thrusts; scale mail and lamellar. Native review
only. Author verdict, sprites, installation and full unit acceptance are separate.

## Authorities and exact motion

Appearance comes from the approved R108 fitted outfit banks (original R101/R103
cuffs/hands). R109 slow ride and R110 full speed stay frozen action authorities;
the latter's lance-carry-only cuff relief does not establish attack clearance.
Saber motion is the author-approved R69 full path and retiming:1.50s down,1.00s up.
Lance motion is the complete R67 medium/downward candidates,2.50s each. No later
separate Mameluke lance verdict was located; do not infer one from Cataphract
donor approval. The new request explicitly asks to prepare and show these clips.

R69 derives from approved local Cataphract attacks, themselves Quaternius-based;
R67 derives from the sealed Cataphract/Border Rider lance transfers and UAL1
Punch_Cross (CC0). These are adapted local motions, not mounted mocap or a
general human-anatomy benchmark. Existing source approvals protect that work;
the current outfit and native equipped action still need a new review.

The source action carries pelvis, three spine segments, neck/head, right
clavicle, complete guarded right arm and thigh motion. Apply body rotation
deltas relative to the original R74 relaxed reference, preserving the current
fitted anatomy and left shield arm. Keep original local joint translations,
scales, forty finger poses, rest bones, original hand mesh and palm mounts.
Original source horse breath and actor travel stay synchronized. Each exact
source native underlap is appended separately with current material bindings;
no old appearance/body/actor is imported over the current outfit.

## Action-specific rig, not an idle guard widened after failure

The original R69 attack authority includes the approved R56e combat guard:
forearm twist up to80 degrees and its original wrist envelope. R108 carries
the stricter idle guard (50-degree twist, smaller wrist envelope). They are
different source scopes, not interchangeable universal human limits. The first
transfer correctly stopped at frame11.5 under the idle envelope; see INCIDENTS.md.

A separate identical-rest current-appearance action rig is copied. The original
R108 rig and its constraints remain present and protected. All original mesh,
UV, weighting, shader, packed texture and action data stay intact. Explicit
Armature/parent bindings point the unchanged artwork to the new rig. Activation
selects the **exact existing source profile** for that action, pinned in
source_profiles.json, never a newly enlarged trial profile. Native Euler source
channels are retained; original per-source bounds are checked before/after keying
and after reopening. This preserves the existing complete action rather than
inventing a new arm solver or changing fingers to fit it.

## Reproduction and checks

Headless Blender4.4 only. `intake.py` creates a fresh owned CodexArt area and case.
`capture.py` pins source hashes and captures every native integer/half phase.
`native_control_probe.py` retains source channel/constraint observations, and
`profile_intake.py` captures actual source profiles. Run each through `run.ps1`
with a fresh tag; it snapshots local recipes and preserves stdout/stderr.
Frozen source paths/hashes and external helper dependencies must still match.

`build.py -Case scale/lamellar` creates the retained replay/fit-probe banks. Each checks all
source phases, fixed original hands/fingers, full source right arm, body/horse
transfer, prop bone mounts, original translations/scales, complete recovery and
all source/current raw assets. Metal cuff/exposed hand and actual held-weapon
surface observations occur every5 native frames plus endpoints. An overlap
produces a saved FAILED_FIT_PROBE and failure report, not a pass. Native files
are actually reopened and every matrix sample compared to pre-save values.

The final executable sequence after that replay is:

1. `articulate_cuff.py` for each style, then its `--extended` trial. Separate
   original-metal copies blend the distal cuff to the existing `hand_r` bone,
   preserving reference surface through the actual skin inverse. The selected
  4mm radial relief clears the original exposed-hand gate at64 samples per style.
   Earlier0–3mm trials failed and stay frozen. The receipt's generic prose saying
  0–3mm is stale; its explicit selected4mm field is the actual authority.
2. Lamellar: `finish_motion.py -Case lamellar`. Scale: **`forearm_skin.py`**.
   The imported scale torso sleeve missed the native guard's forearm-twist skin
   mapping. On a separate outfit copy, transfer its existing `lowerarm_r` weights
   toward the original `CAT_R1_ARM_R_Twist`, with the same smooth25–80% elbow-to-wrist
   rule used by the guard installer. Actual skin inverse preserves the complete
   reference surface below2micrometres. The original body/weights remain intact.
   This clears the sleeve/shaft contact with **all original motion curves intact**.
3. The finished banks are actually saved/reopened, all604 half-frame poses per
   style replayed, and actual equipped geometry checked. Scale medium-lance
   recovery additionally checks every half-frame. Read the final scene receipts.
4. `preview.py -Case scale/lamellar`, then `compose.py` and actual full image review.

Rejected diagnostic routes (`fit.py`, the restored-wrist semantic classifier,
`finish_scale.py`, shoulder/wrist/forearm motion offsets) remain as failure
evidence. None is the final motion or contact policy. The production gate still
uses the original strict `old.cuff_contacts` / `old.weapon_contacts` and original
source profiles. No deliberately ignored body contact, finger deformation or
new attack key is needed. Read INCIDENTS.md before reusing a diagnostic recipe.

Use only **`Mameluke_R111_presets`** and `core.activate(p)` in these melee banks.
`p.actor` names the separate playable action rig; retained R108 metadata/actions
are source data, not another playable lifecycle after the mesh-binding switch.
The fitted cuff and scale lining advertise their original palette roles in the
preset so later finish/team variants must mirror those material slots too.

`preview.py` uses only a successful finished bank. It repeats equipped fit checks
on saved geometry, measures rendered face bounds and uses fixed full-model
cameras. Actual Cycles lighting/materials, process-local OptiX (no preference
save),448px complete loops and640px static/grip proofs. No hands, limbs, colors
or textures are painted into the images. Previews sample every other native
40fps phase (20fps), with honest repeated complete cycles and labelled timing.
`compose.py` builds the dark-background viewer and decoded chronological sheets.

Inspect every complete timeline and all angle/grip sheets via actual pixels
before a review record. Numeric samples and chronological sheets are not a
continuous collision certificate, realtime playback claim or author approval.
Original lining/underarm/waist concerns, full colors/coats, bow/death/cheer,
eight-facing export/lighting and game integration remain separate tracked work.

All outputs and preserved logs stay in the owned CodexArt directory; no Downloads
scratch, game files, Steam or desktop control. Historical native/media/archives
remain untouched. Current stage receipts, not this plan, establish actual results.
