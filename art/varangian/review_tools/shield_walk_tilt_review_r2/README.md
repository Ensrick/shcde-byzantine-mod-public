# Walking shield carry: still R2

PROPOSED STILL ONLY. Author request2026-10-09: "Ok, let's see it".
Existing sword walk R2, frame15, source hash300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3.
Reused existing onehand_shield_tilt_r2 output; no scene or animation rewritten.
The shield arm moves forward/outward and the shield top is6degrees outward,
instead of27.85degrees inward after spacing alone. Original fingers/wrist retained.

![Front](../../review/onehand_shield_tilt_r2/top_out_front.png)
![Side](../../review/onehand_shield_tilt_r2/top_out_side.png)
![Quarter](../../review/onehand_shield_tilt_r2/top_out_quarter.png)

The original report checks shield triangles against torso, clothed backing and
arms at this one pose (all0). This is not an all-frame or arm-anatomy pass.
Shield origin translation is stable; a complete palm/strap orientation audit
remains for the moving correction. The sampled walk-source cloak is unchanged;
no fresh cloth bake or transfer of the later corrected death cloak was made.
Tight upper-body views intentionally crop sword/feet. Front, side, quarter and
the spacing-only side comparison were self-inspected. Exact inputs/media and
actual limitations are pinned in REVIEW_RECEIPT.json. Author verdict pending.

Next: position verdict, then apply to both sword/axe walk loops with continuous
forearm mounting, grasp/guard/contact and fresh cloak/full-native review.
No sprite export, install, game/desktop input or new approval.
