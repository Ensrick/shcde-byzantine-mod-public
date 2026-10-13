# Recorded fixed loop remains OPEN

The read-only NumPy analysis examined every available 120-frame endpoint pair starting at or after frame 240: 439 real windows, starts 240–678, from the unchanged 799-sample record. Runtime was 1.25 seconds. No Blender, solve, smoothing, replay change, or native save occurred.

Only starts divisible by 120 preserve the saved original actor's phase-240 alignment without retiming or splicing. The complete eligible aligned windows are:

| Native window | Endpoint maximum, mm | Endpoint RMS, mm |
| --- | ---: | ---: |
| 240–360 | 116.454 | 43.236 |
| 360–480 | 122.313 | 35.625 |
| 480–600 | **83.805** | **27.853** |
| 600–720, currently saved | 169.464 | 32.075 |

The earlier 480–600 window halves the current maximum and lowers RMS by about 13%. It remains well outside the recipe's 12 mm maximum / 4 mm RMS stop criteria and is not a closed loop. Its contacts and actual saved replay are not certified by the existing 600–720 audit. The best arbitrary start, 472–592, measures 67.199 / 23.579 mm and begins at native phase 112. It cannot replace the saved phase-240 cloak while preserving the original actor clock. Circular phase reordering would move the discontinuity to another point in the cycle rather than close it.

The current 169.464 mm peak is vertex 4234, row 58, column 0, near the lower side hem. Its endpoint displacement is x 24.742, y 167.365, z 9.743 mm. The upper mantle has maximum 74.597 mm / RMS 29.707 mm; the lower garment has maximum 169.464 mm / RMS 35.554 mm. All eight pins have zero recorded endpoint displacement. The original actor's documented surface seam is only 0.000240 mm. The cape has not reached the original actor's one-cycle periodicity.

Around native endpoints 600 and 720, maximum finite-difference speeds are approximately 0.55–0.98 m/s. Endpoint velocity mismatch is 0.804 m/s maximum / 0.172 m/s RMS. Wrapping the positional seam in one 60 fps frame would imply a 10.168 m/s displacement speed, over ten times the nearby native maxima. These velocities are estimates from actual recorded neighboring positions; internal Cloth velocity fields were not captured. `LOOP_VELOCITY_SUMMARY.json` provides explicit m/s fields for these results.

The aligned endpoint errors are nonmonotonic. More unchanged warmup might find a better cycle, but the actual record does not support assuming convergence. The frozen cap chose the latest complete cycle, not the lowest-seam one. It is appropriate to deliver the existing contact-clear video with loop OPEN rather than claim closure from a different cut.

## Next trial proposal, not implemented

Use a bounded physical isolation trial rather than spend another long run waiting for the same profile to settle. Preserve the fixed input/physics/replay triangles, current geometry, eight anchors, actor clocks, and collision settings. First remove only the steady wind forcing (strength 2 to 0), keeping current mass, stiffness, damping, and air settings unchanged. Record complete aligned cycles and their position/finite-difference velocity residuals. This tests whether the predominantly y-directed hem excursion is wind-driven; that causal interpretation is not established by the recorded positions alone.

If the zero-wind trial settles, separately restore a smaller steady wind and measure its effect. If it does not, a separate bending-damping trial, for example 0.1 to 0.5 while keeping bending stiffness 0.006, can test dissipation without intentionally making the mantle stiffer. Keep air damping 1 initially given the previous tiny-mass/high-drag curl observation. These parameter values are controlled test proposals, not validated fixes or automatically queued jobs.

The installed Cotton preset is evidence for a native parameter combination, not proof that it fits this mesh. Its mass 0.300 would be approximately 490 times the current per-vertex coefficient 0.000612443; its bending stiffness 0.500 is approximately 83 times the current 0.006. Blender 4.4 assigns the mass setting to each Cloth vertex in its [implementation](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc). Applying the entire preset would therefore change several interacting quantities drastically and would not isolate a cause. This replaces the preliminary air-damping-4 suggestion stored in the first numeric report; no profile has been edited.

Any future accepted native window still needs actual saved-shell contact, self-contact, replay, and visual checks. Endpoint proximity alone cannot certify the entire loop. Source actors, all recorded keys, and candidate bytes remain unchanged.

Evidence: `C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/fixed_loop_diagnostics_v1/LOOP_DIAGNOSTICS.json`, SHA `707d713a84356254ce832ded88ffb7145f76e2c97292601d08580d60a2ac8ee0`.
