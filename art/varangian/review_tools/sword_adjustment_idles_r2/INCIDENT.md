# Rejected smooth combined idle — 2026-10-10

Failure is author 3D motion review, not a failed installation. Exact report and
failed scene/clip hashes are in FAILED_BASELINE.json. Previous helpers/logs,
all native frames, clips and contact failures remain in sword_fidget_idle_r1.
No game log/installed bytes are relevant because that candidate was never installed.

Observed: the author requests two separate, slightly larger jerky adjustments.
Reproduced source defect: the old builder authors two broad sin^4 envelopes in
one120-frame action. Each movement takes about two seconds with gradual easing.
Prior preservation/contact tests never tested separation or the requested timing.

Correction: start from the same quiet current outfit/grasp checkpoint and produce
separate90-frame actions, shorter asymmetric lift/check/tug/hold/settle envelopes,
larger elbow movement and coupled original hand/forearm prop attachments.
No wrist twist, altered fingers, geometry deformation or native guard changes.

Acceptance matrix:
- Separate actions: two saved scenes and motion-specific three-view media.
- Larger/faster adjustment: actual baseline/candidate control excursion and
  half-frame speed measured by timing_regression.py. Original baseline is RED
  for combined/small/gradual contract. Human interpretation remains author-pending.
- Protected carry: saved original hands/wrists/digits, actual right-hand skin,
  prop mounts, rest/modes/assets and native planted leg checks.
- Contacts: no new sampled cloak/body/gear intersections or increased sampled
  shield/torso/backing maxima. Inherited source carry fitting stays open.
- Complete action: all native frames across game, quarter and side, plus full-arm
  peak/settle diagnostic proofs opened before reporting.
- Lifecycle/coexistence: distinct owned output/logs, source hashes frozen, no
  shared approved scene overwrite, no live game/sprite/install/runtime mutation.

Review is Sol/Codex self-audit, not independent review. Native saved pose timing,
contacts and media are evidence within their stated limits; no numerical check
substitutes for the author's motion verdict. Unit/action approval count stays8/9.
