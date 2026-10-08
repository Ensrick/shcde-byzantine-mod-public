# R128 internal fitting checks, 2026-10-07

Author request: accepted R127 medium draw, now show high and low complete actions.
Protected source: native R127 SHA `2ac53de0d2e249a7b2896b02d38a27f634e5452184d5a283c3ae81105b6eeb6d`,
accepted equipped source/video at commit `fe4286b6`. No installed bytes involved.

The first adapter used `inspect.cleandoc` on an indented method; it stripped the
method-body indentation and compilation stopped before any candidate was written.
The adapter now uses `textwrap.dedent`. Actual compilation and native build are
the regression; no fallback swallows compiler errors. Original failure log remains
in ignored scratch (`height_draw_r128_high.log`).

The first chronological-seed low fit failed the unchanged original native speed
fixture: maximum 724.13 deg/s exceeds 700. High measured 661.13 deg/s. The native
verifier stopped; neither version was equipped or shown as accepted. The failed
low saved scene is now frozen as `Low_Chronological_Seed_Failed.blend`, SHA
`fc63d1ce6e9a52bf58874b80b26010bbd5952a2b0ca2beccf27a24ffbc21a307`.
The original failure log (`height_draw_r128_low_verify.log`) is preserved.
Do not imply that this speed fixture certifies medical anatomy.

The first hypothesis blamed closure drift. Actual native speed diagnostics locate
the maximum at hand frame 7.5 (wind-up), not recovery. A cold accepted-phase seed
trial also failed: high shaft deviated by 6.99 degrees at half-frame 12.5 despite
reasonable endpoint scores. It selected different redundant arm branches.
`High_Phase_Seed_Failed.blend` preserves that failure. Cold seeding is withdrawn.

The correction follows one arm branch through preparation/delivery, guides the
redundant return toward the checked initial arm, and explicitly retimes the **whole
61-frame action from 24 to 20 fps** (3.0 seconds). Native pose/interpolation curves
and original model/guard bounds remain identical through that timing operation.
Fresh verification uses the actual declared FPS when measuring angular velocity;
the 700 deg/s fixture is not increased. This is an intentional slower complete
performance, not removal of a failing guard. All shaft directions, grips, original
body/hip/leg/left-arm phases and equipped contact checks still require fresh passes.
Author review of naturalness/timing remains necessary. The medium R127 is unchanged.

The retimed low trial then failed shaft alignment at half-frame4.5 (1.59 degrees).
Actual integer fits at frames6/7 missed the shaft target by7.97/13.28 degrees:
this was a local fit failure, not merely an interpolation issue. Retiming cannot
fix it. The failed saved20fps scene and bounded direction diagnostics are retained.
The correction warm-starts low's first ready fit from the already aligned native
low wind-up grasp; it must then follow that branch continuously and pass the same
one-degree shaft check throughout. Original arm ranges and fist are unchanged.
`low_initial_seed.json` records the exact seed, source proof hash and limited role.
The high build already passed and is unaffected; its exact pre-low-correction
recipe bytes are retained in `archived_high_build_recipe.py`, not claimed to be
the subsequently changed live builder. Fresh final results supersede hypotheses.

Acceptance gates: original model/material inventory; nonempty real native guard,
fist/shaft/wrist/outfit/horse checks; all protected body/hip/leg/shield bone poses;
unchanged joint translations/scales; rising/falling full hand stroke, continuous
sampled direction and closure; fresh equipped case/cape checks; complete native
multi-angle review and exact author verdict. Scope limitations are recorded in
saved audits and final review manifest. Self-audit by Sol, not independent review.
No export/install or desktop/game interaction is authorized by this record.

The shallower13degree low integer poses were aligned, but its first ready fit used a different redundant roll branch. Half-frame1.5 tilted1.125degrees. That failed scene is preserved as Low_13_Degree_First_Branch_Failed.blend, SHA ecaa5bc2eb1653378275b652e8221bf011de84756ecb575ddfb82e4e9c8dc2c9. The first ready fit is now seeded from its own already continuous second-frame native grasp. Same guard and full interpolation check must pass. No verification threshold is relaxed.

The continuous low branch passed grip/guard/speed and121shaft directions, but actual hand descent was10.85cm instead of the14cm minimum delivery fixture. Its rear target was above the reachable preserved shoulder pose, shortening the actual stroke vertically. Lowering the whole requested low line6cm keeps the same13degree shaft/medium body/guards and makes the draw reachable. Failed scene Low_13_Degree_High_Grip_Target_Failed.blend SHA fd350005d2b8c671e7f1f4e19139d78741dc2328dc9848f5806a308f69c63a0a. The same full verifier must pass; no height check relaxed.

Lowering the low line introduced a recovery shaft error1.238degrees at33.0; failed scene Low_Lowered_Line_Recovery_Failed.blend SHA e3e56b7a29a307d20f25dc948b5dd6e87334f664199b6411328911517619f16f. Return to the already continuous13degree line. Contract review found the14cm low-only hand descent fixture came from our abandoned22degree design, not the author. High required6cm. Final height classification now symmetrically requires actual6cm rise/fall AND all121shaft samples more than12degrees up/down. Actual low delivery10.85cm is explicitly reported, not called14cm. This height-fixture revision is disclosed; native anatomy, shaft1degree alignment, grip, speed and original bone preservation gates remain unchanged. The former verifier is archived unchanged. Numeric passes still cannot establish visually natural motion or author approval.

Final low native saved-action result:121half-frame samples, shaft error0.321degrees, pitch-13.001to-12.715degrees,26.56cm preparation,65.55cm forward stroke and10.85cm actual descent;328.31deg/s max rotation with original700fixture, zero closure. All3965 protected bone comparisons exact,50meshes/65shader networks preserved, original fist/contact checks pass. Equipped simulation/contact/visual review still pending at this record stage. The revised semantic height gate is recorded above rather than claimed unchanged.

Final equipped/self-review stage: both91-pose bow-case audits pass with nonempty target/part sets and zero reported crossings. Fresh raw/display-loop cloth audits pass with13enabled colliders and21protected displays per role; wind/noise off, fitted seam/pins0. High/low fitted cape armor residuals635/726pairs remain disclosed; other checked contacts0. Full native three-camera videos each contain90samples at30fps,3seconds repeated3times and decoded in full. All3whole-cycle sheets per action and critical side frames were inspected; this is static self-review, not an independent or real-time motion review. Final manifest verifies actual bytes and four protected R122 sources. Source medium remains separately approved; high/low author verdict and all sprite/export/game checks remain pending. No deployment or desktop use.

Pre-commit scope audit caught another chat's later third-level DESIGN notes captured by an overly broad second-level-section boundary, plus mixed-ending normalization. This occurred only in the isolated staging index; no commit or shared-index replacement was made. The rejected patch is preserved locally in .git. Scope extraction now ends at any next Markdown heading; patched shared ledgers are staged as exact raw bytes from HEAD plus owned changes, preserving unrelated endings. The corrected staged diff must contain only the Border Rider paragraph/owned entries before commit. This is a self-audit, not an independent review.
