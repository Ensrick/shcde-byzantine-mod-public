# Private Border Rider appearances — candidate0.1.3, uninstalled

The old shared four-coat selector cannot supply six approved coats or the seven
shield patterns. This candidate owns a new save key,
`ByzantineBorderRiderActions.Appearance`. It does not modify Preview's save
types, shared HorseCoatState, Cataphract selection, native unit identities,
orders/stats, geometry, original fists, cloth or audio.

Each owner has separate six-coat/seven-shield remaining pools. Each pool is
shuffled, picks each option once, then refills. Unit choices are keyed by the
existing exact saved Preview global identity; duplicate lower/upper paints,
camera order and ownership changes do not consume another pick. Native tagged
units, including offscreen recruits, are discovered through the public SE query
and sorted by creation identity before assignment. Stock Horse Archers and
recycled untagged native IDs are excluded. The editor ghost uses Bay/Chi-Rho
without consuming any pool.

Both choices, pool permutations/positions and future RNG states are saved
through public SE save callbacks. The parser validates a bounded payload before
replacing any state. Bad input logs an error and refuses rerolls. Handler removal
occurs during normal driver cleanup, not during SE's callback enumeration.
The mappings currently retain dead identities until map unload (100000-unit
bound); they are not pruned opportunistically during load/discovery.

The pools are independent:42 visual combinations are available, but42 recruits
are not promised to cover all42 pairings exactly once. Cataphract's requested
combined distribution is a separate protected system.

`VariantCatalog` requires all377 exact canonical layer entries for29 actions,
matching base frame tables/pivots/page dimensions, a complete export contract
and a fully hashed asset folder before the runtime attaches the existing paint
hook. It refuses a base-only bank. `ArtBank` loads only the requested layer and
caches by action/layer/appearance; all42 combinations reuse13 layer banks per
action. Active layers remain protected from eviction. The inherited768MiB
soft target is not a hard cap when many actions/variants are simultaneously
active: **actual full atlas residency and performance remain a promotion gate**.
No unreviewed DDS/compression work is assumed complete.

The driver logs each sampled unit's actual coat/shield key alongside the paired
action/phase/seat/owner observation. A post-camera sprite assignment is not pixel
appearance or in-game acceptance. Both layers use the actual owner's native
palette, while horse coat pixels remain outside the team mask.

Verification is deliberately separated:

- `StateChecks.csproj`: production pool/parser source, pure tests.
- `checks -- r166-variants`: production Preview identity/save adapter with named
  fake native-unit/archive boundaries. Actual deployed SE interfaces are compiled
  separately; the shim does not prove the native archive backend.
- `checks -- lifecycle <fresh-folder>`: actual production Awake/driver/hook/
  assignment/cache paths, with synthetic one-pixel textures and explicit fake
  Unity/MonoMod/native boundaries. Not a visual variety proof.
- `check_contract.py`: malformed complete/missing/duplicate/layout/hash/runtime
  selector packages on the explicitly synthetic fixture. Never native art proof.
- `build_source.py`: isolated committed source, fresh official dependency check,
  warning-free build, metadata/routing checks, the above tests and candidate ABI.
  Read-only; not a release builder or installer.
- `stage.py`: the complete real variant package is mandatory; all catalog/mask/
  hash/proof checks and committed build precede any candidate packaging.

Only the completed native R166 export can establish real appearance coverage.
Source tests/self-review do not close U-BOR-04/06. No new game test is requested
until all six coats and seven round shields are included and reviewed. No game
or desktop launch is performed by this work.
