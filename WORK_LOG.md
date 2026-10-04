# Work log: who is editing what right now

Every session appends one line before its first edit to a unit, plugin or shared ledger, and
strikes the line (prefix `~~`) in the commit that finishes the work. Keep it short; this file is
the only place a session can see another session's uncommitted claims. Rules in
[CONVENTIONS.md](CONVENTIONS.md) section 1.

Format: `| date | session | subject | paths | state |`

| Date | Session | Subject | Paths | State |
|---|---|---|---|---|
| 2026-10-04 | Sol (Codex, Hoplite audio chat) | ~~Bow vanilla/custom rotation and Varangian stacked-group armor selection~~ | runtime/combat-audio/, runtime/units/src/UnitPlacement.cs, units version metadata and audio notes | INSTALLED from bb2cbdf8; audio 0.1.3 / units armor-only 0.1.44; 192 prior final bow calls, 60 native selector cases, 769 other methods preserved; live acceptance pending |
| 2026-10-04 | Astra (Codex, landscape chat) | ~~Short sparse custom grass diagnostic and offline candidate~~ | ../shcde-landscape-themes/tools/custom_grass_sparse_r1.py, docs/research/custom_grass_sparse_r1.md, CREDITS.md own rows, ISSUES.md L-06, ignored work/custom_grass_sparse_r1/ | PROPOSED review committed in landscape c3feb41; 152 frames, no install; L-06 remains open |
| 2026-10-04 | Claude lead (Fable) | audit fixes: new root docs, banners on historical docs, root .gitignore, runtime/README.md, APPROVALS files for Claude units | README.md, CONVENTIONS.md, TRACKING.md, OWNERS.md, WORK_LOG.md, AUDIT_2026-10-03.md, art/GATES.md, art/EVALUATED_SOURCES.md, art/*/APPROVALS.md (new only), runtime/README.md, .gitignore, tools/check_personal_paths.ps1, tools/release/TESTER_README.md, tools/release/changes/v0.1.0-dev.3.md, banners on HANDOFF.md, ACTIVE_SCOPE.md, art/NIGHT_SHIFT.md, art/NIGHT_2026-09-27.md, HOPLITE_QA_2026-09-27.md, HOPLITE_REST_QA_2026-09-27.md, art/ANIMATION_TRACKER.md | committing 2026-10-04 |
| 2026-10-04 | Astra (Codex, landscape chat) | ~~Flat custom Earth with rigid surface-scattered grass; remove raised tile geometry~~ | ../shcde-landscape-themes/tools/custom_ground_flat_r2.py, tools/finish_flat_ground_r2.py, docs/research/custom_ground_flat_r2.md, ISSUES.md L-06, ignored work/custom_ground_flat_r2/ | PROPOSED review committed in landscape 7a232c4; 152 flat frames, both grass sources; no installation |
| 2026-10-04 | Astra (Codex, landscape chat) | ~~Visible scattered grass cover patches on flat Earth~~ | ../shcde-landscape-themes/tools/custom_ground_cover_r3.py, tools/finish_ground_cover_r3.py, docs/research/custom_ground_cover_r3.md, CREDITS.md own row, ISSUES.md L-06, ignored work/custom_ground_cover_r3/ | PROPOSED review committed in landscape 3036931; 152 flat frames with Leafy Grass patches and 2413 rigid grass instances; no installation |
| 2026-10-04 | Astra (Codex, landscape chat) | ~~Actual visible grass meshes on flat Earth; reject texture patches~~ | ../shcde-landscape-themes/tools/custom_grass_mesh_r4.py, tools/finish_grass_mesh_r4.py, docs/research/custom_grass_mesh_r4.md, ISSUES.md L-06, ignored work/custom_grass_mesh_r4/ | PROPOSED R4 review committed in landscape; 152 flat frames, 1517 actual grass clumps, soil-hidden evidence; no installation |
