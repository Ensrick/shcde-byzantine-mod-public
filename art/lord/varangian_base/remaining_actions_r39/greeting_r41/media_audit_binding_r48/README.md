# R48 saved-observer media binding

This wrapper adds the **actual successful saved observer's** `FREEZE.json`, original clean `COMPLETED.json`, complete `orchestration_sha256` map and the wrapper itself to the existing media preparer's recipes and authority maps. It leaves the original media scripts, source clock, camera, materials, render/package checks and resource rules unchanged. The original preparer is SHA-pinned and receives only two guarded insertions before any bank directory is created.

Run only after the root has verified an actual clean saved audit. Use the original preparer's five path/SHA argument pairs (`--build`, `--audit`, `--solve-freeze`, `--material-proof`, `--actor-proof`) and add:

```text
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media_audit_binding_r48/prepare_bank.py <original arguments> --observer-freeze <actual-output>_dispatch/FREEZE.json --observer-freeze-sha256 <actual-freeze-SHA> --bank-label r48_v1
```

The intended fresh output is `D:/CodexArtWork/Lord_Greeting_R41/cloth_r1/saved_audit_r48_v1`; its sibling dispatch directory contains the observer freeze and completion. These are future inputs, not a claim of audit success. The wrapper refuses wrong output/source/candidate/solve/raw identities, missing or changed orchestration sources, audit failure, unknown or nonzero exit status, monitor termination, inadequate observed memory, or a mismatched completion/freeze/result hash. It runs no Blender or encoder.

`test_offline.py` calls the production collector/binding checks against explicitly synthetic temporary receipts, checks negative cases, imports the transformed original safely, and verifies that removing exactly the two added lines restores the original source. It creates no real bank or native process. The first complete regression is stored privately at `D:/CodexArtWork/Lord_Greeting_R41/media_audit_binding_r48/REGRESSION.json` (27 checks). These fixtures demonstrate refusal/binding behavior, not successful cloth or media output.
