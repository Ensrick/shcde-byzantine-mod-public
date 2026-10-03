# Fire Siphoner final art assembly

Author asks to wrap up the small low/high aim variations, carry the approved
death performances onto the current model, check physics through the actions,
and complete sprite/in-game preparation. Fire effects and fire gameplay remain
separate. Use headless Blender only; no desktop control or game launch.

Immutable current model: ../plume_motion_r3/fire_siphoner_polished_cloth_r3.blend,
SHA256 ab0eee890b91376f8019039b6074800ef8d93d81574080122e04dfdb0c6decf7.
Approved death bodies and compound-physics siphon drops: ../death_candidate/r2/.
Preserve geometry, original UVs/materials, beard options, original fingers,
all existing actions and all earlier sources. Do not repeat the front-grip shift.

Aim is a bounded edit of the accepted R24 forward hip-fire hold: +/-6 degrees
relative to middle, same full-body stance, original palm sockets and coordinated
arm chains. New clips must keep the source head/torso/feet and coherent elbow
branches. Plume-track reuse requires identical head/helmet/torso motion and
separation from the changed arm colliders; otherwise perform a new native bake.

Death integration must preserve the accepted fall/drop/arrow/blood performance.
One source time map applies to every track. Remove preview-only corpse holds and
stationary pauses; never trim a continuing weapon fall because the body is still.
Keep the terminal corpse and blood. Native plume samples remain separate from
display matching; record actual colliders. Inspect complete actions before export.

Status: final animation art assembled and fresh-process checks passed for all
39 banks. Low/high aim, exact joins and native death plume are complete. The
64-sample eight-direction sprite/mask/shadow smoke subset is finished. Review
media, verified ZIP backup and `HANDOFF.md` record this checkpoint. The full
game atlas, private state routing and installation are still outstanding;
nothing from this pass was installed or launched.
