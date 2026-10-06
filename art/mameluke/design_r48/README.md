# R48 fanned tassel, individual strands, 2026-10-05

Author on R47: "Good, can you fan the tassel out a bit and make each strand a
bit more it's own thing so it's less like a thick noodle or wind chime hanging."

Cause in R47: every strand felt the same wind and drag and nothing kept them
apart, so they moved as one bundle. `ornaments48.py` keeps R47's knop
pendulum, cord, wrap, sizes, materials and lance collision, and changes the
strands:

- 96 thinner strands (R47 64; tube radius 2.6 to 1.1 mm, R47 4.0 to 2.6 mm),
  16 nodes each (R47 12) so they can curve;
- each leaves the wrap at its own fan angle, 16-30 deg off the knop axis, with
  a +-8 deg twist, held by root stiffness on its first two segments;
- per-strand drag (x0.7-1.35), length (-14% to +6%) and a travelling gust
  with its own phase, frequency (1.2-3 Hz) and amplitude (standing 0.55,
  riding 1.6 m/s scale);
- soft 7 mm strand-to-strand repulsion from the third node down.

Results: tip spread (RMS radius) 50 mm standing, 53 mm riding; closest strand
nodes 4.7 / 4.5 mm; knop tilt unchanged (11 / 51 deg).

    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r48/render.py -Tag mameluke_r48_tassel -ScriptArgs only=C_tassel
    py -3 art/mameluke/design_r48/compose.py render_receipt_C_tassel.json

Run in the foreground: other sessions' Blender jobs left ~3 GB free.
Boards on D: `design_r48/C_tassel_{standing,riding}_all_palettes.jpg`,
`mounted_red_C_tassel.jpg`. No scene saved, nothing installed.
