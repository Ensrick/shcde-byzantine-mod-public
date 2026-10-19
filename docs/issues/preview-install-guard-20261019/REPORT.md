# D-01: preserve Hoplite art during a full Preview install

State: source correction verified offline. No installation or author acceptance.
The remaining receipt and Lord/Border Rider reproducibility work in D-01 stays
open.

The full installer must require its existing explicit art-change override when
a plan adds, replaces or removes Hoplite files. An override must still refuse
installed files that disagree with their receipt or lack a receipt entry.

The old guard checked replacement and removal but allowed an additional file.
A controlled plan adding a ladder DDS page reproduced that omission. The old
test helper also caught its own "expected refusal" assertion, so it passed
even when the entire guard was replaced with a no-op. Earlier passing test
output therefore does not establish the negative cases.

The correction counts new Hoplite plan entries as art changes and places the
test's missing-refusal assertion outside its catch block. Existing receipt,
drift, extra-file and deliberate-override checks remain. The installer's call
to this guard precedes its first target move or copy.

Actual PowerShell runs show:

- Original checks incorrectly pass a no-op guard.
- Corrected checks reject that control and reject the original guard's added
  DDS plan.
- Corrected production guard passes matching, removal, addition, replacement,
  deliberate overrides, drift and unreceipted-file cases. The maintained
  canonical test also passes and removes its owned fixture directory.

Run the maintained check with
`pwsh -NoProfile -NonInteractive -File runtime/preview/checks/test_full_install_guard.ps1`.
It writes only a small temporary fixture under Preview's ignored output tree.
File contents are controlled hash inputs, not valid image-upload fixtures.
This does not qualify a full current-DDS installation, rollback, rendering or
the accuracy of other historical receipts.

Original guard SHA-256: `d4e0e51c5f561d2cda2a73f4efbe33e65eae9a916b75b11a2f6bff208df80f09`.
Corrected guard: `a5275e1dbe74c3507c5e2a723d93223094b3664fe6e561b76e6ce5aee6958d30`.
Both source files retain their original LF line endings. A private proposal
with normalized CRLF was retained and replaced before source admission.

Bounded raw results are retained under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/release-guard-audit-1/`:
`PRIVATE_RED_GREEN.json`, `V2_REVIEW_HANDOFF.json` and
`CANONICAL_SOURCE_ADMISSION.json`. Independent source review by
`/root/root9_rebind_plan` found no issues; it read the actual execution records
without claiming another test run. Its receipt SHA-256 is
`43a1e924008eafe963da22867cc3c28fcf54c8f283c56745398a74fa7c195be5`.

The installed e612 DDS cohort and Script Extender 2.14.2 are unchanged.
