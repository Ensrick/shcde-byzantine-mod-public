# Mameluke tracker

Status column is truth. Detail lives in each round's README and `DESIGN_BRIEF.md`.

| Item | Status | Round |
|---|---|---|
| Armour finishes (5 x gold/silver trim), team colour on cloth only | Approved | R41, R43-R44 |
| Rare fire-gilded armour | Approved | R45 |
| Shield finishes (10) | Shown, author checked | shield_review_2026_10_05 |
| Lance + sheathed sabre, 50/50 melee loadout | Sheath approved; lance shown | R42 |
| Lance pennons (swallow-tail, streamer) with cloth physics | Approved | R46-R47 |
| Lance tassel, fanned strands | Awaiting review | R48 |
| Bow: Border Rider forward shot on the Mameluke | Shown, good | R49 |
| Shield and conditional lance on the back while shooting | R61 rejected. R62 author-approved in native 3D on 2026-10-08 ("Ok good what's next?"): 45-degree diagonal under shield close to armor, lance loadouts only; 208 finite checks, 160 native motion frames, 91 source hashes unchanged. Saved R61 RED, R62 GREEN; actual geometry guard rejects deliberate drift. Horse/armor contacts recorded, no continuous clearance claim. Border Rider unchanged; no deployment | R50–R62 |
| Gallop barding: Cataphract cloth physics, horse-following top, hanging curtains | Restored working baseline by author direction after R55 review; natural haunch movement accepted. Source 89.9 mm seam still open; no deployment | R51j + R52 trim |
| Rump crown: flatten or suppress natural haunch rise | Closed: author accepts the horse's natural movement and restores the original. R53-R55 alterations shelved | R55 review |
| Fresh hanging rear panels after rigid-top reset | Cancelled by restoration request. Keep the existing R51j cloth bake; do not continue R55 rebuild trials | R51j |
| Tail-opening gold trim: detached fragment and horse contact | R52 native candidate ready for author review; 64 sampled checks clear, not deployed | R52 |
| Rear armor coverage between rump and saddle | Approved in native 3D review. R57 live fit reproduces all 32 approved native stride samples within 0.000060 mm; original motion/cloth retained. No deployment | R56–R57 |
| Cataphract barding: poll armour clip / other fitting | Deferred; natural horse motion must remain. Do not port R53-R55 flattening or horse-weight experiments | main repo |
| Lance ornaments re-simulated with the lance on the back | Back-carry physics not requested; R59 hidden lance superseded by approved R62 rigid diagonal carry. Held-lance actions remain separate | R59 direction |
| Eight bow aims, standing and riding | R58 motion 3D-approved; R59 blanket hide superseded by approved R62 diagonal under-shield carry. Approved full-body bow motion preserved. No sprites or deployment | R57–R62 |
| Bow case closer to horse flank | R60 author-approved: "Also the bow sheath distance is looking pretty good". Case/lip 60 mm inward, suspension endpoints refitted; angle/shape/materials/motion retained. Preserve this placement in R62 and later rounds. No export or deployment | R60 |
| Melee (sabre, lance), idle, deaths, walk | Open | - |
| Sabre melee using complete approved Cataphract mace actions | Native review ready: R63 two-overhand + R63b overhand/uppercut; 144 sampled frames pass native bounds, fixed grip, original fingers/left arm and surface clearance. Uppercut uses -20-degree rigid saber roll to clear its knuckle guard; original contacting baseline preserved. Same source whole-body keys/timing/recovery; R60 case/R56 coverage retained. Both playable scenes verified after save/reopen at all 73 samples each. No sprites/deployment, author review pending | R63/R63b |
| Sprites, runtime, recruitment, in-game test | Not started | - |
