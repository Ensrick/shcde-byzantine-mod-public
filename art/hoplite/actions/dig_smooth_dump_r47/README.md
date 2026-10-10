# R47 smoother, faster loaded digging

The author accepted R46 as a suitable digging motion and asked for smoother, faster motion with dirt dumping. `R46_AUTHOR_APPROVAL.json` records that verdict separately from the proposed R47 polish. The accepted source stays immutable.

R47 retains the accepted body/shovel phase poses, character and prop geometry, original fingers, left underhand and right overhand grips. The complete cycle is 3.2 seconds instead of 4.8 (1.5 times the cadence). Cubic phase travel shortens the stationary tails. Smoothed tool-relative hand rotations and elbow guides are reconstructed on the original native arm circles, with the existing anatomical and temporal limits checked before saving. Native baking is 120 fps; the final review is 30 fps.

Fourteen dark loam grains collect on the correctly oriented blade, lift with it, clear its side edge and drop beside the unit. They tumble under gravity and remain visible through recovery, then reset while hidden for the loop. Edge release is an authored impulse plus measured blade velocity, not a complete contact physics simulation or persistent terrain system.

Review media: `out/motion_4view.gif`, full-size `out/motion_4view.mp4`, `out/game_loop.gif`, and unscaled phase boards. The diagnostic previews hide the back shield to expose both arms; the saved scene retains it. The soil patch exists only in the preview. Renderer manifests bind each image to the saved candidate. `VISUAL_REVIEW.md` records actual pixel review.

Checks cover 769 saved whole/half-frame samples, anatomy, grip attachment, temporal bounds, planted feet, loop, unchanged original geometry, exact accepted body/tool phase poses, dirt attachment/release/floor stop, and encoded media timing. `REVIEW.md` preserves failures and their fixes. Clothing overlaps and exact finger/tool surfaces remain open and are not certified by these checks.

The proposed reusable human bank is `out/shared_human_body_bank.json` (65 bones, 385 native frames, 120 fps). Receivers must preserve the tool-relative grips and validate anatomy, attachments and costume. Reverse filling and sprite/game adaptation remain open. This revision writes no game files and leaves installed B4 dig/fill unchanged.
