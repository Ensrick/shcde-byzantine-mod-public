# R45 review change

Allowed: rider idle timing and horse head-accent timing/amplitude. Preserve approved fitted stance, original hands, all equipment/horse geometry, UVs, weights, rest frames and material values.

Rider motion takes 3.6 seconds instead of 1.8; horse body tempo remains 1.8 seconds. Native head/neck movement gains a brief coordinated accent with complete recovery. The mounted root and attachments follow measured body/palm/forearm/head frames. Cached cloak follows the slower rider clock; its known inherited physics limitations remain.

The first probe exposed render-time replay of the assigned horse action, silently erasing the intended accent after the pre-render checks. Reject that preview. The corrected adapter freezes each complete native horse pose while rendering, restores the source for the next time sample, and measures actual post-render pose preservation on both rigs. See README and ignored rejected observations.

Review status: PROPOSED; no author acceptance of the new timing, no sprite export or deployment.
