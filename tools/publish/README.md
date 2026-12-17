# Public copy of the repository

The author keeps two repositories (2026-12-16: "remove what we can't share", "keep a private
repo and a public one"):

- **Private, complete:** this checkout, its GitLab remote `ensrick7/shcde-byzantine-mod` and the
  private GitHub copy `Ensrick/shcde-byzantine-mod`. Nothing here changes them.
- **Public, filtered:** https://github.com/Ensrick/shcde-byzantine-mod-public and its GitLab
  copy https://gitlab.com/ensrick7/shcde-byzantine-mod-public (push to both). Same history,
  branches and tags, minus every file we may not redistribute. It is MIT (root `LICENSE`);
  third-party art keeps its own licence per `CREDITS.md`.

## What is left out

`public_exclude.txt` lists the paths, one group per asset with its licence. In short:

1. Downloaded model files and their textures whose licence forbids passing the file on
   (CGTrader Royalty Free, Sketchfab Free Standard), anything with an unknown or unverified
   licence, and our `.blend` scenes that embed such a model. Our renders of those models stay:
   the licences allow rendered output.
2. Anything taken from Firefly's games: screenshots and mock-ups with game pixels, stock tiles
   and UI. Our measurements, derived numbers and our own renders stay.
3. Third-party photos and web images used only as visual reference.
4. Every blob over 95 MB (GitHub refuses files over 100 MB); these are large `.blend` scenes.

The script also rewrites the private e-mail address to the GitHub noreply address in commits,
tags and file text, and drops refs other than branches and tags.

## Refreshing the public copy

Run from this checkout, through the machine limits launcher, into a NEW work folder:

```
py -3 -m pip install --target D:/ByzantinePublic-<date>/tools git-filter-repo
py -3 C:/Users/danjo/source/repos/.machine-limits/limits.py run --ram 2 --wait 30 -- ^
  py -3 tools/publish/publish_public.py --work D:/ByzantinePublic-<date> ^
  --filter-repo D:/ByzantinePublic-<date>/tools ^
  --remote https://github.com/Ensrick/shcde-byzantine-mod-public.git
```

Steps: `clone` (mirror clone, keep heads and tags) -> `filter` (git filter-repo with
`public_exclude.txt`) -> `verify` (no excluded path, no blob over 95 MB, no secret pattern,
no private e-mail; personal paths only counted, in `verify_report.json`) -> `push` (batches
under 1.2 GB on disk, main first along its first parent chain, then the other branches, then
tags; plain pushes only). Use `--steps verify` or `--dry-run` to check without pushing.
History still holds Git LFS pointers (Sentinel motion JSON, our own data); the push step copies
their objects from this checkout's `.git/lfs/objects` and uploads them first, because GitLab
refuses refs whose LFS objects are missing. Run the push step once per host (`--steps push
--remote <url>` reuses the same work folder).

The filter is deterministic: unchanged rules on newer history give the same old commit IDs,
so the pushes fast-forward. **Editing `public_exclude.txt` or the e-mail rules rewrites every
commit after the first one affected**; the push step then refuses (it never forces). Only do
that deliberately, with the author's go, and force-push once.

The public copy is not in `repos/.mirror-sync` (RepoMirrorSync makes plain mirrors, which
would publish the unfiltered history). Refresh it with this script only.

## Before adding new files to this repository

Downloaded models stay in git-ignored `_source/` folders (see each `gear/.gitignore`), and
images with Firefly pixels never get committed (DESIGN.md "No Firefly assets"). When something
slips into history anyway, add its path to `public_exclude.txt` with a comment naming the asset
and its licence, and re-run with the author's go for the force push.
