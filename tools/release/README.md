# Tester release packaging (tools/release)

`build_release.ps1` rebuilds the dev zip for volunteer testers. It is published as a GitHub release
of the public, builds-only repo `Ensrick/shcde-byzantine-mod-builds`, whose only file is the tester
README. This repo's source never goes there.

Run from the repository root; the game may stay installed but must be closed:

```
pwsh -NoProfile -ExecutionPolicy Bypass -File tools\release\build_release.ps1 [-Version 0.1.0-dev.1] [-Commit HEAD]
```

It builds from a commit, not the working tree, and changes nothing in the repo or the game:

- `git archive` exports `runtime\` and the few art files the installers and checks read. The unit
  atlases, the Hoplite voice pack and the Border Rider's editor picture are git-ignored build
  outputs, so they are copied from `runtime\preview\out`; every copied atlas must match its
  manifest's SHA-256.
- A `Directory.Build.props` added to the export only sets `PathMap` and no debug information, so
  the DLLs carry no local paths and no PDB is made.
- Each plugin's own `install.ps1` runs against a staging game root that holds copies of the game's
  managed assemblies, BepInEx core and the Script Extender's top-level files. That is the normal
  build (warnings fail), the offline checks, and the exact `BepInEx\plugins\<Plugin>\` layout.
- The editor tab and menu pictures must match `approved_ui_art.json` byte for byte: the reviewed
  from-scratch set (the drawn spear shield and crops of our own idle frames). A new or changed
  picture fails the build until its provenance is recorded there. Never approve stock game art,
  not even as an image-to-image input.
- The package is audited (file types, so no model files; local paths, user name, e-mail, tokens,
  debug data, PNG text chunks, no config files) and zipped with fixed timestamps.

Everything goes to a new run folder under `%TEMP%\shcde-byzantine-release` (or `-WorkRoot`);
nothing is deleted. `out\` holds the zip, `README.md` and `CREDITS.md` (the public repo's files,
also inside the zip as `Byzantine-mod-README.md` and `Byzantine-mod-CREDITS.md`),
`RELEASE_NOTES.md`, `FILES.txt` and `build-info.json`. Their sources are `TESTER_README.md` and
`CREDITS.md` here. CREDITS lists only what the build contains; add a third-party model there when
its renders first ship.

## Left out of the package

- `SpearAudio\SpearImpacts.dat`: crops of four downloaded WAVs whose generator and licence are not
  recorded (`art/sfx/README.md`); it also changes stock Spearmen, Pikemen and Camel Lancers.
- The Border Rider's four horse coats: built from an uncommitted base atlas.
- `StrongholdStaticPreview` (the Imperial Garrison and Ruins add-on): not in git. Its four arch
  sprites are renders of an image-to-3D model whose input image is unrecorded, and its current
  Garrison sprite was an AI edit that took a stock in-game screenshot as an input image (the
  earlier `imperial_garrison_v1.png` had no stock input). The plugin cannot start without the arch
  files.

## Publishing (only after the author's go)

The builds repo's commits use the GitHub no-reply address, never a personal e-mail:

```
gh repo create Ensrick/shcde-byzantine-mod-builds --public --description "..."
gh api -X PUT repos/Ensrick/shcde-byzantine-mod-builds/contents/README.md -f message=... -f content=<base64> -f committer[name]=Ensrick -f committer[email]=<id>+Ensrick@users.noreply.github.com
(the same for CREDITS.md)
gh release create v<Version> <run>\out\<zip> --repo Ensrick/shcde-byzantine-mod-builds --prerelease --title "..." --notes-file <run>\out\RELEASE_NOTES.md
curl -sIL https://github.com/Ensrick/shcde-byzantine-mod-builds/releases/download/v<Version>/<zip>
```
