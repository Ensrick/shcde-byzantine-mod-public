"""Freeze the current Border Rider's actual 32-phase shooting; never save its scene."""
import hashlib,json,sys
from pathlib import Path
import bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2]
sys.path.insert(0,str(ART/'border_rider/candidates/shared_mount'))
import shoot_directions_r36 as s
def plain(v):
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,(Matrix,list,tuple)) or type(v).__name__ in ('Vector','Quaternion'):return [plain(x) for x in v]
    return v
def main():
    bpy.ops.wm.open_mainfile(filepath=str(s.base.BASE))
    stage,originals,_=s.r14.prepare()
    socket=Matrix(json.loads((Path(s.__file__).parent/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=s.r28.build(stage,originals,socket,.50)
    idle=[s.r28.gesture(stage,s.r28.synchronize_seat(stage,f)) for f in idle]
    s.r28.r26.install_horse_samples(stage,idle);rest=idle[0]
    s.r23.apply(stage,rest,True)
    actor,rows=s.build(stage,rest)
    rig=stage.sc.rig
    data={'provenance':'Local Border Rider R36 motion also rendered in R38; procedural source, explicitly preferred by author','rig_matrix':plain(rig.matrix_world),
          'rest':{b.name:plain(b.matrix_local) for b in rig.data.bones},'parents':{b.name:b.parent.name if b.parent else None for b in rig.data.bones},
          'rest_pose':plain(rest['pose'].m),'socket_l':plain(actor.sock_l),'socket_r':plain(actor.sock_r),
          'frames':[{'phase':f['p'],'world':plain(f['pose'].m),'basis':plain(f['pose'].basis()),'bow':plain(f['bow_m']),'arrow':plain(f['arrow']),'nock':plain(f['nock'])} for f in rows],
          'shot_table':s.ba.SHOT_TABLE,'fps':40,'delay':2}
    paths={Path(s.__file__),Path(s.ba.__file__),s.base.br.DATA/'actions.json'}
    for m in list(sys.modules.values()):
        p=getattr(m,'__file__',None)
        if p and Path(p).is_file() and Path(p).is_relative_to(ART):paths.add(Path(p))
    data['helpers_sha256']={str(p.relative_to(ART)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    data['loaded_scene']=bpy.data.filepath
    data['scene_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    (HERE/'donor.json').write_text(json.dumps(data,indent=2)+'\n')
    print('## Frozen Border Rider source',len(rows),'phases',data['loaded_scene'],flush=True)
if __name__=='__main__':main()
