# Mounted idle/standing-shot horse timing candidate

The baseline source uses 12 linearly spaced samples over `Idle_Headlow` frames
0–48, then 8 over 48–100. Native-pixel measurements show most head lowering
in the first few samples and most rising in the last three. This candidate
reassigns those **same 20 Horse Archer phase slots** by cumulative visible
change; no animation state, slot count, rider gesture, kit, scale, camera,
material, or team mask changes. The proposed samples are in
`render_candidate.py::HEADLOW_FRAME` so another render uses the exact values.

Run only after checking that no game or other agent's Blender render needs the
CPU. `run_proof.ps1` launches headless, hidden, BelowNormal Blender with one
thread. From the repository root:

```powershell
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/idle_timing/render_candidate.py -Name border_rider_idle_retime_smoke -Mode smoke
```

`smoke` writes only phases 12–17 and 29–32 at facings 1 and 4 under
`smoke_frames/`. Inspect those at native size and check that both directions
of the 71-entry idle table, the 32-phase standing-shot horse, and the 32→1
join look smooth. `review_smoke.py` writes a 1:1 comparison sheet and prints
the baseline/candidate pixel differences for these transitions. In the smoke
proof, the large 14→15 and 30→31 jumps both became smaller in facings 1 and 4;
the remaining phases still need a complete render before acceptance. `full`
writes all 768 idle/standing horse and upper-rider
beauty frames under `frames/`; `mask` writes matching rider material IDs
there. Neither mode touches `_work/private_frames` or the installed game. A
separate merge/repack step, with all slot/pivot/hash checks, is required if
the candidate is accepted. Keep the baseline if the retime causes another
visible pause or a rider/horse mismatch.
