# Fire Siphoner — first game assembly

Author authorized assembly after reviewing the final art and explicitly requires
the fire effect to be separate from the model (2026-10-03).

Frozen model: `../finish_r1/fire_siphoner_final_art_r1.blend`; its receipt is
authoritative. No mesh, material, finger, action or cloth changes in this pass.
`unit_fire_siphoner_game.py` extends the checkpoint's native adapter with private
eight-facing banks. The native 1,384-frame fallback remains complete. Private
banks cover alert/rest/inspection, reserve run, vertical bash, cheer, low/high aim.
The model's existing team materials produce the masks; ground shadows come from
the actual posed geometry. Nothing is painted onto finished sprites.

`render_game_sprites.py` is a frozen copy of the identity renderer, with exact
same-sample reuse and a physical nozzle attachment record. Reuse only occurs for
identical synchronized action/time/facing, never across different animation
poses. Original per-frame geometry, mask, shadow and provenance checks remain.
Eight-direction world/pixel nozzle offsets are separate metadata; no flame is
baked into the mesh or sprite. Fire stream graphics, mechanics and device sounds
remain separate work. The carrier's existing fire-pot gameplay is not a new
flamethrower implementation.

Production uses the existing 30-degree sprite camera, fixed pixels/metre,
64-sample Cycles lighting, native team mask strength 0.76 and actual silhouette
shadows. The first CPU jobs remain diagnostic outputs only. The chosen export
is `unit_fire_siphoner_gpu_game.py` with `render_game_sprites_gpu.py`: one hidden,
below-normal, two-thread process, OptiX on the RTX 3080 Ti. The shared camera
helper hardcodes CPU; the isolated wrapper explicitly sets GPU afterwards and
asserts it. Actual backend/device are included in the render fingerprint.

`gpu_probe_checks.json` compares four frames from three actions/facings against
the 64-sample CPU reference: exact socket geometry, opaque mean RGB difference
below 0.05/255, edge alpha/mask differences at most 4/255. This verifies this
backend comparison, not animation quality or live gameplay. No sample reduction,
denoising, model changes or lighting changes. Do not change inputs during export.

The original export completed thirteen banks before finding a wrong return-clip
label in the low/high mapping (`aim_to_ready_low` instead of
`aim_low_to_ready`). `unit_fire_siphoner_gpu_game_r2.py` corrects only those two
banks. The thirteen completed banks retain their original source module/hashes;
the final source record includes both modules. `check_export_mapping.py` now
checks every one of the 3,496 planned samples against the receipt's labels and
ranges before rendering, and verifies that the revision changes no other bank.
Never relabel already-rendered frames or rewrite their original provenance.

Runtime routing is exact-identity-only and preserves vanilla Arabian grenadiers.
The private animation clock uses simulation ticks, not wall time. A separate
effect can consume `attachments.json` plus the final displayed slot and firing
phase. Native projectile phase 19 is an event reference, not a baked flame.

**Status: installed on 2026-10-03 at 02:27 America/Chicago, ByzantineUnits 0.1.38.**
The [scoped install receipt](install_receipt.json) records 3,496 frames on two
pages, 3,496 separate nozzle samples, 136 installed files rechecked and 127
unrelated previous files verified byte-identical. Runtime/API/voice/atlas checks
passed before and after installation. The accepted model hash is unchanged.
The game was not launched; [author live QA](IN_GAME_QA.md) remains pending.

The assembly backup is
`runtime/units/backups/20261003-022751-fire-siphoner-assembly/` (old DLL, info,
atlas and receipt), and the visual-only backup is
`runtime/units/backups/20261003-022757-unit-art/`. The existing
`rollback_unit_art.ps1 -DryRun` previews an atlas-only revert, then the same
script without `-DryRun` restores the preceding art while retaining the safe
0.1.38 old-atlas fallback. A full runtime restore uses the assembly backup; the
general `rollback.ps1` removes the whole plugin, so do not use it for this unit.

Live log to look for: `Fire Siphoner private animation banks present: directional
alert/rest/inspection, reserve run, second bash, cheer and low/high aim. Flames
are separate.` The separate flame stream, new device effects and clean/bearded
spawn bag remain pending, as listed in the QA guide and scoped receipt.

## Reproduce this assembly

Use the repository's Python environment (Pillow/numpy) and headless Blender 4.4.
The examples below use `py -3.13`; in a shell without the Windows launcher, use
the configured Python executable instead. Run from the repository root and keep
the model, adapters, render wrappers, camera and finishing inputs frozen.

1. Run `py -3.13 -B art/fire_siphoner/game_r1/check_export_mapping.py`.
2. Run `art/fire_siphoner/run_blender.ps1` with the final blend, script
   `art/fire_siphoner/game_r1/render_game_sprites_gpu.py`, and `-ScriptArgs`
   containing `--unit fire_siphoner_gpu_game --out
   runtime/preview/out/fire_siphoner_gpu_game --blocks walk melee aim idle
   death_arrow death_back death_forward private_ready private_rest
   private_inspection private_run private_vertical private_cheer --resume`.
   These thirteen banks use the original frozen module. Use one hidden worker.
3. Run the same renderer/output with `--unit fire_siphoner_gpu_game_r2 --blocks
   private_aim_low private_aim_high --resume`. Only these two corrected banks use
   the revision module. Do not render them with the original adapter.
4. Finish all complete banks with `py -3.13 -B
   art/fire_siphoner/game_r1/finish_completed_banks.py --raw
   runtime/preview/out/fire_siphoner_gpu_game/raw --out
   runtime/preview/out/fire_siphoner_gpu_game/frames`. This checks the source
   module separately for each bank and uses the unchanged native finisher.
5. Pack exactly those finished banks:

```powershell
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit FireSiphoner --replace runtime/preview/out/fire_siphoner_gpu_game/frames --max-slot 3367 --out runtime/preview/out/identity_units --preserve-team-colour --team-mask-strength 0.76
py -3.13 -B runtime/preview/tools/identity_coverage.py runtime/preview/out/identity_units/FireSiphoner/body_arab_grenadier
./runtime/preview/tools/build_identity.ps1 -Unit fire_siphoner_gpu_game -AlsoUnits fire_siphoner_gpu_game_r2 -SourcesOnly -TeamColour -Blocks walk,melee,aim,idle,death_arrow,death_back,death_forward,private_ready,private_rest,private_inspection,private_run,private_vertical,private_cheer,private_aim_low,private_aim_high -Note '13 original GPU banks, 2 corrected aim banks; same approved art, camera and 64 samples. Flames separate. Composite third-party attribution in CREDITS.md; empty gear registry is not absence of assets.'
py -3.13 -B art/fire_siphoner/game_r1/build_attachments.py --unit fire_siphoner_gpu_game --raw runtime/preview/out/fire_siphoner_gpu_game/raw --atlas runtime/preview/out/identity_units/FireSiphoner/body_arab_grenadier --out runtime/preview/out/identity_units/FireSiphoner/siphon_attachments.json
```

6. Build `runtime/units/ByzantineUnits.csproj` and its checks in Release. For the
   first install, use `install_fire_siphoner_assembly.ps1` with that atlas and
   attachment file: first `-DryRun`, then the same command without it while the
   game is closed. It backs up the old runtime/Fire atlas, checks the inventory,
   preserves other art/config/audio and runs the installed offline checks.
7. Run the [author's live QA checklist](IN_GAME_QA.md). Later atlas-only revisions
   can use `runtime/units/install_unit_art.ps1 -Unit FireSiphoner` on runtime 0.1.38
   or newer. No script in this procedure launches or closes the game.

`review_packed.py` produces diagnostic direction/action contact sheets from the
exact packed crops and the native palette equation. They are offline predictions,
not game screenshots, and never modify installed images or masks.
