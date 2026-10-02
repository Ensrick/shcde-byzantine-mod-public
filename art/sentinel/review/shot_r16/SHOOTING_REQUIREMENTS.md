# Sentinel shooting requirements — 2026-10-02

The Sentinel uses the Archer carrier. Its shooting consists of a shared draw
followed by one of three aim/release branches. Taking an arrow and nocking it
must fit into the draw; there is no separate reload slot in this carrier.

| Sequence | Unique phases per facing | Sprite slots | Visible content |
| --- | ---: | --- | --- |
| Shared draw | 8 | 256–319 | Reach to hip quiver, withdraw arrow, bring to string, nock, raise bow, draw to anchor |
| Level aim | 1 | 320–327 | Hold full draw toward target |
| Up aim | 4 | 448–479 | Transition from shared level draw to higher target |
| Down aim | 4 | 544–575 | Transition to lower target |
| Level release | 8 | 384–447 | Final tension, loose, follow-through, lower/recover |
| Up release | 8 | 480–543 | Same events while aimed higher; recover to shared draw |
| Down release | 8 | 576–639 | Same events while aimed lower; recover to shared draw |

These are **41 unique phases per facing, across eight facings: 328 unit images**
for the shooting set before team masks/shadows. This count does not include
the rest of the Archer's states. The level preview has 17 unique phases.

The held arrow must disappear at **release phase 6**. The engine creates and
renders the flying projectile separately. A second arrow-flight animation in
the unit sheet is unnecessary. The recovery belongs to release phases 7–8.

## Timing and evidence

The local carrier investigation records the actual installed animation tables
and disassembly references in [CARRIER_ARCHER.md](../../../hoplite/CARRIER_ARCHER.md),
shooting states 4/5/6. This is existing local static research plus the earlier
Expansion live observations cited there, not a new game test in this review.
[unit_sentinel.py](../../../../runtime/preview/tools/unit_sentinel.py) agrees
with its slot map; [build_shot.py](../../b3/build_shot.py) provides the review
phase specification.

At the repository's approximately 40 updates/second timing assumption, each
table entry has delay 2, lasting three updates (75 ms):

- Draw: `1×4, 2×3, 3×2, 4×2, 5×2, 6×2, 7×2, 8×2`: 19 entries, 1.425 seconds.
- Level aim: phase 1, one entry. Up/down aim: `1,1,2,2,3,3,4,4`, eight entries.
- Release: `1, 2×2, 3×3, 4×4, 5×5, 6, 7, 8×6`: 23 entries, 1.725 seconds.
- The nominal level pass is 129 updates, 3.225 seconds. The game's targeting
  and state transitions still control actual gameplay. GIF delays round to
  10 ms; the MP4 uses exact 40 fps and duplicated update frames.

## Human movement reference and available source clips

World Archery describes raising and drawing to the face, execution of the
shot, then maintaining follow-through. Its beginner material also teaches
nocking and release. These support the motion order and sustained bow support;
they do not establish a historically specific Byzantine release or grip:

- [World Archery — Recurve](https://www.worldarchery.sport/sport/equipment/recurve)
- [World Archery — Beginners' Awards Program](https://extranet.worldarchery.sport/documents/index.php/?doc=4658)

The locally available original CC0 Quaternius UAL1 and UAL2 Standard GLBs have
43 actions each. Their animation-name inventories were read directly for this
review; neither contains a bow draw/nock/shoot clip. The earlier Sentinel build
borrowed UAL2 `Idle_Shield_Loop` coordination, then authored bow targets. That
idle is not an archery reference. The B3 procedural shooting checkpoint remains
an adaptation to inspect, not an accepted quality benchmark.

## Current review scope

R16 previews the old B3 **level** shooting motion on the exact current armor,
helmet, hip quiver and accepted R15 diamond back shield. The old adapter hides
later Sentinel attachments; the local review restores the accepted shield.
No geometry, saved actions, shared runtime or approved pattern files are edited.

Up/down shooting exists in B3 but has not been freshly reviewed with this body.
After the level shot is accepted, review up, then down, one at a time. Ready,
walking, melee, climbing and other carrier actions remain separate review items.
No new sprite export or installation is part of R16.
