# Current wildlife contract — 2026-10-10

Author clarification supersedes the hunter assumptions in
ANIMAL_NATIVE_LOGIC_R1_2026-10-10.md. Approved animal motion/art is unchanged.

- Greek deer and stag are **cosmetic variants of native gazelles**. Both remain
  `CHIMP_TYPE_DEER`; hunters must return with the retained deer-on-shoulders
  animation. Actual native pickup/carry branches already select that sequence
  for type44. Preserve native hunting, meat and dropoff; no new hunter hook or
  carry metadata is needed. The author explicitly declines another carry-art
  verification round. Old preview's smaller "gazelle" label was incorrect:
  that is the native other-prey/goat sequence.
- **Wolves use SH1:DE stats and behavior.** Hyena scalar defaults do not match:
  wolf HP5,000 / normal melee50; hyena HP12,000 / normal melee100. Both have
  delay2, arrow damage received4,000 and bolt10,000. Preserve native/desert
  hyenas; only tagged Greek wolves receive the requested differences. AI
  equivalence is a separate audit, not inferred from matching scalar values.
- **Bears take the lion slot** with SH1:DE bear stats and behavior, not lion
  defaults. Bear HP20,000 / normal melee100 / delay1 / arrow and bolt15,000
  received. SH1 Bear47 is Crusader Camel47; resolve identities by name.
- **Boars replace the camel editor button in the Byzantine palette**, but are
  new animals, not camels. No camel stats, behavior or unreviewed native carrier
  assignment. Body-contact and confirmed-attacker retaliation remain their
  approved behavioral contract. Ordinary camels remain available in Desert.

Author: "Wolves will have the same stats and behavior as their SH1:DE
counterparts, and so will Bears"; "they are not camels"; "The Bear will take
the Lion slot." Treat those as current requirements, not successful deployment.

Exact source hashes, complete named damage matrices, actual native hunter
selection and reproducible extractor:
`../../../shcde-landscape-themes/docs/research/animal_native_logic_r2/README.md`
and `NATIVE_CONTRACT.json` beside it. No game/install/desktop changes. Companion
L-28-AI/L-28-HUNT stay open for the uninstalled native wildlife integration.
