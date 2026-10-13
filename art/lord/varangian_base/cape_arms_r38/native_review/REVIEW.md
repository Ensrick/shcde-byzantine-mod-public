# R38 pattern-native recipe review

Independent read-only review by the cape media agent. No builder edits, native
solve, source scene load or save occurred in this review.

Reviewed recipe after root's import-path correction:
`build_pattern_native.py`, SHA256
`70656fefc744d29d7422b07366f7d86ec26ae832ea7bd443393ba4f2c5311b55`.
This review does not freeze later recipe or input changes.

## Findings

The original immediate import blocker was fixed by root: both
`art/reference_workflow/checks` and `skirt_restore_r29` now appear explicitly
alongside the gear helper and stable-signature wrapper. The latter dynamically
imports the former compact model-signature implementation.

Static code review finds no remaining immediate Blender 4.4 API blocker.
The temporary actor clock keeps source pose 240 through warmup, then maps to
the original 240..359 carry phases. The complete first periodic cycle is checked
against original evaluated actor/rig hashes. Name-based actor and rig lookups
survive reopening; no post-reopen stale rig/object reference is used.

The original compact source signature is captured at frame 240 before changing
its temporary clock. The original file is reopened, its complete 121-phase
evaluated actor hashes checked, then the frame-240 compact signature checked
before adding the new cape. That signature is a captured schema, not every
possible Blender property. Saved-file whole-static review remains separate.

The cloth uses a real planar rest key with zero deformation influence, while
one phase key supplies all eight pin targets. Unpinned vertices retain the
initially placed cloth coordinates. Exact native samples and actual evaluated
oriented triangle hashes are recorded every step. Final keys replay those
actual samples, with fixed triangulation before an intact 2 mm shell. There is
no output filter, projection or synthetic closure; the measured loop gap is
reported. The original wool material name and render-only cape flags are present.

The raw `triangles` array saved at the end is the prescribed input array; actual
evaluated connectivity is proved by its matching canonical oriented hash at
every sample. Do not describe preservation of original triangle-list ordering
or cyclic corner start as a checked requirement.

## Bounded actual API/binding test

`api_binding_preflight_v2.py` constructed the actual 1,412-point pattern in a
factory scene without loading the actor. It ran all 241 temporary binding
phases, then inspected the Cloth APIs with the modifier disabled. No native
cloth evaluation followed its creation.

- Eight pin target maximum coordinate error: 3.7253e-9 m.
- Unpinned maximum coordinate error: 5.9340e-8 m.
- Planar rest-key influence: zero throughout.
- Sum of binding-key influences: exactly one throughout.
- Rest-shape-key pointer, dynamic-mesh flag, collision and wind collections,
  self collision, fixed triangulation and 2 mm Solidify APIs work in Blender 4.4.
- Native saves and solves: zero. Internal test time: 0.797 seconds.

Receipt:
`D:/CodexArtWork/Lord_Cape_Arms_R38/native_review/API_BINDING.json`.
The first preflight falsely refused Python `is` comparison on an RNA wrapper;
the corrected retained second script compares actual native RNA pointers.
That was a test-assertion problem, not a Cloth API failure.

## Conditions before promotion

Root must bind the actual initial input-shell gate path and digest, its exact
input hash, and the corrected arm-v2 actor source hash in the dispatch freeze.
The recipe's `input_gate_status == 'PASS'` string alone does not establish that
the gate inspected the new actor. The old R34 gate explicitly excludes arm-v2
coverage. Root should recheck source/input/dependency hashes immediately before
reopening and saving to catch drift during the solve.

Using `shape_key_add(..., from_mix=False)` explicitly would harden future
construction against unintended active shape influence. The present actual
binding test passes with the recipe's default; this is a process improvement,
not a reproduced defect in its current input.

Native stability, movement clearance, self contact, half/continuous contacts,
saved replay/static preservation, loop closure, soft folds, weight and the
author's verdict remain unverified. This review permits investigation; it does
not establish a game-ready or accepted cape.
