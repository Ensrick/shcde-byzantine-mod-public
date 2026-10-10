"""Preserve full lance length; raise the shaft through its shoulder collar."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());assert all('R148C.blend' in r['candidate'] for r in bank['sources']);(O/'_work/fitting_manifest_c.json').write_bytes((O/'fitting_manifest.json').read_bytes());records=[]
    for row in bank['sources']:
        src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));guide=bpy.data.objects[row['guide']];assert guide.hide_render and not guide.visible_camera;delta=row['option']['below']-.68
        for key in guide.data.shape_keys.key_blocks:
            pts=np.array([tuple(p.co) for p in key.data]);axis=pts[1]-pts[0];assert abs(np.linalg.norm(axis)-1)<.00001;axis/=np.linalg.norm(axis)
            for p in key.data:p.co=np.array(tuple(p.co))+axis*delta
        dest=src.with_name(src.name.replace('R148C','R148D'));assert not dest.exists();read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        out=dict(row);out['candidate']=dest.relative_to(R).as_posix();out['candidate_sha256']=read.sha(dest);out['previous_trial']={'path':row['candidate'],'sha256':row['candidate_sha256']};out['option']=dict(row['option']);out['option']['below']=.68;out['shaft_raised_m']=delta;out['full_lance_length_preserved']=True;records.append(out);(O/(row['id']+'_receipt.json')).write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n');assert read.sha(src)==row['candidate_sha256'];print('## R148 raised butt',row['id'],'by',round(delta,3),'full 2.76m shaft retained',flush=True)
    (O/'fitting_manifest.json').write_text(json.dumps({'schema':'r148-left-shoulder-carry/1','trial':'R148D','sources':records,'author_review':'pending','installed':False,'sprites_exported':False},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
