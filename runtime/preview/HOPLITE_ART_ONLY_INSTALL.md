# Hoplite art-only QA install

Use `install_hoplite_art.ps1` for a colour, lighting, or sprite-page revision
when the currently installed exact-identity plugin code must stay fixed. It
replaces **only** `units/Hoplite/body_pikeman/{manifest.json,frames.tsv,pageN.png,pageN_m.png}`.
The DLL, `info.json`, Greek audio, editor button, other unit art, and any
user-edited `BepInEx/config/ByzantinePreview.cfg` remain byte-identical.
There is no build, game launch, or desktop automation in this command.

Preview the change first, while the game is closed:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/install_hoplite_art.ps1 -DryRun
```

By default the source is `runtime/preview/out/units/Hoplite/body_pikeman`.
Pass `-AtlasPath C:\path\to\candidate\body_pikeman` to QA another complete
atlas. The dry run reads `installed.json` and hashes every installed file;
an edited/missing/unrecorded installed file causes a refusal. It also checks
every staged page and mask against the manifest hashes and dimensions,
decodes the PNGs, validates every `frames.tsv` row, and requires precisely
the same `(slot, alternate)` set as the currently installed Hoplite atlas.
It does not create a backup or write any file.

After reviewing the art and closing the game, run the same command without
`-DryRun` to make the change. It moves the **complete previous plugin folder**
to `runtime/preview/backups/<timestamp>-hoplite-art/plugins/ByzantinePreview/`,
copies the previous `installed.json` beside it, and verifies SHA-256 and byte
size on every file in the new folder before updating `installed.json`. The
record reflects the new atlas's hashes, frame summary and manifest, the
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

The read-only game-side test exercises a valid changed page, a bad manifest
hash, and changed carrier coverage. It writes only a temporary candidate
under the ignored `runtime/preview/out/` tree and cleans it afterward:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/checks/test_art_only_install.ps1
```
