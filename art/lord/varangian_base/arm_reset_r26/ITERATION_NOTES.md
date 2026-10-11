# R26 retained failed trials

All outputs/logs remain under C:/CodexArtBackups/lord-varangian/arm_reset_r26
and art/varangian/_scratch/logs/Lord_Arm_Reset_R26_*. No failed scene is the
selected authority; no game installation/log was involved.

| Trial | Why it was not selected |
| --- | --- |
| reset_v1 | frame_set needs an integer frame |
| reset_v2/v3 | original edit-bone float32 rebuild is 1.01328e-6 on one weighted leaf; measure before declaring geometry corruption |
| reset_v4 | source raw arms restored, but direct carry-channel transfer leaves open crate hands inappropriate for the narrow haft |
| reset_v5 | selected reset: bind-aware human UAL2 equipped finger preset, original source mesh/weights/rest |
| fit_v5 / early checked runs | direction-angle check forgot normalization after uniform .93 scale; it falsely reported 21.565 degrees on both cups |
| fit_checked_v6 | actual right forearm contacts chest/waist despite numerical grip pass |
| fit_clear_v7 | forearm skin clears, but actual right rigid bracer intersects the chest; skin-only check is incomplete |
| fitted_v8 | axial rigid bracer roll cannot clear that overlap; no rollout or hidden success claim |
| fit_clear_v9 | body-envelope hint conflicts with strict grip fit; no scene accepted |
| fit_clear_v10 | selected equipped fit: lower diagonal shaft and whole-arm target, unchanged wrist/fingers/bounds; all actual selected forearm/bracer contacts zero |
| bound_v1 | missing Python module path; no model accepted |
| bound_v2 | bone parenting float32 skin evaluation differs by 0.01262 mm; 0.002 mm preservation assertion too tight for this evaluated transform; raw source still exact |
| bound_v3 | selected attachment; measured error below 0.02 mm, 25 source-neutral body-follow samples pass |
| covered_v1 | evaluated jacket topology has inherited masking, so evaluated vertex IDs do not equal raw source IDs |
| covered_v2/v3 | older MASK modifiers still hide upper torso; source rear face mask must replace those masks rather than run behind them |
| covered_v4 | restores rear shoulder coverage but also exposes a lower jacket hem; narrow coverage to upper torso |
| covered_v5 | selected final model: original rear upper torso coverage; old sleeve/front/lower hem hidden, original arm mesh/weights unchanged |
| audit_v5 | negative-test rollback restores only parent object, leaving cleared bone-binding metadata; harness failure, not saved model failure |
| audit_v6/v7/v8 | complete binding rollback implemented; 14 negative tests fail as intended; v8 checks selected final model |

Do not repeat the bracer roll or open crate-grip probes. Do not keep the failed
R25 wrist as an immutable success criterion. Source raw mesh equality, a socket
distance and a legal control angle are independent checks, not visual acceptance.
