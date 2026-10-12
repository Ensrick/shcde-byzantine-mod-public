# Deployed troop DDS migration design audit — 2026-10-12

Status: **read-only baseline audit**. This report does not describe an implemented,
converted, installed or accepted DDS release. The author authorized conversion of
the deployed Byzantine troop art while preserving its current appearance. Root
owns production changes and promotion. No build, conversion, installer, game,
desktop or native-game execution was performed for this audit.

The immutable capture has index SHA256
`43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064` and source
claim `e5a70cb8efd3d5927c88ea9d42f23571ed98c82b`. Every one of the 983 listed
atlas assets independently matches its captured source SHA. All audited original
manifest page hashes/dimensions, frame-table hashes/counts, checksum inventories
and heraldry registry links agree; no mismatch was observed. These zero failures
describe original source contracts only, not conversion fidelity or candidate
acceptance.

## Current production scope

The deployed eight-unit roster is Hoplite, Sentinel, Vanguard, Border Rider,
Varangian, Icon Bearer, Fire Siphoner and Cataphract. Scope includes all installed
appearances and private action banks, and all active heraldry standing/white
companions. The existing custom Lord atlas is also included because it shares the
active Preview loader: installed `Lord.PrivateAppearance=true` and
`Lord.PlayerByzantineAppearance=true`; `PreviewPlugin.Start` performs complete
Lord preflight then `PreviewArtLoader.Load(...requireCompleteLord:true)`.
This preserves the existing Lord appearance and adds no new model or behavior.

| Provider | Colour pages | White companions | Masks | Images | Source PNG bytes |
|---|---:|---:|---:|---:|---:|
| Preview 0.1.12 | 162 | 0 | 162 | 324 | 1,202,297,109 |
| Units 0.1.71 | 103 | 0 | 103 | 206 | 1,320,827,428 |
| Border Rider actions 0.1.1 | 58 | 0 | 58 | 116 | 293,499,224 |
| Icon Bearer controller 0.1.8 | 2 | 0 | 2 | 4 | 25,927,213 |
| Team Heraldry library | 111 | 111 | 111 | 333 | 18,602,268 |
| **Total** | **436** | **111** | **436** | **983** | **2,861,153,242** |

Preview's Lord contribution is exactly
`units/Lord/body_lord/page0.png` and `page0_m.png`, 4096×3892, plus its existing
manifest/table. The 60×60 Lord portrait remains a protected UI PNG. All recruitment
buttons, menu tabs and other UI PNGs remain protected. MountedHybrid 0.1.4 has no
PNG reader/decoder in the audited binary and is a protected rendering dependency.

HospitallerTest 0.1.3.1 is separately deployed with 44 troop-atlas PNGs and five UI
PNGs; it is inventoried but excluded by the parent's confirmed scope. Naval ships,
LandscapeAnimals, landscape themes, Garrison/building previews and other mods are
also excluded and protected. No general Unity image loader or Script Extender
asset loader should be changed for this migration.

Exact provider DLL SHAs and assembly/plugin identities are in
[PROVIDER_BASELINES.json](PROVIDER_BASELINES.json). Team Heraldry is a library with
no `BepInPlugin` attribute; its assembly identity and exact SHA are recorded rather
than inventing a plugin version.

## Stock native format and material boundary

The pinned stock `Assembly-CSharp.dll` was read with the existing ILSpy tool.
`spriteLoader.SpriteLoad` loads named `Sprites/body*Sprites` resource groups using
`Resources.LoadAll<Sprite>`, then loads `path + "_m"` through
`Resources.LoadAsync<Texture>`. `addGMFile` maps names such as
`body_pikeman-<frame>` and alternate `<frame>x` into `gmSprites[GM][frame]` and
`gmAltSprites[GM][frame]`. The actual GM constants include Pikeman 40, Knight 44,
Lord 100 and BedouinHealer 209. This stock managed path reads Unity serialized
Sprite/Texture resources, not loose DDS paths.

The parent's fresh read-only stock Texture2D metadata census observed 12 body colour
atlases stored as BC7 and their 12 masks as 11 DXT1 plus one DXT5 (`body6Sprites_m`).
All are 8192×8192 with one mip; payloads are in `resources.assets.resS` and serialized
objects are in `resources.assets`. The installed Unity CoreModule independently
confirms `BC7=25`, `DXT1=10`, `DXT5=12`. Payload arithmetic agrees: BC7/DXT5 use
67,108,864 bytes per page and DXT1 uses 33,554,432. Those body payloads total
1,241,513,984 bytes. Metadata evidence is the ignored
`_work/bc7-dds-20261012/stock-texture-metadata.json`, SHA256
`98eaa971a2f104336fe25573a4b23fc161be74c30107634b3da257596be0e67f`.
Its `resources.assets` input SHA is
`9567ebdce10ef16baf12cf49a9cbdfa064d6b159cdbf3b2d180ea6d04c79730a`;
the census records no image decoding. This is stock packaged texture storage, not
a measured live working set or proof that all pages remain resident concurrently.

DDS is an external container for compatible GPU block data. The local Script
Extender supports it through `GameAtlasManagerAPI.LoadAtlasTexture` and
`TextureExtensions.LoadDds`, which call `LoadRawTextureData` then `Apply(false,true)`.
Its stock-format compatibility does not mean the game originally reads loose DDS
files. That existing override loader is separate from the Byzantine loaders.

Current Byzantine colour and mask pages both use `Texture2D(...RGBA32,false)`;
the default `linear=false` is part of the current sampling behavior. Preserve it,
Point filtering, Clamp wrapping, no mip generation, object names/hide flags,
ownership/cleanup, exact sprite rectangles/pivots/PPU/borders and all alias objects.
Do not introduce another premultiply/unpremultiply operation during conversion:
these production loaders pass their authored RGB/A bytes directly to LoadImage.

All troop routes bind the mask as `_TeamMask` on the native `Unlit/TeamColour`
material. They retain seven cutoff variants: 0, .25, .30, .35, .40, .45, .50. The atlas
builder explicitly documents red as the continuous team-colour influence and green
as the native feet/wall cutaway ramp; green, blue and alpha are copied unchanged.
Some appearances attenuate red deliberately (for example to 0.76). Preserve both
continuous RGB channels and the displayed-colour selector, not just a binary mask.
The exact shader's fractional-alpha sampling has not been proven by this audit.

## Mask decision and geometry constraints

Every one of the 436 in-scope masks was decoded with the existing Pillow dependency
and its actual channel extrema/histograms were inspected. **All 436 contain
fractional alpha**; there are 7,438–3,403,836 fractional-alpha pixels per page. Thus
BC3/DXT5 is the proposed default mask codec, with per-page conversion fidelity
still pending. This alpha audit does not establish preservation of continuous
red/green channels. BC1 would be a
candidate only for a genuinely opaque/binary-alpha page or after independently
proving that the exact shader does not sample that alpha. Stock BC1 masks alone do
not establish that condition for the custom masks. No current page qualifies by
the binary-alpha criterion.

BC1/BC3 share lossy RGB endpoint interpolation: using BC3 does not exempt continuous
red/green from decoded fidelity checks. Include occupied sprite regions, colour
boundaries and cutaway thresholds in the comparison; whole-page averages are
diluted by atlas padding. Colour and mask candidates must be reviewed together.
If a page's BC3 candidate fails these strict fidelity gates, the parent authorizes
a BC7 mask exception only when BC7 passes the identical gates. The conversion map
must retain the failed BC3 receipt, successful BC7 receipt and selection reason
for that exact page. BC7 is supported by the installed Unity/native GPU format and
the existing Script Extender DDS loader; this compatibility does not establish
appearance fidelity. No mask codec is accepted or reported as converted by this
read-only audit.

All widths/heights are within the current 4096 limit. Nineteen Sentinel
`units/Sentinel/body_archer` page pairs have heights not divisible by four (38
images). Examples include 1255, 4003, 4007, 4062 and 854. Their exact paths/dimensions
are in [ASSET_CENSUS.json](ASSET_CENSUS.json). If the chosen DDS encoder/Unity upload
requires block-aligned dimensions, pad to the next multiple of four and update
declared page dimensions. Preserve the original **bottom-left** atlas origin:
adding right/top padding in texture coordinates keeps every existing frame row
unchanged. Padding at the PNG bottom without adjusting the mapping moves sprites.
The converter must prove its vertical flip and padding mapping against actual
frame rectangles. Do not repack the atlas or rewrite pivots/PPU.

The old all-page RGBA32 logical storage is 25,457,669,760 bytes. Proposed BC7 colours
plus 16-byte-block masks (BC3 default or approved BC7 exceptions) have
6,364,720,544 block-payload bytes before DDS headers and any additional padding.
These are corpus estimates, not concurrent GPU allocation or a measured
startup result. DDS disk storage will exceed the current 2,861,153,242 PNG bytes;
full-file hashing and I/O can therefore increase even while decode cost and GPU
storage fall. The existing demand scheduling must remain intact and measurements
must report header/hash reads separately from first-demand upload.

## Exact loader migration surfaces

[METHOD_MIGRATION_SITES.json](METHOD_MIGRATION_SITES.json) records exact installed
method full names, original tokens, instruction indices, offsets and old operands.
It is a **design inventory**, not the final transform allowlist. Protected UI PNG
methods are explicitly marked. Header and manifest parser instruction listings and
the relevant caller graph are included. Full selected method bodies are also
preserved in the ignored design evidence for the transform owner. Instruction-list
hashes bind this report's representation; they are not a replacement for the
transform owner's complete Cecil metadata/body verifier.

Required active surfaces include:

- Both `ByzantineStartupArt.DemandLoader.Load/ReadPage` adapters and both
  `DeferredArt.LoadTexture` methods. Their current real decode operand is
  `ImageConversion.LoadImage(Texture2D,Byte[],Boolean)` at index 68/offset 0xab.
  Preserve byte hash verification, manifest dimensions, metadata coverage, lazy
  page/frame readiness, fault memoization, aliases and heraldry calls.
- Units `AtlasManifest.Parse` enforces `pageN.png/pageN_m.png`; its public
  `ReadVerified`/`PngSize(Byte[],String)` API must remain usable on the migrated
  manifest and bytes. Preserve public signatures and complete table/hash checks.
- Preview `HopliteAppearanceArt.Preflight` and `PreviewArtLoader`
  `PreflightCompletePrivateAtlas/PngSize(String)`. **Both preflight routes are
  active**: `PreviewPlugin.Start` calls the latter for Border Rider, Lord and
  private Hoplite alert/rest/dig/ladder banks. Updating only appearance preflight
  would leave startup scanning old PNG filenames.
- Icon `AttackArt.Texture(Byte[],AttackManifest/Page)` (decode index 36/0x64), with
  existing manifest hashes/dimensions, complete 1024 attack slots and victory-bank
  contract. Preserve all material/cutoff, frame, scale and disposal behavior.
- Border `ArtBank::.ctor`, `Get`, `Texture(String)` (decode index 19/0x28), plus
  `AssetContract.Size(String)`. Preserve all 29 action banks, both layers, phases,
  anchor correction, slot names and protected native routing. `Get` currently
  sets cache bytes to width×height×8; update accounting to the actual compressed
  colour+mask block payload while preserving 768 MiB LRU/in-use behavior.
- Heraldry `SpriteArtwork.White` (decode index 41/0x62) and `StandingPreview.Texture`
  (decode index 20/0x2d). `CaptureBytes` is a byte-SHA identity adapter and can retain
  its public API if registries are migrated atomically. Preserve exact context,
  normal/white sprite normalization, standing idle intervals and material reuse.

No native initializer/trampoline/render hook needs to change for an image-container
migration. These methods must remain structurally protected, including original
native forwarding, arguments, conflict checks and draw-fault guards.

## Manifests and heraldry identity

[MANIFEST_REGISTRY_AUDIT.json](MANIFEST_REGISTRY_AUDIT.json) enumerates all 163 JSON
atlas manifests: 127 Preview, 34 Units and 2 Icon, declaring 534 colour/mask images.
Declared total, normal and alternate frame counts agree with the actual frame tables.
Border's 116 images use `art/sha256.tsv` plus its catalogue/frame tables. Preview's
appearance inventory is exactly `units/Hoplite/assets.sha256` (420 relevant page
and manifest rows); its verifier rejects unrecorded files recursively under
`variants`. Archived PNGs must be outside that scanned tree.

Heraldry has 111 pairs, 111 standing pages, 888 facing rows and 304 source rules.
Update these data together:

- `pairs.tsv`: source-byte DDS SHA column 0, white DDS path/hash columns 1/2;
  preserve dimensions.
- `standing-pages.tsv`: colour and mask DDS paths/hashes; preserve page IDs.
- `standing-rules.tsv`: source DDS SHA column 0; preserve sprite prefix, interval,
  selected page and exact `units/` context.
- `standing-frames.tsv`: preserve all 888 rectangles/pivots and row order exactly.

Passing DDS bytes to the existing `CaptureBytes` while retaining PNG SHA keys would
silently disable the intended white/standing artwork. The audit found 119 shared
original PNG byte-hash groups; directory context must continue to distinguish
deliberately shared Vanguard pages. Identity migration needs an unambiguous
source-path/role-to-DDS-hash map and deterministic identical encoding for aliases.

## Remaining proof

Before promotion, verify every DDS header/format/dimension/mip/payload and full
content hash; every manifest/table/coverage/alias and registry source binding;
all original layout/API/tokens/resources/native flags and non-allowlisted bodies;
actual loader/preflight/deferred-getter/cleanup paths under declared boundaries;
wrong-role/format/size, corrupt/truncated, missing, changed-content and swapped
registry negatives. Bind the exact committed conversion and helper sources and
candidate DLLs to the promotion receipt. Measure actual production header/hash
reads and first-demand decode/upload separately. Synthetic CPU or logical storage
measurements do not establish live startup time, process/GPU memory or rendering.

Complete appearance/team-colour/cutaway and live load/memory acceptance remain the
author's gate. This read-only audit establishes the baseline and migration contract,
not that a lossy compressed candidate preserves every visible pixel.
