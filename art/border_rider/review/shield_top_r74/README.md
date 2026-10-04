# Border Rider R74 — uncompensated five-degree visual trial

**Visible clearance accepted by the author on 2026-10-04:** “Shield clearance is fine now. Let's review directional shooting.” Use the shown R74 fitting unchanged for that review. This author verdict supersedes the previous request for clearance work; historical sampled triangle contacts remain diagnostic evidence, not rewritten zeroes. Directional motion, cloth integration, export and game testing remain separate.

**Angle accepted by the author on 2026-10-04:** “Ok, that's good, let's keep that.” Tied to commit `0e6e37b9` and its shown native media. Preserve this inclination as the target for the next clearance correction. This accepts the visible angle, not the known sleeve/bow/horse contacts or every animation. The original receipts remain pre-review snapshots; no export or installation is authorized by a false contact pass.

Author direction, 2026-10-04: “Try another 5. I'm not seeing a change”. This trial adds **five degrees of upper-edge inward pitch compared with R73**, rotating about the actual board centre so the top's travel is visible. R73 remains the last contact-cleared fitting; R71 is the earlier explicitly accepted checkpoint. **R74 has known contacts and must not be exported or installed.** It is a visual angle review, not a successful fitting.

The upper-direction witness travels about **23.2 mm inward in absolute terms**, 22.3 mm relative to board centre. Of 39 reviewed slots, 11 have reported contacts; maximum contact counts are {'bow': 17, 'string': 0, 'arrow': 0, 'torso': 85, 'horse': 10}. These failures remain explicit.

The R73 centre and attachment translations are held fixed: 10 mm distal slide, 4 mm outward fit, 2 mm upper fit and -4-degree face cant. The extra 5-degree rotation about the forearm's horizontal shield-pitch axis changes total shaft roll from 16 to 21 degrees. The complete body, arms, wrist, original fists, bow/string/arrow, horse, source shield geometry/handle, UVs and materials remain unchanged. All transforms are derived anew from the original mount. The arm solver proxy `s.mount` is untouched.

Why the earlier previews looked subtle: the 2-degree rim inclination was accompanied by millimetre clearance translations. These moved the board outward and partly compensated the absolute top movement. R74 separately records centre-relative upper-edge pitch and **absolute** upper-edge inward travel, and the matched side camera is closer (orthographic span 0.68 m rather than 0.9 m). Both before/after images use the same camera, lighting and source pose; no image editing exaggerates the change.

## Contact failures retained

`rejected_shaft_pivot_preflight.json`: straight shaft-pivot +5-degree family, 288 probes, no fitting cleared the resting upper garment within the bounded offsets.
`rejected_fixed_yaw_centre_preflight.json`: centre-pivot family, resting/forward survivors all touched the rearward bow.
`rejected_face_fit_preflight.json` and `preflight.json`: broader bounded centre fitting; the sole rearward survivor touched the horse at forward full draw. No failed recipe was promoted to a cleared fitting, and no collision threshold was relaxed.

`render_shield_top_r74.py` reproduces the rejected full-fit search and intentionally refuses it. `render_shield_top_trial_r74.py` is the **explicit visual-trial renderer**, with no compensating translations or altered arm pose. Its receipt has `contact_free=false`; preservation success is named separately. The trial is shown despite contacts so the author can judge the requested angle itself before further pose/attachment work.

## Actual review scope

The complete 32-phase stationary forward shot and seven additional full-draw aim poses are evaluated (39 unique slots); all eight relative headings have stills. The source rig basis, posed body and protected source geometry/materials are checked unchanged. Sampled triangle contacts against bow/string/visible arrow/upper garment/horse are measured and retained, including failures. The two-camera full forward cycle includes retrieval, release and recovery at the original 1.95-second timing, without generated inbetweens. 78 native PNG renders are verified and preserved locally under ignored `_frames/`. Close comparison, full-cycle phase sheets and GIF are native render pixels.

This does not certify all 256 directional slots, continuous motion contact, strap fit or anatomy. Resolve the known resting garment and shooting contacts if this larger inclination is selected; that may require coordinated arm/attachment adjustments rather than further translations. R68 directional timing, moving shots, other actions/gear, horse facings, mantle integration and cloth baking, export and installation remain pending. The saved cape is preserved separately.

## Reproduce visual trial

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_top_trial_r74.py `
  -Tag border_rider_shield_top_r74_visual_trial -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_shield_top_r74.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_shield_top_r74.py
```

Recipe: `shield_top_r74.apply(s, frame, 13, .010, -4, .004, .002)` after unchanged R68 body/bow evaluation. The legacy first recipe number is pitch over R69, so 13 is five more than R73's 8. Human-authored source provenance is inherited through R67–R73; private source assets stay local and recorded dependencies are hashed.

Process correction: a centre-relative upper-edge witness does not prove visible absolute top travel when a clearance fit also translates. Record both and show a fixed close side view. Keep an explicitly contact-failing angle audition separate from a contact-cleared authority; preservation checks must never imply fitting success.
