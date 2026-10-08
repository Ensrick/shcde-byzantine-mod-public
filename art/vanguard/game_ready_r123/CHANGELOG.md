# Vanguard current-model installation

## R123 staged candidate (2026-10-08)

Offline candidate 0.1.58 is provisional. The deployed version must be assigned
after rebasing on the latest installed source; other sessions reserve 0.1.58/59.
No R123 game files have been installed.

- Replace the old Vanguard walking, sprinting and alert/rest idle appearance with
  the approved current model in both native weapon kits, all eight directions.
- Preserve true half-phase movement alternates and the complete quiet idle's
  6.5-second timing. Stop old optional fidgets from overwriting current idle art.
- Update the editor/recruitment thumbnails from the actual current rendered model.
- Preserve R122 melee/Cheer, blocked digging, other states, gameplay, voices,
  native hooks and other-unit graphics. This is not a Fire Siphoner correction.
- Freeze the exact installed 0.1.57 source inputs in this release for reproducible
  builds from committed files. Candidate assembled-stack checks, shared install
  lock, dependency pins, rollback and post-install verification are mandatory.
- Author report of old appearance is FAILED live review. New in-game acceptance
  remains pending; no game launch or desktop control by the agent.
