from pathlib import Path
import json
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
catalog=HERE.parent/'patterns.json'
data=json.loads(catalog.read_text(encoding='utf-8'))
for p in data['patterns']:
    p['spawn_eligible']=p['id']!='plain'
    if p['id']=='plain': p['status']='Excluded from spawn selection by author 2026-10-04; legacy asset indices retained for compatibility.'
    if p['id'] in ('flower_border','tetragrammatic_cross'):
        p['review_candidate_scene']=f"patterns_round4/{p['id']}/hoplite_{p['id']}.blend"
        p['review_candidate_status']='Requested 2026-10-04 revision, pending author visual review; approved scene retained.'
data['selection_policy']='Six patterned designs, independently clean/black beard, stable per saved global identity; plain excluded in source selector 2026-10-04. Legacy fourteen asset indices retained. Replacement art/runtime installation pending.'
catalog.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
note='''

### Hoplite shield correction — 2026-10-04
Author requests a thicker cross and larger Bs, no plain shield in the mix, and white flower paint on team color like the crescent/star. R4 widens the tetragrammatic cross from 41.5 to 65 mm, uniformly enlarges the four traced Bs by 35% with 1.5 mm stroke expansion per edge, and recenters them in the quadrants. Flower petals and border use the existing crescent/star ivory white; team field stays tintable. Other designs preserved. Source selector and default preview exclude plain; six designs x two beard states, existing asset indices retained for package compatibility. Matched Cycles red/blue and eight native directions reviewed by agent, author visual verdict and replacement sprite/runtime installation pending. See art/hoplite/review/shield_patterns_r4_2026-10-04.
'''
with (REPO/'DESIGN.md').open('a',encoding='utf-8') as f:f.write(note)
with (REPO/'art/hoplite/APPROVALS.md').open('ab') as f:
    f.write(b'\n\n2026-10-04 shield R4: author requests thicker cross/larger Bs, white flower on team color, and no plain spawns. New paint scenes and source selector prepared; old approved scenes retained. Matched Cycles previews and native directions inspected by agent. R4 author verdict, replacement sprites and installation pending. See review/shield_patterns_r4_2026-10-04.\n')
review=REPO/'art/hoplite/review/shield_patterns_r4_2026-10-04'
(review/'changes.md').write_text('Cross: 65 mm bars, four Bs 35% larger plus bolder strokes; quadrant spacing retained.\nFlower and border: ivory white matching crescent/star; team field unchanged.\nPlain excluded from source spawn/default selection: 100,000 identities checked, twelve patterned/beard choices occur.\nFresh Blender checks: 384 paint faces/432 vertices; geometry, UVs, weights, rig, other materials and original actions exact.\nMatched red/blue Cycles and eight native directions inspected; author verdict and sprite/runtime installation pending.\n',encoding='utf-8')
(HERE/'README.md').write_text('''# Hoplite shield R4

Requested 2026-10-04. `prepare.py` creates new editable vectors, transparent textures and a scoped contract from unchanged R1/R3 references. `build.py` makes two isolated scenes; `audit.py` fresh-opens and compares protected source data. `render_clip.py` uses the established Cycles atlas material/lighting/mask path; `compose.py` assembles raw renders with the game tint formula.

The B shapes/orientation remain the user-photo trace. Uniform scale is 1.35, cross width 0.065 m, extra stroke thickness 0.0015 m per edge. Centers are rebalanced against the same 48-vertex paint boundary; all glyph rectangles fit inside and outside the cross. Flower palette changes only, including its border. Sources and existing atlases remain untouched.

Runtime source keeps fourteen legacy asset indices so existing appearance packages remain readable. Plain indices 0/1 cannot be selected; default is Chi-Rho clean. Six patterns and independent beard choice give twelve active combinations. Focused checks: `dotnet run --project runtime/preview/checks/PreviewChecks.csproj -c Release -- --hoplite-appearance-only`.

Review: `art/hoplite/review/shield_patterns_r4_2026-10-04/`. Agent inspected red/blue closeups, matched before/after, six-design lineups and all native directions. No replacement atlas export or install; author review pending. The old neutral-field preview configuration is deliberately identical for before/after; native proofs are candidate renders, not a claim that installed pixels have changed.
''',encoding='utf-8')
print('Scoped catalog, design and review status recorded.')
