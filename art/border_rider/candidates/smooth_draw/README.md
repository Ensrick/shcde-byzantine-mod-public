# Draw-arm continuity experiment (rejected)

The staged Border Rider attack atlas remains unchanged. The existing action
source gives the draw arm a maximum elbow move 16.1 cm farther than its hand
in one update when standing (14.6 cm while riding). This is a **review
metric**, not a confirmed visible defect at native sprite size. The bow grip,
arrow, spear and horse have no measured crossings in the staged source.

`try_candidate.py` replays the same keyed poses and contact checks, with a
larger penalty on elbow motion in `build_actions.solve_right`. It reads the
current `data/actions.json` and writes only beneath this directory. Run it
through `art/border_rider/run_proof.ps1` on the uniform-scale base when the
game is closed. It does not render sprites or alter the approved source.

| Elbow penalty | Standing excess | Right wrist max | Spear/rider contact |
|---:|---:|---:|---:|
| Approved source: 2 | 16.1 cm | 12.8° | 0 |
| Candidate: 4 | 6.9 cm | 14.1° | 28 triangle pairs at phase 4 |
| Candidate: 8 | 6.9 cm | 17.3° | 28 triangle pairs at phase 4 |

The modified arm passes through the back-slung spear while reaching for an
arrow. Both candidates are rejected. This demonstrates that elbow continuity
and prop clearance must be solved together; tuning the elbow penalty alone
does not improve the complete action. The failed outputs are ignored. A
source-only `measure_rider_frames.py` prints silhouette-change ratios from
the already rendered private PNGs; its high changes in shot recovery are a
prompt for visual inspection, not a correctness criterion.
