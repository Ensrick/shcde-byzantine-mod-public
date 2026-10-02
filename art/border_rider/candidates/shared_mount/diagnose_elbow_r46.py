"""Measure R45's rejected inward elbow in the same torso frame used by R46."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import body_jab_r46 as r

def main():
    old=json.loads((r.previous.OUT/'build_receipt.json').read_text(encoding='utf-8'))
    assert r.base.sha(Path(bpy.data.filepath))==old['candidate_sha256']
    source=json.loads((r.build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    rig=bpy.data.objects[r.base.br.RIG];bpy.context.scene.frame_set(1);body=r.Body(rig)
    hinge=Vector(source['calibration']['hinge_upper']);rows=[]
    for i in range(97):
        bpy.context.scene.frame_set(1+i//2,subframe=.5 if i%2 else 0)
        right,_=body.frame();m=r.build.matrices(rig,['upperarm_r','lowerarm_r','hand_r'])
        s,e=(m[n].translation for n in ('upperarm_r','lowerarm_r'));u=(e-s).normalized()
        h=(m['upperarm_r'].to_3x3()@hinge).normalized();desired=(right-u*right.dot(u)).normalized()
        rows.append({'frame':1+i/2,'elbow_outward_chest_m':(e-s).dot(right),
                     'hinge_outward_angle_deg':math.degrees(h.angle(desired))})
    objects=[{'name':o.name,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,
              'parent_bone':o.parent_bone} for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
    r.OUT.mkdir(parents=True,exist_ok=True)
    (r.OUT/'rejected_r45_diagnostic.json').write_text(json.dumps({'scene_sha256':old['candidate_sha256'],
        'samples':rows,'visible_parent_inventory':objects,'complaint':'Elbow twisted inward; insufficient body motion'},indent=2),encoding='utf-8')
    print('## R45 rejected elbow',[(x['frame'],round(x['elbow_outward_chest_m']*1000,1),round(x['hinge_outward_angle_deg'],1)) for x in rows if x['frame'] in (1,7,17,33,49)],flush=True)

if __name__=='__main__':main()
