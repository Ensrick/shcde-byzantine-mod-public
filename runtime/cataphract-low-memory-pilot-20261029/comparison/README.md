# Finite native-packet comparison

This file-only checker links the actual production `NativeLayer.Read`,
`NativeComposer.Compose` and `NativeShadow.Read` source from
`b3b3269eddacc85091784d0eda7616125e156d7b`. Embedded source hashes refuse a build
using different linked files. No game, Blender, renderer or Unity is invoked.

```text
dotnet Comparator.dll --left LEFT_MANIFEST.json --right RIGHT_MANIFEST.json --out NEW_REPORT.json
```

Each local manifest has `schema: "cat-low-memory-packets/1"`, an absolute
`directory`, `scenarios` (`action`, integer `phases`, `width`, `height`, `groundY`),
and `packets` (`action`, `phase`, `face`, `part`, relative `file`, `bytes`, `sha256`).
It may contain additional provenance fields. Every declared phase requires all
eight directions and all 80 production part identities: 74 native components
and six real projected shadows. Duplicate identities, duplicate JSON fields,
out-of-root files, incomplete domains, altered lengths/checksums and malformed
native packet fields refuse. Neither arm is modified. Reports must be new files.

The proposed three-phase pilot is `lance_walk` 74/75 and `mace_walk` 127, all
eight directions. It compares 1,920 actual packet pairs and 39,744 complete
appearance/palette outputs (six coats, 23 shields, four armor/finish looks and
three palette classes). Existing frozen production packets provide the baseline;
their recipe/checkpoint/index hashes and image-policy provenance must be checked
by the driver before extraction. This comparator checks the supplied manifests
and actual packet bytes, not that upstream provenance independently.

Acceptance gates keep raw alpha/origins/extents and decoded projected shadows
exact. Final composed alpha, full team-mask bytes and extents must be exact;
final encoded RGB differences may be at most one byte. That bound is no looser
than the finite previously qualified image-buffer comparison. Counts, maxima
and examples remain visible; it is not a universal full-action visual tolerance.
Native half RGB/team and covered depth differences are reported separately;
no depth tolerance is invented from the previous two-phase observation.

Only one facing's native layers remain retained, with a 512 MiB decoded-data
limit. Transient encoded/decompression arrays, CLR allocations and compositor
outputs are outside that estimate and have separate process peak counters.
No composed-image corpus is written. A comparison pass is finite pixel evidence,
not full-source, full-action, game or author acceptance.

```text
python test_comparator.py --dll BUILT_Comparator.dll --work FRESH_OWNED_FIXTURE_DIRECTORY --dotnet DOTNET_HOST
```

The small CLI controls use explicitly synthetic CLY1/CSH1 packets. They exercise
the production decoder/compositor and refusal gates, including an occluded real
shadow change and depth changes with identical final output. They are not fresh
rendered or source-art evidence. Every launched dotnet child receives both safe
first-use defaults set to false. Build and execution must keep all other SDK,
cache, PATH and temporary settings child-local too.
