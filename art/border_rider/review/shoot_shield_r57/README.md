# R57 — current Sentinel shield during shooting (diagnostic, not ready)

Author request: check the current shield during stationary and moving bow shots,
preserving the accepted melee setup. This pass tested **32 stationary, aligned
shooting phases**. It did not test the moving clock or 64 relative facings.

The exact R51 Sentinel Chi-Rho shield was appended; its three source mesh/UV/weight
hashes were checked unchanged. `mount.json` measures the existing lowerarm-left
attachment from the protected R51 scene. R38's shot rotations were carried on a
connected pelvis; original source closed-fist coordinates were checked in all
32 phases (maximum allowed error 0.000003 m). No source scene was saved.

**The shield fit failed.** The first/rest frame is clear, but the subsequent draw
intersects the bow, visible drawn string, and sometimes arrow/horse. Counts in
`probe.json` are triangle-pair diagnostics, not anatomical or penetration-depth
certification. The `torso` target is the whole upper garment, including allowed
forearm/strap contact; do not call all of those pairs chest penetration.

Do not export this as a finished shooting loadout. The accepted melee R51/R47
scenes and R56 death scenes remain unchanged. Next: inspect a draw complaint pose,
fit the rigid shield near the elbow without moving original fingers or disguising
the collision, then test the full standing/moving clocks and relative facings.

Reproduce from the repository root (Blender 4.4, headless):

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/sentinel_shields_r51/_work/Border_Rider_Sentinel_Shield_chi_rho_R51.blend -Script art/border_rider/candidates/shared_mount/shoot_shield_r57.py -Tag br_r57_mount -ScriptArgs mount
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/shoot_shield_r57.py -Tag br_r57_probe -ScriptArgs probe
```

Large native inputs and proof renders remain local/ignored. Author review is
pending; this diagnostic changes no installed sprites or runtime.
