# Inspection missing-first capture

This derivative is restricted to the existing
`inspection_body_v6_source_v4` bank and explicit `--resume`. It preserves the
original renderer, native actor, intent, source-time plan, camera/appearance
settings, old PNGs/receipts and all failed dispatch evidence.

After the unchanged complete native source and three-camera preflight accepts
the exact old intent, the two capture passes visit each view/phase once:

1. Initially missing receipts: rear indices 51â€“68, then side indices 0â€“68.
2. Initially existing receipts: front 0â€“68, then rear 0â€“50.

The original pending recovery, reused-image and fresh-render branches are
unchanged. Existing images still receive a **fresh Blender loaded-image
check**. New images retain actual evaluated actor equality, original render,
PNG provenance/CRC/size checks, Blender pixel checks and durable receipt before
rename. There is no decoder-skipping cache. Final per-view records are
normalized to the original chronological source-phase order.

Flushed elapsed-stage markers identify native entry, frozen-bank verification,
dependency/setup, actor fingerprints, each camera's framing, exact intent
acceptance and each capture pass. They report newly captured and existing
image visits separately. These markers do not change source clocks or poses.

`run_missing_first_v2.py` is a minimal selection extension of the independently
cleared V3 media dispatcher. The original retained child handle, sustained
5.5 GiB startup gate, fresh post-hash sample, live 2 GiB reserve, 900 second
bound, two threads and BelowNormal priority remain unchanged. Its separate
freeze additionally pins the original 120 PNGs and receipts. No shared
dispatcher, actor or frozen bank recipe is edited.

`TEST_RECEIPT.json` proves only offline scheduling and AST equivalence. It does
not certify native geometry or pixels. Peer review must clear the exact freeze
before root gives a native lease.

When root grants execution, the prepared command is:

```powershell
& '__R39_BIND_RUNTIME_FWD__/dependencies/python/python.exe' -B '__R39_BIND_REPO_FWD__/art/lord/varangian_base/remaining_actions_r39/media/inspection_missing_first_v2/run_missing_first_v2.py' --bank inspection_body_v6_source_v4 --renderer render_missing_first_v1.py --resume --resource-grant '<exact root grant>'
```

No review completion is claimed from this preparation or from individual PNG
progress. `RENDER.json` remains gated by original validations for all 207 native
images. After a successful capture, use the unchanged original `package.py`
for all three 98-frame, 30 fps source clips and chronological sheets. It
validates every original image and every decoded final frame. Then use the
independently reviewed `overview_v2/build.py` to preserve all 98 frames and
explicit endpoint hold in a labeled three-view overview. Root reviews the
decoded chronological sheets before sharing the completed body-only draft;
cape remains absent and author acceptance is separate.

The prepared rest body bank and actual R38 keep-door phase probe remain
unchanged and independently queued. This derivative does not launch either.

V1 remains frozen and refused: moving its launcher to a nested directory
omitted the original helper directory from Python imports. V2 adds only
that explicit directory and checks actual import resolution before freeze.
