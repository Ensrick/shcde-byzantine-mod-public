# R36 immutable repaired historical preview

The original GPU v2 bank contains one failed black rear image at native frame 354,
video index 57. It and the original package remain preserved. Root rerendered
actual native 354 separately; no raster replacement, synthetic phase, resimulation
or source save was used. This folder merges 239 unchanged original PNGs and five
unchanged original stills through hardlinks with that explicit one-frame overlay.

From the repository root:

```powershell
$repair = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r36/media_repair_v1'
py -3 -B (Join-Path $repair 'merge_bank.py')
py -3 -B (Join-Path $repair 'package_adapter.py') videos
py -3 -B (Join-Path $repair 'package_adapter.py') overview
```

After interruption use `--resume` for the merge and videos stages. The overview
stage verifies and reuses its completed immutable receipt. Never alter hardlinked
images; doing so would change their preserved original source bytes.

The external bank is `C:/CodexArtBackups/lord-varangian/walk_cloak_r36/media_repaired_v1`.
Delivery is `C:/Users/danjo/Downloads/Lord_Cloak_Walk_R36_Reviewed`. The adapter invokes
the original unchanged `media_gpu_v2/package_video.py` and `compose_overview.py`
with the same pinned Python/codec runtime. It changes only the process-local exact
output allowlist because the frozen packager permits only its original output
folder. Frozen recipe references remain original and are supplemented by explicit
merge/repair provenance; no original manifest is presented as having generated
the replacement frame.

`MERGE_INTENT.json` binds all reused source hashes, old receipts, old manifests,
the rejected image, actual replacement, repair renderer and receipt, new overlay
recipes, and nonblack pixel metrics for all 240 frames. `MERGE.json` binds each
hardlink and the new per-view manifests. `MERGE_PROVENANCE.json` accompanies the
four 60-frame 30fps two-second MP4s, full 2x2 overview, five stills and twelve
decoded all-frame JPG sheets. Every delivered file is below 5 MB. Complete pixel
review and author acceptance remain separate from bounded transport checks.

The black-frame regression is reproduced on the failed original and checked on
all 240 merged pixels before encoding. This fixes only the missing image. Native
cloth contact remains RED/unaccepted, naturality still needs shoulder correction,
and the recorded 34.1369906 mm loop seam remains OPEN. This preview is immutable
historical WIP while root develops a denser actual-cloth candidate. No Blender,
game or desktop process is launched by these tools.
