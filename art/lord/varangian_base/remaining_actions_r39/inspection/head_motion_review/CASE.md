# Lord inspection: rejected head shake

Author report: “What is that head shake? He's shaking his head like a nervous tick.”

The rejected V6 uses Quaternius UAL2 `Idle_No_Loop` at65% amplitude over2.25s.
Actual saved build matrices show three negative head-yaw troughs at source
frames30.5,45 and59.5 (about-9.4degrees), alternating with recoveries38,52 and67.
That repeated gesture occupies about0.61s. The earlier31-pose donor review
misclassified it as a restrained inspection. Numerical continuity/grip checks
did not check the motion's meaning or the repeated visual shake.

The narrow candidate interpolates the complete active body pose from actual V6
frames0,23,30.5 and135. All channels use the same quintic phase blend:75frames
to the first glance,30frame pause,90frames to the other glance,30frame pause,
then60frames to exact original recovery. It does not repeat the extra shakes.
Review duration4.75s is separate from the eventual native2.25s mapping.

Protected: original source file/action, all meshes/materials/weights/rest/limits,
fists, static paired-arm carry and planted lower body. The approved R38 walking
source/media remain untouched. This is a new action in a separate scene.

`build_scan.py` saves and reopens the candidate, checks all571 half-frame
guards/fists/paired grasp/actual equipped soles and angular steps, both pauses
and full recovery holds. Actual contact/containment, complete production media,
fresh cape and author acceptance remain separate; these checks cannot approve
the art. `dispatch_scan.py` retains the original5GiB sustained15s launch,
300s startup bound,2GiB live reserve,CPU2/BelowNormal and600s child limit.

Actual baseline regression: `check_scan.py` reads the independently reopened
V6 audit (SHA256 `8e6af22741b5f0b2e7e74de492d0989390beaf4b6b8f009122a9c799931bde5a`).
Its 271 half-frame observations reach 162.19 degrees/second of head yaw and
seven significant direction reversals. That fails this specific slow-scan
contract: at most 24 degrees/second, two deliberate direction reversals,
monotonic travel between glances, two 0.5 second pauses and exact recovery.
The thresholds are an artistic timing contract for this inspection, not
universal anatomy limits. Candidate checks use its actual reopened observations;
an analytic plan or synthetic fixture cannot substitute for them.

Saved result: root G57 completed a new candidate (SHA256
`38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef`).
All 571 saved half-frame checks passed. Actual head yaw peaks at 17.77
degrees/second with two significant direction reversals, and both pauses and
the recovery match the temporal contract. `REVIEW.json` binds the saved scene,
full observations, native process receipt and actual RED/GREEN regression.

State: corrected body action and complete three-view pixels are ready for author
review. Cloak physics, native cadence and author approval remain pending. The
rejected inspection and approved walking source/media remain intact.

Complete corrected three-angle preview and all519 panels are now reviewed; see [MEDIA_REVIEW](MEDIA_REVIEW.json) and [root pixel review](ROOT_PIXEL_REVIEW.json). G59 rear process failure remains disclosed; its complete output was separately revalidated for offline art review. Author acceptance/cape/native/export remain open.
