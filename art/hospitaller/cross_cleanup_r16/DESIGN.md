# R16: Remove The Old Cross Imprint

Author, 2026-10-06: "I just realized there's a silhouette leftover from the
original outfit's cross on all the samples from earlier. It shows up on the white
outfit parts easily like a grey cross behind the crosses".

Source: the R15 packed static candidate, SHA-256
`51906e32868e06c847045e05319c804ad5c790efc860743a3caeaaba5f6c0261`,
commit `68d8bd80`. R15's skirt/pose remain proposed, not approved. Allowed: derived
cloth texture/material cleanup for the inherited donor emblem, in all nine rider
appearance choices. Preserve all geometry, UVs, weights, pose, lighting, new glyph
placement/shape, native team masks, horse and equipment appearance. Keep original
packed maps and material choices intact as rollback inputs. No image generation,
flat whole-cloth replacement, motion bake, export or install.

Identify the imprint in actual packed maps before editing. Compare white-cloth
before/after under fixed production Cycles lighting, new crosses enabled and
temporarily hidden for diagnostic views. Recheck red/blue tint and unchanged
alpha/team-mask pixels. Original licensed donor textures provide material reference;
earlier generated/modified previews are diagnostic history, not quality evidence.
