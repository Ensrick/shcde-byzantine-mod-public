# Static 2D art: stockpile piles, armory displays, icons, buttons

**Author direction, 2026-12-10:** static 2D art for this project and its companions (Naval, Landscape,
APIShared custom goods) is made with the **`shc-nanobanana-assets`** skill. Examples are goods piles in the
stockpile, weapons and armour in the armory, granary food, goods icons, build-menu buttons and building tiles.
Animated units are not covered: they stay on the 3D pipeline in [ART_PROCESS.md](ART_PROCESS.md).

The skill was contributed by CrynCara and is installed for Claude Code at
`%USERPROFILE%\.claude\skills\shc-nanobanana-assets\`. Its `SKILL.md` has the method and workflow, and its
"Local notes" section has this machine's setup state. `references/formats.md` has the game's sprite groups,
image numbers and atlas format. Other agents can run its Python scripts directly.

## How it works

1. Nano Banana (Google's Gemini image model) paints a draft on a magenta background, as an edit of a
   size template rather than a free invention.
2. The scripts key out the magenta, scale the result to game size and pack an `atlas.png` + `atlas.json`.
3. That atlas goes into the Script Extender's `Override/Atlas/<group>/` or into a plugin that draws it itself.

Stockpile images line up with APIShared's native storage: `tile_goods` image = (code - 1) * 4 + 1,
the same math as `StockpileMarker`.

## Rules for this repository

- **Paid images:** every image costs the author money (about $0.034 each, December 2026). Before a batch,
  give the image count and price and wait for a yes, unless the author has set a budget.
- **The API key is the author's:** `GEMINI_API_KEY` is set by the author (SETUP.md steps 4-5). Agents never ask for,
  print or store it.
- **Game art is a template only.** Firefly refused permission to use its assets (2026-09-24).
  - Extracted sprites, size templates and `_check*` images never go into git, an atlas, a review package
    or a release. Only newly generated pixels ship.
  - Sending a template to Google uploads it: tell the author once per project.
- **No-AI-licensed models stay out of the references.** Several models in [../CREDITS.md](../CREDITS.md)
  are under CGTrader's "No AI" licence. Do not send renders containing them to Nano Banana as references
  until that licence's text has been checked for this use.
- **Shipped assets** get a CREDITS.md line naming Nano Banana and the model ID from the draft's `.json`.
  Label them as AI art where the mod site asks for it.
- **The author reviews drafts** before conversion and judges the result in game. A `_check*` sheet
  is not acceptance.
- **Storage:** drafts are disposable review media under the global storage rules
  (`C:\CodexArtReviews\<project>-<review>` by default). Do not use Downloads for scratch.

## Not measured yet

- **Armory:** the sprite group, first image and stage count of the armory's weapon and armour displays.
  Before the first armory asset, extract candidate groups with the skill's `extract_sprites.py` (needs
  UnityPy), find the frames by looking and add them to the skill's `references/formats.md`. Do not
  assume they behave like stockpile fill levels.
