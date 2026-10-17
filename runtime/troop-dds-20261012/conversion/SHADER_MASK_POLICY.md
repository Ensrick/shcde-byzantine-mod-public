# Direct shader-R/G conversion

`mask_policy.MASK_POLICY` is the literal `troop_dds_native_team_mask_rg/1`
contract. Its fixed shader-comparison receipt links the installed serialized
`Unlit/TeamColour` program to the preserved DXBC: mask R tints, G controls
cutaway, B/A are unread, and colour A remains essential. This static proof does
not claim an observed game draw or exclude same-name runtime shader overrides.

The direct `pipeline.py convert/finalize` route encodes masks as BC7 from a
derived B=0/A=255 PNG. It records original source PNG and logical/padded RGBA
hashes separately from derived RGBA/PNG hashes; original/derived R/G hashes
must match. `paddingPreservesAllLogicalPixels=false` describes the derived
encoder representation honestly. The original capture and approved art remain
unchanged. Standard DDS unknown/straight/opaque alpha modes are readable;
premultiplied/custom modes, arrays, mip chains and unsupported formats refuse.

Mask acceptance remains original-colour-alpha-weighted R/G MAE<=3 and p99<=24.
B/A are diagnostics, never a mask-fit trigger or verdict. Colour-alpha/matte,
paired-white, all-frame/standing and registry checks retain their old limits.
Every frame records seven-cutoff CPU alpha diagnostics; selected first/middle/
last frames per page also record eight-palette black/white composites. These
have no new uncalibrated cutoff threshold or native/art acceptance claim.

`--mask-shader-proof <comparison.json>` is required for mask conversion.
The complete map binds the policy helper source and shader receipt; the
supplemental receipt is `troop_dds_mask_channels/2`. Historical `/1` B/A proofs
and the unused corpus/owned-mask fitter route are not relabeled or reused.

An optional `--colour-cache <index.json> --colour-cache-sha <sha256>` uses the
separately reviewed release helper. It rehashes/decodes exact cached colour DDS
before copying, removes old active-repair/alias markers, records cache lineage
and reruns every fresh complete quality/registry gate. All masks are regenerated.

Root runs `shader_mask_checks.py --shader-proof <comparison.json>` and
`mask_channel_checks.py --quality-source <export>/conversion/quality.py` from
the committed export, followed by bounded real representative mask probes.
The focused entry/copy units disclose fake codec boundaries; they do not prove
real compression, runtime resource bounds or installed visual acceptance.
