# Mameluke — additional looking-around rest idle

Author request2026-10-14: “Good, I need an idle with more motion, like looking
around while allowing his sword to rest pointing down”. R105 attentive is approved
separately in its exact approval record. R104/R105 natives, motion sources, archives
and historical review receipts are retained. This candidate remains unapproved.

## Inputs and operation

`CASE.json` resolves the actual author-approved R104 complete relaxed mounted action
and corrected lamellar outfit. `pose.py` checks its exact source SHA before opening.
The original Quaternius CC0 horse motion is repeated twice, unchanged: two3.6s cycles
in the new7.2s loop. Original mounted actor, pelvis, legs, support and source breathing
are sampled together, rather than replaced by isolated limb motion.

Additive look-around uses coordinated spine/neck/head yaw:1.5,2,2.5,10 and13degrees
at maximum, in each measured posed bone's world-up frame. Right turn/hold, return/
pause, left turn/hold, return/pause use quintic interpolation with zero endpoint
velocity and acceleration. Body-chain translation and scale stay source-exact.

The right arm is fitted as a complete shoulder/elbow/forearm/wrist chain through
its existing `CAT_R1_ARM_R` calibrated native controls, with unchanged joint limits.
`arm_fit_final.json` binds the final values. The original palm-relative saber matrix
is retained, including its hilt contact and original mitten/finger pose; neither
the hand mesh nor individual fingers nor independent sword roll is edited. Tiny
1.5degree elbow breathing repeats on the same3.6s cycle. Shield follows its unchanged
forearm-relative attachment. All original actions stay in the file, with four new
complete candidate actions added separately.

## Regression lessons from the rejected probes

- A: original live actions could re-evaluate additive edits. Source sampling now
  happens separately; all participating actions are detached during pose fitting,
  and fresh candidate actions are attached only for writing keys. Original footage,
  fit record and logs survive. **The first source-freeze script ran after the B edit;
  `probe_a_pose.py.txt`/`probe_a_probe.py.txt` contain B, not the exact A input.** Do not
  cite those snapshots as byte-exact A reproductions. Later probes were frozen
  before edits. The amended launcher freezes all local recipes before new runs.
- B: a visually downward blade crossed horse chest armor during glances. Actual
  evaluated saber triangles are checked against every visible mesh; checking only
  the saber origin or neutral view would have missed this.
- C: clear saber, but nearly horizontal upper arm was not a relaxed rest; rejected
  after front/back review. Body targets are prioritized over a forced blade vector.
- D/E: wrist deviation recreated two actual metal-cuff/hand crossings. The original
  approved bracer was preserved; `refine_wrist.py` finds a lower wrist deviation
  while retaining sword clearance. No mesh or visibility workaround.
- A contact helper import resolved an old `contacts.py` after a shared helper
  changed `sys.path`. Own contacts/render helpers now load by exact absolute path.
  Private tracked historical source files stayed unchanged. The accidental old
  audit ran without editing a native; its logs are preserved, not claimed as a
  new current-outfit check.

## Checks and review

`build.py` samples/bakes all four complete actions at half frames,1–289 at40fps.
577 candidate and577 saved/reopened observations protect source rider bases outside
the allowed chains, original40 finger bases, joint translations/scales, horse
motion, mounted object frame, original grip socket, original mesh/weights/material/
image/action/rest/constraint signatures and loop seam.37 fixed raw altered-cuff FACE
selections versus the **entire** hand and19 whole-saber versus visible-mesh surface
checks are repeated after save. The face selection is independent of pose and
survives the original Mask modifiers; neither empty nor pose-dependent cropping
can hide overlaps. Inherited lining contacts and original underarm opening remain
open. These are sampled contact checks, not continuous/all-body clearance.

`render.py` uses current production node shaders and exact Hoplite sprite lighting,
Cycles CPU with two threads. Static full model/arm views include an explicitly
labelled shield-hidden diagnostic. Three complete loop cameras render96 phases
at75ms intervals; GIF70/80ms alternating delays preserve exactly7.2s. Native40fps.
`compose.py` adds dark backgrounds/labels and presentation resizing only. No AI
pixels, model painting or material reconstruction. Before/after uses original
R104 native renders, identical quarter camera and original horse phase repeated
twice;48 matched comparisons, not a misleading retimed source GIF.

Commands from the private repository, one Blender worker at a time:

```powershell
& ./art/mameluke/design_r106/run.ps1 -Script build.py -Tag build_NEW
& ./art/mameluke/design_r106/run.ps1 -Script proofs.py -Tag proofs_NEW
& ./art/mameluke/design_r106/run.ps1 -Script loops.py -Tag loops_NEW
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -X utf8 art/mameluke/design_r106/compose.py
```

Fresh tags do not authorize overwriting a frozen native or nonempty render stage;
those operations refuse existing outputs. New independent candidates need scoped
paths. Work/review/native/checkpoint files live in owned local CodexArt, not
Downloads. Recipes and small receipts are committed; native/review archive is
CRC and member-SHA verified. No sprite, runtime, installation or game changes.

Next: author reviews this complete new action. Other styles/loadouts/banks,
horse palette, bow audit, full variants, exports and game acceptance remain open.
