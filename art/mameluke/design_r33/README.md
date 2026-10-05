# R33 warm and blue-grey finishes: crown alternation and gold eagles

Author request: include the helmet in the finish; shield eagles stay gold;
alternate the crown decoration between gold and the regular helmet metal
on both warm and blue-grey versions. Separate packed scenes inherit R31
and R32 respectively, without replacing either prior version.

Reproduce with the headless Blender wrapper, sequentially: `probe.py`,
`build.py`, `verify.py`, `render.py`; then bundled Python `compose.py`.
Scene and review/backup paths and SHA256 values are in manifest/receipts.
Builder intentionally refuses to overwrite existing candidate files.

The imported helmet has **15 actual connected raised crown rays** plus
one central gold tip. Identify rays by connected component: 274 vertices,
local z maximum above 2.3 and minimum above .4. Sort their centers around
the original cone axis (y=-.0373935). Alternate whole rays: 8 matching steel,
7 gold, with original gold tip retained. Thus eight steel pieces and eight
gold pieces in the crown including the tip. The odd ray ring necessarily
has one adjacent steel pair at its seam; don't silently cut a ray in half
or alter imported geometry to manufacture an even ray count.

`Mameluke_Crown_Finish_R33` is a FLOAT FACE shader attribute: 0 original
nongold metal, 1 retained original gold, 2 crown ray converted to metal.
Helmet shell and nasal guard now match the armor finish directly, without
the R32 heuristic that accidentally protected the warm nongold shell.
Warm steel RGB=(.027,.023,.012), blue-grey=(.075,.10,.135), linear, with
original source luminance variation. Original gold albedo/normal/roughness
is retained wherever tag=1. Turban geometry and material stay unchanged.

Shield eagle regions are selected by **whole connected geometry components**,
including detached feather details: median original diffuse red >.13 and
component center radius >.5 in its native XZ plane. This identifies exactly
six outer eagle motifs (each main component 7,330 vertices), excludes the
central boss and shield plate, and never paints final sprites. Semantic
`Seljuk_Shield_Eagles_R33` FLOAT FACE values are 1 only on those regions.
Copied shader gives them worn gold RGB=(.42,.225,.055) multiplied by original
diffuse relief and .90 metallic. Other shield regions keep each inherited
finish and .30 metallic; original roughness and normals remain untouched.

Independent reopened verification protects all mesh coordinates, topology,
UVs, skin weights, normals, rig poses/rests, object transforms/flags, original
packed images and shader graphs. Only two copied material bindings per
variant and two semantic face attributes are added. No sprite/game changes.
Appearance awaits author review with actual mounted, rider and helmet views.
