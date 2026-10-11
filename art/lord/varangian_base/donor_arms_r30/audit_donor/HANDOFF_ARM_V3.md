# R30 donor arms ready for combined review

Selected native candidate:
`C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_donor/arm_v3/Lord_R30_Donor_Arms_Prototype.blend`

SHA256: `b67f5c0642929617d6c22127dcc06644a2c2f19ee7393151f96e42752b083e1f`

Root has inspected all five v3 fit views and accepted the local shoulder fit for
integration into the full walking review. This is **not yet final user animation
approval, a complete collision-clearance proof, sprite export, or game install**.

## Actual saved checks

`C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_donor/arm_review_v3/audit.json`
records PASS on all 121 integer native carry-walk frames, 240–360:

- Independently freshly opened original R29 and candidate at frame 240 match
  every original raw mesh/key coordinate hash, UV, weight, modifier binding,
  armature, action and material. Only original full-arm and separate giant-cap
  display hiding is permitted.
- Every original shape-key value **and metadata** matches: relative/eval/reference
  settings, key order/links, mute/masks/interpolation, limits, frame and lock state.
- Source closed-hand subset preserves 2,272 raw vertices /3,510 faces, original
  UV/material indices/weights, and persistent source IDs. The original source
  finger pose, neutral wrist, helper hierarchy, rig scale and mace grip remain
  protected by the unmodified R26 source guard and R28 clavicle guard.
- Real donor surfaces are finite, topology count remains constant, and new skin
  weights are normalized and restricted to the named corresponding limb.
- Proximal support IDs, topology, UV and weights remain exact source subsets;
  only the declared new-clone radial taper changes their coordinates. The hidden
  authoritative original arm mesh stays exact. No source joint is moved.

Actual evaluated surface counts:

| New covering | Vertices / triangles |
|---|---:|
| Left/right real donor shoulder plates | 280 /428 each |
| Left upper scales | 127 /203 |
| Right upper scales | 129 /205 |
| Left/right full elbow-lower sleeves | 177 /279 each |
| Source closed hands | 2,272 /3,510 |
| Left/right proximal joint underlays | 140 /194 each |

Source donor is unrigged **Fantasy scaled armor**, nordwar, CC BY4.0. Its actual
upper, elbow/forearm and shoulder geometry, UVs and original PBR textures are
used. Current rigid Viking lamellar bracers remain original R29. Original open
donor glove fingers are not used. Exact donor identities, hashes and credit URLs
are in `DONOR_INVESTIGATION.md`; existing repository CREDITS already covers them.

## Local fit and failed-trial lessons

The oversized separate Quaternius cap is hidden, not destroyed. `arm_v1` had a
rear shoulder seam. V2 closed it with a 140-vertex proximal source support but
created a visibly puffy shoulder; root and subagent rejected that fit despite
passing preservation guards. V3 tapers the new support radially from 0.70 to 0.84
about the original rest upper-arm axis, unchanged axial extent −0.0492..+0.11394m.
Maximum radius falls from 0.10454m to 0.07318m. The plate and proper full donor arm
remain prominent. All failed natives, receipts and PNGs are retained.

The ten-mesh apparent preservation mismatch was a **list/tuple JSON comparison
bug**, not a proved raw-coordinate mutation. Root confirmed it, added stable
signature handling and actual RED/GREEN roundtrip/mutation tests. Paired-native
exact source checks and the stronger key metadata guard remain. See
`FAILED_CHANGE_REVIEW.md`; do not weaken hashes or rebake legacy capes.

## Root's next work

1. Select exactly the v3 SHA above; apply only the three approved B-waist objects
   using root's guarded waist recipe. Preserve all held R29 skirt/leg skin.
2. Run source preservation and original arm/clavicle guards again on the combined
   saved native. Review the full 60-frame walking sequence from all three planned
   angles, including both shoulders/elbows and mace grip.
3. Show the full combined result to the author, then commit only reviewed recipes,
   receipts and notes using the established shared-checkout workflow.

Known limits: the narrow light rear shoulder strip belongs to held torso or
underlayer geometry and was left unchanged at root's direction. BVH contacts are
diagnostics; deliberate garment overlap and hand/haft contact are not classified
as clearance passes. Other actions and cloak baking remain separate work.
Inherited authored joint envelopes protect this carry action; they are not a
proved universal human-motion model. Later actions must pass their own complete
saved geometry/guard and moving visual reviews.

No commits, game launch/deployment, shared model overwrite, or desktop control
were performed by this subagent. Its owned code/docs are complete for handoff;
root owns final integration and source-control work.
Root has permission to commit the entire owned `audit_donor` recipe/docs folder
in its isolated index and close the released claim rows; no other agent files
are granted by this handoff.
