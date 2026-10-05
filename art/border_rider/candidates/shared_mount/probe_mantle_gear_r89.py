"""Read-only geometry/attachment inventory on the current Border Rider assembly."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as shot
base=shot.base
ROOT=HERE.parents[1];OUT=ROOT/'review/mantle_motion_r89'

def matrix(m):return [list(r) for r in m]
def main():
    s=shot.setup();up=shot.upper(s,0)
    low=shot.r28.synchronize_seat(s['stage'],s['idle'][16])
    f,carry=shot.combine(s,up,low);shot.apply(s,f)
    def region(o,root):
        points,_=base.hc.ac.world_mesh(o)
        local=np.array([root.inverted()@__import__('mathutils').Vector(v) for v in points])
        return dict(name=o.name,count=len(points),bounds=[local.min(0).tolist(),local.max(0).tolist()],matrix=matrix(o.matrix_basis))
    report=dict(current_chest=matrix(s['stage'].sc.rig.matrix_world@f['pose'].m['spine_03']),
        source_chest=matrix(s['stage'].sc.rig.matrix_world@s['rest']['pose'].m['spine_03']),
        source_neck=list(s['stage'].sc.rig.matrix_world@s['rest']['pose'].head('neck_01')),
        current_shield_root=matrix(s['shield'].matrix_world),
        round_parts=[region(o,s['shield'].matrix_world) for o in s['shieldparts']])
    receipt=json.loads((ROOT/'review/mantle_neck_r60/receipt.json').read_text())
    cape_path=Path(receipt['candidate']);assert base.sha(cape_path)==receipt['candidate_sha256']
    names=('BR_R58_Mantle | native cloth','BR_R58_Mantle | baked native cloth display',
        'BR_R58_Upper_Chest_Clasp','BR_R58_Mantle_Neckline_Closure')
    with bpy.data.libraries.load(str(cape_path),link=False) as (src,dst):
        assert all(n in src.objects for n in names);dst.objects=list(names)
    report['mantle_source']=str(cape_path);report['mantle_source_sha256']=base.sha(cape_path)
    report['mantle_objects']=[]
    for name,o in zip(names,dst.objects):
        points=np.array([tuple(v.co) for v in o.data.vertices]);keys=o.data.shape_keys
        report['mantle_objects'].append(dict(source_name=name,name=o.name,bounds=[points.min(0).tolist(),points.max(0).tolist()],
            vertex_count=len(points),matrix=matrix(o.matrix_world),key_count=len(keys.key_blocks) if keys else 0,
            modifiers=[dict(name=m.name,type=m.type,enabled=m.show_viewport) for m in o.modifiers],
            groups=[g.name for g in o.vertex_groups]))
    cat=ROOT.parent/'cataphract/shields/teardrop_review_catalog.json'
    rec=next(r for r in json.loads(cat.read_text())['entries'] if r['key']=='almond_kite/chi_rho_gold')
    path=ROOT.parents[1]/rec['scene'];assert base.sha(path)==rec['scene_sha256']
    names=('Cataphract_Shield_Anchor','Cataphract_Variant_Board','Cataphract_Variant_Paint')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        assert all(n in src.objects for n in names);dst.objects=list(names)
    anchor,board,paint=dst.objects
    report['kite_source']=str(path);report['kite_source_sha256']=base.sha(path)
    report['kite_objects']=[]
    for name,o in zip(names,dst.objects):
        report['kite_objects'].append(dict(source_name=name,matrix=matrix(o.matrix_basis),parent=o.parent.name if o.parent else None,
            bounds=None if o.type!='MESH' else [np.array([tuple(v.co) for v in o.data.vertices]).min(0).tolist(),np.array([tuple(v.co) for v in o.data.vertices]).max(0).tolist()]))
    (OUT/'inventory.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R89 inventory recorded: protected current rider, source mantle and exact teardrop',flush=True)

if __name__=='__main__':main()
