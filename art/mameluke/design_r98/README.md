# R98 — approved scale-mail appearance on mounted idle and slow walk

The author's approved R97 scale outfit stays intact. This round connects that fitted actor to the complete existing saber relaxed idle and slow walk, for native 3D review before sprite export. It does not replace the approved lamellar action files or install anything.

**2026-10-12: READY FOR AUTHOR NATIVE REVIEW.** Both complete natives pass saved replay (289 idle/65 walk half phases), visible contact checks (37/65), all ten finish bindings per action, and source-data preservation. All 18 production Cycles probes and 208 loop frames were self-inspected, including 104 decoded GIF frames. Exact timing is 3.6s idle/0.8s walk. Actual active material image assets are packed and scene-object/data dependencies local (`native_dependencies_receipt.json`). Review page: `C:/Users/danjo/Downloads/Mameluke_R98_Scale_Motion_Review/index.html`. `review_receipt.json` records the scoped result; the author's verdict remains pending.

## Sources and ownership

- Appearance: exact R97 native and approval in `../design_r97/scene_receipt.json` and `AUTHOR_APPROVAL_2026-10-11.json`.
- Whole-motion preservation checkpoints: approved R74 saber idle and R83 saber walk, hashed in `capture_receipt.json`. Their underlying horse clips are the registered Quaternius CC0 Horse_Idle and Horse_Walk; the rider adaptation is existing local work, not human mounted mocap or a general quality guarantee.
- Actual fitted actor: `Mameluke_R92_Cataphract_Assembly_Rig`, not the old hidden `Shared_Humanoid_CC0_Rig`. Actual horse: `AnimalArmature` driving `Kenchoo_Body_CC0_Gaits_PROOF`.
- Original raw meshes, UVs, weights, rest skeletons, material graphs, packed images and source actions remain unchanged. Native R93 head/neck seat, approved R95 shield attitude, all original arm/leg bases and all 40 original finger bases are protected.

## Motion and dependent equipment

`capture.py` samples the exact saved whole source at half phases. `motion.py` retains the fitted scale actor's original posture, applies only the recorded source spine/neck/head rotation changes, and follows the actual animated saddle seat. It does not attach an old action blindly to the new rig, reshape fingers, stretch limbs or add improvised one-limb movement. The saber follows the original right palm frame and shield the original forearm frame.

`build.py` keys complete independently owned actor/horse/saber/shield actions, including every original fixed limb and finger. It saves, freshly reopens, then compares actual evaluated head, torso, horse, whole pose and equipment at every half phase. Source timing is unchanged: idle 145 inclusive frames/3.6s, walk 33 inclusive frames/0.8s, both at 40fps.

The walk imports the five already fitted moving R83 horse-armor/trim/saddle-cover surfaces. The corresponding raw originals remain hidden and preserved. Each moving copy uses the exact approved R97 scale shader for its role. `appearance.py` extends all ten finish/trim bindings to these copies by explicit role name. It changes no armor-style spawn weights, runtime variants or troop identity.

## Executed checks and review

Executed results, rather than this description, are authoritative: `idle_scene_receipt.json`, `walk_scene_receipt.json`, `idle_contacts.json`, `walk_contacts.json`, `appearance_binding_receipt.json`, and the native render/media receipts. `PROBE_SELF_REVIEW.json` records inspection before full loops. Final self-review is separate from the author's verdict.

Contact checks use nonempty actual visible scale-chest and horse selections against the shield. Walking garment samples are compared with the actual saved donor and checked against the horse's lower-leg surfaces. These are finite triangle-crossing checks, not continuous clearance, containment, universal anatomical constraints or a claim that unseen straps are correct. The native head/neck audit separately retains original local translations and measures its actual collar seam.

Production-material Cycles previews use the unchanged Hoplite sprite lighting configuration and fixed full-mounted game/side/back cameras. An optional licensed detailed bow is substituted only for these renders, with exact input hashes and isolated cleanup; it is never saved into the native or backup. Composition adds only the dark review background and labels. No raster material masks or model pixel recoloring.

## Reproduction

Use Blender 4.4 headlessly, one worker, and the installed bundled Python for `compose.py`. Native construction/checks and probes use one thread; full Cycles idle uses two render threads and walk four on this 8-core machine. Actual local source locations and hashes are in the receipts; native outputs live outside Git under `C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r98/`. All native images are packed. The `_work/` motion cache is private and regenerates from the immutable source files through `capture.py`; importing that script runs capture, so do not import it for utilities.

Sequence: capture once; build with `kind=idle` or `kind=walk tag=FRESH_TAG`; run corresponding `contacts.py`; run `verify_appearances.py`; render each `kind` with `stage=probe`; inspect every probe; render `stage=loop`; compose only complete banks. Existing destinations are refused. `run_review.ps1` records and gates this executed batch; preserve its logs before a failed rerun. Do not rerun the current completed namespace or overwrite an existing candidate. New corrections need a fresh owned namespace and frozen sources.

Failure evidence remains in `memory_failure/`, `INCIDENT.md`, and `binding_receipt_failure/`. The cache correction preserves identical source data and checks. The later receipt correction prevents Blender's loader from replacing the immutable name list used as JSON keys; the contact import now resolves the real maintained helper. Actual old/corrected production regressions and original failed logs are retained.

## Remaining scope

Author review of these two scale actions is pending. Lance carry, attentive idles, gallop, combat, bow, cheer and deaths need separate fitted-scale validation. The requested complete eight-facing team/horse/appearance/loadout gallery and the independent mounted bow aim/gait/layer audit remain open. Standard approved appearance registration still points to R97; these unreviewed motion candidates are not promoted as approved. No sprites, game integration, installation or game/Steam/desktop use occurred.
