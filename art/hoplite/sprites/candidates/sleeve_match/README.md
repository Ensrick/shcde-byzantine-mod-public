# Sleeves matching trousers

Author, 2026-09-30: "His sleeve color should match his pants (not the coat that covers the shoulders)".

Colour correction approved by the author on 2026-09-30: "Oh, that's much better".

`sprite_config.candidate.json` removes only the two padded sleeve objects from
team-colour coverage. `gear/sleeve_colour.py` samples the unchanged trousers'
albedo through their own UVs and applies that brown to the sleeves, retaining
the quilt texture's light/dark variation. The shoulder coat, underskirt and
shield keep their team colour. Both sleeve object slots share the same new
material; the saved model, original materials, meshes and animation files are
preserved. Geometry/pose fingerprints are asserted before and after application.

This is now the default config for new author-facing atlas clips. The full
Hoplite sprite renderer and its optional-track wrappers also accept it through
their config/base-config argument. No full sprite build or game install has
been performed. Pass this config explicitly when the unit reaches FINAL;
do not fall back to the older sleeve team-colour config.

The matched red/blue before-and-after and all eight native facings are in
`art/hoplite/review/sleeves_round1_2026-09-30/`. The old idle/alert package
remains a record of the accepted motion but shows the superseded sleeve colour.
