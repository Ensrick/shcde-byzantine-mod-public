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
