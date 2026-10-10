# Continuous melee-death cloak: r10

3D-APPROVED 2026-10-09: "Ok, good, I see no issues." Exact selected scene and
media are pinned in AUTHOR_APPROVAL_2026-10-09.json. Original melee R1 was rejected for a split cloak;
the earlier R5 body/fall approval and separate R25 climbing approval stay scoped.
Source SHA-256: `a1741d2fd682adb82573cee92e033be5b9265d02ae08fea633c1ac1d97d285b1`. Selected scene SHA-256:
`517d7a0a1127a5db04db771abfc81ca6f3cf723bfcb20980278b858ad9cb464b`. No game/export/installation changes.

The original shoulder wrap and back mantle now share one rendered garment and
a correctly wound seam. Fresh coupled native cloth uses sewing springs,
original neckline support and animated body/gear/floor colliders. Twenty
standing warm-up frames settle the join before the 0..162 action; those frames
are excluded from the previews. The displayed freeze is checked against every
native solved sample, including actual KEY action-slot binding. The original
body, release, passive shield, blood and finger actions are unchanged.

![Game-angle preview](C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/review/sword_melee_cloak_join_r1/r10/varangian_sword_melee_game_joined_cloak_r10.mp4)

[Quarter view](C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/review/sword_melee_cloak_join_r1/r10/varangian_sword_melee_quarter_joined_cloak_r10.mp4)
and [side view](C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/review/sword_melee_cloak_join_r1/r10/varangian_sword_melee_side_joined_cloak_r10.mp4).
All three contain 163 native frames at 30 fps, 5.4333 seconds. Actual MP4 sample
and timing tables were checked; no interpolation or skipped native frames.

Checks: 76 original meshes,
54 material graphs, actual decoded source images,
65 rig bones and all
191 original actions with their complete curves preserved.
Saved garment is one connected component, with no nonmanifold edges. All 163
displayed integer samples have zero new upper-cape/seam contact rows against
the eleven named body/gear targets and zero cape-floor issues. All 489 rendered
samples were self-inspected by Sol/Codex across 21 numbered native banks;
initial/impact/settling stills were also viewed at native size. Alpha bounds
are clear of every frame edge. Hashes and exact coverage: REVIEW_RECEIPT.json.

Limits: the whole garment report retains 662 contact rows,
including neckline/head/mail/wrap contacts. These are not waived or certified
collision-free by the new seam gate. The original source contact probe covers
only 0, 5, 54; it does not establish that every retained contact is inherited.
No subframe, penetration-depth, full-containment or cloth-self-contact
certification. Native frame inspection is a self-review, not independent review, and does not
establish in-game quality. The author's separate verdict approves the selected
R10 3D preview; complete-unit sprite export and game acceptance remain pending.
