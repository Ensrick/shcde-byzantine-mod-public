# Horse sources

## The horse in use: Quaternius, Ultimate Animated Animal Pack, "Horse"

- **Creator:** Quaternius.
- **Licence:** **CC0 1.0 Universal** (public domain dedication). No credit is required.
  - The pack page says "CC0" and links the CC0 1.0 deed.
  - The pack's own `License.txt` says "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication"
    (vendored verbatim as [`assets/LICENSE_UltimateAnimatedAnimals.txt`](assets/LICENSE_UltimateAnimatedAnimals.txt)).
  - Poly Pizza lists the same horse as "Licence: CC0 1.0".
- **Accessed:** 2026-09-26.
- **Pack page:** https://quaternius.com/packs/ultimateanimatedanimals.html
- **Download:** the Google Drive folder that the pack page's Download button opens,
  https://drive.google.com/drive/folders/1uJ3N5HfB7jKTseJUNQr3N4YaN0UuEtHk
  - `Blends/Horse.blend` (Drive file id `1XEstRdaMvbc7Xb5tK_mk6KP6fkFz_WXh`);
  - `License.txt` (Drive file id `1F2uy8T2fRpdc6gZ4mnS02_C2E63WvKtn`).
- **Mirror, not vendored:** Poly Pizza, https://poly.pizza/m/qvTrSG9pZF ("Horse" by Quaternius, animated,
  uploaded 2021-09-07), GLB `https://static.poly.pizza/d37dbc87-ca61-4b2c-a2da-d2f0c4240bef.glb`. It is an
  FBX2glTF conversion with the same 50-bone rig and 13 actions.

### Vendored files

| File | Bytes | SHA-256 |
|---|---|---|
| [`assets/Horse.blend`](assets/Horse.blend) (saved by Blender 2.79; opens in 4.4) | 2,850,084 | `56cb97026a6f4dbd9024e94cc58784e94e635042e4686b4c2344bf1eba715e01` |
| [`assets/LICENSE_UltimateAnimatedAnimals.txt`](assets/LICENSE_UltimateAnimatedAnimals.txt) (the pack's `License.txt`) | 364 | `83d8959f9fc56353ed571fbe2dc52e4bcd64508e2399501cd45ac2ce3df0bf8c` |

### Credit text, ready to paste (optional under CC0)

> Horse model and animations: Quaternius, Ultimate Animated Animal Pack (https://quaternius.com), CC0 1.0.

### Licence note: the site-wide licence changed

Since 2026-08-28, https://quaternius.com/license.html shows the **Quaternius Asset License (QAL) v1.0**.
- It covers assets "released by Quaternius under this License".
- Its section 7 says licence changes do not apply to assets already obtained under an earlier version.
- This pack's own page and `License.txt` still say CC0 1.0 (checked 2026-09-26), and a CC0 dedication
  cannot be withdrawn.
- Even under the QAL, using the horse in the mod is allowed without credit. The QAL only forbids
  redistributing the model itself as an asset.
- The Quaternius UAL1 and UAL2 clips in `art/shared_humanoid/assets/` are in the same position.

### What the file holds

- **Mesh** `Horse`: 1,093 vertices, 2,182 triangles, and 8 flat-colour materials: `Main`, `Main_Dark`,
  `Main_Light`, `Hooves`, `Hair` (mane and tail), `Muzzle`, `Eye_White` and `Eye_Black`.
- **Armature** `AnimalArmature`, 50 bones:
  - spine `Body`, `Back`, `Torso`-`Torso3`; neck `Neck1`-`Neck3`; `Head`; four ear bones per side;
  - fore legs `FrontShoulder`, `FrontUpperLeg`, `FrontLowerLeg`;
  - hind legs `BackShoulder`, `BackLeg`, `BackUpperLeg`, `BackLowerLeg`;
  - tail `Tail1`-`Tail7`;
  - IK hoof controls `IKFrontLeg` and `IKBackLeg` (unparented) carrying the hoof bones `FF` and `FFB`,
    with pole targets. The fore legs are 2-bone IK chains, the hind legs 4-bone chains.
- **Actions** (30 fps, frame ranges):

  | Action | Frames |
  |---|---|
  | `Walk` | 0-35 |
  | `Gallop` | 0-18 |
  | `Idle`, `Idle_2`, `Idle_Headlow` | 0-100 each |
  | `Eating` | 0-180 |
  | `Attack_Headbutt` | 0-31 |
  | `Attack_Kick` | 0-30 |
  | `Death` | 0-30 |
  | `Gallop_Jump` | 0-44 |
  | `Jump_toIdle` | 0-52 |
  | `Idle_HitReact_Left`, `Idle_HitReact_Right` | 0-20 each |

- **No trot and no canter** in the pack.

## Real size

`build_horse.py` writes `Horse_RealSize.blend` and `data/horse_source.json`:
- **Scale:** × 0.408201 puts the withers 1.500 m above the hooves' lowest point. The withers are the
  highest body point where the mane ends, in the standing `Idle` at frame 0.
- **Resulting size:** head top 1.97 m, nose to tail 2.32 m, 0.58 m wide, front to hind hooves 1.28 m.
- **Placement:** the origin is the ground point midway between the front and hind hooves.
- **Method:**
  - the scale is baked into the bones' rest and the mesh, and every location key is scaled with it;
  - object scale stays 1;
  - replayed against the source, every action except `Gallop_Jump` matches within 0.013 mm;
  - `Gallop_Jump` is 35 mm off at the top of the jump, where the 4-bone hind-leg IK is at full reach and
    its solve is not unique. It is not used.

## Other candidates checked on 2026-09-26 (not used)

| Asset | Where | Licence | Why not |
|---|---|---|---|
| "Horse" by Quaternius (2023) | https://poly.pizza/m/D3hAeqeDBE | CC0 1.0 | 17-bone rig with one bone per leg, neck and tail; `Walk` and `Run` only |
| "Horse" by Quaternius | https://poly.pizza/m/F8HAAcLeBL | CC0 1.0 | Not animated |
| "White Horse" by Quaternius | https://poly.pizza/m/bEdE4rmZy9 | CC0 1.0 | The same horse and actions with a white coat |
| "Rigged Horse" by Lyndon Daniels, rigged by ChadM | https://opengameart.org/content/rigged-horse | CC0 | Rig only, no animations |
| "Blender horse rig Alex" by waylow | https://opengameart.org/content/blender-horse-rig-alex | CC-BY 3.0 | Rig only, no animations |
| "LowPoly Animated Farm Animal Pack" by Quaternius (2018) | https://opengameart.org/content/lowpoly-animated-farm-animal-pack | CC0 | An older pack by the same creator; not downloaded |

**Not searched:**
- Sketchfab, whose downloads need a signed-in account.
- Other shops.

No NC or ND licence, no ripped game asset and nothing from Firefly was considered.
