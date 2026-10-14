# Inspection cloak and arm gold, R40

Author direction, 2026-10-14: keep the approved model, two-handed mace carry and
slower inspection; restore the cloak with cloth physics and show the complete
action from several angles. Match the arm scales to the torso and helmet.

The source is `CURRENT_INSPECTION.json`'s approved 4.75-second body action,
SHA `38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef`.
The shader-only actor is `arm_gold_r40/README.md`'s candidate `dd831b45`.
Neither a cloak correction nor a material correction authorizes changing the
body, original fists, wrist controls, paired grip, motion or other actions.

## Reproduced failures and prevention

1. **Native script imports:** Blender's `--python` did not add the script's
   sibling directory to `sys.path`. G65 stopped before preparation. The V2
   bootstrap adds its own directory before imports and checks the actual loaded
   helper paths. Preserve the failed run; an isolated Python import test alone
   does not establish native Blender startup.
2. **Action-specific cloth:** the approved walking cloak recipe produced a
   local hairpin fold during quiet inspection warmup. The complete saved audit
   reproduced zero body crossings but 2,501 accumulated self-pair observations.
   Actual shell probes located a real edge/interior-face crossing, rather than
   merely a shading artifact or a shared-vertex false positive. Reusing a cloth
   recipe requires a fresh complete action solve and saved replay audit.
3. **Live cache observation:** G70 produced all 130 genuine trial samples and
   actor hashes. After downstream shell changes during multi-frame inspection,
   a later live-cache phase no longer matched the captured raw sample. Cache
   invalidation is the suspected mechanism; its native exit remains failed.
   Inspect frozen raw samples through a disposable replay mesh instead;
   never certify a recomputed phase as the captured phase or widen the equality
   tolerance to conceal invalidation.

The first physical correction trial changes only bending stiffness from
`0.006` to `0.012`. The original pattern, UVs, eight attachments, 2 mm shell,
2 mm self distance, mass, damping, collision settings, zero standing wind/noise
and exact body clock remain unchanged. A partial trial is diagnostic evidence,
not a completed action or permission to bypass the full saved audit.

Private work and failure receipts: `D:/CodexArtWork/Lord_Inspection_Cape_R40`.
Native scenes: `D:/CodexArtBackups/lord-varangian/inspection_cape_r40`.
Large scenes, raw samples and render frames stay outside Git and Downloads.

## Delivery gate

Require a genuine complete solve, original-model/action preservation, exact
saved integer and half-frame raw replay, complete integer shell/body/self
checks, and the full three-angle clip with the accepted cameras and lighting.
Review the actual rendered/encoded sequence for natural drape and colour;
numerical checks alone do not establish appearance. Final author acceptance,
native game timing, sprite export and installation remain separate stages.
