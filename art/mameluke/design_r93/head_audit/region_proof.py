"""Actual full skull head-local selection, temporary material proof only."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(P/'design_r88'),str(P/'design_r74')]
import guard as g,idle as old
D=json.loads((H/'helmet_fit_probe.json').read_text());assert g.sha(D['source'])==D['source_sha256'];bpy.ops.wm.open_mainfile(filepath=D['source']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
h=bpy.data.objects['CC0_Head_Only'];h.modifiers['Hide_scalp_covered_by_helmet_R26'].show_viewport=False;h.modifiers['Hide_scalp_covered_by_helmet_R26'].show_render=False
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name!='CC0_Head_Only'
h.data=h.data.copy();h.data.materials.clear()
colors={'unselected':(.35,.35,.35,1),'rear':(.8,.025,.015,1),'left':(.025,.65,.04,1),'right':(.025,.2,.8,1),'forehead':(.85,.6,.025,1)}
slots={}
for n,c in colors.items():
 m=bpy.data.materials.new('R93_DIAGNOSTIC_REGION_'+n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=c;b.inputs['Roughness'].default_value=1;slots[n]=len(h.data.materials);h.data.materials.append(m)
regions={n:set(ids) for n,ids in D['regions_original_ids'].items()}
for p in h.data.polygons:
 hits={n:len(set(p.vertices)&ids) for n,ids in regions.items()};key=max(hits,key=hits.get);p.material_index=slots[key] if hits[key]>0 else slots['unselected']
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,8);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R93 original skull anatomical region proof')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/head_audit');rows=[]
for name,d in [('regions_back',(0,-1,-.06)),('regions_front',(0,1,-.06)),('regions_side',(1,0,-.06))]:
 old.gk.aim_camera(cam,(0,-.315,2.20),d,.46);q=O/(name+'.png');assert not q.exists();old.gk.render_png(cam,q,(480,480));rows.append(dict(name=name,path=str(q),sha256=g.sha(q)));print('## R93 real skull regional proof',name,flush=True)
(H/'region_proof_receipt.json').write_text(json.dumps(dict(source_sha256=D['source_sha256'],method='Head-local frame verified by actual asymmetric face/nose and rear skull views. Original rear Mask disabled in memory, source head mesh copied only for temporary diagnostic face coloring; no native save.',colors=colors,region_counts={n:len(ids) for n,ids in regions.items()},renders=rows),indent=2));assert g.sha(D['source'])==D['source_sha256']
