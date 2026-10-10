"""Read-only measured fitting inventory of the exact failed bow assemblies."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';W.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def world(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    a=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices],dtype=float);t=np.array([tuple(x.vertices) for x in me.loop_triangles]);ev.to_mesh_clear();return a,t
def obj(term):
    xs=[o for o in bpy.context.scene.objects if o.type=='MESH' and (o.name.endswith(term) or term=='VikingShieldWood' and term in o.name) and o.name.startswith('BR_R89_Display_')]
    assert len(xs)==1,(term,[o.name for o in xs]);return xs[0]
def frame(f):bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()

def main():
    bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes());records=[]
    for name in ('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4'):
        row=next(a for a in bank['actions'] if a['id']==name);source=R/row['candidate'];assert sha(source)==row['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(source));snap=[]
        print('## R144 ACTUAL DISPLAY NAMES',[o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('BR_R89_Display_')],flush=True)
        for f in (691.,721.,751.,781.,811.):
            frame(f);parts={}
            for term in ('BR_Spear','BR_Quiver','BR_Tack','Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms','VikingShieldWood'):
                ob=obj(term);a,t=world(ob);parts[term]={'object':ob.name,'center':a.mean(0).tolist(),'minimum':a.min(0).tolist(),'maximum':a.max(0).tolist(),
                    'vertices':len(a),'parent':ob.parent.name if ob.parent else None,'shape_keys':len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0,
                    'drivers':[(d.data_path,d.driver.expression) for d in ob.data.shape_keys.animation_data.drivers] if ob.data.shape_keys and ob.data.shape_keys.animation_data else []}
                if term=='BR_Spear':
                    _,_,axes=np.linalg.svd(a-a.mean(0),full_matrices=False);axis=axes[0];axis*=1 if axis[2]>0 else -1;parts[term]['axis']=axis.tolist()
                if f==691.:np.savez_compressed(W/(name+'_'+term+'.npz'),points=a,triangles=t)
            spear,st=world(obj('BR_Spear'));horse,ht=world(obj('Kenchoo_Body_CC0_Gaits_PROOF'))
            count=len(BVHTree.FromPolygons(spear,st,all_triangles=True).overlap(BVHTree.FromPolygons(horse,ht,all_triangles=True)))
            snap.append({'frame':f,'parts':parts,'baseline_spear_horse_pairs':count})
        records.append({'id':name,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'frames':snap})
        print('## R144 INVENTORY',name,json.dumps({k:v for k,v in snap[0].items() if k!='parts'}),flush=True)
        print('## R144 PARTS',json.dumps({k:{x:v[x] for x in ('center','minimum','maximum')+ (('axis',) if k=='BR_Spear' else ())} for k,v in snap[0]['parts'].items()}),flush=True)
        assert sha(source)==row['candidate_sha256']
    (O/'source_inventory.json').write_text(json.dumps({'schema':'r144-read-only-fitting/1','records':records,'installed':False},indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':main()
