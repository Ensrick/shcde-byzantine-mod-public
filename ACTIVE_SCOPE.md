# Active Byzantine work: Hoplite, Border Rider, custom Lord

The author narrowed this Codex work to these three subjects on 2026-09-26. Claude is handling the other Byzantine units. Work on the Imperial Garrison building and its recruitment panel is coordinated in a separate chat; this repository's preview plugin consumes its verified purchase receipts. Do not treat work on other units in the shared checkout as part of this pass.

## Hoplite

- **Installed candidate:** the exact-identity v0.1.5 preview has the 0.90-scale, subdued team-colour main atlas, brown padded short outer skirt, smaller chest arrow, Greek voice DAT, and optional verified-purchase bridge. It is not yet accepted in game. Ordinary Pikemen must remain unchanged.
- **Separate staged art:** all-facing B4 alert and corrected relaxed rest atlases have strict offline checks, but have not been installed. The installer can select each track independently after the baseline is reviewed.
- **Still open:** native-size jog atlas and a measured solo/group movement gate; B4 dig correction; ladder climbing permission and art; smoother/longer attacks; helmet shine; victory-button live check. The source-only art and measured routes are in `art/hoplite/REVIEW_2026-09-26.md` and `runtime/preview/HOPLITE_JOG_SPEED_ROUTE.md`.
- **Next live acceptance:** place one tagged Hoplite beside an ordinary Pikeman; verify graphics, team colours, Greek speech, recruitment payment, transformation, and save/load. Review each later animation track one at a time. Do not launch the game for this automatically.

## Border Rider

- **Rough source:** mounted ride, idle, shot, melee, ordinary death, and arrow death actions are authored on the shared horse/rider rig. The horse and upper rider use the two native Horse Archer GM layers, with one source shot for both standing and riding.
- **Private art:** 2,848 source frames have been rendered. The death sequences are being corrected for canvas-edge clipping without changing the living-unit camera scale. The two complete packed atlases, exact slot/pivot/hash checks, and native-size review must pass before staging.
- **Runtime boundary:** only the exact `byzantine:border_rider` Garrison receipt may tag a Horse Archer. Both GM layers must preflight together; ordinary Horse Archers retain their stock art. The rough draft is not installed. Horse-coat and team-colour variants remain future art work.

## Custom Lord

- **Rough source:** six actions on the CC0 shared humanoid, an imperial outfit, slim sheath and gorget, and a grounded defeat. The approved atlas camera is 72 px/m at a fixed (128,80) ground pivot.
- **Runtime boundary:** a ninth Options portrait chooses a private appearance for the exact player Lord; four complete custom-AI package keys may select it for exact AI Lords. Native LordType values 0–7 and all stock Lord GM files are untouched. Multiplayer player selection remains stock.
- **Still open:** full 1,936-slot private atlas, portrait, strict pack/loader checks, optional staging, and live UI/save-load/AI review. The source route builds and its focused 85 checks pass; no Lord art is installed.

## Working rule

Use headless Blender only. Do not take over the desktop or launch SHCDE. Keep source, ignored packed outputs, and installed game files distinct. Install and review one visible change at a time, preserving the current Hoplite baseline until the author has judged it. Recheck the game process before any approved local install. The relevant build commands and exact remaining checks are in each subject's README and `runtime/preview` route documents.
