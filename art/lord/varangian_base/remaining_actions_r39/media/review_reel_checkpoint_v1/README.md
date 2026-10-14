# Lord R39 current body review reel checkpoint

This text-only archive preserves the exact local reel sources, clock refusals,
finalization recipe, index, visual-review and delivery receipts, and independent
transport audit. Personal paths are replaced only in these reversible copies.
Original frozen local files remain unchanged. Videos, PNGs, JPEGs, native scenes,
large arrays, executable binaries and trusted local path bindings stay external.

The available reel shows **calm walk, inspection, rest**, each in front-quarter,
rear-quarter and right-side views. It contains 248 frames at 30 Hz, 8.266667
seconds. Body only; cape absent. Inspection retains its original 30-frame endpoint
hold and contacts are pending. Rest has different EEVEE lighting. None of this is
model, animation, cape, author or game acceptance. Greeting, three attacks, death,
actual keep-door guard and cape remain open.

The final output was checked against all 248 existing overview frames and 744
phase-bound original PNG panels. Those checks span 657 distinct PNG paths because
inspection's existing hold repeats 87 panel bindings. All 13 final reel sheets and
five rest-overview sheets were reviewed chronologically at overview display scale.
H264 recompression has bounded error; identical pixel bytes are not claimed.

The initial concat and V3 concat kept all 248 presentation timestamps but wrote
zero duration for the last sample. The V2 attempt was rejected by the installed
FFmpeg for conflicting output options. These failures are preserved. The final
simple-movie post-step changes only the encoded terminal sample duration to
1/30 second. An independent read-only probe compared all timestamps and parsed
the MP4 sample table: source `[(247,512),(1,0)]`, final `[(248,512)]`. It also
verified recipe/receipt/movie/sheet hashes and all 744 phase bindings. Its scope
does not include a new pixel decode or anatomical acceptance.

The earlier apparent inspection leg erasure was classified as a review-display
discrepancy: original PNG, decoded video and stored JPEG pixels retain coverage.
The precise presentation cause remains unresolved. No pants/model/pixel repair
occurred. The classification's exact receipt is bound in the preserved final
receipt and independent transport record.

## Exact recovery

`files/` contains non-launchable `.snap` templates with normalized LF endings.
`MANIFEST.json` records original and sanitized SHA256 hashes, original byte sizes,
required markers and original CRLF line positions. Trusted bindings are external
local configuration; never put their actual values in Git.

```text
python -B restore.py --bindings <trusted-local-bindings.json> --verify-only
python -B restore.py --bindings <trusted-local-bindings.json> --out <fresh-private-directory>
python -B test_restore.py --bindings <trusted-local-bindings.json> --work <fresh-test-directory> --receipt <fresh-test-receipt.json>
```

The established restorer verifies every reconstructed hash before any output
write. Recovery tests check all original byte hashes, restored Python/JSON syntax,
a real fresh restore, and refusal of wrong bindings, corrupted payloads and an
occupied target. Recovery never overwrites, deletes, reintegrates or launches.

This archive is not a dependency-closed runtime. Frozen source bank MEDIA/spec/
render receipts, source PNGs, native scenes, helper dependencies, font and exact
codec availability must be checked before rerunning restored sources. Source and
external locators in the manifest retain their original binding relationship;
recovery copies are not automatically placed at those locations.

`RECOVERY_TEST.json` is the actual recovery result. `SOURCE_CHECKPOINT.json` binds
the archive, current external delivery and independent transport audit while
keeping external media out of Git. No new render, native solve, model edit,
Downloads write, game launch or deployment was performed for this checkpoint.

The borrowed negative fixture first changed an unused declared path spelling,
which correctly left all reconstructed hashes unchanged. That fixture failure
and source are preserved in `TEST_FIXTURE_INCIDENT.json` and
`test_restore_baseline.py.snap`. The corrected fixture changes a marker actually
used by a payload; its three refusal cases now pass. The restorer was unchanged.
