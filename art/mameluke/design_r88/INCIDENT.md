# R88 direct Cataphract fitted outfit reuse

2026-10-10 Sol CLAIM R88: author REJECTS R87b distorted Mameluke full outfit (loony toon). Preserve committed R87b native/media/verified ZIP at10ea66c. Reuse actual fitted Cataphract R91 full body and matching horse scale materials directly, with rig compatibility and exact donor geometry checks. Preserve Mameluke head/helmet, fists/grips, equipment, horse geometry and actions. Private native review only; no source Cataphract edits, sprites/runtime/install/game.

R87 passed original-data preservation and component-count checks, which did not certify the new garment proportions. The raw donor was remapped by estimated limb/trunk landmarks; that mapping is withdrawn. The actual fitted Cataphract geometry and materials are the requested appearance source. Static author review and affected action fitting remain separate.

First append attempt stopped before native save: Blender library loading mutates the destination names list into object references. The recipe had passed the intake lists directly, so a subsequent dictionary lookup received an Object rather than a source name. Exact failed recipe and direct_reuse_build logs are preserved. The correction copies the input names lists before loading; no donor mesh, pose, guard or tolerance changes.

The executed second recipe is preserved as build_copied_names_executed.py. The maintained build.py caches the same complete action signature once per verify call instead of recomputing it once per original action; this is a performance-only change, with identical expected signatures and preservation coverage. No model edit or gate was changed.

The unsaved copied-names build was intentionally stopped after109CPU seconds while its original verify loop redundantly re-enumerated every action once per protected action. No native existed and no other job was interrupted. The preserved executed recipe records that behavior. The subsequent build uses the maintained cached-action signature loop, with the same complete expected signatures and comparisons. This removes repeated verification work, not a protection requirement.

Current direct reuse saved/reopened successfully. Original123 meshes,134 material graphs,24 actions and2 rigs protected; both fitted donor body signatures and PBR image-payload graphs match exactly. Maximum weighted deform-bone rest-matrix difference2.980232238769531e-7, below the existing2e-6 comparison threshold. Original horse base geometry is identical across primary scenes; six material slots change only. These signatures establish direct source preservation, not naturalness/animation acceptance. Current static previews use the actual Cataphract native scale body and matching horse shaders, with the unchanged Mameluke head/helmet and kit.
# Completed source-identity regression and static review

The preserved rejected R87b native was opened and measured by `baseline.py`.
Its two raw-fit meshes fail identity with the independently measured Cataphract
fitted source; the saved R88 replacement meshes match that source exactly.
Seven actual Cycles frames and all seven compositions were opened and inspected,
including full-horse views, rider-only front/side/back and the matched-camera
before/after. Neck and shoulders now follow the fitted source rather than the
estimated raw refit. Author acceptance and full-action garment fit remain open.

