# Cataphract approved-source production preparation R115

Author, 2026-10-14: “Excellent! That all looks fantastic. I think we're all set
for in-game now.” The exact shown R114 corrections are approved in
`../../review/variant_fit_finish_r114/author_approval.json`.

This folder advances that approved art toward sprites and installation. It owns
no other unit or shared installed assembly. `inputs.json` pins fourteen complete
native motion files and the current fitting/material/mask recipes. Earlier source
approvals remain scoped to the actual shown action; no filename called CURRENT
substitutes for the action authority. Every native source remains unchanged.

The first export is the approved complete gentle rest: 72 phases at20fps,
3.6 seconds, all eight native facings, original source physics and a rigid turn
of evaluated-mesh snapshots. Beauty uses the approved material recipe and
Hoplite sprite lighting; masks come from the3D authored surfaces and preserve
transparent heraldry. Posed triangles produce the original projected shadow.
Do not rotate the live rig/modifier hierarchy or manually paint a sprite mask.

`native_source_audit.json` is a read-only native inventory. It does not prove
complete fitting/contact coverage. `rest_geometry.json` and the render receipt
record actual evaluated-surface facing/closure/pixel coverage once completed.
The raw `_work/raw/rest` output is one action, **not an installable complete unit**.

Remaining production stages are explicit in inputs.json: source-compatible
cuff/helmet/shield propagation, complete equipment/drop checks, remaining action
exports, long gait/secondary-motion routing, variant selection, owner-color bank
selection, atlas validation, committed installation and author game acceptance.
The outdated R96/R98 walk pilots must not be installed or silently sped up.

Normal owner color, dedicated darker Black team material and Yellow-only white
gold heraldry are separate bank needs. Current owner color must select the bank
after an ownership change; it is not a saved random cosmetic choice. Shield,
horse, weapon, armor style and weighted finish remain separate appearance axes.

Run headlessly from the repo, using the existing Blender/OptiX runtime:

```powershell
pwsh -NoProfile -File art/cataphract/production/r115/run.ps1 -Script audit_sources.py -Tag source_audit
pwsh -NoProfile -File art/cataphract/production/r115/run.ps1 -Script render_rest.py -Tag rest_render -TimeoutSec 7200
```

One owned Blender process, two logical CPU cores, two render threads and one
existing GPU. Existing logs/partial pixels refuse overwrite. Preserve and inspect
failure evidence before any correction. Work stays in ignored `_work`; no
Downloads scratch, visible Blender, game launch or desktop control.

2026-10-14 stage **RAW**: R114 approved complete3.6s gentle rest RAW RENDERED:576 native-facing sprites,1152 beauty/mask images,41 original evaluated surfaces including four curve grip/support parts. Original hand/rig/action/source retained, facing error below1micrometre and exact source endpoint closure. Actual nine installed atlas manifests/pages verified;352MiB per base bank, eager full-variant products would exceed practical texture memory. Finishing/self-review and full-unit source/variant/owner/timing routing/installation remain pending.

2026-10-14 stage **COMPATIBILITY**: Read-only native cuff transfer preflight: 5 of14 sources match approved selected actual deform weights/rest bind/topology/UV and original/fitted coordinate states. Incompatible actions: medium_lance, downward_lance, mace_melee, lance_death, lance_arrow_death, mace_cheer, lance_cheer, mace_death, mace_arrow_death. Preserve all original hands/actions; no blind transfer or source save. fit_transfer_preflight.json holds exact per-part differences. Complete fitting/equipped review and remaining actions/variant/runtime/install still OPEN.

2026-10-14 stage **REVIEWED**: R114 approved rest FINISHED and SELF-REVIEWED at game size:576 poses across all8 facings, source3.6s preserved, nine complete chronological sheets actually opened. Native3D team mask/transparent art and projected shadow verified; no new pose, hand, geometry, color, outline or sharpening edit. Private raw/finished backup readback verified. Remaining action/variant/owner-color/long-loop routing, bounded resource implementation, complete package/install and author live acceptance OPEN.

## Source-specific forward cuff fitting D

During export preparation, nine older action sources were found to use different actual right-arm skin bindings. Their sampled outer cuff distances were45–75mm on the right and51mm on the left. Blind rest-coordinate transfer is not valid. Failed A/B/C files and logs remain preserved. D uses the original action’s actual hand section and smooth existing-cuff fitting, without posing or deforming its original hands. The saved D source passes201 half phases at maximum6.03/7.61mm left/right; actual source/candidate topology, UVs, all cuff weights and whole original hand read back. Nine complete decoded movie pages and matched front/side/quarter arms inspected. **SELF-REVIEWED; author verdict pending.** This is a correction proposal on an older action, not a new motion or installed unit. Review forward_cuffs_D_whole.mp4 and forward_cuffs_D_front_arms.mp4. Original R114 approval and completed rest export remain intact.

2026-10-14 stage **SOURCE_FIT**: Source-specific forward cuff D PROPOSED author review: native1e99f7be, original motion/hand/UV/deform weights/materials/cloth preserved. Older nine action sources have distinct bindings and measured wrist gaps; raw rest-patch transfer forbidden. A numerical-pass/visual-fail and B/C distance failures retained. D fits actual source hand cross-section and original cuff geometry:201 half phases left6.03/right7.61mm, actual two-file unchanged UV/topology/weights/whole hand readback. All153 complete native source-time movie/endpoint panels and matched front/side/quarter views actually inspected; private source/failure/raw backup verified. Author D verdict and propagation remain pending under art review process; game unchanged. Approved R114 art and completed rest export retained. Full atlases/routing/variants/bounded loading/install/live acceptance OPEN.
