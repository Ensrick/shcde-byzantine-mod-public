# Original static preservation continuation

`audit_original_static.py` is prepared for a candidate-only, read-only job after root authorization. Use the existing `saved_v2/source_state.json` and `source_compact_controls.json`; their SHA256 and typed digests are pinned in the driver. Never recapture the source.

The driver requires exactly four additions to the complete source ID inventory: one object, mesh, Key, and action, linked to the build's new replay object. It records all 39 inventory categories and the new IDs' links, memberships, and counts before deleting only those four IDs in disposable memory. It rejects any removal, other addition, or original ID referencing the new mesh/Key/action. The complete remaining inventory must equal the source. The native file is not saved, and the untouched candidate is reopened before exit.

The remaining original scene is collected with the untouched pinned `nc.state()` and the same `audit_saved.compact_extra()` used for the actual persisted source receipt. Both complete typed digests must match their source authority exactly. No original object, hidden cloth, attribute, RNA container, action, or material category is omitted or normalized. The explicit new garment exclusion is recorded and belongs to the separate focused audit.

The frozen base schema covers 103 original mesh object signatures, 107 mesh/rig bindings, four rigs, 188 actions, 71 materials, 97 mesh attribute inventories with 961 attributes, all 119 objects' modifier RNA, nine shape-key inventories, 97 surface-layout inventories, and 68 material/image-binding inventories. It preserves geometry/topology/material indices, all UV buffers and layout, vertex-group names/weights, original hidden garment coordinates/keys, rest/pose rigs and inheritance, raw action coordinates/handles/interpolation, shader defaults/links and the captured shader controls, modifier ordering/settings/masks/pointers, and assignment slots.

The compact source schema additionally covers the complete ID name inventory, all 119 objects' writable scalar/array/ID controls, constraints, custom properties, fields and pose controls; 314 animation bindings with NLA/drivers; scene/render clocks and controls; three collection memberships/control rows; full 188-action slots/layers/curves/groups/mute/modifier/easing/control metadata; four node groups; and four rigs' writable rest-bone controls. Its exact schema is preserved. The prior source compact schema does not separately serialize embedded world/material node-tree animation rows; material node-tree animation absence is also checked by the frozen base material flags. This audit does not broaden the old schema into a certificate for every Blender field.

The prior 483.546-second stage included both base and supplemental source collection. The old 600-second attempt then started a second full candidate capture, which explains its incomplete comparison. One candidate-only capture after excluding the new 530,000-plus shape points should have comparable original cost, but completion within the cap has not been measured. Set the external cap to 600 seconds. The internal budget is 570 seconds between stages; actual base and supplemental comparison receipts are durable individually, so timeout leaves truthful partial scope.

Visible expensive loops are linear in their inventories, not a demonstrated O(N²) algorithm. The frozen modifier tree contains 12,980 `ShapeKeyPoint` RNA nodes because rest-key `data` and `points` aliases are both captured. Each node repeats property-schema traversal and Python conversion. Raw action signatures visit every coordinate/handle/interpolation point, then supplemental action metadata revisits seven key-control fields, writable FCurve controls, groups, and modifiers. Mesh attributes similarly convert each element into canonical JSON. A faster bulk serializer would need byte-equivalent source digest proof for every existing category; no such substitution is needed for this prepared pass.

Only compact inventory, timing, category digests, action-count statistics, and result receipts are written. The driver does not duplicate the 9.8 MB source state or emit a large candidate metadata tree, avoiding extra disk use. No Blender job has been launched for this preparation.

Invocation after candidate freeze:

```powershell
& art/shared_gear/run_blender.ps1 -Script art/lord/varangian_base/walk_cloak_r36/attachment_review/audit_original_static.py -Blend FINAL_CANDIDATE -Tag r36_original_static_v1 -TimeoutSec 600 -ScriptArgs @('--out','NEW_OWN_OUTPUT','--candidate-sha','FROZEN_SHA')
```

Optionally pass `--focused-receipt` to record the separate addition/motion/contact report's path and SHA. That report's conclusions are not inferred by this original-ID check.
