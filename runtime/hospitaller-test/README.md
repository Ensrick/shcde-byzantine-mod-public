# Hospitaller Editor Test R1

## Proposed Appearance Choice (0.1.4)

Not installed. The installed game remains at 0.1.3 with its original black kit.
Templar R1 is a private material review, not a complete gameplay export yet.

The proposed selector is **Options > Player > Military Order**, within the native
scrollable Player page, after the Lord portraits. It is not a HUD control or an
animation audition dropdown. Native Player-panel visibility owns its layout;
multiplayer/lobbies/networked contexts hide it. Live placement/scrolling QA is pending.

The preference is `[Appearance] Outfit = Hospitaller` or `Templar` in
`BepInEx/config/HospitallerTest.cfg`. It is a client-wide appearance preference for
the exact tagged test knights, not a new unit or a change to ordinary Swordsmen.
The same stats, voices, saved identities and automatic action playback remain.

The runtime accepts complete banks at `art/looks/hospitaller/atlas.json`,
`art/looks/hospitaller-black/atlas.json` and `art/looks/templar/atlas.json` under the
owned plugin directory. Their 14 actions, timing, loops, frame counts, cell sizes
and pivots must match the original; page hashes are checked before use. Black
selection uses the native remapped renderer colour, never a hardcoded player ID.
The new Hospitaller banks load as a pair or retain the original. An unavailable
Templar bank disables that menu option without erasing a saved preference or
silently pretending Templar is displayed. The current installer ships only the
original art: extend its reviewed-package manifest when full outfit exports are
approved. Do not copy unreceipted banks into a live installation.

Offline persistence check: build PolicyTests for net481 and pass a fresh config
path as its third argument, after atlas.json and voices.json. This creates only
the isolated test config and never loads Unity/the game. Full native-menu QA and
all-action Templar export remain pending; public redistribution also requires
completing the purchased donor licence record in the military-orders repository.

Separate singleplayer test of the reviewed two-handed foot Hospitaller. The
native Swordsman is the gameplay carrier, not a global sprite/stat replacement.
Ordinary Swordsmen and exact Byzantine Varangians remain their own units.

## Use

In the Map Editor's Troops section, click the separate **Place Hospitaller**
button below the existing **Cheer** button. There is no animation dropdown or
Hospitaller troop tab to locate. The landscape theme button remains unobstructed.
The test takes the editor's current player ownership and normal troop tool controls.
Initial maximum/current HP scale together to preserve wounds; baseline25000
becomes50000. Outgoing melee damage is twice the current Swordsman matrix, composed
after the installed Byzantine balance handler. Native speed, armour, attack-hit
cadence, building damage, non-speech sounds, recruitment mechanics and normal selection labels remain
Swordsman's. No shared carrier defaults or damage rows are written.

Native movement/combat/death state selects the new art automatically.
Five attack clips cycle through successive native attack cycles; each includes
its recovery. A lower native movement-delay tier selects sprint. Walk preserves
three cloth strides and sprint six, including native midpoint frames. Idle units
cycle ready, the approved joined rest transition, relaxed idle and joined return.
Corpses use a fixed final blood/arrow pose and visually disappear after one second
in native corpse state; native corpse cleanup remains the engine's responsibility.

The R1/R1.1 display-only animation auditions were removed at the author's
request in R1.2. Deaths now appear only when native gameplay selects them; they
are not manually forced or repeated. All fourteen banks remain intact. Only
exact test units participate, not ordinary carriers.

## Build And Install

`dotnet build runtime/hospitaller-test/HospitallerTest.csproj -c Release`
builds only this add-on against the installed Script Extender2.12.0 and game DLLs.
`dotnet run --project runtime/hospitaller-test/tests/PolicyTests.csproj -c Release --framework net8.0`
runs pure offline tests, not a Unity/native launch. Passing the installed
`art/atlas.json` path additionally tests the actual runtime parser and all page
hashes/cells. Build the suite with `--framework net481` and run its resulting
`PolicyTests.exe` with that same path to check the installed extender JSON
dependencies in a .NET Framework harness as well.

Production export inputs and source hashes are in
`art/hospitaller/sprites_test_r1/prepare.py`. Generated render, shadow, mask, atlas,
visual review and coverage receipts live under
`D:/CodexArtScratch/hospitaller-game-test-r1`. No live cloth is exported and no
approved scene is saved or edited. The black/white order kit is not team-tinted.

With the game closed, `install.ps1 -DryRun` verifies the frozen atlas/visual review
and game build. Pass `-VoicePath <prepared-foot-voice-folder>` to both installer modes.
`install.ps1` exports/builds committed add-on source, copies only its named folder, preserves
existing DLL witnesses, and writes `installed.json`. It never launches Steam or
the game, passes startup arguments, or rebuilds ByzantineUnits/ByzantinePreview.
`rollback.ps1` moves only the exact receipted test package out of the game's plug-in
tree and restores its previous test-package backup when applicable. It does not
delete saved identities from maps or undo shared carrier/unit art.

## Acceptance And Deferred Work

Source choreography and the prior cloth reviews were author-accepted. Offline
tests verify ID/save-policy, HP/damage arithmetic, UI predicates and native-slot
routing, not an executed native game session. Native-size comparison, mixed
stock/test placement, reload, all menu switches, attack-hit timing, every action
and final in-game appearance remain **pending author testing**. Gameplay attack
timing is compressed to the native Swordsman's cadence; the selector retains
authored timing so these can be distinguished. Residual cloth contacts disclosed
in the accepted scene reviews have not been hidden or claimed collision-free.

Mounted barded horse/lance/shield, Templar colours and the future one-handed
sword/shield foot kit (with separate animations/smaller sheath) are deferred.

## Installed Receipt: 2026-10-04

Installed `HospitallerTest0.1.0` under the game's isolated `BepInEx/plugins/HospitallerTest`
folder. All51 deployed files match their SHA256 receipt;93 pre-existing DLLs and
all14 source scenes are unchanged. The game was closed and was not launched.
The release build has0 warnings/errors; the pure-policy suite passes6527
assertions. All7760 atlas colour/mask cells round-trip byte-exactly with their
original pivots and native cutaway ramp. Visual coverage: all14 eight-facing
five-phase sheets and every exported phase in facings3 and6 (28 chronological
sheets). Large sheets are overview reviews, not new per-triangle contact audits.
Details are in `installed.json` and the D: export/review/verification receipts.

Runtime textures, masks, sprites and materials use rooted references and
`HideAndDontSave`; only the root driver GameObject uses `DontDestroyOnLoad`.
Unity documents that the latter is for root GameObjects/components, not these
asset objects ([Unity API](https://docs.unity3d.com/2021.3/Documentation/ScriptReference/Object.DontDestroyOnLoad.html)).
No existing plug-in's asset lifecycle is changed by this test.

Author check: place test and stock Swordsmen side by side, try all facings,
movement, actual combat, both death types and save/reload. Leave the troop pages and
switch editor menus to verify the controls disappear. These are pending live
checks, not claims that the test has already succeeded in-game.

## R1.1: Missing Control And Standalone Placement

The author's first live R1 attempt found no cross tab. `BepInEx/LogOutput.log`
shows `Invalid Hospitaller atlas manifest` in `Atlas..ctor`, before any UI could
be attached. The installation and pixel checks passed but did not exercise
Unity's native `JsonUtility` deserialization of these add-on DTOs. That is a
failed startup, not an author-navigation issue or successful live placement.

R1.1 replaces that dependency with explicit `JsonDocument` property reads from
the Script Extender's already-installed `System.Text.Json`. The same parser is
compiled into the offline tests and reads the actual installed 14-action atlas,
all7760 cell records and44 page hashes in both net8 and net481 harnesses. Each
passes24265 assertions. It adds the missing Script Extender `info.json` metadata.
These do not claim execution of the game's native renderer or Noesis controls.

Per the author's correction, placement no longer uses `BottomTabs1`, hidden
Bedouin buttons, `BuildMenuGrid`, selected-radio state or tab styles. A separate
`LayoutRoot` panel uses the existing Cheer implementation's coordinate system:
Place Hospitaller at(360,48), selector beneath, outer bounds(356,44,250,68).
Visibility uses the same three editor troop page pairs as Cheer, including the
Byzantine troop page, with no controls on ruins, buildings, frontend or gameplay
menus. It does not change native buttons or Cheer. All14 animation auditions,
exact identities, sprites and2x HP/melee policy are preserved. Any later live
failure must be diagnosed from the log before attributing it to button location.

R1.1 is installed:52 deployed files verified,93 other DLLs unchanged, atlas SHA
unchanged. The previous R1 package is preserved at the backup path in
`installed.json`. Build0 warnings/errors; real installed atlas parser suite24265
assertions on each test target. No game launch or desktop input. Next live startup
and the visible button remain author acceptance work.

## R1.2: Clear Landscape Toggle; No Audition Dropdown

2026-10-05: The author reports small remaining problems and is reviewing death;
do not change death choreography, art or normal playback in this pass. The
existing R1.1 game log confirms successful add-on startup, standalone panel
attachment and exact-tagged placement (native25000HP became50000). It does not
establish acceptance of every animation or menu arrangement.

The landscape control occupies LayoutRoot(360,44,150,27). R1.1's Hospitaller
panel(356,44,250,68) overlapped it. R1.2 shrinks the placement-only panel to
(284,84,164,35), directly below Cheer's(284,44,64,34). Two pure rectangle
regressions test clearance of both complete controls, not just their labels.
No landscape/Cheer code is edited. The dropdown and all display-only audition
overrides are removed. Native state routing, death fall/final-frame mapping and
one-second corpse display are unchanged. The atlas and all source animations
are unchanged; this is not a new death render or approval.

R1.2 build has0 warnings/errors and24267 assertions pass in each test target,
including the actual installed atlas. Updated button placement remains pending
the next author launch; no game launch or desktop input by the agent.

## R1.3: Foot Voices

Use the author's prepared Knight recordings (2026-10-05), unchanged PCM/gain:
six selection, five foot movement, three foot attack, recruitment, dig refusal
and dismissal. Seventeen WAVs, no mounted files. The absent Foot_ATKW1 uses
Foot_ATKW2 temporarily; Moat2/3 reuse the single refusal line. No death, victory,
combat-impact or attack-contact sound is invented or repurposed as speech.

The existing ByzantinePreview speech owner still selects the clicked/first
selected local speaking unit and uses the game's speech channel. The add-on
composes with the public managed ByzantineVoiceApi, checking live exact global
identity/carrier/owner before answering. Original family answers take precedence;
ordinary Swordsmen and Varangians keep their voices. It does not take Sword_
registration from the Varangian, patch native speech code twice, replace stock
WAVs, rebuild either shared plugin or write its configuration. Disposing the
add-on removes the managed adapters and restores the original delegates.

The actual installed voice API passes eleven offline detour/ownership checks,
including 1,000 concurrent resolver pairs and restoration on disposal. The
net8/net481 policy suites additionally validate every WAV/hash, token length,
all mapped speech slots and local exact identity gates. These tests create no
Unity audio, play no speech and do not launch the game. Audible selection/order
and editor recruitment acceptance remain pending the author's normal restart.

Provenance: author-generated ElevenLabs recordings already listed in the main
CREDITS.md. This private local test does not establish public redistribution
rights; plan-tier/date clearance is still outstanding for a public voice build.

The author's subsequent timing/team-colour corrections are separate review work;
see FOLLOW_UP.md. R1.3 changes neither approved art nor attack pacing.

R1.3 is INSTALLED from6f87e43b: all70 package files match their receipt,
including17 recordings and their manifest;93 other DLLs are unchanged. The
R1.2 atlas hash and all existing art file hashes are preserved. The former
package is recoverable at the backup path in installed.json. No game launch or
desktop input; actual audible voice acceptance remains pending the author.

## 0.1.3.3: Deferred Art Loading (staged 2026-11-26)

Startup no longer decodes the art. `Atlas` validates the manifest at LibraryLoaded;
a background thread reads, SHA-256 verifies and decodes the page files; `TestDriver`
uploads one per frame; any draw first completes whatever is outstanding. A failed
check stops the test exactly as a failed startup check did. Log lines:
`Hospitaller art deferred: ...` at startup and `Hospitaller art ready ... ms after
startup: ...` when the last page is uploaded (decoder route, verify time, Unity-thread
upload time and first-use waits). Offline checks and their limits: `tests/StartupArt/README.md`.

## 0.1.3.4: Throughput and First Use (staged 2026-11-27)

0.1.3.3 tied uploads to one per frame, so a loading screen with a handful of frames left the
bank unfinished (no ready line in the G0 run). Two background threads now claim files; every
waiting file is uploaded each frame within a small budget; a draw needs only its own page and
realizes it on the Unity thread when necessary. `tests/StartupArt/MonoBench` times the decoder in
the game's own embedded Mono without launching the game.

## 0.1.4.1: Deferred Loader in the Appearance Line (proposed 2026-12-07)

The 0.1.4 appearance source now carries the installed 0.1.3.4 loader. The original bank
behaves and logs exactly as above. Outfit banks under `art/looks/` (Hospitaller, the
remapped-black Hospitaller and Templar) are each a deferred `Atlas` with their own label
(`Hospitaller outfit art (<look>) deferred/progress/ready`). `AppearanceBank.Pump` loads
them one at a time after the original bank is complete, the selected outfit first; a
draw that needs an outfit page earlier realizes that page only. A failed outfit page
retires that bank (the unified pair together) and the outfit resolves again without
it: Templar falls back to Hospitaller, the pair to the original art. Offline checks:
`tests/StartupArt` (deferred loader, outfit banks) and `tests/PolicyTests.csproj`.
