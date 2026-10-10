"""Separate rear-shot lean correction; original character and forward carry preserved."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,body_frame,inspect_fitting as read,geometry_reader as geo
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());(O/'_work/fitting_manifest_d.json').write_bytes((O/'fitting_manifest.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
    for row in bank['sources']:
        if row['id'].endswith('_0'):records.append(row);continue
        src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));guide=bpy.data.objects[row['guide']];band=bpy.data.objects['R148_Shoulder_Leather_Collar'];option=dict(row['option']);option['lean_y']=.16;poses=[]
        for f in range(691,812):
            read.frame(f);pts,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,err=body_frame.fit(ref,pts);poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist()})
        support,axes,bottom=probe.trajectory(poses,option)
        for i,key in enumerate(guide.data.shape_keys.key_blocks):
            old=np.array([tuple(p.co) for p in key.data]);oldaxis=old[1]-old[0];oldaxis/=np.linalg.norm(oldaxis);rotate=Vector(oldaxis).rotation_difference(Vector(axes[i])).to_matrix()
            for p in band.data.shape_keys.key_blocks[i].data:p.co=Vector(support[i])+rotate@(p.co-Vector(support[i]))
            key.data[0].co=bottom[i];key.data[1].co=bottom[i]+axes[i]
        dest=src.with_name(src.name.replace('R148D','R148E'));assert not dest.exists();read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        out=dict(row);out['previous_trial']={'path':row['candidate'],'sha256':row['candidate_sha256']};out['option']=option;out['candidate']=dest.relative_to(R).as_posix();out['candidate_sha256']=read.sha(dest);out['rear_lean_correction']='Upper shaft leans farther behind torso to clear bow release; collar rotates with shaft. No actor poses changed.';records.append(out);(O/(row['id']+'_receipt.json')).write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n');assert read.sha(src)==row['candidate_sha256'];print('## R148 REAR LEAN',row['id'],flush=True)
    (O/'fitting_manifest.json').write_text(json.dumps({'schema':'r148-left-shoulder-carry/1','trial':'R148E','sources':records,'author_review':'pending','installed':False,'sprites_exported':False},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
