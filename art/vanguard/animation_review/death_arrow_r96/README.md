# Vanguard arrow death R96: visible final-frame blood

Author, 2026-10-05, approving R95: "Arrow death is excellent! we need blood on the
final frame." R95 motion, equipment, arrow, cameras and timing are unchanged.

R95's pool (0.56 x 0.40 m, near-black, centred under the chest) was hidden by the
corpse. R96 hides it and adds `Vanguard_Death_Blood_R96`: an irregular pool 1.12 m
across the shoulders by 0.72 m, plus a connected 0.48 x 0.34 m lobe on the right,
in the Border Rider's accepted blood material (R54/R56: base colour (.32,.015,.015),
roughness 1). Its name keeps the export's `Vanguard_Death_Blood` shadow exclusion.
Growth keeps R95's timing: hidden to frame 51, 60% at 70, full at 82 (phase 24).

## Reproduce

From the repository root with `../victory_dig_r70/run.ps1`:
`build.py` on the R95 settled scene (hash-checked), `render.py` on the saved R96
scene, then `py -3 compose.py`. Heavy output: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r96/`.

`render.py` uses R95's camera bank and settings and renders phases 21-24 plus
phase 20 as a control. `compose.py` asserts the control matches R95's own frame
(no pixel over 8 levels), reuses R95's phases 1-20, and counts pixels that change
on the final frame (front quarter 1129, side 1791, rear quarter 1952).

## Checks and limits

Only an added flat mesh and a hidden R95 pool; no body or equipment data touched.
The pool's red is close to the red team-colour preview of the sleeves.
State: PROPOSED, author review pending; not exported or installed.
