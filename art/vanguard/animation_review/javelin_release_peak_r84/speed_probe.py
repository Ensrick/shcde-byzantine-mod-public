"""Quick read-only full-cycle speed audition before expensive preservation checks."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);socket=Matrix(m['overhand_socket_hand_local']);rows=[];prev=None
for i in range(481):
 t=1+i*.25;bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();p=(rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket).translation;ch=rig.matrix_world@rig.pose.bones['spine_03'].matrix;rel=ch.inverted()@p
 if prev is not None:rows.append({'frame':t,'world_m_s':(p-prev[0]).length*160,'chest_relative_m_s':(rel-prev[1]).length*160})
 prev=(p.copy(),rel.copy())
result={'sha256':m['sha256'],'peaks':{key:max(rows,key=lambda r:r[key]) for key in ('world_m_s','chest_relative_m_s')},'release':next(r for r in rows if r['frame']==58),'post_release_peaks':{key:max((r for r in rows if r['frame']>58),key=lambda r:r[key]) for key in ('world_m_s','chest_relative_m_s')}}
(HERE/'speed_probe.json').write_text(json.dumps(result,indent=2)+'\n');print('## R84 quick speed',result,flush=True)
