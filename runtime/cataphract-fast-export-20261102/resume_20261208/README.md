# Cataphract retained-bank resume audit, 2026-12-08

Author direction: “Ok, continue where you left off.” The current checkpoint,
installed plugin and resource hold were read before any further export.
Approved animation and appearance sources were not changed.

## Actual results

- Current disk: CataphractTest 0.1.1.12, DLL `3db60705f6b74104320b58e47ae18efa2c21141f15004557e503fcb653fc3d86`, one-appearance description and `art` / `art_dds`. No game launch.
- Active resource HOLD `099d19840ebb5b6b6cd23980d218a231be1462db90b318dcc9773573b0b55381` remained byte-identical. No renderer, GPU operation, game write, dependency/environment change or heartbeat activation.
- Retained source `0aaa3c79809691620e66051222485209a7d8d5d6`: natural resident window 0→2, frames 0/1, original facings, both provisional metadata receipts and final progress consistent. All 80 streams, 1,280 indexed packet hashes/headers/ranges and 58,818,871 encoded bytes checked. Production prefix checks bracketed the reads.
- The current explicit phase1 parser reads the passive, pinned real-bank recipe. The current full checkpoint loader refuses with `Parent closed FAST checkpoint identity differs`: captured worker `b05df257…`, current worker `27b9ff69…`. The recorded worker is reproducible exactly from its recorded Git commit with CRLF checkout encoding. It has not been lost or replaced in its receipt.

This is a self-audit of retained transport and consumer readiness. It does not
establish whole-action/native source fidelity, original process retirement again,
any new C# composition result, visual quality, export throughput or installation.
The existing checker refusal was preserved; no historical SHA or quality gate
was rewritten. No change to rendering or packet quality was made here.

## Reproduction and evidence

Local, ignored preparation scripts/recipes:
`_work/cataphract-resume-20261208/` (`audit_retained.py`,
`check_worker_lineage.py`, `CPU_RECIPE.json`, `LINEAGE_RECIPE.json`).
The passive case is
`_work/cataphract-fast-export-20261102/resume_readiness_20261208/passive_phase1_case.json`.

Actual guarded CPU results in the sibling framework repository:

- `.local/autonomous-20261130/cpu-runs/cat-retained-phase1-readiness-20261208/`: `AUDIT.json` SHA-256 `7cf11e1f7f7f91585a23de80eb3f4085a3fdd0f14a85a2a9eb598c43f7e2907b`; `RESULT.json` SHA-256 `637364b37196182ce8cf958e21a2d826ffe5f9efcacebbf6b71608e48208d85c`.
- `.local/autonomous-20261130/cpu-runs/cat-captured-worker-lineage-20261208/`: exact Git/encoding provenance in `LINEAGE.json` and separate `RESULT.json`.

The two maintained CPU Jobs closed successfully in 2.750 and 0.640 seconds;
peak Job **commit**, not resident RAM, was 32,145,408 and 34,312,192 bytes.
Both used a 256 MiB process cap / 512 MiB aggregate cap, two CPUs, 60-second
aggregate deadline and 4 GiB desktop RAM/commit floors. Input and PATH checks
passed. Output was below 0.1 MiB per Job. These measurements are file/Git-only
and cannot predict Blender memory use.

## Read-only consumer correction

[`retained_phase1_checkpoint.py`](../retained_phase1_checkpoint.py) adds an
explicit consumer for this exact saved proof/source cohort. The ordinary live
loader is unchanged. The reader authenticates every saved helper witness against
its immutable Git blob (including exact checkout encoding), then reuses the
maintained full checkpoint/source/provisional/stream/retirement checks. Historical
Python is never executed. The maintained verifier bytes are themselves pinned.
No receipt, bank packet, current source guard or resource hold is rewritten.

Its returned data deliberately has no `bank_proof`, mint, START or resume
capability. The provider is not automatically activated in the normal exporter
or C# runner. Offline comparison preparation can explicitly use:

```python
from retained_phase1_checkpoint import RetainedPhaseOneCheckpoint
latest, keys, reference = case.closed_inputs(
    checkpoint, api=RetainedPhaseOneCheckpoint)
```

[`test_retained_phase1_checkpoint.py`](../test_retained_phase1_checkpoint.py)
requires the actual saved bank and passive recipe listed above. **Eight controls
passed**, including actual phase1 input setup against the original frozen
reference, the unchanged ordinary-loader refusal, wrong proof/scope/boolean,
changed saved helper hash, conflicting source witnesses and absence of runtime
capabilities. This is a self-review using existing native-boundary metadata;
it does not re-execute or independently recertify the old native process.

Actual guarded integration evidence:
`.local/autonomous-20261130/cpu-runs/cat-retained-phase1-reader-integration-20261208/`
in the sibling framework repo. The Job closed in 27.109 seconds, peak Job commit
44,904,448 bytes, all input/PATH checks unchanged. The earlier seven-control
qualification is retained in `cat-retained-phase1-reader-20261208/`; these checks
overlap and must not be added as independent coverage.

Next, pin this provider in an explicitly reviewed compositor source cohort and
compare actual phase1 under the maintained qualified work envelope. This setup
pass grants no new compositor execution or render authority and no quality pass.
The active resource hold and unresolved full-image quality issue remain in force.
The canonical [continuation instructions](../../cataphract-test/full-variants-v1/NEXT.md)
now supersede the October live-PID/restart plan.
