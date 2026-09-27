# Cataphract gear: the author's ornate mace

The author (2026-09-27): "I downloaded an ornate mace for the cataphract, if you can make it a little shiny
and give it to the cataphract's that have maces, I'd appreciate it." Only family A (even unit index, the mace
riders) carries it; family B keeps the lance.

## Source

| | |
|---|---|
| Model | "Ornate Fantasy Mace - Game-Ready PBR Melee Weapon" by neofigurelab |
| Page | https://www.cgtrader.com/free-3d-models/military/other/ornate-fantasy-mace-game-ready-pbr-melee-weapon |
| Licence | CGTrader Royalty Free License |
| Downloaded file | `ornate_spiked_mace_pbr_v1.zip`, 27,205,761 bytes, SHA-256 `9f765a398a4f7b80fcdc3cb9f88e5cb7f32a0390424484cd466b7ea6a0a4c7a1` |
| What it holds | `scene/ornate_spiked_mace_pbr_v1.obj` (77,640 quads, one UV map) and `.mtl`; `textures/..._basecolor.jpg` (8192 px) and `..._normal.png` (4096 px); preview images. No roughness or metallic map. |

### Licence handling

- The licence lets us use the model in the game and in rendered images, and forbids passing the model on.
- So the zip's contents are copied into the git-ignored `gear/_source/` (the author's Downloads folder is only
  read), and everything built from the mesh or the textures stays there too: `gear/_source/prepared/`.
- Only renders and numbers are committed. No `.blend` holding the model may be committed:
  `cat_gear.strip_models()` puts the old procedural mace back on any object and removes the model's mesh,
  material and images before a save (as `var_common.strip_models` does for the Varangian's gear).

## Preparing it: `prepare_mace.py`

Run once after a fresh download; it writes `gear/_source/prepared/ornate_mace.blend` and `ornate_mace.json`.

- **Frame:** as `cat_common.build_mace`'s old flanged mace (the gear kit's, 20 % larger): the butt at the
  origin, +Z up the haft to the head, **0.792 m** overall from the butt to the spike's tip (×0.00121 from the
  model's 654.6 units); one flange of the head toward +Y. +Z is the haft's centreline fitted over the fist's
  width round the grip, 0.12 m above the butt (`cat_common.MACE_GRIP`, unchanged); it is 0.7 deg off the
  model's long axis.
- **Head:** from about 0.6 m above the butt to the spike's tip at 0.792 m, 62 mm from the axis at its widest
  (the old head's flanges: 0.65-0.79 m, 74 mm).
- **Grip:** the model's haft is 27 mm across at the fist (radius 13.1-13.8 mm). It is made **round, 31 mm
  across**, from 0.05 to 0.19 m above the butt, fading back to the model's haft over 1 cm below and 3 cm above.
  31 mm is the round size on which the B3 power grip passes `art/tools/grip_enclosure.py` (varangian-gear's
  finding). The largest point move is 2.9 mm. The pommel cap below stays as it is.
- **Mesh:** decimated (collapse) to 15,528 triangles from 155,280; the grip is rounded after the decimation,
  so it stays round (15.2-15.5 mm radius). Against the full model the renders at 57.37 px/m differ in only
  13 of 19,600 and 19 of 8,928 pixels by more than 8/255 in facings 1 and 3, render noise; a close-up at
  300 px/m differs in 154 of 39,040 pixels, with no visible loss.
- **"A little shiny":** a Principled BSDF with the model's base colour and normal maps (downscaled to 1024 px),
  **metallic 0.85, roughness 0.30**, set by eye after trials at 0.25, 0.35 and 0.45 in Cycles under the sprite
  rig's light (`mace_look.py tune`). At game scale the trials look alike; 0.30 keeps the small highlights on
  the model's yellow inlay crisp, and nothing burns out. For Workbench (the review sheets' `TEXTURE` colour) the base colour
  texture is the material's active node.

## Using it: `cat_gear.py`

`cat_gear.ornate_mace(name)` returns the mace as an object in the scene, not parented, in the old mace's frame.
cavalry wires it into `art/cataphract/b3/cat_common.py`:

```python
sys.path.insert(0, str(HERE.parent / "gear"))
import cat_gear  # noqa: E402

def build_mace():
    return cat_gear.ornate_mace("Cataphract_Mace")
```

`MACE_GRIP` stays 0.12 and `MACE_SCALE` is no longer used. `CATAPHRACT_MACE=procedural` builds the old mace.
A missing prepared file stops the build with a message; it never falls back silently.

## Look check, 2026-09-27

`review/cat_mace_old_new.png`: the old and the new mace in the mace rider's hand at the idle pose (`cat_idle`,
family A, phase 1), rendered as the preview sprites are (Cycles, 64 samples, the sprite rig's `hoplite-b`
light), in the three-quarter view close up and in game facings 1 and 3. `data/mace_check.json` holds the numbers.

- **Grip:** the new mace **passes** the B3 grip's enclosure gate: palm gap 1.03 mm, finger overlap at most
  0.94 mm (pinky 1.66 mm), wrap 254 deg, knuckle row 0.0 deg. The old mace's 36 mm haft fails the same gate,
  the fingers up to 3.8 mm inside it.
- **Crossings** of the new mace with the rider (the fist on its grip left out) and with the horse and its
  caparison: **none** over the idle's 12 phases, cataphract-helper's melee (family A, 18 phases) and both
  deaths (24 phases each).
- **Known:** at game scale the new mace reads darker and slimmer than the old: a dark shaft and a smaller head
  with yellow highlights.
  In this check the new mace rode the old mace's drop in the deaths, so it lands 2 mm into the ground (death A,
  phase 14) and then lies 9 mm above it, both under a pixel at 57.37 px/m. The drop rests the mace on its own
  vertices (`cat_deaths`), so this goes once `build_mace` returns the new mace.

## Commands

From the repository root, one Blender process at a time (`run_blender.ps1`: headless Blender 4.4, `-t 2`,
`--factory-startup`, BelowNormal priority; logs in `gear/_scratch/logs/`).

```powershell
pwsh -File art/cataphract/gear/run_blender.ps1 -Script art/cataphract/gear/prepare_mace.py -Tag prepare
pwsh -File art/cataphract/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend -Script art/cataphract/gear/mace_look.py -Tag look
pwsh -File art/cataphract/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend -Script art/cataphract/gear/mace_look.py -Tag look_melee -ScriptArgs melee
pwsh -File art/cataphract/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend -Script art/cataphract/gear/mace_look.py -Tag look_deaths -ScriptArgs deaths
py -3 art/cataphract/gear/mace_sheet.py
```

`inspect_mace.py` prints the source model's size, axis and profile (read only). For the checks above only,
`prepare_mace.py` with `-ScriptArgs full` writes the undecimated `ornate_mace_full.blend`, and `mace_look.py` with
`-ScriptArgs tune` (and the outfit `-Blend`) renders the roughness trials and the decimation check into
`gear/_scratch/look/`.
