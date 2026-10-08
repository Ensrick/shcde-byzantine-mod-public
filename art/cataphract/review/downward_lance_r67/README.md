# R67: Cataphract downward lance thrust

**PROPOSED: complete action ready for author review.** Author requested this next action after approving R66: “Do it.” R66 remains unchanged and approved. This separate round covers the steel/Black/floral-round/lance assembly only, with the original palm attachment and full preparation, drive and recovery. No sprite export, native timing patch, game launch or installation.

## Actual source and timing

Motion donor: author-approved Border Rider R118, native `Border_Rider_Underhand_Down_Stab_R118_REVIEW`, frames 1–49 at 24 fps, source SHA `77b5fe3a3733958c95086c2f0d880012e9debe68e94c81b7978a8b5ededcbb64`. Source approval (“Great!”) is recorded in `art/border_rider/review/underhand_stab_r118/README.md` and its cape review. Underlying human-authored clip: Quaternius UAL1 `Punch_Cross`, CC0, with a documented mounted spear adaptation. This is not mounted motion capture, and source approval is not proof of every subsequent retarget.

The actual six-view source video was decoded and its first complete 2-second cycle inspected (`source_side_whole_cycle.jpg`, `source_review.json`). It repeats three times; do not mistake the six-second video for a six-second attack. R67 retains the whole action but retimes it to 2.5 seconds, matching the approved R66 review cadence: 100 frames at 40 fps. The downward drive is around frame 34. Native carrier/hit timing remains a separate export decision.

## Preserved gear and motion fitting

Current appearance: approved R43, steel armor, darker Black horse, small round white floral shield. Original R66 grip is retained exactly: 1.375 m from the butt of the unchanged 3.3 m lance. Original fists, native rest bones, segment lengths, joint translations/scales and material graphs stay protected. Full-body source rotation deltas drive pelvis/connected legs, spine, clavicles and head through rest-aware mapping; native bounded recipient controls fit the weapon arm.

Trial 1 followed the drive but the forward-only solver fell into a bad branch on recovery (0.376 m target error on the same return target). The correction adds the known feasible initial/rest controls to multi-start fitting, and reuses the checked initial control branch for the source-identical endpoint hold. Trial 2 then exposed actual forearm containment at ready and late recovery, despite clear weapon triangles. The unchanged evaluated hull guard selects the smallest additional outward fit (15 mm on those keys) for the heavier recipient sleeve. Its mesh selection is verified; speed-path hidden deforming meshes are restored before actual containment inspection. No finger deformation or guard bypass.

`motion_regression.json` records the failed/corrected fitting and the actual checked forward/down drive: 0.517 m forward and 0.112 m downward between windup and strike samples. All 100 original integer body/weapon phases pass the listed native guard/contact checks. Numerical checks are not general anatomical certification or author approval.

## Cloth and final verification

Fresh cape physics uses this action's captured horse, body, armor, saddle and arm colliders. Closed torso hulls plus arm capsules respond within each distance iteration. The four-stage settling recipe and periodic initial-state solve use the approved R66 cloth profile; raw endpoint drift, explicit final-recovery closure and fitted stretch remain separate measurements. Gates are unchanged. The first four periodic cycles failed the unchanged raw-drift gate and remain in `cycle_selection_trial1.json`. Eight cycles of the same physical profile produced a passing unblended cycle 5: raw drift 27.064 mm, P95 stretch 1.01504, maximum stretch 1.12836, pinned roots 0 m. Final 0.625-second recovery fitting corrects at most 27.064 mm, separately measured; fitted P95/max stretch 1.01511/1.12836. This is not an exact periodic physical orbit.

Approved R58 physical plume is resampled in the rigid helmet-local frame and transferred to this action, with no new mesh, anchor patch, stiffness change or amplitude gain. Inherited plume/helmet contacts must match the independent canonical source at original samples; fractional contacts stay explicitly flagged. It is not a zero-contact plume certificate.

## Reproduce

From the repository root, headless only and one owned Blender job at a time:

```powershell
& art/cataphract/review/downward_lance_r67/reproduce.ps1 -Render
```

Private approved source scenes/caches must be present at the recorded scratch paths. The recipe inspects the exact donor, fits/checks the connected rider, captures colliders, transfers the local plume, settles/selects/fits the new cape, runs complete equipped checks, renders fixed views, saves/reopens the actual scene and seals media/evidence. It is a local production recipe, not a standalone redistributable source package. After rendering, inspect the complete decoded timelines and actual grip frames, update `visual_review.json` for the exact media hashes, then run `py -3 art/cataphract/review/downward_lance_r67/seal_review.py`. Sealing refuses missing or mismatched visual-review evidence. Failed trials remain beside the successful candidate; process findings are in `PROCESS_NOTES.md`.

Shown action only. Other equipment/coat/gold combinations, high lance attack, deaths and cheer remain separate. No installed/current-game acceptance is claimed.

## Completed review evidence

Three complete 50-frame / 2.5-second GIFs show right-side, front-quarter and weapon-arm views. All 100 integer phases pass the listed complete equipped/native guard/lance/hand/cape checks; 150 actual images were rendered. The saved scene was independently reopened for 101 integer and 100 half-frame samples, with the listed checks passing. Original fists, joint bounds, material graphs, rest bones, segment translations/scales and protected other mesh signatures remain unchanged. Inherited plume-contact identities are preserved at integer samples; fractional flags remain disclosed. These are sampled checks, not continuous collision or universal anatomical proof.

Saved preview SHA: `63578185d86379746a7adc26cd5305ce1e4207d6067937b04d855712f1684004`. See `review_receipt.json`, `visual_review.json`, `Cataphract_Downward_Lance_R67_Preview.json` and `reopened_checks.json`. The candidate is not installed and has no author verdict yet.
