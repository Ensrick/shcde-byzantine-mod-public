# Independent R38 mass-only recipe review

Scope: read-only comparison of the running mass4 trial with the frozen
`build_pattern_native_v2.py` and its dispatch evidence. Production builders,
runners, native scenes, inputs, outputs and processes are not executed or
modified by this reviewer. Actual motion, saved contacts/static inventory,
pixels and author acceptance remain separate checks.

## Native semantic result

The only native source differences are the mass multiplier, its added
`1 < mass_scale <= 32` guard, and two descriptive setup fields. Reversing
exactly those allowed replacements reproduces the frozen baseline **text
exactly**, and the resulting AST is identical. This covers all native source,
not only matching a few interesting setting lines.

- Frozen baseline recipe SHA256: `0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c`.
- Mass recipe SHA256: `68f4d472a1602ef68a1c9767c94179f7ecd44ff57f750d5e66e4620e914e90fd`.
- Exact source Arm V2 SHA256: `33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
- Exact V5 pattern input SHA256: `cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a`.

The actual recorded setup mass changes from 0.0018984429771080613 to
0.007593771908432245, exactly 4×. Every recorded nonmass profile field,
full binding clock, rest description, source/input, eight pin IDs, colliders,
warmup120, final bound600 and wind remains equal to the baseline.

Code for fixed oriented triangles, original source motion/static preservation,
the eight bindings, unfiltered raw samples, real cycle selection, source/hash
rereads and the saved replay/UV/2mm shell is unchanged. There is no 4380/3256
dimension assumption: vertex count is obtained from the actual 1413-point input;
constant 1554 in the air setting is the stated nominal-drag reference. No new
guard is relaxed by the mass derivation.

The dispatched freeze/STARTED PID 55736 command is bound to the exact source,
mass recipe and dispatch freeze. The recorded command is headless and the
runner's 20-minute child bound controls only its owned native child. This
review did not launch or stop any process.

## Evidence dependency omission is explicit

The mass runner's dependency map omits three records that the baselineV2
runner froze: arm-fit audit, coverage and witness receipts. The exact source
and pattern byte guards still protect the physical inputs, so this is not
evidence that the dispatched source or motion changed. It is a reduction of
the baseline evidence-drift guard and must not be described as unchanged.

`DURING_REVIEW.json` independently verifies all three files against their
**baseline expected signatures**. The reviewer repeated those checks after
the actual job completion receipt exists. These supplemental reads do not
retroactively put the omitted guards into the original running freeze.

For future trials, copy the baseline evidence dependency map before replacing
the native recipe/adding the mass derivation. Also gate the reconstructed
allowed derivation itself: the current runner snapshots currently present
recipe hashes rather than comparing the candidate's allowed changes against
the baseline. The independent review proves this actual dispatched derivation;
it is not a universal future producer guard.

## Receipts and repetition

During-job review SHA256:
`6a88167461c96ae8a20982d4d7fa4c727cd11e7531fdb5ae272d70d3d0967204`.
The receipt records actual dependency signatures, omitted baseline signatures,
the native diff, exact text/AST parity, actual setup comparison and scope limits.

Once `dispatch_mass4_v1/COMPLETED.json` exists, run the same read-only recipe:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/cape_arms_r38/mass_recipe_review/review.py --stage after --output art/lord/varangian_base/cape_arms_r38/mass_recipe_review/AFTER_REVIEW.json
```

The after-stage requires the actual completion record and refuses evidence
drift. Neither a solver completion nor this semantic pass establishes improved
drape, weight, contact clearance or the author's approval.

## Post-completion result

`AFTER_REVIEW.json` repeats the same verifier after the actual completion
record: exit code 0, 601 actual samples and selected steps 480–600. The
native source, physical inputs, existing dependencies, setup and binding
clock remain exact. Each of the three omitted fit receipts still matches
the baseline expected signature; their absence from the original dispatch
guard remains explicit. The during-job receipt is retained unchanged.

After-job receipt SHA256:
`bfc61969579bb424a8beb83358af47a09a8fa4264cf609eb421bf7db66acf375`.

`FINAL_RECEIPT.json` binds both reviews to the completed candidate and raw
sample signatures. It rechecks currently present dependencies without
executing production code. This is semantic and evidence review only;
native motion, saved contact audits, pixel review and author acceptance
are separate.
