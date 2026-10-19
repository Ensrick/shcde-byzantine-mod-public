# Frozen troop DDS assembly transform

This tool rewrites only five captured installed providers: Preview 0.1.12 →
0.1.14, Units 0.1.71 → 0.1.72, Border Rider Actions 0.1.1 → 0.1.3, Icon Bearer
Controller 0.1.8 → 0.1.10, and Team Heraldry file version 0.1.0.0 → 0.1.2.0.
Heraldry keeps assembly identity 0.1.0.0; its informational version becomes
`0.1.2+troop-dds-20261012`. Units 0.1.72 is an intermediate: the separate
[exact manifest repair](../repairs/FOLLOWUP_20261018.md) produces final 0.1.73.
These version changes identify the October 18 follow-up; prior BUILD5 receipts
and binaries retain their original versions and remain immutable.
The frozen index fingerprint is hardcoded. No live
game path is a build input or output, and the tool never loads a game assembly
for execution.

`release.py prepare` audits the frozen providers and builds the exact committed
DDS/hash sources plus provider-specific body templates. The public reference
copies only allow compilation against original private Page/counter fields;
they are explicitly nondeployable and never enter the candidate or final bundle.
An extern alias isolates their original hash types from the exact compiled hash
source. The merge verifies identical existing hash implementations in Preview
and Units instead of duplicating them.

`release.py check` also writes code-only candidates and verifies them. Its asset
contract explicitly says nondeployable. `release.py build --mapping <complete
mapping.json>` additionally requires the completed conversion and quality gates.
The output location is under the frozen baseline's sibling `transform` folder,
including when the source is run from a committed export checkout. Generated
outputs are isolated from source; the binding lists only explicit source files.

Example (repository root, explicit Python 3.13):

```powershell
python runtime/troop-dds-20261012/transform/release.py check --baseline _work/bc7-dds-20261012/baseline --out _work/bc7-dds-20261012/transform/check
```

The recipes bind full frozen-stack hashes, exact provider bytes, versions,
method signatures/tokens, original body fingerprints or instruction
index/offset/opcode/operand, compiled helper bytes, and immutable asset contract.
The methods permitted by `Program.cs` are limited to texture/header/preflight
and filename metadata seams plus two diagnostic labels. Portrait/editor PNG
loaders, frame/material construction, native hooks, static initializers and
all other original bodies remain protected.

The templates preserve owner counters, Keep/Destroy calls, CaptureBytes identity,
StandingPreview context, terminal white-page failure memoization and caller
ownership. Texture creation uses the reviewed strict DDS helper; there is no PNG
fallback. Original public `PngSize` signatures remain available and validate DDS
bytes. The descriptor names/manifest dimensions represent physical ceil4 storage;
logical frame rectangles, pivots, PPU, row order and context remain unchanged.

Border Get has two explicitly fixed IL changes beyond the DDS filenames:

- Original instructions 105–114 (width × height × 8) become
  `PayloadBytes(colour) + PayloadBytes(mask)`. Both actual formats determine the
  result; BC1, BC3 and BC7 are supported. The 768 MiB Trim/LRU/in-use logic stays
  byte-for-byte unchanged.
- Original material local store 128 and Objects.Add instructions 150–153 move
  immediately after successful construction, before hideFlags/SetTexture/SetFloat.
  The old initializer `dup` becomes a reload of that same local. This ensures
  existing Loaded.Destroy owns the material if a setter fails. Successful shader,
  seven cutoff bindings, slot routing and cache behavior remain unchanged.

All four plugins retain their hard SE dependency and explicitly require 2.14.1
using the supported minimum-version attribute constructor. Only Heraldry adds
the expressly approved SHCDESE 2.14.1 assembly reference. All existing references
remain exact. New crypto imports in Border/Icon/Heraldry are limited to the same
seven reviewed bcrypt imports from committed FastHash; original game native
imports and hooks remain exact.

Mono.Cecil 0.11.6 supplies all transformations and verification. Its first
serialization can reorder original Microsoft compiler nested definition rows.
A narrowly scoped [dnlib 4.5.0](https://github.com/0xd4d/dnlib) serialization pass
restores the frozen type/field/method/parameter/property/event row IDs, preserves
maxstack and timestamp, and seeds the exact original reference order. It does
not modify the transformation. Cecil then verifies all original tokens,
metadata/layout/API/resources/references and every expected body against a fresh
application of the allowlisted transform. Two outputs must have identical SHA256.

Mutation controls reject baseline/no-op output, altered approved or unrelated IL,
static initializers, layout/version/reference/resource/native imports, helper
source bodies, asset hash/schema and pinned dependency bindings. Border adds
specific incorrect RGBA-accounting and missing-material-ownership controls.

The release asset gate independently checks exactly 983 original PNG sources,
168 migrated metadata files, the complete protected remainder, physical DDS
headers/payloads/hashes, logical size preservation, frame table bytes and alias
identity. Colors/white companions require BC7. Masks permit BC1 only with no
fractional alpha, BC3, or BC7 with exact failed-BC3 and passed-BC7 receipts using
the same frame gates. Conversion quality evidence is bound; this transform does
not itself establish live appearance, native GPU behavior or memory timing.

The actual2D texconv writer uses depth1 in the otherwise unused depth field.
`validate_dds_header` accepts only depth0/1 while continuing to reject DDSD_DEPTH,
volume/cube caps, non2D DX10 dimensions, arrays, additional mips and payload
differences. The production asset gate calls this same validator.
`header_controls.py` runs the frozen depth0-only gate against all983 actual
incomplete-map headers (RED), then the corrected header gate (GREEN), positive
depth0 controls and depth2/depth-flag/volume-cap/dimension4 refusal controls.
It also verifies that the complete asset gate still refuses the failed,
incomplete map. These are header controls only; they do not approve pixels,
quality receipts, a complete release map or deployment. No header is normalized.
The control command requires explicit `--runner-sha` and `--validator-sha` pins.
It snapshots the exact runner and validator before executing validator bytes,
then binds the frozen original source, baseline index, incomplete map, census,
registry audit and declared Python dependencies before the tests. Execution uses
the captured validator bytes at its declared path. Final snapshots must equal
the initial hashes, sizes and timestamps. Stale source pins and mid-run changes
to private source copies are refusal controls; canonical sources are never
modified by these controls. The receipt records both snapshots and remains a
header-only result. The release source inventory includes this control runner.

Code checks, actual-entrypoint fixtures with declared boundaries, current managed
and native ABI gates, committed export/source binding, guarded promotion and
author live acceptance are distinct gates. This directory supplies the first
two structural inputs; root owns promotion. Live acceptance remains PENDING.
