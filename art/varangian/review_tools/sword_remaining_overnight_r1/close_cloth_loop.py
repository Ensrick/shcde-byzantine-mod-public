"""New isolated candidate: final48-frame position closure, final12-frame velocity closure."""
import bpy,sys,json,os,math,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H,sha
from mathutils import Vector
O=ROOT/'art/varangian/review/sword_remaining_overnight_r1'
source_name=os.environ.get('VARANGIAN_LOOP_INPUT','climb_r2');target_name=os.environ.get('VARANGIAN_LOOP_OUTPUT','climb_r3')
assert source_name in ('climb','climb_r2') and target_name in ('climb_loop_audition','climb_r3')
source=O/source_name;target=O/target_name;target.mkdir(exist_ok=True)
assert not (target/'manifest.json').exists(),'Preserve prior candidate and dependent outputs before rebuilding'
r=json.loads((source/'manifest.json').read_text());assert r['cloth']!='pending' and sha(source/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source/r['candidate']),load_ui=False)
setup=json.loads((source/'climb_setup.json').read_text());sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
sc.frame_set(0);bpy.context.view_layer.update();root0=(rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy();sc.frame_set(144);bpy.context.view_layer.update();travel=(rig.matrix_world@rig.pose.bones['root'].matrix).translation-root0
garments=[o for o in sc.objects if o.name.startswith('Sword Ladder Overnight R1 cloak | ') and not o.hide_render];assert len(garments)==2
reports=[];span=48;velocity_span=12
for o in garments:
 entry=next(x for x in setup['source_cloth'] if ('Shoulder wrap' in x['name'])==('Shoulder wrap' in o.name));pins=set(entry['pins']);assert len(o.data.vertices)==len(entry['points'])
 keys=[o.data.shape_keys.key_blocks[f'Native cloth {f:03}'] for f in range(145)];p0=[v.co.copy() for v in keys[0].data];p1=[v.co.copy() for v in keys[1].data];pe=[v.co.copy() for v in keys[-1].data];prev=[v.co.copy() for v in keys[-2].data];shift=o.matrix_world.to_3x3().inverted()@travel
 delta=[b-a-shift for a,b in zip(p0,pe)];velocity=[(b-c)-(d-a) for a,d,c,b in zip(p0,p1,prev,pe)]
 pin_error=max(delta[i].length for i in pins);assert pin_error<.002,('Native pinned body loop must already close',o.name,pin_error)
 ulast=(span-1)/span;last_position_weight=3*ulast*ulast-2*ulast*ulast*ulast
 vlast=(velocity_span-1)/velocity_span;last_velocity_weight=vlast*vlast*vlast-vlast*vlast
 velocity_coefficients=[(d*(1-last_position_weight)-dv)/last_velocity_weight for d,dv in zip(delta,velocity)]
 maximum_change=0
 for f in range(144-span,145):
  u=(f-(144-span))/span;h01=3*u*u-2*u*u*u
  vu=max(0,(f-(144-velocity_span))/velocity_span);h11=vu*vu*vu-vu*vu
  for i,v in enumerate(keys[f].data):
   if i in pins:continue
   correction=delta[i]*h01+velocity_coefficients[i]*h11;maximum_change=max(maximum_change,correction.length);v.co-=correction
 assert maximum_change<.5,('Closure fit exceeds bounded half-metre',o.name,maximum_change)
 closure=max((keys[144].data[i].co-keys[0].data[i].co-shift).length for i in range(len(p0)))
 velocity_closure=max(((keys[144].data[i].co-keys[143].data[i].co)-(keys[1].data[i].co-keys[0].data[i].co)).length for i in range(len(p0)))
 free_velocity_closure=max(((keys[144].data[i].co-keys[143].data[i].co)-(keys[1].data[i].co-keys[0].data[i].co)).length for i in range(len(p0)) if i not in pins)
 pinned_velocity_closure=max(velocity[i].length for i in pins)
 assert closure<.002 and free_velocity_closure<.002,('Closure fit did not meet unpinned native discrete endpoints',closure,free_velocity_closure)
 reports.append(dict(garment=o.name,raw_maximum_position_seam_m=max(x.length for x in delta),raw_maximum_velocity_seam_m_per_frame=max(x.length for x in velocity),fitted_position_seam_m=closure,fitted_velocity_seam_m_per_frame=velocity_closure,unpinned_velocity_seam_m_per_frame=free_velocity_closure,pinned_velocity_seam_m_per_frame=pinned_velocity_closure,all_velocity_within_2mm=velocity_closure<.002,maximum_change_m=maximum_change,pins_unchanged=len(pins),pinned_position_seam_m=pin_error))
sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
path=target/'Varangian_Sword_Climb_Overnight_R3.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=False)
new=dict(r);new.update(candidate=path.name,candidate_sha256=sha(path),previous_candidate_sha256=r['candidate_sha256'],cloth='Frozen native cloth with artist-fitted position and unpinned velocity closure; authored pinned velocity residual reported; raw solve preserved separately',state='PROPOSED',author_review='pending',game_installed=False)
(target/'manifest.json').write_text(json.dumps(new,indent=2));shutil.copyfile(source/'climb_setup.json',target/'climb_setup.json')
(target/'loop_fit.json').write_text(json.dumps(dict(source_folder=source_name,source_sha256=r['candidate_sha256'],candidate_sha256=new['candidate_sha256'],position_span_frames=span,velocity_span_frames=velocity_span,reports=reports,limits='Frozen display cloth only; no body, props, fingers, materials or original source curves altered. Pins stay authored. Cubic endpoint fit is not a new physical solve. Full actual contact, position/velocity closure and all three complete native views still mandatory.'),indent=2))
print('CLOTH_LOOP_FIT',reports,flush=True)
