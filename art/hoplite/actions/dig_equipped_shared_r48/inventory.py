"""Read-only inventory of approved dig and two current receiving models."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
sources={'hoplite':ROOT/'art/hoplite/actions/dig_smooth_dump_r47/out/hoplite_tgrip_motion.blend','sentinel':Path('D:/CodexArtReviews/sentinel_team_depth_r65/Sentinel_Team_Depth_R65_v4.blend'),'vanguard':Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-palm-r105/vanguard_relaxed_javelin3_r105.blend')}
records={}
for unit,p in sources.items():
 bpy.ops.wm.open_mainfile(filepath=str(p));weighted={m.object for o in bpy.data.objects if o.type=='MESH' and not o.hide_render for m in o.modifiers if m.type=='ARMATURE' and m.object};assert len(weighted)==1,(unit,[o.name for o in weighted]);rig=next(iter(weighted));records[unit]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_rig':rig.name,'rig_matrix':[list(r) for r in rig.matrix_world],'bones':{b.name:{'parent':b.parent.name if b.parent else None,'rest':[list(r) for r in b.matrix_local],'deform':b.use_deform,'constraints':[(c.type,c.name,c.mute) for c in rig.pose.bones[b.name].constraints]} for b in rig.data.bones},'objects':{o.name:{'type':o.type,'visible':not o.hide_render,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'mesh':o.data.name if o.type=='MESH' else None,'materials':[m.name for m in o.data.materials if m] if o.type=='MESH' else [],'matrix':[list(r) for r in o.matrix_world]} for o in bpy.data.objects}}
 print(unit,'bones',len(rig.data.bones),'visible meshes',[n for n,o in records[unit]['objects'].items() if o['type']=='MESH' and o['visible']],flush=True)
(H/'out/source_inventory.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
