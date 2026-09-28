# Tester release packaging (tools/release)

`build_release.ps1` builds the dev zip for volunteer testers. It is published as a GitHub release of
the public, builds-only repo `Ensrick/shcde-byzantine-mod-builds`, which holds only the tester
README and CREDITS.md. This repo's source never goes there. Published so far: v0.1.0-dev.1
(commit 425c860) and v0.1.0-dev.2 (ByzantineUnits 0.1.20 at 01ccfd3, ByzantinePreview 0.1.8 at
9bf4fc0, zip SHA-256 A28B7A66...).

Run from the repository root; the game may stay installed but must be closed:

```
pwsh -NoProfile -ExecutionPolicy Bypass -File tools\release\build_release.ps1 -Version 0.1.0-dev.2 [-Commit HEAD] [-PreviewCommit <commit>] [-PinZip <release zip>] [-PinsFile <pins file>]
```

`-PreviewCommit` builds ByzantinePreview from its own export of another commit, for example to keep
a published ByzantinePreview while HEAD carries a newer one; each plugin's commit goes into the
release notes. The Varangian voice pack (`runtime\preview\out\audio\VarangianVoices.dat`) is
copied, and so ships in ByzantineUnits, only when the ByzantinePreview being built has the voice
bridge (`src\ByzantineVoiceBridge.cs`), the only thing that plays it; the gate also fails if it
would ship without the bridge in the packaged ByzantinePreview.dll.

It builds from a commit, not the working tree, and changes nothing in the repo or the game:

- `git archive` exports `runtime\`, the repo-root `CREDITS.md` and the few art files the installers
  and checks read (the Cataphract gold checker's lamellar scripts only where the commit has them).
  The unit atlases, the Hoplite voice pack and the Border Rider's editor picture are git-ignored
  build outputs, so they are copied from `runtime\preview\out`. Hoplite tracks the build does not
  install (only Alert by default) stay out, because ByzantinePreview's checks read every unit
  folder and a newer track may already be in the working tree.
- `pins.json` then replaces files with their copies from an earlier published release, byte for
  byte (the release zip's SHA-256 is checked; `-PinZip` passes a local copy, otherwise it is
  downloaded). Each pin's `notes` line goes into the release notes. Every atlas must then match
  its manifest's SHA-256. `-PinsFile` tries another pins file without changing `pins.json`.
- A `Directory.Build.props` added to the export only sets `PathMap` and no debug information, so
  the DLLs carry no local paths and no PDB is made.
- Each plugin's own `install.ps1` runs against a staging game root that holds copies of the game's
  managed assemblies, BepInEx core and the Script Extender's top-level files. That is the normal
  build (warnings fail), the offline checks, and the exact `BepInEx\plugins\<Plugin>\` layout.
- Gates, all of which fail the build:
  - every packaged picture and sound must be in `approved_art.json` with the same SHA-256 (an
    atlas through its `manifest.json`), including the editor tab and menu pictures;
  - an entry's optional `requires` (for example `{"ByzantineUnits": "0.1.24"}`) names the lowest
    plugin version that can load it; a package with an older plugin fails. Set it when a
    reviewed atlas uses slots older plugins reject, such as the Vanguard's idle-clip slots
    2428-3195 (ByzantineUnits 0.1.24 and later; 0.1.20 and older fall back to stock art). The
    plugin's own offline checks, run by its installer, also reject slots outside its catalog;
  - an atlas's review must list every third-party model its `sources.json` records as gear;
  - every model a packaged file lists must be `verified` in `third_party_models.json`, and the
    shipped `CREDITS.md` must have its row (title, author, licence) and, where it has one, its
    "Our changes to" list.
- The package is audited (file types, so no model files; local paths, user name, e-mail, tokens,
  debug data, PNG text chunks, no config files) and zipped with fixed timestamps.

To review a new or changed file: read its provenance (the atlas's `sources.json` and render
scripts; for a picture, how it was made), then add or update its `approved_art.json` entry with
its SHA-256, the models it shows and its source. Never approve stock game art, not even as an
image-to-image input, and never a render of an unverified model.

Everything goes to a new run folder under `%TEMP%\shcde-byzantine-release` (or `-WorkRoot`);
nothing is deleted. `out\` holds the zip, `README.md` and `CREDITS.md` (the public repo's files,
also inside the zip as `Byzantine-mod-README.md` and `Byzantine-mod-CREDITS.md`),
`RELEASE_NOTES.md` (with each atlas's team-colour pixel count), `FILES.txt` and
`build-info.json`. The README's source is `TESTER_README.md`; `changes\v<Version>.md`, when present,
becomes its "Changes" section. `CREDITS.dev1.md` is the credits text v0.1.0-dev.1 shipped; later
releases ship the repo-root `CREDITS.md`.

## Left out of the package

- `SpearAudio\SpearImpacts.dat`: crops of four downloaded WAVs whose generator and licence are not
  recorded (`art/sfx/README.md`); it also changes stock Spearmen, Pikemen and Camel Lancers.
- The Border Rider's four horse coats, unless every coat's manifest names the build commit's base
  horse atlas (its `horseCoat.sourceAtlasSha256`); v0.1.0-dev.1 left them out for that reason.
- `StrongholdStaticPreview` (the Imperial Garrison and Ruins add-on): not in git. Its four arch
  sprites are renders of an image-to-3D model whose input image is unrecorded, and its current
  Garrison sprite was an AI edit that took a stock in-game screenshot as an input image (the
  earlier `imperial_garrison_v1.png` had no stock input). The plugin cannot start without the arch
  files.

## Publishing (only after the author's go)

The builds repo's commits use the GitHub no-reply address, never a personal e-mail:

```
gh repo create Ensrick/shcde-byzantine-mod-builds --public --description "..."   (first release only)
gh api -X PUT repos/Ensrick/shcde-byzantine-mod-builds/contents/README.md --input <body.json>
    (body: message, base64 content, sha of the file being replaced, and author and committer
     Ensrick <65567354+Ensrick@users.noreply.github.com>; the same for CREDITS.md)
gh release create v<Version> <run>\out\<zip> --repo Ensrick/shcde-byzantine-mod-builds --target main --prerelease --title "..." --notes-file <run>\out\RELEASE_NOTES.md
curl -sIL https://github.com/Ensrick/shcde-byzantine-mod-builds/releases/download/v<Version>/<zip>
```
