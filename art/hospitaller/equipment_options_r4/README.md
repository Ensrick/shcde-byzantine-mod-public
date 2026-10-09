# Crusader Equipment Options R4

PROPOSED local 3D review, not a source approval, complete action, runtime option
or game installation. X-ORDERS-03 remains OPEN. Private inputs and media stay
outside Git; manifest.json contains hashes and bounded evidence.

## Confirmed Scope

Four shield silhouettes: the two latest downloaded heaters, original purchased
Crusader kite, and retained clean triangular kite. Each has independent
Hospitaller/Templar/Jerusalem crosses and white-on-team, team-on-white and
quartered patterns. The existing generated heater is not a fifth new choice.
No cosmetic distribution probability is introduced.

The one-handed branch now proposes the new Nordling blade/guard with D's
authored octagonal pommel and supplied brushed-steel/leather finish. The author
explicitly selected Arming Sword 241012, not the round-pommel C. Dark-brown grip
is retained. No historical date is claimed solely from pommel shape.

This does not change the longsword branch, installed kit, mounted lance kit or
approved R33/R34 transfers. Original finger/body/cloth poses remain untouched.

## Implemented Changes

- Sword: complete 11360-vertex D pommel and 962-vertex end cap transferred;
  Nordling blade/guard coordinates and topology unchanged. Original Nordling
  pommel retained hidden in the isolated assembly. D maps reused, brown dye is
  a reversible shader multiply. In-hand fitting extends only the copied
  72-vertex grip 14.39%, moving the pommel seat back0.05409 scene units and
  moving the assembled grip axis0.07860 for guard clearance. No finger edits.
- Shield paint: original source meshes, backs, straps and metal rims preserved.
  N1's separate authored metal cross excluded from the new shape copy. Its244
  painted board faces are replaced. N2 uses124 board-front faces, Crusader
  kite16 and retained triangle169. Fresh paint avoids old heraldry albedo and
  normal ghosts; clean supplied wood grain gives a subtle reversible bump.
- Physical-size UVs use equal X/Z projection, with image-padding correction
  only. Nine fake-user materials survive saving; a fresh-open selector tests
  exactly the chosen shape's complete visible object set in all36 combinations.
- First heater: authored wooden handle frame matched to the existing palm grip;
  shield height retains the old heater's scale. Its placement remains a proposed
  fit. Other three shapes are painted choices, not individually fitted yet.

## Checks And Review

Actual source and final scenes reopened. All source mesh geometry/UV signatures
and source actions preserved; evaluated rig basis error0 at151 half-frame
samples. Physical gear mount maximum error0.00000392 scene units. Actual
131-point/249-face palm/fingers tested in16 phases: failed first fit243 pommel
surface pairs, final fit0 blade/guard/pommel pairs. Both separating-plane gaps
are about0.012. These checks do not certify skin compression, all body contacts,
fresh cloth or complete animation quality.

Cycles:36 paired front selections; all four shapes have paired back/profile/
oblique renders; four equipped body views, three unobstructed fist views and
isolated fitted blade/hilt proofs. Nonblank/unclipped checks and exact paired
alpha are in manifest.json. Closeups intentionally crop adjoining anatomy or
the blade; they are marked diagnostic. Five final Downloads sheets visually
opened. Source backs/rims use black coverage masks so native tint affects only
paint, using the existing extracted game RGB table, not guessed web colors.

Inherited frozen cloak is not rebaked. Shield/body contact and alternate-shape
hand fits need subsequent review; full one-handed attacks/actions remain open.
No new runtime menu, sprites, dependency updates, installation or game launch.

## Reproduction

Every output directory must be fresh. Tools accept explicit private paths:

1. intake.py: new archive extraction; components.py/inspect.py: actual donor
   surfaces, frames, materials and bank identities.
2. sword.py: source FBX, D normalized donor scene and its supplied texture root.
3. shields.py: prior shield-catalog root, isolated clean triangle and glyph
   source scene. render_shields.py reopens the saved36-choice bank; use
   --extra-only for paired additional views.
4. fit.py: protected R3 scene plus isolated sword/shield banks. audit.py reopens
   source and candidate; any failed preservation/hand gate exits nonzero.
5. Established foot_sword_shield_r1/render.py --still --frame270 and
   foot_grip_r3/detail.py give production body and unobstructed grip views.
   render_sword.py --original isolates the fitted sword in its original frame.
6. compose.py uses explicit palette/font/output/Downloads paths. Replacing an
   owned review requires its previous checks receipt and exact current hash;
   changed or unrelated files cannot be overwritten. record.py validates input,
   candidate and final-copy hashes and records RED/GREEN evidence.

Blender scripts must run with --python-exit-code1. Source .blend files load with
load_ui=False and use_scripts=False. See FAILURE_REVIEW.md for retained trials.

## Provenance

D: Arming Sword 241012 by leeeck, CC BY4.0, existing primary source verification
and credits retained. New Nordling sword and both new heaters still have
unresolved creator/source/license evidence; they are private evaluation inputs,
not cleared production assets. No downloaded binaries are committed or released.
Original Crusader kite and sheffrator triangle retain their earlier records.
