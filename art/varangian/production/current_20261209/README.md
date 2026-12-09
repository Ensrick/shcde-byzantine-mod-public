# Varangian production preparation

The author approved the darker shield field, five designs and matching
fire-gilded helmet on December 9, 2026. The exact appearance approval is in
`art/varangian/review_tools/round_shield_helmet_r2/AUTHOR_APPROVAL_2026-12-09.json`.

`sources.py` verifies 27 action assignments across 25 unique scenes. It can
also freeze the approved Danish sprint and the two separate sword/shield
adjustments with `--private-only`. `launch.py inventory` reads the first
evaluated frame, assigned body action and visible equipment from each
scene. Production rendering opens the exact scenes without saving them.

## Native art

- The default carrier pack is 1,184 images. It covers all eight Swordsman
  blocks, including the 128 walk in-betweens and the four native facing pairs
  used for idle and cheering.
- The separate ladder pack contains 96 images at prospective slots
  1088–1183. The renderer samples the approved ascent and hides the ladder
  geometry. It emits no ground shadow. Runtime still has to align the
  animation with the ladder displacement on each rung.
- The Danish disease and melee deaths use the same approved early-ragdoll
  action. Disease excludes all blood objects. The initial impact timing is
  retained approximately, then the fall is compressed to the carrier's
  one-shot frame window. The last frame holds the fully settled body.
- The petal wheel and diamond ring retain the original round boss. Chi-Rho,
  crescent and star, and four-disc cross use the bossless board. The diamond
  ring reuses the approved petal shield's paint opening. The nearest diamond
  pigment is 92 mm from the boss in the reference geometry. The R2 UV mask
  limits team tint to the authored paint regions. Fire-gilded uses the
  approved helmet shell and the existing silver-trim material recipe.

`export.py <loadout> <pattern> <finish>` renders and finishes one bank at a
time. Run the working-reserve check on the actual output volume first. The
shared packer performs crop readback in its confined output directory before
the completed atlases move to the owned work folder. `encode.py` then
verifies the Microsoft encoder and shader proof, produces native BC7 page
pairs, and independently decodes and measures every frame against the
source. Keep inputs, frame tables, packed art and failed receipts. Remove
the checked and reproducible frame intermediates after packing.

The first complete bank is Danish axe, steel, with the bossed petal wheel.
The 1,184 carrier entries cover exactly the same slot keys as the installed
carrier table. The project's production manifest reader accepted every
record. The matched 96-frame ladder bank passes separate DDS and
shadow-free checks. These are offline checks on the staged atlas.

## Runtime status

The appearance candidate uses the saved exact global ID to choose one of
five shield designs and a finish. One in seven is the target frequency for
fire-gilded armor, matching the Cataphract configuration. Repaints and load
order use the same ID mapping. Each loadout needs all ten complete carrier
atlases before it uses the variation. Existing editor ghosts use the base
atlas. No separate appearance data goes into the save.
The offline production build passed AbiCheck against Script Extender
2.15.2.0 with no warnings. Its version is still the baseline version, so
the assembly is a development candidate and needs release metadata before
deployment.

The game uses DDS and the live matching DLL receipt is
`runtime/abi/receipts/20261203-184655.json` (Units 0.1.77.11). The older art
installer reads a stale plugin inventory and expects PNG. The authenticated
DDS deployment path needs a scoped current-art bundle. The installed DLL
and native data have not been changed by this batch.
The legacy installer's dry run stopped on the installed `assets/tab_active.png`
inventory entry before reading the new atlas.
`stage_carrier.py` stages the verified default appearance for the maintained
exact-hash installer. Its Danish axe dry run passed on the current install.
Subsequent sprite inspection caught a white blood pool in 32 melee frames.
The staged atlas remains as failure evidence. The production renderer now
preserves diffuse-only material colors when creating the team-mask node
graph. A rebuilt and visually checked atlas needs a new release receipt.
The corrected diamond appearance requires its own qualified banks and the
appearance route. The live silent graphics preflight also stopped for RAM,
with 4.95 GiB available against the runner's 8.50 GiB requirement.

The game carrier has no native ladder, sprint or leisurely fidget action.
The ladder hook precedent is currently Hoplite-specific. The approved
sources remain available for exact-ID state routing and a native
wall-entry, climb, exit and stock-control test. A full appearance load,
movement and death playback, save/reload, and the installed background
launch are still open.
