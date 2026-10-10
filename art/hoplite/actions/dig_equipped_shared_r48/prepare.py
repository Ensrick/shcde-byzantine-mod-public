"""Freeze R47 approval and equip its unchanged action with the approved shield."""
import bpy,json,hashlib,shutil,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];S=H.parent/'dig_smooth_dump_r47';OUT=H/'out'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p);return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
source=S/'out/hoplite_tgrip_motion.blend';assert sha(source)=='0ccc371a189cfed12c392df04668ce9cd50c9f04f826801a2520bc9e9d2bf6be'
approval={'date':'2026-10-09','state':'AUTHOR_APPROVED_COMPLETE_R47_DIGGING_MOTION','quote':"Excellent, this is the animation we'll use now. Let's make sure that his shield is on his back, and see if we can get this working for others. Obviously we wont need the ground, and it's ok in this instance if his spear is magically not present, because that's how the game does it",'source_commit':'b178b9ee2e61f2d35e0d035cc56044d1f0cc549a','scene':pin(source),'preview':pin(S/'out/motion_4view.gif'),'scope':'Complete3.2s R47 digging motion, grasps, smoother timing and dirt dump. Preserve motion; show back shield; no ground/spear. Receiving equipped models and game integration require their own review.'};write(H/'R47_AUTHOR_APPROVAL.json',approval)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']
shield_source=ROOT/'art/hoplite/shield_icon_candidate/bright_gold_r6/chi_rho/hoplite_chi_rho.blend'
assert sha(shield_source)=='a9154806f4707a421e4f3fe172571fc03244444973de0d6468437747625e3b35'
with bpy.data.libraries.load(str(shield_source),link=False) as (a,b):b.objects=['Byzantine_Left_Forearm_Shield']
donor=b.objects[0];assert donor;shield.data=donor.data
for k in donor.keys():shield[k]=donor[k]
bpy.data.objects.remove(donor,do_unlink=True);shield.hide_render=False;removed=[];hidden=[]
for o in list(bpy.data.objects):
 if o.name in ('Ground','R13_Review_Ground'):
  removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
 elif 'spear' in o.name.lower():o.hide_render=True;hidden.append(o.name)
scene['hoplite_motion_status']='AUTHOR_APPROVED_R47_MOTION_EQUIPPED_REVIEW';scene['hoplite_motion_scope']='unchanged approved dig; smooth cream-gold Chi-Rho shield spine mount; no ground/spear'
scene.frame_set(1);dest=OUT/'hoplite_equipped_dig.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record=json.loads((S/'out/motion_native.json').read_bytes());record.update(scene=dest.relative_to(ROOT).as_posix(),sha256=sha(dest),motion_author_approved=True,author_approved=False,scope='Unchanged author-approved R47 motion; approved smooth Chi-Rho shield shown on existing fixed spine mount, no ground/spear. Equipped display verdict pending.');write(OUT/'motion_native.json',record)
write(H/'inputs.json',{'approved_motion':approval,'shield':pin(shield_source),'allowed':['Shield appearance/visibility/back attachment','Remove ground and hide spear','Exact isolated receiving-unit transfer and kit fit'],'protected':['All R47 bone channels/fingers/tool/dirt/timing/recovery','All receiving source bytes and their existing action approvals','Game files'],'removed_ground':removed,'hidden_spear':hidden})
for name in ('assemble_media.py','cycle.json'):shutil.copy2(S/name,H/name)
shutil.copy2(S/'out/directions_aj.json',OUT/'directions_aj.json')
for name in ('doctor','routes','sources'):
 p=Path(__import__('os').environ['TEMP'])/f'hoplite_r48_{name}.txt'
 if p.exists():shutil.copy2(p,OUT/f'workbench_{name}.txt')
print('EQUIPPED_UNCHANGED_APPROVED_DIG',sha(dest),'ground removed',removed,'spear hidden',hidden,flush=True)
