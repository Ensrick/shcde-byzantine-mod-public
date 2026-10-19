# Release discovery in Windows PowerShell

The maintained release-currency check reported UNKNOWN under Windows PowerShell
5.1 even though the primary API supplied published stable releases. The decoded
JSON array arrived as one nested pipeline item, so the selector saw no release
tag. PowerShell 7 enumerated the same array.

The correction explicitly enumerates the decoded array before counting and
appending its rows. The existing stable-version, publication-date, pagination,
HTTP-status and fail-closed rules remain in place.

The original checker failed the new mocked-discovery regression on actual
Windows PowerShell 5.1; its 15 existing policy cases passed. The corrected checker
passed 25 cases on both Windows PowerShell 5.1 and PowerShell 7. Coverage includes
multiple/single/empty release arrays, actual discovery-to-policy selection,
100-row continuation without a pagination header, explicit pagination, malformed
pagination, status/JSON errors and the 20-request limit. HTTP calls were recording
doubles; these tests do not establish current release currency.

The failed real UNKNOWN receipt and baseline source are preserved privately.
The qualified checker SHA-256 is
8b54f9da1b4be6ca557a321ca4dae2805647c208bde99a7b2e8833278118e911.
The executed augmented test used mixed line endings; Git normalizes two append
joins to LF without changing its PowerShell statements. A fresh real API check
remains separate. No dependency update, installation or game launch occurred.

Private provenance: script-extender-currency-json-array-20261019-1 handoff
012a1600b1569ac6c69bb95864e0767e5fb16498b997372d7835220616bf2bb2;
actual offline execution 9c6dadb7 (full identity retained in that handoff).
