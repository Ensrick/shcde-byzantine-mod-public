"""Source-ID front-sector guide following root's measured lower-flare finding."""
import hashlib,json
from pathlib import Path
from collections import defaultdict

OWN=Path(__file__).resolve().parent
MAP=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review/mapping_v3/mount_map.json')
r=json.loads(MAP.read_text())
groups=defaultdict(lambda:dict(full_front=[],side_fade=[],front_raw_z=[]))
for x in r['rows']:
    u,v=x['original_plate_uv']
    if v>=.9117306-1e-6:continue
    if u<=.4706+1e-6:
        groups[x['component']]['full_front'].append(x['id'])
        groups[x['component']]['front_raw_z'].append(x['raw_position'][2])
    elif u<.546814-1e-6:
        groups[x['component']]['side_fade'].append(x['id'])
for ci,g in groups.items():
    if g['front_raw_z']:g['front_raw_z_bounds']=[min(g['front_raw_z']),max(g['front_raw_z'])]
    del g['front_raw_z']
out=dict(status='PROPOSED SEMANTIC EDIT REGION GUIDE ONLY; ROOT OWNS MOTION FIELD/REVIEW',source=r['source'],source_sha256=r['source_sha256'],map=str(MAP),map_sha256=hashlib.sha256(MAP.read_bytes()).hexdigest(),source_origin='Exact original static Chinese Side_skirt1_low UVs by matching native IDs, including proximity transfer only onto same-side original sheet triangles for trim.',parent_scope_change='Root independently measured R30 front lower plate/trim223..245mm excursion at frame284 with thigh influence around.85. Root explicitly requires scoped lower front skin changes; previous1192 lower-motion guard is a historical descriptor, not the revised motion acceptance rule. All raw shape/UV/material and non-target arm/action guards remain.',parameters=dict(front_split_original_u=.2265625,front_sector_through_u=.4706,side_fade_ends_u=.546814,header_lower_v=.9117306,front_factor='1 below .4706; 1-smoothstep(.4706,.546814,u) through side;0 at/above .546814',lower_region='original UVv below header lower arc; use declared geodesic/header transition for upper mounting field'),components={str(ci):g for ci,g in sorted(groups.items())},main_sheets={str(ci):groups[ci] for ci in [8,33]},limits='This identifies original garment sectors, not actual replacement weight values or a successful hinge. Component8 and33 are complete curved side sheets; never bind their entire surfaces rigidly to the belt. The full_front label is a proposal derived from source UV columns, not evidence every selected vertex is visibly defective. Inspect actual material continuity and complete motion before integration.')
(OWN/'front_tasset_regions.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('## front sectors',{str(ci):dict(full_front=len(g['full_front']),side_fade=len(g['side_fade'])) for ci,g in sorted(groups.items())})
print('## main exact IDs',{str(ci):groups[ci] for ci in [8,33]})
