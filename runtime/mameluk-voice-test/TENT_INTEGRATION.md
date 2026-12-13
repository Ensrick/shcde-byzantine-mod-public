# Arabian tent and editor integration

**0.2.2 installed locally December 13, 2026. Silent startup and paid skirmish passed. Author check pending.**

Each Mameluk draws a saber or lance and scale or lamellar armour. 0.2.1 shipped only
the scale art, so every lamellar draw fell back to scale. 0.2.2 adds the 50 lamellar
tracks (100 in total) and moves the editor button to a tile on the Arabian troop tab.

- Source `1d6a274ac77b88c5c23814f39e5f319ceb12ea9d`, installed DLL
  `3d15fad10dfc144fe8f6e5095086a34b0f253319a523442121bf0b3b582c9421`.
- Offline qualification passed. Whole-install ABI: 34 assemblies, 34 existing warnings.
- `live-022-graphics/run-20261213-083522`: graphics startup PASS, sprites loaded, tile attached.
- `live-022-paid/run-20261213-083721`: S5 PASS on the full build, one 240-gold hire with
  the exact recruit voice route. Batch mode, so no sprites were drawn.
- Rollback receipt: `live-022-install/20261213-083409.json` under the Mameluk core work folder.

Not yet shown: lamellar riders drawn in a match, the tile's position and placement by
click, and audible speech.

# Earlier record: 0.2.1, December 9, 2026

Core build 0.2.1 was installed locally and passed silent graphics startup.

The Steam install received the 50 verified animation tracks, eight-bay panel,
portrait and runtime at 5:05 PM Central on December 9. The build uses the scale
kit and chestnut coat with saber and lance loadouts. The 20 human recordings
match the private masters. The scoped installer verified 355 candidate files
and preserved 5,428 other plugin and config files. Whole-install ABI passed
with 34 assemblies and 34 existing warnings. The installed DLL is
`2f8d4d05783cff3dfd0977bd3d96187991a1e377ee0923c5b36a91cf0b216019` from
`422133b435e36d0b9992010436c7f564e6f8153d`. The rollback receipt is
`live-core-install/20261209-170431.json` under the owned Mameluk core work folder.

`live-core-graphics/run-20261209-170532` tested that exact Steam install.
The game loaded the private animation catalogue and exact identity provider,
reached the menu 16.2 seconds after arming, and recorded 78 Unity Updates and
60 later Present callbacks. It exited normally with zero desktop window hits.
Peak committed job memory was 8.44 GB and game working set 4.03 GB. The
runner verified 5,736 plugin and config hashes. This run had sound disabled.

The follow-up paid skirmish on this exact build is pending. The maintained S5
runner refused before launch on each admission retry. It requires 9.50 GiB
available RAM and measured 7.10 GiB on the last retry. The previously isolated
S5 paid-path proof below used the same recruitment and dialogue implementation
with carrier graphics. No audible playback or live skirmish sprite acceptance
has been recorded.

The author approved Script Extender 2.15.2 and APIShared 0.84.0 for this test.
The coordinated live install completed at 2:03 PM Central with the required
LandscapeAnimals 0.2.3.5 rebuild. Whole-install ABI checked 34 assemblies with
zero errors and 34 existing warnings. Rollback details are in the local
cohort receipt under the owned Mameluk core work directory. The installed
stack passed G0 in `live-G0/run-20261209-142910`. The game reached the menu
19.5 seconds after the harness armed, recorded 81 Unity updates and 60 later
Present-hook callbacks, then exited normally after 51 seconds. Peak job commit
was 8.47 GB and peak game working set was 4.05 GB. The Script Extender captured
a handled null read during startup. The run continued to completion, restored
all changed files and verified the hashes of 5,383 plugin and config files.
The run used the older Mameluk plugin and had sound disabled.

The captured play-session log identifies the installed DLL as `85858369…`. It
loaded the 20-clip bank and bound the voice bridge. The editor button attached,
but the session recorded zero Mameluk identities, custom routes, and native
passthrough decisions. That build identifies units created with its own editor
button. It has no way to identify a recruit from an ordinary tent. The log does
not establish the outcome of a particular editor click or the user's audio mix.
The preserved December 4 S1 rig log does reproduce an editor failure. Both
placements created a unit, but the custom unit did not gain an exact identity.
The new creation path tags units that are still initializing, as well as already
live units, while the dialogue still requires a live local unit. S1 now allows
native creation to settle. The old log lacks the create-state value.

The isolated December 9 S1 run verified that correction in the committed
0.2.0 diagnostic. It created two units through the actual editor placement
handlers and settled one exact Mameluk identity. All 19 selection/order
requests resolved to the actor's lines for that identity and to the stock
route for an ordinary Horse Archer. Unity read all 20 clips with zero PCM
error. The entire S1 run reported 107 passes, no failures and seven optional
skips. It exited normally after 141 seconds and peaked at 10.39 GB committed
and 4.75 GB game working set. The Script Extender recorded a handled startup
null read again. The diagnostic and test harness were removed,
and the rig's original DLL and metadata hashes were verified after rollback.
Evidence is in `rig-voice-S1/run-20261209-143333` and `rig-voice-proof.json`
under the same work directory. S1 disables sound and contains no paid hire.

## Candidate behavior

- Copies the Bedouin row's 69-unit horizontal pitch. The Arabian tent's seven
  portraits, purchase targets and rally controls move together. The eighth slot
  is a Mameluk with a mounted portrait from the source art. The Arabian
  cloth and poles use eight bays while the original floor and ledger stay
  in place. The installed UI selects the local Arabian tent in
  `INSIDE_MERCPOST` (44). The purchase queue can settle after the panel closes.
- Uses a provisional 240-gold price. The SDK checks gold and peasant availability
  and reports the exact paid reservation. Only its global unit ID is added to the
  Mameluk save data. The regular Horse Archer and Border Rider keep their routes.
- Adds the VA recruitment line after payment. The 19 selection/order lines use
  the existing Preview voice bridge through APIShared. The actor's 20 recorded
  clips are unchanged. Playback is still unverified in a real game.
- The two armour and two weapon choices use separate no-repeat pools. A reload
  preserves loadouts and both pools. The previous identity payload is readable;
  the old plugin cannot read newly saved loadouts, so preserve older saves for
  any rollback. The mounted melee-priority controller can read the exact unit.
  Health, attack and defensive balance are still at the carrier's values.

## Export and verification

The first playable catalogue uses one scale-mail appearance and one solid
chestnut coat, with both saber and lance. It retains relaxed and attentive
idle, walk and gallop, both melee sequences per weapon, both deaths, and
eight relative bow directions for standing and riding. The normal game clock
still requests every slot. The core atlas uses a reduced sample schedule with
explicit held slots and both sides of the arrow release edge. The native
release slot retains the nocked pose for its first two simulation ticks.
The armour and horse finish matrix remains deferred.

The light export makes copies of the helmet shell, wrap and shield mesh in
memory, and reduces those three meshes from 536,042 to 96,486 triangles
while retaining original material slots and UV layers. Source rigs, mesh
files and animation keys stay intact. At one rear gallop draw pose,
eight-facing silhouette IoU was 99.81–100% and mean visible premultiplied
RGB error was 1.52–2.64 out of 255. The seven warmed Blender render/save
operations averaged 0.78 seconds versus 1.22 previously. The full eight-view
pilot was 25.78 versus 25.30 seconds including cold setup and proxy creation.
The broad initial attempt also spent several minutes simplifying another
asset before drawing a frame. The recipe is now limited to the compared
rigid parts. [Blender 4.4 Decimate Modifier](https://docs.blender.org/manual/en/4.4/modeling/modifiers/generate/decimate.html)

Render a private core bank using `export_bank.py --core` with the same
path arguments required by the full bank. Use `--only` or `--max-new`
to bound work under the existing memory guard. The release uses
`release.py --core` and requires all 50 tracks, the portrait and the
eight-bay tent texture. The core verifier keeps the phase counts intact
and checks the matching source atlas rectangles for skipped samples.

`export_bank.py` replays the hash-pinned private scenes and accepts `--only`
for bounded actions. Run it with the repository, private design checkout,
preserved art, Blender executable and an owned `_work` directory. It exports one
track at a time, writes checksums for completed frames and packs eight directions
into palette-mask and colour atlases. Interrupted runs resume only from matching
source, recipe and frame checksums. Raw files are removed after atlas readback.

The original full-quality scale/saber idles produced 512 frame readbacks, team
coverage and geometric ground shadows. Each took about 15 minutes with a
single Blender worker. The first attentive attempt reached the 5 GiB available
RAM floor. Its retry completed after memory recovered and reused the verified
checkpoints. The December 9 core bank qualified all 50 tracks, including both
weapons and both independently clocked bow layers.

`--team-aov` reads the model-authored team mask from a Cycles custom value pass
alongside the ordinary colour render. The eight-facing rear-aim draw sample
took 30.05 seconds, down from 44.83 seconds for the same inputs and two passes.
Its colour bytes were identical and its team weights differed by at most two
out of 255. The packed idle sample also kept exact colour, alpha and atlas
coordinates. Transparent pixels carried no team weight. These timings cover
one eight-facing pose each. [Blender 4.4 render passes](https://docs.blender.org/manual/en/4.4/render/layers/passes.html)

The game selects the horse's gait from the lower native slot and the rider's
shot and relative aim from the upper slot. The exporter uses the R116 native
face partition, projects a pelvis anchor for each frame and packs the ground
shadow with the horse and lower body. The game translates the upper sprite by
the difference between the two anchors. At the same native pose and gait, the
rear-aim layer test across eight facings rejoined within about 0.1/255 mean
premultiplied RGB error from a full render. A few seam pixels differed more.
The complete scale/lance aim-6 upper bank rendered 256 frames in 521 seconds
and passed packed readback. A nine-field atlas row initially hit the old
seven-field readback parser. The parser was corrected and repacked the verified
source frames without rerendering.

The matching lower bank rendered and packed 256 frames in all eight facings.
The two banks allow 8,192 shot/gait/facing combinations within this one aim.
At the measured draw pose, the saved anchors agree with the native Blender
pelvis to within 0.000005 sprite pixels. The pelvis also rotates up to 12.22°
during the reference gallop. Shift alone only matched 36–68% upper-silhouette
intersection over union across the eight facings. A 2D rotation projection
helped seven facings and reduced agreement in the remaining one. A second
diagnostic stabilizes the complete upper pose around the pelvis in 3D,
including the bow, string, arrow, lance and sling. For the same phase pair it
raised overlap to 82–96% with the source upper layer shifted by its anchor.
The first comparison excluded the saddle join. A subsequent light-mesh test
compared four shot phases across eight facings at the most pitched gallop
sample. The translated upper over the shared lower had 95.42–99.77% waist
silhouette overlap against a full render with a stabilized torso, versus
87.03–98.24% against the original gallop pose. The in-memory stabilization
keeps hold of the bow and changes the carried lance angle relative to the
horse. Both controls and all 32 comparisons are in `steady_seat_pilot`.
Standing shots have a constant pelvis transform in the source cache. The
in-game riding split remains an approximation that needs a playback check.

The lower packer now stamps each ordered integer shadow triangle only once.
The eight test facings for one actual riding phase gave identical shadow pixels
and took 4.04 seconds versus 10.13 seconds using the prior polygon loop. The
standing pilot's entire packed colour page, mask page and frame table also
matched the old path byte for byte.

The current base catalogue defines 100 tracks across four armour/weapon
loadouts. Seven actions in each loadout use a full sprite. Standing and riding
bow actions each use eight independent upper aim tracks and one shared lower
track. The approved solid chestnut material now binds to the actual baked horse
surface for both shooting modes. The older idle checkpoints predate that
binding proof. Full coverage of white, chestnut, dark brown, black and grey,
plus the R118 armour finishes and trim, is still open. The R118 private scene
library preserves those material choices for export.

### Comparison with the expansion units

The SHC2 Ranger started with a 1,852-triangle game mesh, matching donor
motions and texture UVs. Its early 280-frame colour/mask export took 97 seconds.
The complete Ranger candidate logged 1,232 animation entries, 1,094 unique
render outputs and 15 minutes 19 seconds with four CPU threads, 64 samples and
mostly 256-pixel canvases. Another full Ranger run took about 28 minutes.
The Stronghold 2 Hobilar is a better mounted reference. Its five primary
Blender job logs total 60 minutes 18 seconds for 944 unique poses, before
finishing. Exact matching poses filled 2,080 game names.
[Ranger source inventory](../../../ranger-sprite-prototype/ASSET_PROGRESS.md) · [Hobilar exact pose plan](../../../ranger-sprite-prototype/HOBILAR_KNIGHT_TARGET_RENDER.md)

The Mameluk catalogue originally requested 24,640 frame slots, including
16,384 upper-body shooting slots. There are four armour/weapon loadouts and
eight relative bow aims per movement mode. It uses one CPU render thread.
The sampled lower-layer stencil projects about 821,000 triangles. Actual
Blender render/save took 492 of 632 seconds in the first lower bank and 391
of 521 seconds in the upper bank. Lower-bank packing added about five minutes
with the old triangle loop. The heavier character and materials and the number
of output poses dominate. Reducing ray samples alone leaves scene setup and
shadow processing intact.

Take exact pose reuse from the Hobilar exporter. Lower shooting slots that
resolve to the same source gait, at the same facing and fixed shot/loadout,
now share one render and one atlas rectangle. The upper-body tracks remain
separate while the shot pose itself changes. The measured lower bank has
64 distinct packed results across 256 scheduled slots. The exporter uses
72 renders and 184 aliases. It keeps a separate source sample at the gait
closure because its source rider pose data differs even though the final
lower-layer pixels match. Blender time fell from 632 to 152 seconds. The new
render-and-pack took 202 seconds in total, down from about 15 minutes 34 seconds
with the old render and triangle loop. All 256 decoded colour/mask crops,
pivots and anchors matched the prior bank exactly. The atlas went from five
colour/mask pairs to two. This benchmark covers one lower layer.

For the next larger speed gain,
benchmark a sprite-specific simplified asset copy with baked detail and the
same poses/masks, or batch the eight views with shared scene setup. Compare
the full in-motion quality and resource use before changing the renderer.
Keep the first playable build separate from the full optional palette matrix.

The current candidate compiles. Its 1,103 offline checks cover recording routes,
save/load, appearance pools, all 64 bearing combinations for each shooting mode
and independent progression of both clocks. All 20 decoded recordings match
the private masters. The installed XAML and Preview/SDK metadata contracts pass
on both stacks. The candidate ABI check passed against SE 2.15.2 with zero
warnings. The earlier live log shows APIShared 0.73.4 supplying the voice
dispatcher. The silence was observed with zero registered Mameluk identities,
despite successful bank and bridge registration. A shared dependency upgrade
alone does not fix that. Paid reservation and voice routing passed separately
on the isolated skirmish below. Interactive input, custom in-game sprites and
audible speech remain to be verified.

Earlier S1 attempts were refused for 9.38 and 8.47 GiB available RAM against
9.50 GiB required, or because Steam was closed. December 9 resumed with Steam
running and paused the art export while verifying the game. The melee render
reused its 141 completed, checksummed frames on restart.

## Release gates

The release script requires all atlas tracks before producing a local bundle.
Validate cross-gait compositing and review balance in a skirmish. The original
wrap and costume remain in the private source scenes. A distributable build
also requires licence evidence for the downloaded helmet wrap.
Script Extender 2.15.2 and APIShared 0.84.0 are now installed on both the
live installation and the isolated rig. [Script Extender 2.15.2](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/v2.15.2) · [APIShared releases](https://github.com/SHCDE-APIShared/APIShared/releases)

Build from a commit, use the scoped install transaction, then verify
G0 startup and the actual recruitment path. `check_log.py --paid` requires the
eight controls, exact paid ID, actual clip readback, custom sprite assignment and
a routed line. Silent checks cannot establish what the user hears in play.

The batch paid-hire probe activates only in the maintained S5 skirmish and
only if `mameluk-paid-probe.txt` in that run's evidence directory contains its
exact `BYZ_SELFTEST_RUN` token before the plugin starts. It requests at most
one native Arabian tent when the test map has none, sets the test map's
managed selection and calls the native panel setup. It then calls the same
submission method as the eighth button. The SDK's paid reservation, carrier
conversion and shipped voice lookup are exercised. An isolated diagnostic may
omit the sprite catalogue to test the purchase while the atlases export; it
uses carrier graphics and has no combat override. Batch mode disables actual
sound and may not report camera visibility. `check_log.py --paid-batch`
verifies the shared reservation, decoded clip and paid unit voice route.
Use the full graphics and paid log checks separately.

The isolated test in `rig-paid-S5/run-20261209-152541` verified the real eight
controls at 69-unit pitch, a 240-gold native reservation from owned tent 5/965,
and settled recruit 1/981. The paid recruit decoded `MamelukRider_Recruit1.wav`
and routed the native Ahorse selection request to `MamelukRider_S1.wav` for
that same global ID. `check_log.py --paid-batch` passed. The enclosing stock
stress run was incomplete because its unrelated mass-movement verdict was
unmeasured. The game exited normally after 128 seconds, with 9.93 GB peak job
commit and a 4.74 GB peak game working set. The four diagnostic files were
rolled back, the original DLL and metadata hashes matched, and the rig again
passed ABI with 35 assemblies and 34 existing warnings.
