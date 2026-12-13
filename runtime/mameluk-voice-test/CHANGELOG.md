## 0.2.2 (2026-12-13)

- Map Editor: the Mameluk is now a tile on the Arabian troop tab, right of the
  stock Arabian units, with his portrait and the stock tile style. The separate
  "Place Mameluk" button is gone. Placement and saved identities are unchanged.
- Add the lamellar armour as the second visual variant. Until now only the scale
  kit was exported, so every rider who rolled lamellar was drawn in scale.
  `export_bank.py --core --lamellar` and `release.py --core --lamellar` render
  and ship both kits.

## 0.2.1 (2026-12-09)

- Fit the Mameluk and the seven ordinary recruits into an eight-bay Arabian
  tent. Use the Bedouin pitch and the Arabian tent cloth and ledger artwork.
- Render a lighter scale kit for the first playable bank, with a solid chestnut
  horse and both weapons. Hold selected game slots on exact sampled source
  poses, keeping the visible arrow release and grounded death endpoints.
- Route the actor's recordings through the exact paid identity. Ordinary
  Horse Archer speech keeps its established route. Gameplay verification pending.
- Keep the nocked arrow through the first two ticks of the native release slot
  while the horse's gait advances on its own clock.

## 0.1.0.1 (2026-11-26)

- Add info.json: GUID MamelukVoiceTest (the BepInEx GUID), NetworkMode 0 (Clientside),
  approved by the author on 2026-11-26 ("Yes, add NetworkMode 0"). The Script Extender
  stops logging "Mod has no info.json" for this folder, and multiplayer lobbies list the
  plugin as client-side instead of a bare gameplay mod. Fits the code: voice routing
  only, and the editor spawn, placement and speaker paths test multiplayer per call.
- Otherwise version strings only (project, InformationalVersion, BepInPlugin). Source is
  the installed 0.1.0 (ae60ff3f; src unchanged since). Voice bank files are unchanged.
- State: PROPOSED (staged bundle); install and silent launch check by the lead.

## 0.1.0 (2026-10-23)

- Add an editor-only Mameluk voice identity, with Horse Archer placeholder art/stats.
- Route the human Arabic VA bank through the existing speech owner, retaining
  ordinary Horse Archer and Border Rider speech and all installed gameplay/art.
- Add exact save identities, closed-bank validation, bounded diagnostics, production
  policy tests and a default-inert native placement/Unity clip diagnostic.
