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
shadows. Four independent hidden, below-normal, two-thread Blender processes
render disjoint block folders. Do not change inputs while they run.

Runtime routing is exact-identity-only and preserves vanilla Arabian grenadiers.
The private animation clock uses simulation ticks, not wall time. A separate
effect can consume `attachments.json` plus the final displayed slot and firing
phase. Native projectile phase 19 is an event reference, not a baked flame.

Status: assembly in progress; no game launch or live QA performed in this pass.
