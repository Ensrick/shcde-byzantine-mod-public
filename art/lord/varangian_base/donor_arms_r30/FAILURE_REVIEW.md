# R30 fitting and verification failures

Author direction: preserve the massively improved R29 baseline; fix stiff belt,
padding flare and giant sleeves using real donor arms and shoulders. All trials
are separate native files. Nothing was installed or exported during this round.

| Failure | Observed cause and correction | Evidence / prevention |
|---|---|---|
| Review launched before waist save finished | Missing native input; no model mutation. A dependent render was dispatched prematurely. | Retained `lord_r30_waist_review_v1` log. Checked runner now requires existing exact-hash input; missing/stale tests reject before Blender. |
| v1 waistband flares with stride | Pelvis-heavy upper-skirt averages were extrapolated into padding/chest where that skirt had no source data. | Native8-phase views and independent measured field comparison. Torso-area band and measured upper extension replace that field; saved guard rejects v1. |
| Bv2 reveals a dark upper-skirt fold | Tighter neighboring padding exposed a defect in the trial full-R27 skirt assembly. v1 also used that full skin, so the restoration alone is not established as the cause. | Native front240 and all eight phases retained. Final retains the improved entire R29 skirt; test requires exact whole source skin and motion. |
| Bv2 changes upper-torso metadata | Blend at zero pruned451 zero memberships above1.12m. Numerical deformation was unchanged, but those fields were protected. | Independent saved-field RED. Skip that region before mutation; exact919-dictionary guard, not just a weight tolerance. |
| Donor arm v1 exposes shoulder hole | Hiding original arm clothing uncovered a proximal connection gap beneath the new plate. The donor's upper scales alone do not close the torso join. | Source component proof includes whole upper/lower sleeves; five actual native views reject exposed join. Small separate fitted joint support is declared and reviewed. |
| Shoulder support v2 is too bulky | Exact original proximal source surface protrudes above the donor plate as a plain brown lip. Exact source geometry is not proof of correct fit. | Failed native/view receipt retained. Only the new support receives a declared local radial fit; original source arm/fists stay untouched. |
| Ten original meshes falsely reported changed | Stored JSON converts the helper's shape-key tuples into lists. Comparing serialized against live rows flags container type despite identical raw co and key hashes. Initial raw-mutation/cache explanations were wrong. | `signature_type_diagnosis_v1.json`; repeated paired/default native loads demonstrate exact raw/key arrays. JSON-stable wrapper plus actual-signature RED/GREEN and real-mutation rejection. No mesh or cache exception added. |
| Independent group-name test too strict | Required new pelvis/spine_02 groups on edited belt/padding were treated as a forbidden change. | Retained RED. Existing names/order remain exact; additions limited to declared central owners. Model field unchanged. |
| Credit append omitted by shared-row helper | A leading newline made its first-line duplicate detector match the empty string, silently skipping the new usage note. Existing source credits were retained. | Final committed-path inspection caught the missing CREDITS change. The append now starts with its unique heading; an isolated follow-up records the usage note and verifies it exists in HEAD. |

The failed preservation assertions identified only whole mesh names initially.
That did not establish which field differed. Research and multiple fresh loads
ruled out the proposed cache explanation; field-level type comparison reproduced
the real comparison defect. Future diagnostics must print the exact differing
field and its representation before attributing a model mutation.

The final gate retains all raw-coordinate and shape-key checks, compares paired
native inputs, normalizes only JSON container representation and preserves the
failed logs. It does not discard raw mesh coordinates or weaken a hand guard.
The new runner also snapshots recipe bytes, so editing a shared recipe while a
job runs cannot change the code that job executes or obscure its provenance.

Independent waist and donor audits are scoped separately; the root's final
combined walk review is a self-review. Neither numerical coverage nor visual
self-review is the author's acceptance. Cape remains hidden and preserved pending
an equipped bake after fitting; no cloak improvement or completed unit is claimed.
