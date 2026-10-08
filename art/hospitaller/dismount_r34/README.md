# Current-Source Dismount R34

State: PROPOSED separate dismount review. Shown R33 mounting is 3D-APPROVED at
source515bd553/approval7fe84b9d. Its scene and GIF hashes stay frozen; this new
action does not overwrite them, use the obsolete R21 dismount or install anything.

## Method

The current71 active actions are linear, with no NLA, drivers or curve modifiers.
Copies reflect the complete144-frame timeline, including the body, dependent
skirt, belt/sheath, mantle and all shield/lance handoffs. Original actions remain
in the file. All287 half-frame native poses and original object-root matrices are
compared against actual mounting source in reverse, not only four key poses.
No new wrist/shoulder/hand/foot/body fitting changes the approved movement.

The rider returns the lance to the right side and shield to the front-left flank,
supports himself on the saddle/left stirrup and steps down. Sword stays sheathed
at the approved hip-relative angle. Horse remains planted, not a new gait.

The cape begins at the exact approved mounted display. Its actual mantle-hem
seam, original rest pattern and all35 body/horse/gear contacts/self collision are
retained. A fresh forward-time native bake supplies the final display, not
backwards physics playback. Soft springs (weight0.25 in the previously free
region) follow the approved cape positions as guides during descent. Original
41-point hard seam and next-row soft pins stay unchanged. No output collision
projection or blanket outfit inflation. It is **guided native cloth**, not a
physically calibrated unassisted garment; it starts at zero cloth velocity.

The unassisted A trial caught during step-down and is retained/rejected. B's
maximum stored-rest edge ratio is2.927 versus A7.459, and peak strict native
self-crossing pairs16 versus A572 broadphase candidates. B still has native
self-crossings at76 of144 frames, often in the sewn neighborhood; it is not
collision-free. Numeric improvement does not substitute for full pixel review.
See `FAILURE_REVIEW.md` and the actual audit/contact/review receipts.

Saved source/candidate audit preserves353 original meshes,110 original actions,
three rigs,209 materials and47 images. All287 half-frame reversed poses/object
roots match within3.6e-7 maximum matrix-component difference. All144 frozen
display samples replay within0.9 micrometers; first mounted display join is
exact. Fourteen sampled displayed contact phases retain hidden mantle/sewn-layer
crossings and12 body pairs at84. They are disclosed, not counted as a clean pass
or proof of continuous clearance. Native pose/asset checks are self-audits.

## Full-Rate Review

Production path: inherited Cycles lighting/materials, neutral/unlit team mask,
native team-one RGB, four400x440 views. Render every source frame:144 at24fps,
1152 neutral/mask PNGs. Stable global256-colour GIF palettes and delta encoding
keep every frame without temporal decimation. GIF's hundredths-of-second clock
requires40/50ms intervals; all durations and decoded pixels are checked against
the quantized inputs. Final standing pose gets an extra one-second hold.

The completed review receipts record actual saved preservation/playback/contact
coverage. All 144 poses/four views were opened on 32 decoded pages from the actual
final GIFs. Their 144 decoded frames, durations and pixel readback passed. Both
new GIFs were copied to Downloads and SHA256-readback verified (3.45 MB front/left,
3.21 MB rear/right). Each loop lasts 6.96 seconds, including the final hold.
See `review_coverage.json` for actual observations and residual folds/contacts.
Do not infer author approval from these self-checks.
No native carrier timing, other cosmetics/shields, new mounted actions, sprite
export/runtime or game result is certified here.

## Reproduce

Use Blender5.2.0 LTS fbe6228777e7, the exact approved source/display NPZ hashes
from R33 and preserved F detail samples. Private output must be a fresh folder.

```text
blender -b -t 2 --python-exit-code 1 --python build.py --
  --source <approved-R33.blend> --approved-samples <R33-display.npz>
  --detail-samples <preserved-F-native_samples.npz> --out <new-private-dir>
  --guide-weight 0.25
```

`audit.py` opens actual source/candidate separately. Production renderer is the
protected R27 `render.py` with `--step 1`; `compose.py` keeps all144 frames.
Full decoder is R31 `decode.py`; `record.py` validates complete file hashes and
coverage before packaging path-free observations. Existing private asset licence
restrictions and inherited human supported-transfer reference remain; no new
model/texture is introduced or redistributed.
