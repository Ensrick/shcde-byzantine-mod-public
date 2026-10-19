# Stock Pikeman Cheer regression

This finite offline check exercises selected actual GM40 source methods from a
commit. It does not load the game or a plugin. It leaves Preview's existing
`Program.cs` and `PreviewChecks.csproj` alone.

From the repository root, with Python and PowerShell 7 already available:

```powershell
python runtime/preview/checks/stock-cheer/check.py --powershell 'C:/path/to/pwsh.exe' --revision HEAD --output-dir _work/preview-stock-cheer-check-1
```

The output directory must be fresh and strictly below this repository's `_work`.
The driver refuses a dirty/different driver, reads production/test bytes with
`git show` from the selected commit, and exports only the small explicit source
closure. It uses the existing `tools/abi/ParityGate/compiler-capture/resource_envelope.py`
Windows jobs and read-sharing locks. Each compiler/entry process has a 45-second
deadline; total run 120 seconds, retained output 32 MiB, per-process commit 1 GiB and
job commit 2 GiB. Its own declared CLR fixture has a 280,000-check cap and four
failure samples per group. Output records source blobs/hashes, extracted bodies,
input bookends, results, raw closes and owned process/memory accounting.

Optional historical RED control (the baseline needs no game or old test files):

```powershell
python runtime/preview/checks/stock-cheer/check.py --powershell 'C:/path/to/pwsh.exe' --revision HEAD --baseline-revision 4196ab44d9c8c50a3106cc712083bebe404bc7c9 --output-dir _work/preview-stock-cheer-red-green-1
```

The baseline contributes its exact old in-hook stock block and Refresh method.
The wrapper supplies only the old block's original local arguments. Current
reader/helper support is compiled into both modes for separately named support
controls; those support checks are not evidence about the old caller. Baseline
direct cursor/tag guard failures bypass the old outer ghost/private routing and
must not be described as defects in the complete old paint hook.

## Covered boundary

The fixture and PowerShell Add-Type wrapper are byte-for-byte ports of the
qualified 2026-10-19 controls. The focused driver ports the same unique source
anchors and extraction rules. It compiles the exact stock draw/helper/reader,
Refresh, ReadIdentity, tagged idle reader and RefreshRequest bodies, plus the
actual native-record and ReadIdentity-overwrite slices. Unique-anchor changes
fail closed and require reviewing the selected-source adapter again.

The grid covers 62 idle slots 192..253, four cardinal camera rotations, eight
world directions and 140 audition updates: 277,760 draws. Total 277,865 checks include
stale/missing/dead/carrier/tag/camera/direction guards, original native sprite
reference/alternate arguments, first-success generation pin, actual-shaped
G1->G2 identity overwrite before two successive paints, latest-native restore
once then zero queue, cancellation and paint-before-first-Refresh expiry.
Private eligibility/selection and held-release controls execute; private final
art does not. The independently transcribed native phase table computes
`120 + 8*phase + relativeFacing`; it does not call the production selector.

Native authority is CrusaderDE.dll SHA-256
`fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2`.
Its retained decompile SHA-256
`17c4af34fbbdf5a3e4edf4b6e6185984d99edbcf0fea2fd7777efb6f24a9d541`
places Pikeman idle states at lines 186310–186357 and victory at 186413–186446.
Native RVA 0x32E058 contains raise `[1,2,3,4,3,2,1,2,3,4,3,2]`;
RVA 0x32E190 contains cheer `[5,5,6,6,7,7,8,8,5,5,6,6,7,7,8,8]`.
Native selects one table by its flag; the existing visual audition concatenates
the two for 140 updates at 40 Hz. It does not reproduce the native state machine.
Direction is already camera-relative in native manager+0x6AC; named SE
`GameUnit.r_Direction` is at unit+0x50 with unit array manager+0x65C.
This storage contract was inspected in official SE 2.14.3 SHA-256
`5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498`.
The test uses named-field logical storage, not that native ABI.

The renderer, Unity lifetime, sprite/color lookup, native-forward call, reduced
ordinary GM40 routing, unit manager, clock and map are explicit CLR doubles.
Full paint-hook/initializer/menu/scheduler, actual event lifecycle, Unity/native
memory, shaders/materials, private final art, sprite pixels and live acceptance
remain unproved. Generation protection begins after the first successful stock
draw and depends on existing fresh-Binding/removal delivery; absent lifecycle
delivery causes conservative refusal. Stock follows the last recorded native
idle request even if a new AI order briefly precedes its repaint, matching
the six Units stock routes. Private AI-state/slot/art/timing/ladder logic is
unchanged. The broader all-stock coverage/policy limits remain in
`docs/issues/stock-cheer-20261019/REPORT.md`.
## Committed port qualification, 2026-10-19

The explicit 71261017/4196ab44 driver pair passed its expected-result gate:
current 277,865 checks GREEN, original facing/sit and identity failures RED.
Two owned processes closed and all 39 declared input bookends matched.
This qualifies the maintained selected-source port; full plugin/hook/native,
Unity materials/pixels, installation and author acceptance are separate.
See the dated [stock-Cheer report](../../../../docs/issues/stock-cheer-20261019/REPORT.md).
