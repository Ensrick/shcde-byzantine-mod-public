"""Nonempty mount, seat, boot/iron and garment contact diagnostics."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'));sys.path.insert(1,str(here.parent/'cosmetics_r12'));sys.path.insert(2,str(here.parent/'mounted_barding_r8'))
import fit
import selection
import tack
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
selection.select(scene,'hospitaller','white_on_team','heater','gold',True);fit.update()
bank=json.loads(scene['r12_bank']);rig=bpy.data.objects['Templar']
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,faces,ids=fit.body_regions(body);horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
hp,hf=fit.evaluated(horse);saddle=bpy.data.objects['Naminoff_Gear_01'];sp,sf=fit.evaluated(saddle)
hip=fit.position(rig,rig.pose.bones['mixamorig:Hips'])
seat=fit.tree(sp,sf).ray_cast(hip+Vector((0,0,1)),Vector((0,0,-1)),2)[0]
assert seat is not None,'No saddle surface below the actual hip'
iron_obj=bpy.data.objects['Crusader R9 | quarter-turned stirrup irons'];ip,iff=fit.evaluated(iron_obj)
parts={part['id']:part for part in tack.parts(iron_obj)}
boot_irons=[]
for side,part_id,sign in (('Right',3226,-1),('Left',3412,1)):
    part=parts[part_id];assert part['vertices']==186
    selected=set(part['indices']);points=[ip[i] for i in selected]
    sole=min(v.z for v in points);factor=json.loads(scene.get('r17_scale','{"factor":1}'))['factor']
    bottom=[v for v in points if v.z<sole+.016*factor]
    center=sum(bottom,Vector())/len(bottom)
    leg_ids={i for i in ids['legs'] if p[i].x*sign>0}
    assert len(leg_ids)>100
    boot_floor=min(p[i].z for i in leg_ids)
    boot_low=[p[i] for i in leg_ids if p[i].z<boot_floor+.030]
    boot_center=sum(boot_low,Vector())/len(boot_low)
    ankle=fit.position(rig,rig.pose.bones['mixamorig:'+side+'Foot'])
    boot_irons.append(dict(side=side,part_id=part_id,vertices=len(selected),sole_band_vertices=len(bottom),
        iron_floor_m=sole,iron_center=list(center),boot_floor_m=boot_floor,boot_low_center=list(boot_center),
        ankle=list(ankle),boot_to_iron_floor_m=boot_floor-sole,horizontal_center_error_m=(Vector((center.x,center.y,0))-Vector((boot_center.x,boot_center.y,0))).length))
contacts={}
for name,obj in [('horse',horse),('saddle',saddle),('saddle_underlay',bpy.data.objects['Crusader R6 | layered saddle underside']),
                 ('front_barding',bpy.data.objects[bank['copies']['Crusader R11 | front dark cloth equal print']]),
                 ('rear_barding',bpy.data.objects[bank['copies']['Crusader R11 | rear dark cloth equal print']])]:
    q,g=fit.evaluated(obj)
    for region in ('legs','outer_skirt','mail_skirt'):
        contacts[region+'/'+name]=len(fit.crossings(p,faces[region],q,g))
q,g=fit.evaluated(bpy.data.objects['Mounted lance shaft'])
contacts['horse/lance']=len(fit.crossings(hp,hf,q,g))
prop_floors={}
for name in ('Mounted lance shaft','Mounted lance steel leaf',bank['shields']['heater']):
    points,triangles=fit.evaluated(bpy.data.objects[name]);assert points and triangles
    prop_floors[name]=min(v.z for v in points)
report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),hip=list(hip),seat=list(seat),hip_to_seat_z_m=hip.z-seat.z,
    horse_bounds=[[min(v[j] for v in hp) for j in range(3)],[max(v[j] for v in hp) for j in range(3)]],
    regions={n:dict(vertices=len(ids[n]),triangles=len(faces[n])) for n in ('legs','outer_skirt','mail_skirt')},boot_irons=boot_irons,
    contacts=contacts,held_prop_minimum_z_m=prop_floors,scope='Static triangle crossings and selected surface landmarks; not containment, full boot enclosure, physiological articulation or moving cloth.')
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
