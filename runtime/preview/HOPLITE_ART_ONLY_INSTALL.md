# Hoplite art-only QA install

Use `install_hoplite_art.ps1` for a colour, lighting, or sprite-page revision
when the currently installed exact-identity plugin code must stay fixed. It
replaces **only** selected atlases under `units/Hoplite/`. Pass `-AlertAtlasPath`,
`-RestAtlasPath`, and/or `-DigAtlasPath` to replace those private tracks in the
**same** verified swap. A rest or dig track may be added when absent, but must
contain exactly 32 or 120 complete normal slots respectively. All candidates
must be outside the installed plugin.
The DLL, `info.json`, Greek audio, editor button, other unit art, and any
recorded `BepInEx/config/ByzantinePreview.cfg` remain byte-identical.
There is no build, game launch, or desktop automation in this command.

Preview the change first, while the game is closed:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/install_hoplite_art.ps1 -DryRun
```

By default the source is `runtime/preview/out/units/Hoplite/body_pikeman`.
Pass `-AtlasPath C:\path\to\candidate\body_pikeman` to QA another complete
atlas. For the darker main and alert pair, use two isolated folders:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/install_hoplite_art.ps1 `
  -AtlasPath C:\path\to\candidate\body_pikeman `
  -AlertAtlasPath C:\path\to\candidate\body_pikeman_alert -DryRun
```

The dry run reads `installed.json` and hashes every installed file and the config;
an edited/missing/unrecorded installed file causes a refusal. It also checks
every staged page and mask against the manifest hashes and dimensions,
decodes the PNGs, validates every `frames.tsv` row, and requires precisely
the same `(slot, alternate)` set as the corresponding currently installed Hoplite
atlas. Newly added rest/dig tracks must cover every required private slot.
All candidates must match one another and any untouched Hoplite tracks
in sprite scale and team-mask strength; each needs nonempty team-mask coverage.
It does not create a backup or write any file.

After reviewing the art and closing the game, run the same command without
`-DryRun` to make the change. It moves the **complete previous plugin folder**
to `runtime/preview/backups/<timestamp>-hoplite-art/plugins/ByzantinePreview/`,
copies the previous `installed.json` beside it, and verifies SHA-256 and byte
size on every file in the new folder before updating `installed.json`. The
record reflects every selected atlas's hashes and frame summary, the
unchanged DLL and other files, the current config hash, and the backup path.
If the swap fails, it moves the previous folder and receipt back. The
normal `rollback.ps1` still removes the entire preview if that is wanted.

To return to an earlier art version while keeping the same DLL and config,
use the backed-up atlas folder as `-AtlasPath` with this same command. First
run it with `-DryRun`; the slot-coverage rule also applies to the return path.
Do not move or delete backups needed for this comparison.

This path is deliberately narrow. New runtime behavior, audio, editor icon,
or a changed slot set requires the full `install.ps1` validation and install.
If an optional Hoplite alert/rest/dig atlas is already installed, its scale
and team-mask strength must continue matching the new main atlas. A visual
change in the game still requires in-game QA by the author.

The test exercises valid changed main and alert pages, bad
manifest hashes, changed carrier coverage, and scale/team-mask mismatches. It
writes only temporary candidates under the ignored `runtime/preview/out/` tree
and cleans them afterward. A simulated post-move failure tests rollback inside
a private fake game tree; it never swaps files in the real game:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/checks/test_art_only_install.ps1
```
