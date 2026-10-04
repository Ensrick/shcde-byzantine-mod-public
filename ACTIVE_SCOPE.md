# Active Byzantine work: Hoplite, Border Rider, custom Lord

> **Historical snapshot (2026-09-26).** Ownership has moved on; see OWNERS.md. [TRACKING.md](TRACKING.md) lists the live records; [CONVENTIONS.md](CONVENTIONS.md) has the current rules.

> **Historical scope snapshot (2026-09-26).** Installation claims below were overtaken by later deploys. See [CURRENT_STATUS.md](CURRENT_STATUS.md) for the receipt-checked 2026-09-27 in-game status and open QA.

The author narrowed this Codex work to these three subjects on 2026-09-26. Claude is handling the other Byzantine units. Work on the Imperial Garrison building and its recruitment panel is coordinated in a separate chat; this repository's preview plugin consumes its verified purchase receipts. Do not treat work on other units in the shared checkout as part of this pass.

## Hoplite

- **Installed candidate:** the exact-identity v0.1.5 preview has the 0.90-scale Archer-matched team-colour main atlas, brown padded short outer skirt, smaller chest arrow, Greek voice DAT, and optional verified-purchase bridge. The 2026-09-26 colour-only update strengthens the team mask to 1.0 and darkens only shield paint RGB; all 1,270 source frames, alpha, shadows, slot mapping, and scale passed offline checks. It awaits in-game colour QA. Ordinary Pikemen must remain unchanged.
- **Separate staged art:** all-facing B4 alert, corrected relaxed rest, verified 256-slot private jog, and verified 120-slot B4 dig atlas pass offline checks. None has been installed. The default staged folders still use the older 0.76 mask, while isolated, checked 1.0-mask candidates for all four tracks are ready under `runtime/preview/out/hoplite_archer_colour_{alert,rest,dig,jog}/`. Promote and install one track only after reviewing it against the main atlas. The jog has no runtime route yet; the dig route is source-complete but needs live dig/fill QA.
- **Still open:** a measured solo/group movement gate for jog; live dig/fill trace; ladder climbing permission and runtime; smoother/longer attacks; helmet shine; victory-button live check. The source-only art and measured routes are in `art/hoplite/REVIEW_2026-09-26.md`, `runtime/preview/HOPLITE_JOG_SPEED_ROUTE.md`, and `runtime/preview/HOPLITE_DIG_RUNTIME_ROUTE.md`.
- **Next live acceptance:** compare one exact-tagged Hoplite with a vanilla Archer under red and blue teams, especially shield brightness and cloth saturation. Place it beside an ordinary Pikeman to check carrier isolation; verify Greek speech, recruitment payment, transformation, and save/load as separate observations. Review each later animation track one at a time. Do not launch the game for this automatically.

## Border Rider

- **Rough source:** mounted ride, idle, shot, melee, ordinary death, and arrow death actions are authored on the shared horse/rider rig. The horse and upper rider use the two native Horse Archer GM layers, with one source shot for both standing and riding.
- **Private art:** 2,848 source frames and both sparse Horse Archer layers pass exact slot, pivot, alpha, page-hash, and native-size checks. The death frames use a larger canvas at unchanged scale. The compact, page-height-trimmed atlases are committed as a staged preview package, not installed. A verified 0.76-strength team mask now covers the rider's pale skirt and sleeves; horse, skin, kit, and all original beauty pixels remain unchanged.
- **Runtime boundary:** only the exact `byzantine:border_rider` Garrison receipt may tag a Horse Archer. Both GM layers must preflight together; ordinary Horse Archers retain their stock art. The rough draft is not installed. Extreme 135°–180° independent aiming turns, a blood pool, and horse-coat variants remain art or live-QA work.

## Custom Lord

- **Rough source:** six actions on the CC0 shared humanoid, an imperial outfit, slim sheath and gorget, and a grounded defeat. The approved atlas camera is 72 px/m at a fixed (128,80) ground pivot. A native-size stock comparison shows the final corpse's core width is comparable to stock, but the fall starts late and the corpse nearly reaches the canvas edge; keep the current scale and pivot. The melee spin needs a full-body motion pass after live QA.
- **Runtime boundary:** a ninth portrait in pregame single-player Options chooses a private appearance for the exact player Lord; the game's Lord grid is hidden during simulation. Four complete custom-AI package keys may select it for exact AI Lords. Native LordType values 0–7 and all stock Lord GM files are untouched. Multiplayer player selection remains stock.
- **Staged, not installed:** the full 1,936-slot private atlas and 60×60 Options portrait pass exact source/pixel/pivot/page checks. The portrait matches raw atlas slot 307 pixel-for-pixel. The source route builds and its focused 95 checks pass. The locked Scribe Options tile now preserves a Byzantine choice, stock portrait hover names remain visible, multiplayer stock choices preserve the saved single-player Byzantine preference, and the installer rejects a Lord portrait without the required body atlas.
- **Still open:** pregame UI, save/load persistence, native Lord appearance trials, AI-key, and animation review. No Lord art is installed.

## Working rule

Use headless Blender only. Do not take over the desktop or launch SHCDE. Keep source, ignored packed outputs, and installed game files distinct. Install and review one visible change at a time, preserving the current Hoplite baseline until the author has judged it. Recheck the game process before any approved local install. The relevant build commands and exact remaining checks are in each subject's README and `runtime/preview` route documents.
