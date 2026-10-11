"""Native geometry evidence of contact and obstruction; not approved artwork."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import inspect_fitting as read,geometry_reader as geo,body_frame,torso_contact as contact,render_sprites as rs,gear_kit as gk
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];ref=np.load(P/'_work/body_reference.npz')['points'];raw=np.load(P/'_work/canonical_lance.npz');bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));sc=bpy.context.scene
    with bpy.data.libraries.load(str(R/prior['canonical_library']),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
    pole=b.objects[0];sc.collection.objects.link(pole);pole.hide_render=False;pole.visible_camera=True;pole.data.vertices.foreach_set('co',raw['points'].astype(np.float32).ravel());pole.data.update();rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R149_Contact_Diagnostic');records=[]
    for f in (691,751):
        read.frame(f);clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,clasp);mount,record=contact.exposed(rot,off);a=math.radians(45);b=math.radians(-40);axis=rot@np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);bottom=mount-axis*1.6;q=Vector((0,0,1)).rotation_difference(Vector(axis));pole.matrix_world=Matrix.Translation(Vector(bottom))@q.to_matrix().to_4x4();record['frame']=f;record['axis']=axis.tolist();records.append(record)
        for view,d in {'left':(-1,0,-.16),'rear':(1,-1,-.16),'right':(1,0,-.16)}.items():
            gk.aim_camera(cam,Vector((0,-.15,1.85)),Vector(d),4.3);dest=O/'_work/diagnostic_frames'/(str(f)+'_'+view+'.png');dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(600,760));print('## R149 DIAGNOSTIC',f,view,flush=True)
    (O/'diagnostic_contacts.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
