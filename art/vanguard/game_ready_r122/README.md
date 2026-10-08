# Vanguard R122 scoped game export

The author asked to proceed with approved melee, team-colour previews and Cheer
while corrected digging remains blocked. This is a partial current-model update,
not a claim that every approved animation has been exported or accepted in-game.

`plan.json` pins the frozen R49 thrust, R53 overhead, R69 passing cut and R119
celebration. R119/R120 victory and the three melee actions were previously
approved; this export changes neither joint poses nor attachments. R69's old
CURRENT_REVIEW prose still says pending, whereas GAME_STATE_CHECKLIST records the
later powered-cut approval and the conversation accepts it with “Great!”.

Render the saved scenes directly: the runtime consumes 2D pixels, so no 66-to70
rig migration is needed for these actions. This does **not** complete a reusable
native-rig retarget. The camera, scale, lighting and geometric ground shadows use
`art/hoplite/sprites/sprite_config.json`. Source files are never saved. Neutral
R13 team images replace red preview images in memory. R69/R119 may have discarded
unused neutral images: recover them from frozen R49, verifying their paired red
sample images pixel-for-pixel before use. Masks come from material assignments,
including authored strength0.94, without another global0.76 attenuation.

## Reproduce

Headless Blender4.4, `-b -t2 --factory-startup --python-exit-code1 --python`
`art/vanguard/game_ready_r122/render.py -- --group GROUP` for thrust, overhead,
passing_cut, cheer. Run `art/hoplite/sprites/finish_sprites.py` against the plan's
output/raw and output/frames for each group. Run `preview.py`, then `pack.py`.
All heavyweight pixels live under the external output directory in plan.json.
Packer copies old pages byte-for-byte, replaces only native512–767 and appends
private3200–3551. All608 new crops must round-trip; all120 dig rows remain exact.

Run `build.py` with system Python after committing the owned delta. It copies
the **actual installed**0.1.55 source snapshot, applies only the committed
Vanguard patch, bumps isolated metadata to0.1.56 and builds both production
projects. The compiled check compares all unrelated methods/types, normalizing
only release version and Roslyn static-constructor lambda ordinal. It also
exercises native phase/facing, missing-bank fallback, idle preservation and Cheer
termination, and verifies production hook calls and exact-identity gates.
Run `install.py` to stage/full-check and install if the game is closed; it never
launches the game. Backups and receipt record the precise installed scope.

## Routing and limits

Native Skirmisher melee sequence A/B/B becomes thrust/overhead/passing cut by
reading its existing counter (+0x37C), only for a live tagged Vanguard. No native
code patch, damage/event/AI write or stock Skirmisher replacement. Each16-pose
attack keeps the native64-update1.6-second cadence; R69's2.2-second source is
compressed. R49 skips the windup/extension holds and retains complete recovery.
Building attack retains the existing first-block mapping and faster cadence.
Cheer uses28 complete poses over140 updates (3.5seconds) in every facing. Native
celebrate is state-gated to the same private bank; ordinary idles remain untouched.

Walk, sprint, climb, idles, throw and deaths remain their installed versions in
this scoped update; their approved current-model exports are separate work.
Corrected digging remains blocked. In-game acceptance requires the author's
review of melee timing, celebration completion/rest transition and team colour.

## Installation evidence

INSTALLED2026-10-08 at06:21, version0.1.56, source06a96a26. See the frozen
`install_receipt.json`, `compiled_scope.json` and `atlas_audit.json` here.
11,408 route cases;828 unrelated methods/173 type layouts;407 production checks
both staged and installed.157 unrelated owned files and4045 external files
hash-preserved. All608 new pixels/masks round-trip and3288 old entries, including
120 dig frames, are exact. Review assets are in `review/`.

The first **offline** preflight rejected the old3195-max test and stale manifest
team-pixel count before any game writes. Fix06a96a26 retains strict legacy idle
clip bounds, admits the new private maximum and recounts all mask pages. Its
failed log remains at the external output's `preflight_failed_v1.log`; this is
not an in-game failure or a claim of author acceptance.

Author test list: place Vanguards on red/blue teams; observe repeated melee for
thrust/overhead/passing cut and recovery; trigger developer Cheer in different
facings, verify the complete gesture and return to idle. Ordinary Skirmishers
should still look and behave as before. No game launch or desktop use occurred.
