# Inspection cloak: one physical correction

The author accepted the slower inspection and asked for real cloth on the cloak,
with the complete action shown from several angles. Preserve the approved body,
two-handed carry, closed fists, equipment, geometry and 0–285/60 Hz action.
The separate six-slot arm material change is bound to its saved preservation proof.

## Exact authorities and scope

| Input | SHA-256 |
|---|---|
| Approved slow inspection body | `38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef` |
| Saved arm-gold actor used for cloth | `dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06` |
| Arm material preservation proof | `a295091fb3585c34644fef52fe247e23749b559d230a7095b865f21adea77940` |
| Original R38 planar textile/input | `cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a` |
| New V3 full-case freeze | `66ac03e2dc7fc9705db0f285050ca549f180047bfc5ccb0531d6313e8386d95e` |

V3 changes **only bending stiffness from 0.006 to 0.012**. Self-collision distance
and rendered thickness stay 0.002 m. Keep the 1,413 vertices, 2,629 oriented
triangles, eight pins and local fastening coordinates, planar rest pattern, UVs,
material, 34 original equipped colliders, mass, damping and quality. Standing wind,
noise and flow are zero. Simulate 120 settling steps followed by all 286 body
poses: 406 genuine samples, with review samples 120–405 unchanged.

The seven existing V2 adapters were copied into this sibling. The changed source
files are `case_common.py` (one physical delta and directly frozen observer
helpers), `prepare_case.py` (separate IDs and exact one-field comparison), and
`native_bootstrap.py` (actual bending/self-distance readback). Original sources
and failed runs are preserved. No gate is weakened.

## Observed failures and evidence

| Stage | Actual result |
|---|---|
| G65 startup | Missing sibling import before preparation; separate V2 added explicit Blender import paths. |
| G66/G67 | Preparation and full native solve completed cleanly; original quiet-standing parameters. |
| G68 full saved audit | All 286 body phases/11,154 physical surface observations: zero body crossings, **2,501 nonadjacent cloak self crossings**. All 571 replay samples and five captured static categories passed. Proposal rejected. |
| G69 actual shell probe | Mapped sheet vertices 209/210/222/223 meet free boundary 54/55/56, approximately 15 cm from pin 42. It is a local hairpin, one mesh edge apart. |
| Independent raw history | Boundary clearance falls from 26.07 mm initially to 1.156 mm at raw120; the boundary crosses the interior from raw127 through405. This supports a bending trial; the exact Blender self-collision neighbor exclusion remains a hypothesis. |
| G70 bending-only trial | 130 genuine forward steps and exact body hashes recorded. Post-capture live-cache inspection failed on seek/toggle at129. The failed process receipt remains failed; raw data is preserved. Independent raw checks find no targeted edge crossing in130 samples; actual shell120 has zero self crossings. This does not establish the complete action. |
| G71 raw observer | Root caught raw/evaluated mesh variable shadowing before launching the first draft. Separate V2 completed native/caller0: both actual shells120/129 have zero body/self crossings, all78 physical surface observations complete, float32 replay error zero. This remains two partial phases, not full-action approval. |
| G72 preparation | Completed native/caller0; all286 body phases and the original four input/gate/actor/static hashes match the previous V2 preparation exactly. |

Evidence is under `D:/CodexArtWork/Lord_Inspection_Cape_R40`, in
`inspection_r40_v2`, `shell_probe_r1`, `bend012_trial_r1`, and
`bend012_observer_r2`. The independent diagnosis is
`arm_gold/self_contact_review/FINAL_DIAGNOSIS.json` and the partial comparison is
`BEND012_REFUSED_PARTIAL_DIAGNOSIS.json` in that directory. Root owns shared
delivery rows and native scheduling.

## Required next gates

1. Fresh read-only observation of exact raw120/129 through disposable meshes,
   fixed triangulation and the original full 2 mm shell; compare all physical
   source surfaces and nonadjacent self contacts. No new solve or save.
2. V3 preparation, full406 native solve and saved286 full-shell/body/self audit,
   plus571 half/integer replay checks and original captured static schemas.
3. Complete 4.75-second multiview MP4; inspect drape and the unchanged paired
   grip/body/materials. The bending trial changes drape measurably; numbers alone
   cannot establish a natural cloak.
4. Author review. Native 2.25-second mapping, sprite export and game acceptance
   remain separate and open.

Current state: G73 full solve is running. **No completed V3 full cloth proposal
or approved caped movie exists yet.** G71's actual result is
`c064aeadae2c58acbc16b35c664efe8e0e15afb461db6c80926e28d92c98be9a`.

## Process corrections

- Capture cloth sequentially forward and preserve raw samples first. Adding or
  toggling modifiers and then seeking a live Cloth cache is not a trustworthy
  observer of those samples. Observe an exact disposable raw mesh, as the final
  saved-replay pipeline does; assert float32 identity and report storage error.
- Never overwrite the persistent raw-mesh variable with an evaluated `to_mesh()`
  temporary. `to_mesh_clear()` invalidates the temporary. Check lifetime scope
  before native launch and exercise both requested phases.
- Bind the actual observer helper closure directly, including `generic.py`,
  `replay_v2.py`, `native_capture.py` and `triangle_contact.py`, before and after
  the job. G69 had only an indirect audit-result authority chain plus an external
  post-collection seal; its scope gap is recorded rather than retroactively
  presented as native-entry verification.
- Reproduce failure before tuning. Change one physical field, preserve the
  failed bytes, and keep partial diagnostic success distinct from complete
  saved geometry, visual approval, export and live acceptance.

## Completed native and saved audit, 2026-10-14

G73 and G74 subsequently completed with native/caller exits zero. The full native
run contains 406 samples; its first 130 positions are bitwise identical to the
short trial. The saved actor retains the original five captured static schemas
and all 286 original body/attachment phases. Full 286 body and 286 nonadjacent
self-contact observations report **zero crossings**, across 11,154 physical
surface/phase observations. All 571 raw integer/half replay observations passed;
maximum replay error is 1.238e-7 m and pin error 6.003e-8 m. The four actual observer
helpers and all frozen source/phase receipts were rehashed after closure.

| Completed artifact | SHA-256 |
|---|---|
| Caped scene | `45108085659ef56df8f1e15044a81fbe3ff5c9cd3081ea53f0f19ef755e55acc` |
| Raw native samples | `39fa868593fc43dbeafc5df96d60004ef4f6bae49b2c51214db545fc76bc0c29` |
| Saved audit result | `8341f47a39df13aa2c12ab3387a625ed148c459b3e610cab6cb8a815bc5bd20a` |
| Saved audit process receipt | `4c81a6af15e40dec2c00515f53e3e440680515211aedbf1ddb7bf65dbb77a79c` |
| Complete physics/source packet | `114070e50231156e199d7c3f4ea9c5599ba4c853c3c73354aebf8b375057baac` |

The saved scene is
`D:/CodexArtBackups/lord-varangian/inspection_cape_r40/inspection_bend012_r40/Lord_R39_inspection_bend012_r40_Cape.blend`.
`D:/CodexArtWork/Lord_Inspection_Cape_R40/inspection_bend012_r40_v3/FINAL_PHYSICS_PACKET.json`
binds the scene, raw data, exact source/material proof, source code freeze,
native process receipts, physical readback, static capture and saved audit.

This is a scoped saved-geometry pass. Complete multiview media and the author's
verdict are pending; continuous/half-frame body/self contacts, native 2.25-second
mapping, sprite export and game acceptance are not certified. No other Lord
action or unit receives approval from this result. Root/media owner now own the
three-angle full 4.75-second movie; no source or helper edits are needed for it.
