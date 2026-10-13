"""Classify full native observations against the unchanged authored sewn zone."""
from pathlib import Path
import json,hashlib,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def classify(mode):
    path=H/f'{mode}_saved_checks.json';native=read(path);zone=read(H/'source_sewn_zone_N.json')
    rec=read(H/f'{mode}_scene_receipt.json');assert sha(R/rec['scene'])==native['candidate_sha256']==rec['scene_sha256']
    assert native['native_half_phases']==289 and not native['faults']
    assert len(native['cape_contacts'])==289 and [r['frame'] for r in native['cape_contacts']]==[i/2 for i in range(289)]
    targets=set(read(H/f'{mode}_fit_receipt_N.json')['colliders'])|{'R97_Cataphract_Helmet','Cataphract_Mace','Cataphract_R10_Leather_Reins'}
    assert zone['source_sha256']==native['seam_allowance']['source_sha256']
    assert zone['native_polygon_topology_sha256']==native['seam_allowance']['native_polygon_topology_sha256']
    allowed=set(zone['fully_authored_sewn_polygons'])|set(native['seam_allowance']['exact_allowed_cape_polygons'])
    rows=[];all_new=set()
    for row in native['cape_contacts']:
        ids=row.get('outside_approved_static_seam_cape_polygons',row.get('outside_approved_static_seam_cape_triangles'))
        assert ids is not None
        assert set(ids)==targets and set(row['surface_triangle_pairs'])==targets
        faults={}
        for name,polys in ids.items():
            if name=='R97_Cataphract_R83_Full_Original_Torso':
                all_new.update(polys);bad=sorted(set(polys)-allowed)
            else:bad=polys
            faults[name]=bad
        rows.append({'frame':row['frame'],'outside_authored_sewn_region_polygons':faults})
    maxima={name:max(len(r['outside_authored_sewn_region_polygons'][name]) for r in rows) for name in rows[0]['outside_authored_sewn_region_polygons']}
    report={'candidate_sha256':rec['scene_sha256'],'native_check_sha256':sha(path),'source_zone_receipt_sha256':sha(H/'source_sewn_zone_N.json'),'native_half_phases':289,'outside_authored_sewn_region_maxima':maxima,'new_vs_static_seam_polygons':sorted(all_new),'all_new_torso_contact_polygons_fully_original_sewn_zone':all_new<=set(zone['fully_authored_sewn_polygons']),'rows':rows,'limits':'Reclassification of unchanged actual native observations. Preserve all reported shoulder contacts and exact-static RED receipt. Original first30-vertex sewn exclusion is independently read from actual R90 native; fully weighted polygons only. Not zero-contact, continuous-collision or author/game acceptance.'}
    (H/f'{mode}_sewn_clearance_N.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    assert not any(maxima.values()),('Free cape/current kit contacts remain',maxima)
    return report
if __name__=='__main__':
    r=classify(sys.argv[-1]);print('R109 native authored-seam classification PASS:',r['native_half_phases'],'phases; no free/current-kit contacts')
