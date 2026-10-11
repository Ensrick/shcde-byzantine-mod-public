"""Native labeled-face region proof BEFORE anatomy integration, no source saves."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent.parent/'design_r74')]
import append_authored_neck as a,idle as old
P=json.loads((H/'original_neck_payload.json').read_text());S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());rows=a.select_authored_neck(P,1.49);assert rows;V={int(v['id']):v for v in P['vertices']};ids=sorted({i for _,f in rows for i in f['vertices']});by={sid:i for i,sid in enumerate(ids)}
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();h=bpy.data.objects['CC0_Head_Only'];r=bpy.data.objects[S['assembly']['actor_rig']]
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):h.data.vertices[i].co=p
for m in h.modifiers:
 if m.type=='MASK':m.show_viewport=False;m.show_render=False
h.data.update();me=bpy.data.meshes.new('R93 Actual Central Authored Neck Faces');me.from_pydata([V[i]['baked'] for i in ids],[],[[by[i] for i in f['vertices']] for _,f in rows]);o=bpy.data.objects.new('R93 Selected Original Neck Faces',me);s.collection.objects.link(o)
for sid,idx in by.items():
 for name,w in V[sid]['weights'].items():
  vg=o.vertex_groups.get(name) or o.vertex_groups.new(name=name);vg.add([idx],w,'REPLACE')
m=o.modifiers.new('Actual original neck skin','ARMATURE');m.object=r;m.use_deform_preserve_volume=True;mat=bpy.data.materials.new('Diagnostic actual neck selection red');mat.use_nodes=True;bs=mat.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.75,.012,.018,1);bs.inputs['Roughness'].default_value=.85;me.materials.append(mat)
for p in me.polygons:p.use_smooth=True
for ob in s.objects:
 if ob.type in ['MESH','CURVE']:ob.hide_render=ob.name not in ['CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Mameluke_R88_Cataphract_R83_Full_Original_Torso',o.name]
bpy.context.view_layer.update();cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,10);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R93 actual source neck selection before append');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/neck_selection');O.mkdir(parents=True,exist_ok=True);renders=[]
for key,dr in [('front',(0,1,-.02)),('side',(1,0,-.02)),('back',(0,-1,-.02))]:
 q=O/(key+'.png');assert not q.exists();old.gk.aim_camera(cam,(0,-.315,2.055),dr,.62);old.gk.render_png(cam,q,(600,600));renders.append(dict(key=key,file=str(q)));print('## central source-neck selection',key,flush=True)
assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['scene_sha256'];(H/'neck_anatomical_selection.json').write_text(json.dumps(dict(source_asset_sha256=P['source_sha256'],source_binary_sha256=P['source_bin_sha256'],faces=len(rows),vertices=len(ids),face_ids=[f['id'] for _,f in rows],vertex_ids=ids,criterion='Actual original sourceZ>=1.49, allXwithin145mm, noarm skin influence>5%, connected byoriginalnative topology toretainedHeadIDs. Native reddish selection overlay only; noactualheadappend, nofacepainting orsource save.',rows=renders),indent=2))
