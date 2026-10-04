# Vanguard lean-back javelin throw, R80

Author request: "Ok, now have him lean back with it a and then throw."

This offline candidate continues the accepted R79 wider-elbow opening. The
manifest identifies the frozen input and saved output by SHA-256. R79 and the
approved model remain intact. Author approval of this full throw is pending;
there is no sprite export, game deployment or desktop interaction.

## Motion and attachment method

Start from the full-body R79 action, retaining its hips, root travel and leg
motion. Add a smoothly retimed chest windup of 12 degrees backward at frame 38,
followed by a forward drive through release at frame 58. Divide the added pitch
over the three spine bones rather than bending the arm alone. Forward hand
travel accelerates quadratically through this phase. Solve the whole right arm
from the original calibrated palm socket and shaft direction, preserving the
original fingers. Release high, then let the empty arm follow through downward
and recover to the exact opening carry pose at frame 97.

Human motion reference: Quaternius UAL2 Standard, OverhandThrow (CC0), source
hash and diagnostic receipt in the manifest. Reinspection established that
source frame 10 is the high-hand release reference; frame 12 is already the
downstroke. The human upper-arm orientation provides a phase reference for the
constrained arm solve. It does not certify the adapted javelin/shield action.

Keep the elbow outside the body during the loaded windup, then ease that
positional guide away as the elbow leads forward. A constant outward guide
incorrectly blocked the forward throw. Keep the held wrist within 25 degrees
of its local calibration and the elbow flexion within 8-135 degrees; do not
relax those bounds to force an unreachable target. These are local art controls,
not universal medical ranges. After release, fade the wrist deviation toward
neutral over six frames. Interpolate the empty arm back to the preserved carry.

The shield and spare javelins remain attached to the left arm. Preserve the
source left-arm world orientations while translating with the moving shoulder;
this avoids pitching the spare poles into the boots during the forward lean.
Do not move individual props or change fingers to hide attachment problems.

The released javelin travels briefly in the preview (frames 58-61, then hidden).
This is an offline trajectory illustration, not game projectile implementation.
The original closed hand is preserved; an opening-finger action is not added.

## Reproduction and review

Use Blender 4.4 headlessly via `../victory_dig_r70/run.ps1`. Run `build.py` on
the R79 scene named in its manifest. The output root is currently
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r80`, chosen because C:
was running out of space; change the explicit OUT path if reproducing elsewhere.
The source and appearance hashes must match before building.

Run `audit.py`, `check_render.py` with `-ScriptArgs @('check')`, and
`motion_check.py` on the saved R80 blend. Inspect reports, including zero named
equipment intersections; the audit reports observations rather than asserting
every contact count. Actual saved wrist measurements are authoritative: solver
search metrics after release describe the ghost shaft target before the empty
hand wrist adjustment, not the final visible wrist.

Preservation checks cover 79 meshes, 85 materials, 70 original bind bones,
624 exact protected animation channels, all original fingers, 97 foot support
samples, and exact source endpoint poses. Contacts sample 193 integer/midpoint
held-shaft poses and 97 shield/spare-to-body poses. Intentional hand/haft contact
is excluded. These checks are not continuous collision or artistic certification.
The recovery's interpolated hinge-plane departure is reported, not presented as
a strict anatomical solve. Review it visually along with the whole action.

Render `render_batch.py` with `-ScriptArgs @('quarter')` and `@('throw_side')`.
Both show 48 poses spanning the complete 2.4-second action, plus grip close-ups
at 38, 50 and 57. Fixed cameras use a 23-degree elevation and 4.4-unit orthographic
full-body view; close-ups use 1.0 unit. `compose.py gif quarter throw_side`
creates the loops with 50 ms frames, checks decoded pixels and duration, and
creates sheets covering every rendered pose. Review all sheets and the close-ups
before promoting a candidate. Run `finalize.py` only after that visual review.

## Rejected probes retained for diagnosis

The early forward target was blocked by a phase-inappropriate outward elbow
rule. A later straighter release required excessive wrist bend. Neither was
promoted: the source release phase was reinspected, and a high bent-elbow target
was used instead. The first complete candidate brushed a boot with a spare
javelin and abruptly neutralized its release wrist. It is retained under
`first_contact_candidate` on D:, with its own old receipts and renders. A fixed
world-wrist shield target also failed its bound; the current source-orientation
guard method supersedes it. Diagnostic JSON files in this case are not final
review receipts. Only hash-linked current receipts describe the final candidate.
