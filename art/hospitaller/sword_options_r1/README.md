# Downloaded sword selection R1

The author selected option A, Oakeshott Type XIV, on 2026-10-08 and requested
a dark brown grip. This selects the model, not its final in-hand scale or motion.

Four downloaded models were evaluated headlessly with Cycles, eight renders:
full silhouette and an oblique grip/guard detail per source. Uniform transforms
normalize sword length to one display unit; no vertices/topology were changed.
All eight images and the composite were opened. Sources remain outside Git.

`manifest.json` binds archive hashes, original vertex counts, official Sketchfab
metadata, reconstructed shader decisions and rendered media hashes. The download
Zone.Identifier archive UIDs match all four source model UIDs; signed download
query strings are not retained. A/C/D are CC BY 4.0. B is vegu's renamed
Soldier's Sword, CC BY-NC 4.0, and is not selected or approved for distribution.

A's OBJ points to a missing MTL basename; the supplied MTL has no texture links.
Its supplied steel and leather maps were reconnected. Its comparison grip color
is the gray MTL Kd, explicitly provisional; the selected brown is a separate
reversible material edit. B retains authored glTF PBR nodes; C/D restore supplied
map links. D's leather gloss is inverted to roughness. No image generator used.

The existing ready-loop shield fit is author-rejected. See
`SHIELD_REJECTION.md`; numerical original-grip checks did not cover board/torso
clearance. No source approval, sprite export, game or runtime change here.

Tools: `extract.py`, `inventory_blender.py`, `render.py`, `publish.py` require
explicit local source/output/font arguments. Outputs refuse directory/file reuse.
The failed import-name collision and lazy glTF image assertion are retained as
private trial logs/partial outputs; renderer code now avoids both defects.
