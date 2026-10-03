"""Increase IK sampling density without altering the transition duration."""
import bpy,sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac
import preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((HERE/'motion_receipt.json').read_text());source=Path(bpy.data.filepath);assert sha(source)==r['candidate_sha256'];before=preserve.manifest();m=Motion();checks={}
for x,y in [('walk','run')]:
 pa,pb=r['cores'][x],r['cores'][y];a=m.sample(pa['body'],pa['prop'],1);b=m.sample(pb['body'],pb['prop'],1);old=r['transitions'][x+'_to_'+y];recipe=old['recipe'];count=(old['range'][1]-1)*4+1;fps=old['fps']*4
 result,rows=m.bridge(a,b,count=count,palm_mode=recipe['palm_mode'],palm_bias=recipe['palm_bias'],pivot=recipe['rear_grip_pivot']);assert result is not None,rows
 for label,poses,mounts in [(x+'_to_'+y,result[0],result[1]),(y+'_to_'+x,list(reversed(result[0])),list(reversed(result[1])))]:
  p=m.write('FS_Dense_'+label.title()+'_R2',poses,mounts,fps);p['recipe']=recipe;p['replaces_art_action']=r['transitions'][label]['body'];r['transitions'][label]=p
 checks[x+'_to_'+y]=rows
preserved=preserve.check(before);p=r['cores']['rest'];ac.play(m.rig,bpy.data.actions[p['body']]);ac.play(m.prop,bpy.data.actions[p['prop']]);m.scene.frame_set(1);bpy.context.preferences.filepaths.save_version=0;dest=HERE/'fire_siphoner_transition_polish_r2.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r['physics_cache_reuse_parent']={'source':str(source),'source_sha256':sha(source),'all_parent_data_preserved':preserved,'changed_clips':['walk_to_run','run_to_walk'],'scope':'Add two densely sampled joins. Every parent mesh, action, material, image and bind matrix remains identical; no existing animation or collider fitting is changed.'};r.update(candidate=str(dest),candidate_sha256=sha(dest));r['dense_refinement_samples']=checks;(HERE/'motion_receipt.json').write_text(json.dumps(r,indent=2));print('DENSE FAST JOIN SAVED',count,fps,flush=True)
