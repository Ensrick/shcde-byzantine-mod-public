# DDS 2D header compatibility incident

PERF-01 / [GitHub #60](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/60).
Stage: local proposed-release validation failure; narrow source corrections and
actual-header controls pass; committed-export integration remains in progress.
No DDS release has been installed, and this is not an observed live-game failure.

## Contract and reproduction

Official encoded 2D DDS bytes must reach the existing Script Extender compressed
upload path unchanged. Reject volumes, arrays, cube maps, unsupported formats,
mip chains, malformed sizes and unexpected payload bytes. Sprite geometry,
pixel fidelity and source provenance remain separate mandatory gates.

The first committed block-selector proof used source
`d7845075622b7d75317fd2a115c95131e46bb6b0`; exact exported selector SHA-256 was
`4abd3bb6235b57b4e136b4a31add780ad96b90775e760395a6a6ff298e807608`.
It rejected the first official BC7 input before output creation because
`dwDepth` was 1, while the owned strict reader required 0. Numeric frame gates
did not run, and no assembled payload was produced.

The original empty stdout file remains untouched. A fresh reproduction is
explicitly identified in private `conversion/block-proofs/` evidence:
`fullpage-d784507562-header-failure.json` and
`fullpage-d784507562-reproduction.stderr`. The latter SHA-256 is
`ffc55103e26ff76e3f6dd95dd7d659f8d35727e54910f87bf46cce7daa777e7e`.
The original frozen exported C# reader SHA-256 is
`e7796fc5d7b1ecdecdf7ed3b7175597e61bea053da42d4d03d88a4f8a4f14607`.

## Confirmed cause and scope

A read-only two-pass inventory found all 983 canonical candidate DDS headers
have depth 1, flags `0xA1007`, one mip, DX10 resource dimension 3, array size 1,
straight alpha 1, caps `0x1000` and caps2 zero. None has the DEPTH flag, volume
cap or a 3D resource declaration. Header bytes, file sizes/mtime and the exact
incomplete mapping stayed unchanged. This inventory did not rehash payloads.

Microsoft documents `dwDepth` as unused outside volume textures. The exact
[DirectXTex mar2026 source](https://github.com/microsoft/DirectXTex/blob/mar2026/DirectXTex/DirectXTexDDS.cpp)
sets depth 1 when writing Texture2D and assigns metadata depth 1 when reading
DX10 Texture2D, independently of this unused header field.
[DDS_HEADER reference](https://learn.microsoft.com/en-us/windows/win32/direct3ddds/dds-header).
Independent inspection of the captured Pfim and Script Extender assemblies
confirmed their compressed 2D path computes and uploads payloads from width,
height and mip count; this depth field does not affect that path.

The defect is in four owned validators: `loader/DdsHeader.cs`,
`conversion/block_select.py`, `transform/asset_gate.py`, and
`release/transaction.py`. The frozen converter and preview reader already
permit depth 0 or 1. Earlier synthetic tests populated depth 0 and even
classified depth 1 as invalid; they did not exercise the actual official
headers through the stricter owned readers.

## Narrow correction and acceptance

Permit only depth 0 or 1 while retaining every existing restriction excluding
the DEPTH flag, volume/cube caps, arrays, DX10 dimensions other than Texture2D,
mip chains, unsupported formats and inconsistent sizes. Preserve the official
header and compressed payload bytes; do not normalize headers or relabel
encoder provenance. Pixel-quality limits remain unchanged.

Required evidence is the archived original reader rejecting unchanged actual
headers, the corrected reader accepting all 983, and depth 2, DEPTH flag,
volume caps, dimension 4, cube, array and mip mutations still being rejected.
Run applicable source controls again from the exact committed export, then
retry the private full-page proof in a fresh output directory. Complete asset,
loader, transform, corpus, release and native ABI gates still precede any
installation. Author rendering/startup/GPU acceptance remains pending.

## Current evidence

The loader and release correction is committed as
`8e45b9ed9c14f6ff152f90c29605e1b9b5cde2cf`; the selector correction is committed as
`a1477443d63267fb91b73aad9410378ed4de39b5`. The latter's exact exported
selector SHA-256 is
`a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568`.
Working-source compiled reader tests reject all 983 actual headers on the old
reader and accept all 983 on the corrected reader; 5,034 corrected controls pass.
Receipt SHA-256 is
`c262dd107e077f8b348d88b44d6a52d7512ef9538cba92e2f42d05f84ec57716`.
The separate release census and 22 transaction fixture groups pass. Their
declared managed, fake-directory and stubbed boundaries remain in force.

The matching transform correction is committed as
`4caf5d896137948e6f765345181e426d82d4696b`. Its complete 84-file committed
export ZIP SHA-256 is
`c090b3fb153290f28c72430b94850aee953cc3f32d5554f5e00beefedd4414ea`.
All exported source bindings remain unchanged through the repeated checks.
The actual exported C# reader SHA-256 is
`a19bb8bdac2027fd994e646b2d86cd012a7bf8122e17c735ea06cc5b5cc7334c`;
its compiled 983-header old-RED/new-GREEN receipt SHA-256 is
`4e154ed03febbbd8ddd2ea4b0e34c8b87b0a35c91f71913c9247d32bb5795a2c`.
The exported helper adapters again pass 146 controls per provider alias,
receipt SHA-256
`85e7413a7f56945798556f765c57d8971e817e4617c4a5fb1ea00ee6e1aee81f`.

The exported transform header runner repeats all 983 old-RED/new-GREEN and
depth-zero positives, four malformed-layout refusals, and four stale/mid-run
source-provenance refusals. It captures 27 initial source/input/dependency
records before executing the validator and compares them at completion. Its
receipt SHA-256 is
`bfe2318c92d194c1b0b0031e74ea66fe6af4d75c3d51e10c6b01e4d88fa73d68`;
the complete-export stability audit SHA-256 is
`e6d701ce985278ddc587c1005530ba7210c30b0e26c9709388d28b86412ff4da`.
The actual incomplete failed-quality mapping remains refused.

The exported release transaction repeats all 22 offline fixture groups and
983-header old-RED/new-GREEN census controls. Its combined source/map-stability
receipt SHA-256 is
`0ed87567cce88e30e2ae72ac9bf5bb76bb95d3837ccb4c985df3051f6accc037`.
None of these header, fake-directory or managed tests decode a complete asset
or execute the live Unity/game uploader. Source correction is verified at the
stated boundaries; complete conversion/provider/package acceptance is pending.

The retried exact-export private selector proof now gets through the header and
checks all 2,500 original frames. It remains **RED for compression fidelity**:
10 frames fail original weighted mask R/G p99 limits, while all supplemental B/A
and raw mask-alpha checks pass. Receipt SHA-256 is
`987b8447364a89fa9ae462bab28a8be60d8a0db1f68a863ae5388b54a5a0b7e6`.
This separates the repaired header defect from the unresolved image-quality
problem. The private output is not an accepted conversion or install artifact.

Root record: Sol (ChatGPT Codex), 2026-10-13 UTC. Independent read-only evidence
and review supplied by the DDS review and release-audit subagents. This record
does not assert completed release integration or authorize promotion by itself.
