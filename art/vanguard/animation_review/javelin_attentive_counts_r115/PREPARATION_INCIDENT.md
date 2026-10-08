# R115 preparation encoding failure

Before recording approvals or editing any tracking row, the case preparer refused
its template comparison. Windows bundled Python defaults to cp1252, while the
recipe file is UTF-8. Reading its en dash without explicit encoding produced
three characters instead of one, so the guard correctly stopped preparation.
Failed recipe preserved as `prepare_failed_encoding.py`; bounded old-path
reproduction is `diagnose_prepare.py` and `template_failure.json`.

Correction: read/write generated recipes explicitly as UTF-8. Already-created
identical recipes are validated rather than overwritten on resume. Tracking
reads preserve any legacy undecodable bytes with surrogateescape; only owned
rows are replaced. The same diagnostic with `--utf8` must match the exact row.
This is a tooling preparation failure, not a model or live-game defect.

PowerShell native exit codes also require an explicit gate: joining independent
native commands with semicolons does not stop later commands after an error.
Inspect each dependent stage's returned exit code before proceeding. The two
old/new-path JSON receipts establish the narrow encoding failure and correction;
they do not establish model quality or any live-game result.

Approved R108 input is unchanged. Separate count scenes were built from the
correct source while tracking preparation was blocked; neither was exported,
installed or approved by the author. They still need the independent complete
saved comparisons and actual material review. No game was launched.
