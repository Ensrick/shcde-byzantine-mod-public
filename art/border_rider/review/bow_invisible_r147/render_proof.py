"""Native material proof; only carried-gear visibility changed."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import visibility as v,render_sprites as rs,gear_kit as gk,inspect_fitting as read
def main():
    bank=json.loads((O/'inputs.json').read_bytes());cfg=bank['config'];records=[]
    views={'front':(0,1,-.18),'side':(1,0,-.18),'rear':(1,-1,-.24),'game':(.612372436,.612372436,-.5)}
    for ident in ('standing_aim_0','moving_aim_4'):
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
        rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
        cam=gk.ensure_camera('R147_Bow_Only_Proof');read.frame(751);v.verify(sc,ident)
        active=[o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.visible_camera]
        assert sum('Kenchoo_Body' in o.name for o in active)==1
        assert sum('Warrior_Part_Upper' in o.name for o in active)==1
        assert sum(o.name.endswith('BR_Bow') for o in active)==1,'Held bow must remain visible'
        for name,direction in views.items():
            gk.aim_camera(cam,Vector((0,-.2,2)),Vector(direction),5.3)
            dest=O/'_work'/f'{ident}_{name}.png';assert not dest.exists()
            gk.render_png(cam,dest,(560,760));v.verify(sc,ident)
            records.append({'action':ident,'view':name,'frame':751,'candidate_sha256':row['candidate_sha256'],'file':dest.relative_to(O).as_posix(),'sha256':read.sha(dest)})
            print('## R147 proof',ident,name,flush=True)
    (O/'render_manifest.json').write_text(json.dumps({'lighting':cfg['lighting']['preset'],'samples':16,'frames':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
