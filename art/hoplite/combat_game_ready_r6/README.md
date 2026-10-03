# Approved Hoplite combat: R3 double pokes and R6 overhead

The author approved the R3 low/high double pokes (`9c51df6`), then the R6
overhead return (`5107489`, verdict recorded at `2c2cf69`), and requested an
installation for live verification. Keep the overhead's 125 ms preparation,
200 ms strike and 400 ms recovery. Render all three aims, eight directions,
seven shield patterns and both beard appearances through the existing 64-sample
Cycles production renderer: 32,256 unique sprites.

A separate `body_pikeman_combat` track preserves the installed R2 attack track
for building attacks. All existing movement, climb, death, main sprites, stable
appearance choices and audio banks stay byte-identical. The loader preflights
the entire fourteen-appearance combat package before allocating its textures.

The old four native passes total132 updates, while the approved motion totals148.
The private runtime adds eight terminal recovery updates to each long native
pass of an exact tagged Hoplite. It forwards the audited no-argument
`PikemanUpdate` function at RVA0x145030 with its valid noncontact table entry14,
restores terminal counter15, then releases the native transition after eight
simulation updates. The new pass's last-clock is rebased to prevent skipping its
initial poses. Native cancellation/target/state changes win immediately.
Ordinary Pikemen, building attacks and multiplayer never enter this route.

Low double45 + overhead29 + high double45 + overhead29 =148 updates /3.7 seconds
at40 Hz. Original counter3 damage opportunities occur at cycle updates9,30,83,104;
damage amounts and formulas remain native. Repeated damage opportunities are
about10.8% less frequent than the old3.3-second schedule. This is the timing cost
of preserving the approved return, not a visual compression hidden in export.
The extra overhead is cosmetic and adds no damage. Its contact cue at58/132 uses
the existing sixteen-clip shared, visibility/channel-gated spear shuffle.
Native damage/kill audio handling and every voice/sound bank are retained.

`freeze_runtime.py` verifies the installed spear-audio R3 snapshot against its
source hashes and installed DLL. `runtime_patch/` changes four existing sources
and adds two runtime classes; `apply_runtime.py` proves the other39 source files
remain identical. Other chats' working-tree runtime changes are outside this build.
The live entry guard refuses another mod's inline patch and pins the complete
native function hash and unit layout. These checks do not prove live detour behavior.

Reproduce: headless Blender `prepare.py`, Python `run.py`, `prefinish.py` and
`package.py --prefinished`; Blender `check_poses.py` and Python
`check_transitions.py`. Freeze/apply runtime, run `check_native.py`, build the
isolated Release project, then `check_runtime.ps1`, `test_installer.ps1`,
`install.ps1 -DryRun`, `install.ps1` with the game closed.

Validation covers288 actual exported poses,12 guard transitions, the native
function/tables, all148 mapped ticks/directions/aims, uint-clock wrap, an independent
counter/terminal model, complete sprites/masks/pivots/inventory and transaction
rollback. It does not establish continuous collision freedom, live native-hook
operation, interrupted combat or multiplayer support. Installation gets a scoped
backup and `rollback.ps1`; the game is never launched by this workflow.
