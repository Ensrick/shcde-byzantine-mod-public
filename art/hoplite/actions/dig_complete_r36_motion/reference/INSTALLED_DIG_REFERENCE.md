# Human-authored digging reference for R36

Read-only audit, 2026-10-08. This is reference evidence, not a fitted Hoplite
action or an approval. [Measured receipt](installed_dig_reference.json) pins the
originals and the [reproducible reader](audit_installed_dig_reference.py).

The installed workbench source `kaykit_tools` is
`art/reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb`, SHA-256
`e3b62dc122c5073373376a846e354137add2088ddcce8731c389fc5c20734aad`.
Its creator is Kay Lousberg/KayKit and the included animation license is CC0.
`Dig` lasts 4.6667 seconds with one-hand entry, three strokes and recovery;
`Digging` is a 1.4-second loop. Actual installed Quaternius `ual1` and `ual2`
inventories contain no action whose name matches `Dig`.

The original GLB has a mannequin and hand slots, **no shovel mesh or observed
soil/load track**. Original body-only evidence is in
`../../dig_reference_kaykit/donor_body_only/`: the full
`Dig_overview.jpg`, loop `Digging_overview.jpg`, fixed cameras, videos and
`joints.json`. Separate fitted-prop evidence is in
`art/reference_workflow/dig_reference_kaykit/prop_fit_review/`; its two contact
sheets and metadata use an inferred constant right-slot offset and 0.65 prop
scale. Its blade coordinates are mechanical inference, not creator-supplied
contact or soil motion.

## Useful measured phases

| Phase | Loop time | Measured cue |
|---|---:|---|
| Ready/prepare | 0–0.10 s | Asymmetric bent-arm hold; both arms begin lowering |
| Lower/drive | 0.10–0.3667 s | Fitted blade reaches −4.36 cm; shaft pitch 68.82°; torso lean 14.79° |
| Rise/sweep | 0.3667–0.8667 s | Blade rises 57.29 cm while upper shaft endpoint falls 15.98 cm |
| Lift peak | 0.8667 s | Blade +52.93 cm; shaft pitch 12.65° |
| Empty reset | 0.8667–1.4 s | Returns to the initial loop hold |

The full `Dig` repeats low/high pairs at approximately 0.7/1.2, 2.1/2.6 and
3.5/3.9667 seconds. It joins the left hand around 0.27–0.30 seconds and releases
it during the final recovery; those regrips cannot be copied into a fixed
two-hand Hoplite cycle. Donor foot bone heads remain fixed, while hip height
varies about 6.7 cm.

The loop's right elbow is still **4.77 cm above its own shoulder at blade low**;
at lift peak it is **15.32 cm below**. Thus most elbow descent happens during
the rising/sweeping phase. Copying this would repeat the author's rejected weak
arm shove. Its handle-down/blade-up sign is useful for a lever phase, but the
support hand also travels substantially: this is not evidence of a fixed
lower-hand or ground pivot. The large lateral sweep and near-vertical insertion
also differ from the requested 45° near-left-foot shove.

For R36, use the human rhythm for preparation, rise and smooth recovery. Author
the actual axial shove, short soil-breaking lever, carried load, side release
and empty return separately around the corrected Hoplite initial pose. Measure
shoulder-relative elbow motion during the shove rather than borrowing the
donor's lift-only elbow descent. Keep declared complete fist contacts, native
rest-plane articulation, feet, arm/equipment clearance and no-added forearm
nesting through every phase and half key. Review actual equipped pixels and dirt
release; no source inventory or numerical receipt certifies those.

No original source, historical action, installed bank, R36 pose or scene was
changed by this audit. The KayKit and Hoplite skeletons differ; local Euler
rotations are not transferable anatomical targets.
