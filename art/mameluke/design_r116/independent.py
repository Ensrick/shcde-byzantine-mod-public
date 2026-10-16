"""Whole-subtree transport between exact approved shooting and gait samples."""
from pathlib import Path
import importlib.util,json
spec=importlib.util.spec_from_file_location('r116_r115_replay',Path(__file__).parent.parent/'design_r115/replay.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
c=r.c;np=c.np
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def compose(x,up,low,br,support,shot,gait,offset):
 names=list(up['names']);root='spine_01';sub={root}|{b.name for b in x['rig'].pose.bones[root].children_recursive};basis=low['basis'][gait].copy();posed=low['posed'][gait].copy();parent=x['rig'].pose.bones[root].parent.name;j=names.index(parent);carry=low['posed'][gait,j]@np.linalg.inv(up['posed'][shot,j])
 # Transport the complete approved upper subtree; no finger/joint authoring.
 for k,name in enumerate(names):
  if name in sub:
   posed[k]=carry@up['posed'][shot,k]
   basis[k]=up['basis'][shot,k]
 assert max(float(np.abs(basis[k]-up['basis'][shot,k]).max()) for k,name in enumerate(names) if name in sub)<1e-12
 world=np.array(x['rig'].matrix_world);carry_world=world@carry@np.linalg.inv(world)
 data={'indices':np.array([0]),'names':up['names'],'basis':basis[None],'posed':posed[None],'horse_names':low['horse_names'],'horse_world':low['horse_world'][gait:gait+1],'horse_basis':low['horse_basis'][gait:gait+1],'bow_vertices':transform(up['bow_vertices'][shot],carry_world)[None],'arrow_world':(carry_world@up['arrow_world'][shot])[None],'arrow_visible':up['arrow_visible'][shot:shot+1],'string_vertices_0':transform(up['string_vertices_'+str(shot)],carry_world),'string_triangles_0':up['string_triangles_'+str(shot)]}
 for key in low:
  if key.startswith('gear_'):data[key]=low[key][gait:gait+1]
 donor={**br,'indices':np.array([0]),'guide':transform(br['guide'][shot],carry_world)[None],'sling':transform(br['sling'][shot],carry_world)[None],'cuffs':transform(br['cuffs'][shot],carry_world)[None]}
 cached={'indices':np.array([0]),'sling':transform(support['sling'][shot],carry_world)[None],'cuffs':transform(support['cuffs'][shot],carry_world)[None]}
 return data,donor,carry_world[:3,:3]@offset,cached,carry_world
def apply(x,up,low,br,support,shot,gait,offset,weapon='lance'):
 data,donor,mount,cached,carry=compose(x,up,low,br,support,shot,gait,offset);check=r.apply(x,data,donor,mount,cached,0,weapon)
 check.update(shot_index=int(up['indices'][shot]),gait_index=int(low['indices'][gait]),upper_transport=carry.tolist());return check
