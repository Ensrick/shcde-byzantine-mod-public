# Building the owning Preview DDS provider

The Preview project requires explicit generated page identities. A direct build
without `DdsPreviewPageIndexDataSource` fails before Csc. Generate that file with
the maintained command below, then pass its absolute path to the owning project.
Use a committed source export, an owned output directory and an explicitly
frozen dependency stack containing the exact reviewed SE 2.14.3 assembly.
Build the matching Heraldry helper first, then pass its absolute assembly path
explicitly to each of its three direct consumers: Preview, Units and Icon.

```powershell
$indexSource = Join-Path $ownedBuildDirectory 'TrustedPageIndexData.g.cs'
python -B runtime/troop-dds-20261012/transform/generate_preview_index.py `
  --contract $acceptedContract `
  --contract-sha256 a9faac75f7bcd9c5c90c58708043ad4ef9d25e016e3e6e84b14db661dd323a57 `
  --data-sha256 34ecf9a490ad7a641deb12e3c4eaf087f93a2e5206bef275bde61e76566e5ad5 `
  --out $indexSource
if ($LASTEXITCODE -ne 0) { throw 'Preview identity generation failed.' }
dotnet build runtime/preview/ByzantinePreview.csproj -c Release `
  "-p:GameDir=$frozenDependencyStack" `
  "-p:HeraldryReferencePath=$freshHeraldryAssembly" `
  "-p:DdsPreviewPageIndexDataSource=$indexSource"
if ($LASTEXITCODE -ne 0) { throw 'Preview compilation failed.' }
```

Set `$ownedBuildDirectory` to an existing absolute scratch directory,
`$acceptedContract` to the exact completed converter contract and
`$frozenDependencyStack` to the frozen build references. Set
`$freshHeraldryAssembly` to the absolute path of the newly built matching
Heraldry DLL, outside the immutable dependency stack. Preview, Units and Icon
accept the same `HeraldryReferencePath` property and refuse a missing file
before Csc. Ordinary callers retain the GameDir fallback; coordinated release
builds must supply and pin the fresh helper explicitly. Border has no direct
Heraldry reference. The current accepted contract has 324 Preview identities (162 colour/mask pairs). A changed contract
requires its own reviewed contract/data hashes. The generator accepts no stub,
live-asset discovery or payload-learning option, and refuses existing outputs.
It calls the same `generate_preview_trusted_index` implementation used by the
transform route, with `code_only=False`.

The future owning release recipe must run this generation step before capture
and both compiler builds. Its actual Csc inputs must contain the shared
`loader/TrustedPageIndex.cs` and generated file exactly once, with the generator,
contract and generated source hashes recorded and stable. Capture must also
prove that all three direct consumers resolve the same newly compiled Heraldry
assembly through `HeraldryReferencePath`, rather than the old stack helper. The existing
`source-build` packaging command consumes those compiler/QA records; it does not
generate them or convert a manual compile into a release.

This is a compile-only route. The retired `runtime/preview/install.ps1` copied
PNG art and cannot deploy the DDS provider. Deployment uses the committed DDS
release/transaction gates and coordinated dependency cohort. Private fixture
entry flags or constructed tiny data factories are test boundaries and do not
belong in the production project or owning-source manifest validation.

## Prospective0.1.18 one-bank layout candidate

The legacy generator above remains strict324/162. The separate committed `../troop-dds-20261012/layout/produce_bank.py` route creates a fresh source-bound bank and exact overlay from the frozen one-bank proof; `generate_layout_index.py` derives330 paired identities from that overlay and records its actual generated-source hash. Pass only that newly qualified source through `DdsPreviewPageIndexDataSource`; never reuse the historical private index. No build, install or native acceptance is established by these source instructions.
