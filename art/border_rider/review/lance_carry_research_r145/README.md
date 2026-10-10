# R145: lance handling while shooting a bow

2026-10-10. Historical research and author rejection record; no new 3D candidate,
sprite export, installation or live acceptance.

## Author direction and preserved baseline

> The spear can't be static. Do some research on how these lance and bow riders
> would handle their lance. I'd imagine they just leave the lance somewhere they
> can ride back to or something. I don't know

R144's rigid saddle carry is **AUTHOR REJECTED in source review**. It was not
installed. Its frozen recipes, source receipts, review media and numerical checks
remain intact at commit `277056a93e`. Its clearance results did not establish
historical handling or acceptable motion. The fitting addressed intersections by
following the saddle alone; it did not meet the author's movement requirement.
This is a source-design failure, separate from the earlier R138 live incident.

The ground-drop/retrieval suggestion is exploratory, not an instruction to add
logistics or alter the agreed automatic melee/ranged behavior. R143's balanced
riding approval, R135's saddle-mounted bow case and earlier accepted art remain
protected. No request to restore a weapon-swap animation or manual combat mode.

## Evidence found

1. **Maurice, Strategikon I.1-2**, c.600, trans. George T. Dennis, 1984,
   pp.11-12. The mounted training drill switches between bow and a lance carried
   on the back, while riding. The equipment list includes Avar-type lances with
   leather thongs at midshaft. This supports retaining the lance during shooting;
   the passages do not provide a complete fastening diagram or motion amplitude.
   [Published translation and indexed page excerpts](https://books.google.com/books/about/Maurice_s_Strategikon.html?id=ihDmbG-BhXsC).
   The relevant p.11-12 excerpts were retrieved through indexed book search;
   a complete facsimile of those two pages was not obtained in this research.

2. **Leo VI, Taktika VI.2 and VII.4**, early tenth century, ed./trans. George
   Dennis, 2010, pp.83 and109. VI.2 lists short cavalry lances with midshaft
   thongs. VII.4 repeats the mounted bow/lance drill, describing the lance as
   carried on the shoulder. It explicitly practices replacing it there to use
   the bow again. This is a prescription, not an exact construction drawing.
   [Readable text of the published translation](https://www.scribd.com/document/624845682/Taktika-of-Leo-IV).
   The upload title incorrectly says Leo IV; its title page identifies **Leo VI**,
   Dumbarton Oaks2010. [Edition metadata](https://byzantine.lib.princeton.edu/byzantine/translation/15660).
   Leo draws on Maurice; these are not two independent demonstrations of the
   mechanism. Do not treat the drill as universal across all Byzantine centuries.

3. **Al-Tarsusi's manual for Saladin**, late twelfth century, as discussed by
   David Nicolle in *The Iconography of a Military Elite, Part II*, Mamluk Studies
   Review19 (2016). Nicolle reports holding the lance beneath the right thigh
   for shooting, or beneath the left if a sword occupies the right-side position.
   This supplies a different documented carry, in a Muslim context. The original
   Arabic passage was not independently inspected; this finding is secondary
   scholarship, not our own primary-source translation.
   [Institutional article record](https://knowledge.uchicago.edu/records/9hze7-4jy50),
   [indexed article PDF](https://knowledge.uchicago.edu/record/1188/files/MSR_XIX_2016_Nicolle.pdf).
   PDF retrieval failed in the browser tool; the indexed relevant passage was
   available. It does not specify enough here to infer the lance's exact angle.

4. **Procopius, Wars I.1.12-14**, sixth century, trans. H.B. Dewing. He describes
   some mounted bowmen with a spear attached to them and shooting while riding.
   It corroborates carrying both; it supplies no precise sling geometry.
   [Public-domain translation](https://www.gutenberg.org/files/16764/16764-h/16764-h.htm).

No inspected passage establishes routine dropping of the lance on the ground and
riding back to recover it as the normal bow/lance switching method. That is a
limit of this research, not proof that a rider could never discard a weapon.

## Recommended reconstruction, not implemented

For the Border Rider, prototype a **leather sling carry behind the shoulder**.
Back/shoulder carry and midshaft thongs are documented; the particular sling
layout, restraints and amount of sway are reconstruction choices. Allow the
rigid shaft to change angle with the supported rider/horse movement. Do not
reintroduce the old unrestrained torso parenting that drove it through the horse.
The under-thigh method is an alternative to evaluate, particularly for the later
Mameluke. Neither proposal has been fitted or visually approved here.

Start with one representative complete forward/rear bow action and native
front/side/rear previews. Establish the attachment and natural motion before
propagating it to all sources. Read the current modeling/animation/reference
guides before authoring; historical prose is not pose footage. Keep the shaft
rigid and the fist, arm lengths, shooting poses, approved cloth and other gear
protected. An infeasible fitting requires changing the fitting, not the anatomy.

## Next fitting acceptance matrix

| Requirement | Required evidence before promotion |
|---|---|
| Lance remains physically supported while both hands shoot | Clear native close views of sling/contact, including rear aim |
| Visible restrained movement rather than rigid saddle carry | Complete standing/moving loops; no floating, pendulum extremes or bent shaft |
| Full-length lance clears horse/rider/bow/shield/cape | All eight relative aims, facings and independent upper/lower phases; contact exemptions explicit |
| Prior approved work remains intact | Protected source hashes and original mesh/material/curve comparisons |
| No doubled gear or rider in the layered sprites | Revisit upper/lower ownership for the chosen carry; R144's saddle-only export proposal is superseded |
| Review and installation are distinct | Author approves source preview, then frozen export/assignment checks and separate in-game QA |

U-BOR-01 remains OPEN. R144 is preserved as rejected evidence; R145 finishes the
research only. No new art, runtime or in-game fix is claimed.
