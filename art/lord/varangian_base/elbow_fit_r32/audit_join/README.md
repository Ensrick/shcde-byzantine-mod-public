# R32 independent join review

This folder diagnoses the Lord's scale sleeve / elbow / cuff connection and
checks a bounded correction. It does not change a `.blend` or install sprites.

Source is exact R31 SHA256
`6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`.
The selected trial is two new original-arm elbow subsets, with a prescribed
`.72` radial inset from the actual original upper/lower rest centerlines. Its
native SHA256 is
`f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6`;
frozen donor plan v3 SHA256 is
`7a9ef71739f9364566fb381bfd3b5b1255491b2e50ef5e17187cc739647737f7`.
Every pre-existing surface, source body, fist, rig, waist, material and action
must remain exact. Axial dimensions and original subset topology/UV/skin/IDs
remain exact; only the two new patches have fitted radial coordinates.

## Final saved-native review

Wait for root's complete successful fresh 18-surface capture and receipt. Do
not read a partially written capture directory. `saved_audit_v1` aborted during
the source-first modifier serializer, before model comparison; it is not a
model failure or usable capture. `saved_audit_v2` also stopped in the source-first
serializer, on a cloth point-cache collection self-reference, before candidate
capture. The fresh capture is v3; consume it only after its complete PASS receipt.
Run:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' `
  art/lord/varangian_base/elbow_fit_r32/audit_join/probe_native_fitted_patch.py `
  C:/CodexArtBackups/lord-varangian/elbow_fit_r32/saved_audit_v3 `
  C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v3/patch_plan.json `
  C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/native_fitted_v1
```

The output directory must be fresh. `native_patch_inputs.py` rejects invalid
receipts, changed source/candidate bytes, changed existing raw or world paths,
wrong source IDs/skin/binding, and new coordinates outside the frozen direct
source inset. The geometry probe queries the actual saved fitted patches over
all 241 half-frame carry phases. Only held armor's earlier query can transfer,
after exact raw/world/chain equality; new patch geometry is queried again.

`native_fitted_patch_diagnostic.json` is an input/preservation and bounded
geometry receipt. Positive ring rays can hit distant folds; some right ray
origins lie outside the source contour. Inclusive triangle contacts include
tangencies and garment laps. Neither zero misses nor zero contacts is a model
acceptance gate. Native multi-angle views and the author's approval are separate.

## Completed actual fitted result

[ACTUAL_FITTED_RESULT.json](./ACTUAL_FITTED_RESULT.json) pins the completed v3
capture, fitted native, frozen plan, query helpers and full external diagnostic.
All 16 original surfaces and their 241 half-frame native paths remain exact.
The new left 297-vertex / 483-face and right 320-vertex / 525-face patches match
the direct-source `.72` radial rule, with axial dimensions retained.

At offsets `[-.06,-.04,-.02,0,.02,.04,.06]` m, the left ring pattern improves
from `[32,32,32,31,29,32,32]` to all 32, supplying 964 missing source rays across
the cycle. The right improves `[32,32,30,32,30,32,32]` to
`[32,32,30,32,32,32,32]`, supplying 482. The remaining right rays at −2 cm,
0° and 348.75°, are the previously investigated outside-contour origins;
they are not a reason to expand the patch.

Both fitted patches have zero tested inclusive contacts with belt, waist
padding, torso and skirt at all 241 phases. Intended sleeve/cuff laps persist:
left upper/lower/cuff pair counts are 54/61/57, right 137/99/50. These are
inclusive triangle contacts, not a strict penetration or volume-clearance test.
The two matched true-side stills show continuous elbow fabric without an obvious
new elbow bulge. Root owns the full moving review; author approval remains pending.

## Controls and historical evidence

`test_coverage_negative.py` uses actual source armor: finite unchanged topology
displaced away loses coverage, and an empty selection rejects.
`test_crossing_controls.py` uses actual source crossing and near-miss faces and
checks winding, argument swap, common rigid transform, displacement, empty
selection and conservative-pruning index preservation. The contact predicate
does not certify coplanar contacts, solid containment or unsampled times.

See [DIAGNOSIS.md](./DIAGNOSIS.md) for actual source anatomy, rejected DQS and
coordinate-fit trials, the oversized exact-source underlay, source-ID evidence,
and the process changes. `verify_actual_patch.py` is specifically for the
unfitted exact-source trial; it must not be used to approve a fitted path.
`capture_lower_candidate.py` was never dispatched after DQS rejection.

External receipts live under
`C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/`. Root owns final
integration, source authority, commit, review media and any later cape bake.
