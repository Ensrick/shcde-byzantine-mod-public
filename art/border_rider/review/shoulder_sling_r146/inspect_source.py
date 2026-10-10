"""Read-only calibrated torso and carry inspection of frozen bow source."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read
import geometry_reader as geo

def main():
    bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
    row=next(r for r in bank['actions'] if r['id']=='moving_aim_4')
    src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
    out={'source':row,'parts':{},'armatures':{},'phases':[]}
    for o in bpy.context.scene.objects:
        if o.type=='ARMATURE':out['armatures'][o.name]=[b.name for b in o.pose.bones]
    for term in ('Warrior_Part_Upper','Male_Peasant_Arms','BR_Tack','BR_Spear','BR_Spear_Strap','Kenchoo_Body_CC0_Gaits_PROOF'):
        ob=read.obj(term);a,t=geo.world(ob);np.savez_compressed(O/('_work/'+term+'.npz'),points=a,triangles=t)
        out['parts'][term]={'name':ob.name,'bounds':[a.min(0).tolist(),a.max(0).tolist()],'vertices':len(a),'shape_keys':len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0,'drivers':[(d.data_path,d.driver.expression) for d in ob.data.shape_keys.animation_data.drivers] if ob.data.shape_keys and ob.data.shape_keys.animation_data else [],'parent':ob.parent.name if ob.parent else None}
    for f in (691,721,751,781,811):
        read.frame(f);parts={}
        for term in ('Warrior_Part_Upper','BR_Spear','BR_Spear_Strap'):
            a,t=geo.world(read.obj(term));parts[term]={'center':a.mean(0).tolist(),'bounds':[a.min(0).tolist(),a.max(0).tolist()]}
        out['phases'].append({'frame':f,'parts':parts})
    (O/'source_inspection.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('## R146 SOURCE',json.dumps(out),flush=True)
if __name__=='__main__':main()
