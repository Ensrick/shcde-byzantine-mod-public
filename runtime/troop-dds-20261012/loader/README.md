This helper is a proposed DDS factory for the frozen troop providers. It calls the
public installed SE `SHCDESE.Extensions.TextureExtensions.LoadDds(byte[])`. That API
uses Pfim with `decompress:false`, uploads compressed blocks, and calls
`Apply(false,true)` to release the CPU texture copy. It preserves row order and
alpha. The helper never decodes a PNG or falls back to a PNG loader.

The conversion and promotion gates own original PNG provenance, encoder identity,
quality, straight alpha and bottom-up orientation. DDS does not encode row orientation.
Physical DDS pages are padded to multiples of four with transparent pixels at the
right and top in Unity coordinates. The original logical frame rectangles, pivots,
pixels per unit and source tables remain unchanged. Runtime manifests and Heraldry
registries bind the DDS path and full SHA-256; original PNG hashes remain in the
offline conversion map and baseline rather than requiring PNG reads at startup.

The public API is:

- `DdsHeader.ReadPrefix(string path)` returns only the 128-byte legacy or 148-byte
  DX10 header. It validates the header and actual file length without reading payload.
- `DdsHeader.Size(byte[] prefix,string name)` returns `ValueTuple<int,int>` physical
  dimensions. This is a dimension-validator seam; callers use `ReadPrefix` for file
  length validation and retain their full stream hash audit.
- `DdsHeader.Validate(byte[] data,long fileLength,string name)` returns `DdsInfo`
  with physical dimensions, Unity format, header length and compressed payload length.
  A negative length means a prefix-only check; upload always supplies the full length.
- `DdsTexture.ReadVerified(string path,string expectedHash,int width,int height)`
  reads one validated file and verifies all bytes with the existing `FastHash.Create`
  BCrypt provider. The caller owns the transient returned byte array.
- `DdsTexture.Upload(byte[] data,int width,int height,string name)` validates full
  bytes, dimensions and graphics format capability, uploads through SE, checks the
  returned dimensions/format/nonreadability/single mip, and applies the original
  name, Point, Clamp, HideAndDontSave and DontDestroyOnLoad settings.
- `DdsTexture.Load(string path,string expectedHash,int width,int height,string name)`
  is the composition of ReadVerified and Upload for callers that do not capture bytes.
- `DdsTexture.PayloadBytes(Texture2D texture)` returns the actual texture's one-mip
  compressed payload length. Cache owners sum colour and mask individually while
  keeping their existing budget and lifetime policy. `DdsHeader.PayloadBytes` accepts
  an explicit format and physical dimensions without native Unity access. Both reject
  unsupported formats or nonaligned dimensions; BC1 uses eight bytes per block and
  BC3/BC7 use sixteen. Payload size is not measured driver or process memory.
- `DdsTexture.GetStatistics()` reports cumulative file/read/hash/upload/creation
  counts, uploaded compressed payload bytes and upload failure count. Uploaded bytes
  are not resident GPU, driver, private-process or working-set memory.

Accepted formats are legacy DXT1/DXT5 and DX10 BC1_UNORM, BC3_UNORM or BC7_UNORM.
The strict package contract is one mip, nonarray 2D, noncube, no volume, positive
dimensions divisible by four, exact base linear size and exact payload length.
The unused 2D `dwDepth` field may be zero or one; the pinned DirectXTex encoder
writes one. The DDS depth flag, volume/cube caps, DX10 non-2D dimension, arrays and
mip chains remain forbidden, and depth values above one are refused. Header and
compressed payload bytes are preserved rather than normalized.
Typeless, sRGB-tagged, premultiplied-alpha and unsupported DXGI formats are refused.
Exact DX10 alpha declarations 0 (unknown), 1 (straight) and 3 (opaque) are accepted.
Premultiplied (2), custom (4), reserved values and extra high bits are refused.
The conversion/release gate proves the original alpha and role interpretation:
colour coverage remains intact, and an opaque mask declaration requires the
explicit converter mask policy. Header validation neither decodes opacity nor
changes compressed channels or payload bytes. Partial native resources are destroyed
before an exception escapes. No texture or source buffer is cached by this helper.

The proposed DeferredArt seam replaces only its texture factory body: ReadVerified,
Upload, then the existing `StandingPreview.SetContext(Path.GetDirectoryName(path))`
immediately followed by `SpriteArtwork.CaptureBytes(texture,data)`. CaptureBytes
receives DDS bytes whose identity matches the migrated registry. The existing
EnsureFrame transaction, seven materials, sprite creation, owner-thread guard,
memoized failures, stable wrappers and alias-aware release remain in the provider.
The transformer must retain/reuse the exact existing FastHash type in Preview and
Units, and inject that same source into other providers that need it. It must not
overwrite unrelated eager PNG consumers.

Run the isolated checks with:

```powershell
py -3 runtime/troop-dds-20261012/loader/tests/loader_checks.py `
  --source runtime/troop-dds-20261012/loader `
  --stack <frozen-stack> --out <isolated-output>
```

The runner compiles the actual helper against captured SE/CoreModule with warnings
as errors, proves an expected RED with the original RGBA/PNG core source, then tests
the proposed source seam for both wrapper aliases. Unity, SE upload and Heraldry
are explicitly managed boundary stubs. These tests establish validation, forwarded
compressed byte identity, source-adapter transactions and resource ownership. They
do not establish actual installed IL wiring, Pfim decoding, GPU pixels or destruction
timing, visual quality, live memory or startup improvement. Those remain separate
release and author acceptance gates.

`tests/depth_header_checks.py` compiles the exact archived original header reader
and the corrected reader against one declared `TextureFormat` enum boundary. It
uses captured encoder headers and file lengths for an original RED/corrected GREEN
control, checks the unchanged bytes returned by `ReadPrefix`, and tests forbidden
depth/volume/cube/dimension/array/mip layouts. It reads no compressed payload and
does not establish pixel quality, native upload behavior or final package acceptance.

The dedicated alpha-mode check compiles only the exact `DdsHeader.cs` with a
`TextureFormat` enum boundary. It exercises modes 0/1/3 for BC1/BC3/BC7, rejects
premultiplied/custom/reserved declarations, retains opaque-header layout and
payload-length refusals, and verifies unchanged tiny synthetic DDS bytes.
It performs no image decode, Unity/SE call, native upload or game execution.
The canonical header already admits mode 3, so this regression should be GREEN
on the unchanged source; do not manufacture an old-source RED.

Run it separately in a fresh isolated directory (Root serializes compiler use):

```powershell
$work = [IO.Path]::GetFullPath('_work/opaque-alpha-header-checks-current-1')
$header = [IO.Path]::GetFullPath('runtime/troop-dds-20261012/loader/DdsHeader.cs')
dotnet build runtime/troop-dds-20261012/loader/tests/OpaqueAlphaHeaderChecks.csproj `
  -c Release --nologo "-p:TestWork=$work" "-p:HeaderSource=$header"
dotnet "$work/bin/OpaqueAlphaHeaderChecks.dll" "$work/report.json"
```
