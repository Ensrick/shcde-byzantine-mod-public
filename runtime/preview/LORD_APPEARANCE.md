# Exact Byzantine Lord appearance route

> **Deployment update (2026-09-27):** The private Lord atlas and Options portrait are installed in ByzantinePreview 0.1.8 and loaded at startup. The newer gilded-helmet output remains staged; player selection and save/load still need live QA. See [CURRENT_STATUS.md](../../CURRENT_STATUS.md). The older "not installed" text in the build history below describes the earlier candidate.

The Lord carrier analysis in
[CARRIER_LORD.md](../../art/hoplite/CARRIER_LORD.md) shows why a ninth native
LordType value is unsafe: the engine's appearance switch recognizes only 0-7
and rewrites the Lord GM file on every update. It also shows that all eight
native Lord GM files use the same 1,936-slot layout. This route keeps LordType
within the stock 0-7 range and draws the private Byzantine atlas for one exact
Lord unit after the stock draw. The Byzantine player choice uses native
Crusader LordType 0 as its building style.

## Guarded runtime route

- [LordAppearanceRoute.cs](src/LordAppearanceRoute.cs) records a player choice
  and tags only a matching CHIMP_TYPE_LORD global ID. Each read rechecks unit
  type, global ID and owner under the engine lock, so a reused native slot or
  pooled renderer cannot inherit the appearance. Its private map-save chunk
  persists tags. A missing chunk clears them; malformed data is rejected
  before changing live tags.
- [LordAppearanceData.cs](src/LordAppearanceData.cs) holds the exact AI keys,
  native Lord GM allowlist, complete 1,936-frame atlas contract, and deterministic
  save codec. Its focused offline checks run with
  `dotnet run --project runtime/preview/lord-checks/LordChecks.csproj -c Release`.
- [LordOptionsSelector.cs](src/LordOptionsSelector.cs) adds a ninth
  **Byzantine** 60×60 button in the unused centre cell of the existing Options
  Lord portrait grid. Its image is cropped from our own native-size Lord sprite;
  `BYZ` text is the fallback if the portrait is absent. The game shows this
  grid in pregame single-player Options and collapses it while a simulation is
  running. Clicking the tile first applies the game's normal Crusader choice,
  which saves and sends LordType 0, then saves the BepInEx Byzantine appearance
  preference for the next Lord creation. A saved game's exact Lord tag is
  persisted separately. A
  successful click on any of the eight native Lord choices clears the private
  choice after the game's usual LordType action. The button is hidden in
  multiplayer until appearance choice can be synchronized across clients.
  The installed XAML leaves the centre of the second row open at the chosen
  position; its Noesis styling still needs visual review in game.

  In the installed Script Extender 2.10.4 UI, the parent grid binds to
  `OptionsMPLordVis`. `HUD_Options` collapses it when `SimRunning` or the
  multiplayer Options screen is active. The native portraits send the eight
  hover-name commands on `MouseEnter` and `-1000` on `MouseLeave`.

  The native Scribe tile is locked until newsletter signup. Opening its signup
  prompt does not change LordType and must leave a Byzantine choice selected;
  selecting Scribe after unlock clears the private choice like the other tiles.
  An internal Crusader command from the Byzantine tile is guarded so it does
  not clear the Byzantine preference. A direct player click on Crusader does
  clear it. A Byzantine preference left by an older profile is reconciled to
  LordType 0 in the frontend before a new single-player map starts. While
  Byzantine is selected, the underlying Crusader portrait uses its normal
  border so the Options page shows one selected portrait.
- The game's `HUD_Buildings` and `HUD_Main` logic branches on native
  `lord_Type`: Arabic types 1 and 6 and Bedouin types 2 and 7 show mosque names,
  sketches and tooltips. Crusader type 0 uses church/cathedral content, as do
  the other non-Arabic stock types 3-5. The private sprite route changes only
  the chosen Lord's appearance; type 0 for Byzantine keeps cathedral buildings
  while retaining the existing Arabic/Bedouin choices.
- [PreviewPlugin.cs](src/PreviewPlugin.cs), [PreviewArt.cs](src/PreviewArt.cs)
  and [SpriteSwap.cs](src/SpriteSwap.cs) load the Lord atlas only after a
  complete-table preflight, and keep it separate from the carrier-wide GM
  art table. After the stock draw, only a renderer bound to an exact Lord
  global ID may use it. Startup verifies the Script Extender names and values
  of all eight native Lord GM files. Pooled visuals get a native-frame restore, and a
  periodic read handles late custom-AI registration. Missing art or a failed
  route leaves the eight native choices in place.
- The four AI identities use the complete, case-insensitive Script Extender
  registration names below. AI packages must register under these exact
  keys; matching a display name or a substring is intentionally insufficient.

| Character | Full custom-Lord key |
|---|---|
| Isaac II Angelos | `Byzantine_Isaac_II_Angelos` |
| The Logothete | `Byzantine_Logothete` |
| The Strategos | `Byzantine_Strategos` |
| Alexios I Komnenos | `Byzantine_Alexios_I_Komnenos` |

The game sets the local custom lord's internal `lordName` from its package
folder name, so these are folder-safe names, not display names. A workshop
package prefixes this name with its workshop ID and a backslash; this draft
intentionally does not guess that prefix. A separate exact workshop mapping
must be added when those published package IDs exist.

The Script Extender's `GetCustomAILordNameByPlayerId` resolves the active
skirmish/multiplayer AI-slot name. The route also requires the slot to be AI
controlled and that complete name to be registered. When a saved AI tag no longer names
the same character, its stock Lord art is shown. If the AI metadata appears
after the native Lord creation event, the next exact-identity read adds that
AI tag once the complete key is registered. A player tag is never inferred
from profile preference during this late read.

## Local build and package status

The code compiles and is connected. The complete 1,936-frame private atlas and
60×60 Options portrait are staged under `runtime/preview/out/units/Lord/` for
the optional local preview package. They have not been installed or tested in
game. The existing Lord entry in PreviewCatalog remains disabled as a
carrier-wide route.

`install.ps1` defaults to Hoplite, with an optional `-Units Hoplite,Lord` path
after the Lord atlas and portrait are built. The installer requires the complete
`body_lord` atlas as well as the portrait before changing the installed plugin.
No live install or game launch was used for this draft. Under `[Lord]`, the config entries are
`PrivateAppearance=true` and `PlayerByzantineAppearance=false`; the
Options tile controls the latter. An incomplete atlas or disabled private
appearance suppresses the tile and never redirects stock Lords.

Build and validate the model and atlas as described in
[art/lord/README.md](../../art/lord/README.md). The offline Lord policy checks
run with `dotnet run --project runtime/preview/lord-checks/LordChecks.csproj -c Release`.
The shared preview checks validate page hashes and exact Lord slot completeness
whenever the local output folder exists. The packed candidate passed the
all-frame alpha, pivot and pixel audit, 95 Lord policy checks, and shared
PreviewChecks. The death block's tighter 123 px maximum width versus the
stock 153 px is a rough-art difference, not a missing frame.

The Options route preserves stock portrait hover names while Byzantine is selected;
leaving a stock portrait restores the Byzantine label. A successful stock choice
clears the private choice only in single-player. Multiplayer keeps its stock Lord
selection and does not erase the saved single-player Byzantine preference. The
internal exact-ID refresh can restyle a live single-player Lord if an internal
caller changes the choice, but the native Options page does not expose its Lord
grid during a running simulation.

After an author-approved install, confirm the log reports the complete 1,936-frame
Lord route, then run this local in-game QA sequence:

1. Before starting a single-player match, open Options and inspect the 60×60
   ninth tile and selection styling. Hover all eight stock portraits: their names
   should appear, then Byzantine should return on pointer leave. Clicking the
   locked Scribe tile should open its prompt without clearing Byzantine. Choose
   Arabic or Bedouin, then Byzantine: the next match should offer cathedrals.
   Directly choose Arabic or Bedouin again and confirm their mosque names and
   sketches return.
2. In separate pregame trials, choose each available native Lord type 0–7 and
   then the Byzantine tile before starting the match. Unlock Scribe before its
   native-type trial; otherwise use its locked-prompt test in step 1. With a
   stock AI Lord present, only the player's exact Lord should use private art.
   Inspect movement, guard, greeting, melee, and death at game size, including
   scale and ground pivot.
   In running-game Options the native Lord grid and ninth tile should be absent.
3. Start a match with Byzantine selected and save it. Return to the frontend,
   choose a native Lord, then reload that save: its exact tagged Lord should
   return Byzantine. In a separate stock-Lord match, save, return to the
   frontend and choose Byzantine, then reload: the stock save should stay stock.
   A fresh map must not inherit either previous Lord's global ID.
4. Register each of the four exact local AI keys above alongside an unrelated stock
   AI and verify only the matching AI Lords draw private art through save/reload.
   A different key must retain stock art. The current route does not infer workshop
   prefixes.
5. Open multiplayer Options: the native Lord grid and Byzantine tile should
   both be absent. Return to pregame single-player Options and confirm the
   Byzantine preference is still selected. If another multiplayer UI path
   exposes a native Lord command, it must not clear that preference.

The Lord atlas and UI changes remain staged, not installed or live-approved.
The [carrier analysis](../../art/hoplite/CARRIER_LORD.md) also lists game-mode
observations to confirm with a read-only trace.

Multiplayer player selection remains stock until an explicit synchronized
choice message exists. A profile's Byzantine preference remains stored but
does not alter a multiplayer player Lord. AI Lord selection can still use this
route if every peer has the same registered AI package and atlas; otherwise
the local renderer falls back to stock. Campaign Lord appearance also falls
back to stock unless the exact Lord identity was chosen through this route.
