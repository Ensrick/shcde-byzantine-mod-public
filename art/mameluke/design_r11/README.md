# Mameluke R11 — Quaternius face and black beard

Author request: show the Quaternius face with a darker skin tone and black beard,
replacing the blank face. Static appearance review only.

The R10 scene had assigned `Cataphract_Coif`, a flat dark material with shader
nodes disabled, to the head, eyes and eyebrows. `face_probe.json` records this
cause. The original Quaternius head geometry is retained. Restore its original
`T_Superhero_Male_Dark.png` atlas and brown-eye atlas through the original
`UVMap`; give the eyebrows a near-black matte material. These are object-local
material bindings; the actual coif and other units' materials stay unchanged.

The original Quaternius `Hair_Beard` mesh is attached in the actual Head rest
frame and weighted only to Head. Its original strand texture and normal map
remain, with a black tint. The helper's lower-lock clearance adjustment is
recorded in the manifest; appearance still needs author review on this rider.
This is a stylized base face with skin/beard styling, not a separately named
Arab head asset. Source pack: Quaternius Universal Base Characters, CC0 1.0.
All donor files and their license are copied into the Downloads backup.

The frozen source scene is R10, including the sabre's latest 90-degree roll.
Existing mesh geometry, UVs, weights, world transforms, both rig poses and
unrelated material bindings are checked before and after saving/reopening.
This does not validate action clearance or repair the inherited weapon hand.

From the private checkout root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r11/build_review.py -Tag mameluke_r11_face_beard
python art/mameluke/design_r11/compose.py
python art/mameluke/design_r11/backup.py
```

Candidate and source hashes are in `manifest.json`; actual front, side, quarter
and mounted renders are in `review/`, with media hashes. The reviewed scene is
saved before setting up review cameras/lights. No sprites or game files are
changed. No generated bitmap artwork was used.
