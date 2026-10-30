# Finite native variation qualification

The old strict comparator and its failed report remain unchanged. This separate,
model2 CLI compares an unchanged original render, its actual repeat, and a
candidate. It links and embeds the same three production decoder/compositor/shadow
sources at `b3b3269eddacc85091784d0eda7616125e156d7b`; embedded normalized hashes
refuse changed build inputs.

```text
dotnet Variation.dll --original A_MANIFEST --repeat A2_MANIFEST --candidate C_MANIFEST --out NEW_REPORT
```

All manifests use `cat-low-memory-packets/1` as documented by the strict
comparator. They require distinct packet roots and files. Actual qualification
requires lance_walk phases 74/75 and mace_walk phase 127, all eight facings,
74 component layers and six real projected shadows: 1,920 packet pairs and
39,744 appearance/palette compositions for each comparison. Only explicitly
synthetic controls may declare a smaller complete phase domain.

Both original/repeat and original/candidate must pass. Raw origins, extents,
alpha and decoded shadows remain exact. Native RGB/team values may differ by
at most one adjacent positive binary16 value; changing a team 0/1 endpoint
refuses. Covered depth may differ by at most one integer millimetre. Integer
millimetres are recovered from the production decoded float without applying
an inaccurate float comparison against .001.

The check inspects every changed covered-layer pair ordering in each actual
three-layer appearance. A crossing requires an ORIGINAL depth gap of at most
one millimetre. A separate original layer copy retains original RGB, alpha,
and extents and receives only validated compared depth values and changed
nonendpoint adjacent-half team inputs. Original RGB and alpha remain unchanged. The actual
production compositor uses those layers and the original real shadow to
produce a legal reference. Schema `cat-native-variation-comparison/2` reports
`validatedTeamPropagations` per comparison and preserves all normal original
mask differences beside the legal-reference comparison. Compared output must match that reference's full
mask, alpha and extents exactly, with final RGB differences at most one byte.
No pixel is ignored and no global large mask or RGB allowance is introduced.
When neither covered pair ordering nor selected component team inputs change,
the legal result equals the original composition and that exact composition is reused.

Model1 and its failed native original-repeat report remain preserved at commit
`8ffa844419b38fa8119cea75a4b278ea5a913aa4`; the reviewed model1 executable bundle
also remains preserved locally. Its unchanged-renderer control demonstrated a
one-adjacent-half nonendpoint team input changing the final byte across a
rounding boundary. Model2 broadens the legal original-field reference only by
that validated input propagation. It does not permit a final mask byte error.
Two-step team changes, endpoint changes and every other original numeric bound
still refuse. Original-repeat and candidate must each satisfy the same model.

`--self-test-frame-guard` runs the actual final-frame gate on synthetic identical
frames and on a frame with exactly one mask RED byte changed at the final-frame comparison
boundary. It requires that the tampered frame fail, and emits explicitly
non-qualification JSON. This gate control is not native render evidence.

Only one facing's three input sets and two legal sets remain retained, bounded
by a 512 MiB decoded-data budget. Encoded/decompression/CLR/compositor transients
are excluded from that estimate and process peak counters are also reported.
No composed image corpus is written. Parent qualification must separately bind
actual source/pose guards, decoded texture reload proof, invocation/process
closure, bank preservation, memory and timing. A comparator pass alone does not
qualify a full animation or a game installation.

```text
python test_variation.py --dll BUILT_Variation.dll --work FRESH_OWNED_FIXTURE_DIRECTORY --dotnet DOTNET_HOST
```

Controls exercise the real CLI and production codecs using small synthetic
packets. They do not render, launch the game, mutate source art or prove native
pixel quality. All SDK/cache/temp settings must remain in copied child
environments, including both safe first-use flags set explicitly to false.
