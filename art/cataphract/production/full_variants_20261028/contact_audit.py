"""Finite actual-surface checks; no pose editing or collision-result waiver."""
from pathlib import Path
import argparse,bpy,json,sys,time
import numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
sys.path[:0]=[str(H),str(R/'art/cataphract/review/shield_collision_r71')]
import loadout as look
from shield_select import select
from contact_geometry import crossing_pairs
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--only');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
n=look.n;inp=n.read(H/'inputs.json');donors=None;refs=look.sf.references();rows=[];started=time.monotonic()
SHIELDS=['sentinel_round/flower_border','almond_kite/chevrons_white','long_kite/chevrons_white']
def surfaces(o,board=False):
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
    mesh.calc_loop_triangles();v=np.array([(ev.matrix_world@p.co)[:] for p in mesh.vertices],float);faces=[]
    for t in mesh.loop_triangles:
        name=mesh.materials[t.material_index].name if t.material_index<len(mesh.materials) and mesh.materials[t.material_index] else ''
        if board and any(word in name.lower() for word in ['straps','grip','pad']):continue
        faces.append(list(t.vertices))
    ev.to_mesh_clear();return v,np.array(faces,int)
def original_shield(o):return o.name.startswith(('R114_Round_','Cataphract_Round_flower_border_')) or any(s.material and 'Sentinel_Alt_Round_R8_Source_Material' in s.material.name for s in o.material_slots)
for item in inp['actions']:
    if a.only and item['action']!=a.only and not(a.only=='deaths' and 'death' in item['action']):continue
    action={'action':item['action'],'source_sha256':item['sha256'],'styles':[]};rows.append(action)
    try:
        session=look.Session(item,refs,donors,geometry_only=True)
        phases=sorted(set(int(round(i*(len(item['frames'])-1)/8)) for i in range(9)))
        for style in ['scale','lamellar']:
            candidates=[]
            for key in SHIELDS:
                update,_=session.select(style=style);advance,rec=select(key,update,death='death' in item['action'],paint=False);parts=[bpy.data.objects[name] for name in rec['parts']]
                candidates.append((key,advance,parts))
            update,_=session.select(style=style)
            baseline=[o for o in session.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and original_shield(o) and len(o.data.vertices)>100]
            assert len(baseline)>=2,'Missing actual source shield baseline'
            candidates.insert(0,('source_native_round',update,baseline))
            targets=[o for o in session.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground' and 'Blood' not in o.name and not original_shield(o)]
            assert len(targets)>20,'An empty/reduced target list is not a pass'
            entry={'style':style,'targets':[o.name for o in targets],'phases':[]};action['styles'].append(entry)
            for phase in phases:
                frame=item['frames'][phase];update(frame)
                target_surfaces={o.name:surfaces(o) for o in targets};trees={name:BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True) for name,(v,t) in target_surfaces.items() if len(t)}
                sample={'phase':phase,'native_frame':frame,'shields':[]};entry['phases'].append(sample)
                for key,advance,parts in candidates:
                    advance(frame);hits=[]
                    for o in parts:
                        v,t=surfaces(o,board=True)
                        if not len(t):continue
                        tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
                        for name,other in trees.items():
                            pairs=tree.overlap(other)
                            if not pairs:continue
                            q,tt=target_surfaces[name]
                            # Bound temporary NumPy arrays even for dense corpse
                            # intersections. Check every pair; no truncated pass.
                            cross=sum(crossing_pairs(v,t,q,tt,pairs[start:start+4096]) for start in range(0,len(pairs),4096))
                            if cross:hits.append({'board':o.name,'target':name,'crossing_pairs':int(cross),'broadphase_pairs':len(pairs)})
                    sample['shields'].append({'key':key,'crossings':hits})
            print('## equipped native surface audit',item['action'],style,'9 phases',flush=True)
        session.verify();action['source_motion_geometry_fists_preserved']=True;action['shader_graphs_checked']=False
    except Exception as error:
        # Keep exact coverage gaps/failed attachments; do not label missing data clear.
        action['error']=repr(error);print('## native surface audit coverage gap',item['action'],repr(error),flush=True)
    (W/f'contact_audit_{a.attempt}_progress.json').write_text(json.dumps(rows,indent=2)+'\n')
result={'status':'FINITE_AUDIT_NOT_CONTINUOUS_COLLISION_OR_AUTHOR_APPROVAL','rows':rows,'seconds':time.monotonic()-started,'scope':'Three retained shape envelopes, both armor styles,9 actual phase samples per source action; shield support/grip/pad contacts intentionally excluded, physical board/rim retained. No poses or source scenes changed.'}
(W/f'contact_audit_{a.attempt}.json').write_text(json.dumps(result,indent=2)+'\n')
print('## Completed finite contact audit',len(rows),'actions',flush=True)
