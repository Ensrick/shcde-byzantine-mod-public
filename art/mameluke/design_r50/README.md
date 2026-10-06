# R50 shield and lance on the back while shooting, 2026-10-05

Author on R49: "Good, if he's a lance variant, I need to see the lance on his
back when he's shooting. I also need to see his shield on his back while
shooting, unlike the border rider who's small shield fits the arm fine while
shooting."

`render_back_carry.py` is R49's scene (Border Rider forward shot, motion
unchanged, Mameluke R42 body and gear) plus:

- shield R28 and its handle leave the bow hand: front facing backward, eagles
  upright, centred at spine_03 and held rigidly to it. Ray casts over the
  shield footprint against the deformed lamellar, sash, helmet and head put the
  back surface 0.213 m behind spine_03; the shield sits 0.02 m off it
  (shift 0.243 m);
- lance variant: the R42 lance takes the Border Rider's slung-spear line
  (2.40 m spear; lance 3.20 m centred on it, head up, 32 deg from vertical),
  pushed 0.157 m outward so the shaft passes 3 cm outside the shield; rigid to
  spine_03. The Border Rider's strap fits his spear, so it stays hidden: there
  is no sling strap yet;
- reins hidden while shooting, as R80's are.

Rendered: lance variant, stationary and riding, every second native frame,
game, side and back views. Not rendered: sabre variant (shield only; same
placement). Not measured: drawing elbow against the shield's upper edge at
full draw (visually close), strap fitting. Front barding still skinned only to
the horse; R51 ports the Cataphract's barding cloth physics to the gallop.

    (from shcde-byzantine-mod) pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script <worktree>/art/mameluke/design_r50/render_back_carry.py -Tag claude_mameluke_r50_lance -ScriptArgs "variant=lance,modes=stationary+riding,step=2"
    py -3 art/mameluke/design_r50/compose.py lance

Clips on D: `design_r50/mameluke_lance_{stationary,riding}_back_carry.gif`.
