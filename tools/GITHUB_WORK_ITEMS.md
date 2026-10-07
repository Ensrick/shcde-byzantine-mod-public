# Publishing project work items

Public tracking lives in `Ensrick/shcde-byzantine-mod-builds`:

- [Scope and completion index](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/5)
- [Priority-one publication incident](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/4)
- [E-03 spear icon defect](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/6)

The connected integration returned HTTP 403, `Resource not accessible by
integration`, on October 7. The authenticated GitHub CLI successfully created
issue #4 and read it back. That establishes a working publication route; it does
not claim the connector's permission was repaired. Use the CLI for authorized
issue publication instead of treating this connector denial as a repository or
account-wide inability to write. No credential or account-permission changes
were necessary.

### Access-path audit, October 7

The author challenged the original blocked-publication report. A new comparison
confirmed both access paths identify Ensrick and report admin/push access to the
same repository. The connector again rejected a body update to existing issue
#4 with 403. Sending the identical body through `gh issue edit` succeeded; the
actual body read back exactly. Repository identity, issue number and payload were
valid. The connector also reported empty installation and installed-account
lists; those responses alone cannot establish the precise missing grant.

[GitHub's REST troubleshooting](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api)
identifies this error as insufficient integration-token permissions. Account
admin permission does not establish token permission for an issue mutation.
The connector does not expose its credential scope or the accepted-permission
response header. The sanitized observations and request hash are in
`GITHUB_ACCESS_AUDIT_2026-10-07.json`.

The agent's mistake was reporting one connector denial as an overall GitHub
publication blocker before establishing the available local route. For authorized
GitHub work in this workspace, start with the installed authenticated `gh` CLI.
Use the board publisher below for delivery tracking, and ordinary `gh` commands
for other owned issues. No connector repair or new authorization is needed to
use that existing route; a connector denial remains a separate capability fact.

Initial publication verified all 29 issue titles and generated bodies (27
parents, 134 child items, one index and E-03); the receipt-based second readback
also passed. Issue #4 was closed after its four resolution checks were complete.
This closes publication only; the published gameplay/artwork work remains in
its recorded state.

## Authority and boundaries

`PROJECT_WORK_ITEMS.json` remains the structured local delivery record, with its
owned section rendered into `ISSUES.md`. Unit approvals and installation
receipts remain with their owners. The public mirror publishes one scope index,
one issue per parent deliverable, and the separately reported E-03 defect.
Parent issues contain the child checklists, states, evidence, acceptance criteria
and dependency links. The lettered local defect ledgers are not all mirrored by
this tool.

Checked children mean accepted or explicitly moot. Approved source art,
successful exports and installations are credited in evidence without silently
checking unfinished work. The publisher neither closes nor reopens issues and
does not change acceptance, assignments, the game or releases. Evidence filenames
are relative to the source/companion repositories; the public builds repository
does not host those files. Later and separate scope keeps those labels.

`PROJECT_GITHUB_PUBLICATION.json` records the frozen source SHA-256, base commit,
verification time, issue IDs/URLs and SHA-256 of each published managed section.
The base commit is context, not a claim that the working-tree snapshot was clean.
Owners can keep editing their items during publication: the batch freezes one
validated snapshot, and subsequent publication carries later changes.

## Repeatable publication

Run from the source repository root with Python and an authenticated `gh` on PATH.
Do not output authentication tokens. Use publishing only within the user's
authorized issue-creation/update scope.

```powershell
python tools/project_work_items.py
python tools/test_github_work_items.py
python tools/github_work_items.py --plan _work/github-publication/next-review
```

Planning only reads GitHub, validates/freezes the current JSON and writes ignored
preview files. Review `plan.json` and the generated `.md` bodies. Choose a fresh
plan-directory name for each new snapshot; do not overwrite an older plan.

```powershell
python tools/github_work_items.py --publish _work/github-publication/next-review
python tools/github_work_items.py --verify _work/github-publication/next-review
python tools/github_work_items.py --verify-receipt PROJECT_GITHUB_PUBLICATION.json
```

Publishing discovers stable `byzantine-work-item` markers across open and closed
issues. It creates missing items, adds the resulting cross-links, then reads back
every final title and managed body before writing the publication receipt.
Offline tests cover duplicate refusal, interrupted-create recovery, manual-note
preservation, remote-edit refusal and unsuccessful readback. They are not proof
of GitHub access; the real readback is the publication gate.

On an interrupted run, rerun **the same** `--publish` command. The ignored journal
and exact sent bodies help recover an unknown creation outcome without blindly
creating a duplicate. An unexpected marker, changed managed section/title,
ambiguous boundary or readback mismatch stops publication. Reconcile the local
work item with the remote edit before making a new plan. Do not delete markers
or bypass refusal to force an overwrite. GitHub read/edit is not an atomic lock;
coordinate simultaneous edits inside a managed section. Text outside that
section is preserved by the publisher.

Commit the refreshed receipt and only your owned local work-item/ledger edits.
Follow the shared-checkout staging rules in `CONVENTIONS.md`; never stage other
owners' changes merely because they were part of the published snapshot.
