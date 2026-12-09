# Varangian shield and helmet review

December 9, 2026. The author retained the petal wheel from the previous
Varangian sheet, requested darker shield paint and asked to reuse designs
from the other shields, with the boss removed where it covers the design.
The author liked the fire-gilded armor and requested a matching helmet.

- [Shield comparison in red and blue](C:/CodexArtReviews/byzantine-varangian-petal-shield-r2/shield_comparison.jpg)
- [Gilded helmet comparison](C:/CodexArtReviews/byzantine-varangian-petal-shield-r2/gilded_helmet.jpg)

The petal wheel retains its boss. The four borrowed options are the
Sentinel Chi-Rho, crescent and star, four-disc cross and twelve-diamond
ring. They use a copy of the Varangian board with 496 faces of the two
boss components removed. The remaining 384 faces retain their original
coordinates and UVs. A full-face paint disk spans the center. The
Sentinel Chi-Rho uses the original sign and uniform scale. Red and blue
are darker, with the original wood-grain variation and separate fixed
pigment. The sheet includes close views and approximate game-scale samples.

| Active source surface | Material inputs |
|---|---|
| Torso, padded torso and arm/leg armor | Texture-driven base color, metallic and roughness, plus a linked normal map |
| Helmet bowl and mail | Principled BSDF with constant base color, metallic and roughness |
| Helmet bands and face trim | Principled BSDF with an AO-driven color ramp and constant metallic and roughness |

The helmet shell candidate uses warmer gold and varies its roughness
procedurally across 0.34–0.51. The bands, face trim and mail use the
previous alternate materials. The approved-looking gilded body in the
comparison uses the prior Cataphract-style material graph, including the
silver fittings. The source diagnosis above covers the actual Danish
greataxe scene used for the review.

The reusable appearance library was reopened. All five neutral paint
materials carry packed UV masks. Final tint behavior in the atlas,
the new shield choices and helmet finish await approval. The spawn chance
for gilded armor remains an open production item.
