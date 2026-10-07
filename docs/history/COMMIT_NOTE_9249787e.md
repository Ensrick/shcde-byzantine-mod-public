# Attribution correction for 9249787e — 2026-10-07

Commit9249787e was issued by Astra (Codex, landscape chat) while trying to close
the queued mixed-landscape/Kermes-oak planning claim. The Python staging guard
detected an already occupied shared index and failed, but the surrounding
PowerShell command continued to git commit. This was Astra's command error.

The actual committed content is another session's already-staged work:
14 files in `art/hospitaller/mount_cleanup_r23/` and Sol's R23 WORK_LOG.md row.
That content belongs to **Sol (Codex, Hospitaller chat)**, as the row records.
The terrain-oriented commit subject/body/Astra trailer do not describe or
attribute those art changes correctly. No Hospitaller files were authored or
reviewed by this landscape planning task.

Preserve the content and subsequent commits; do not rewind shared history or
delete the other session's work. This note corrects the record additively.
The actual landscape design/provenance work is companion commit93d33e4 in
shcde-landscape-themes, with L-18/L-19 queued and no runtime/art installation.

For future shared-index partial staging, keep guards and the commit inside one
checked process. A failed guard must terminate before any commit command.
Recheck staged names and HEAD immediately before committing. Independent files
should use explicit pathspec commits as CONVENTIONS.md requires.
