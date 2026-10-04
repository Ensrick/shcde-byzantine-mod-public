# Work log: who is editing what right now

Every session appends one line before its first edit to a unit, plugin or shared ledger, and
strikes the line (prefix `~~`) in the commit that finishes the work. Keep it short; this file is
the only place a session can see another session's uncommitted claims. Rules in
[CONVENTIONS.md](CONVENTIONS.md) section 1.

Format: `| date | session | subject | paths | state |`

| Date | Session | Subject | Paths | State |
|---|---|---|---|---|
| 2026-10-04 | Claude lead (Fable) | audit fixes: new root docs, banners on historical docs, root .gitignore, runtime/README.md, APPROVALS files for Claude units | README.md, CONVENTIONS.md, TRACKING.md, OWNERS.md, WORK_LOG.md, AUDIT_2026-10-03.md, art/GATES.md, art/EVALUATED_SOURCES.md, art/*/APPROVALS.md (new only), runtime/README.md, .gitignore, tools/check_personal_paths.ps1, tools/release/TESTER_README.md, tools/release/changes/v0.1.0-dev.3.md, banners on HANDOFF.md, ACTIVE_SCOPE.md, art/NIGHT_SHIFT.md, art/NIGHT_2026-09-27.md, HOPLITE_QA_2026-09-27.md, HOPLITE_REST_QA_2026-09-27.md, art/ANIMATION_TRACKER.md | committing 2026-10-04 |
