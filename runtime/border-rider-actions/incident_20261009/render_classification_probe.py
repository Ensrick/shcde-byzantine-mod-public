"""Render independent red-upper / blue-lower class labels on the real source.

This is a diagnostic render; it does not edit sprite colours or a saved scene.
The normal lower pass runs first so Blender performs its actual frame/visibility
evaluation. A semantic emission pass then detects every visible upper surface.
"""
import sys
from pathlib import Path

R=Path(__file__).resolve().parents[3]
mode=sys.argv[-1]
assert mode in ('baseline','corrected')
source=Path(__file__).with_name('export_visibility_baseline.py' if mode=='baseline' else 'export_visibility_corrected.py')
code=source.read_text()
if mode=='baseline':code=code.replace('phase_indices=[16];facings=[1]','phase_indices=[16];facings=[1,5]')
else:code=code.replace('phase_indices=[0,13,16,26];facings=[1,5]','phase_indices=[16];facings=[1,5]')
old="gk.render_png(cam.cam,dest,(W,H));"
assert code.count(old)==1
code=code.replace(old,old+"\n            if layer=='lower' and not ids: classification_pass(dest)\n            ")
prefix=r'''
def classification_pass(dest):
    original={o:[s.material for s in o.material_slots] for o in active}
    sample=sc.cycles.samples
    def label(name,color):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear()
        out=m.node_tree.nodes.new('ShaderNodeOutputMaterial');em=m.node_tree.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value=color;em.inputs['Strength'].default_value=1
        m.node_tree.links.new(em.outputs[0],out.inputs['Surface']);return m
    red=label('ClassUpper',(1,0,0,1));blue=label('ClassLower',(0,0,1,1))
    for o in active:
        for s in o.material_slots:s.link='OBJECT';s.material=red if o in upper else blue
    sc.cycles.samples=1;rs.set_view(sc,'Raw')
    gk.render_png(cam.cam,dest.with_name(dest.stem+'_classification.png'),(W,H))
    for o in active:
        for i,m in enumerate(original[o]):o.material_slots[i].material=m
    sc.cycles.samples=sample;rs.set_view(sc,cfg['render']['view_transform'])
'''
code=code.replace("benchmark='benchmark' in args",prefix+"\nbenchmark='benchmark' in args")
sys.argv=['blender','--','moving_aim_0','benchmark']
exec(compile(code,str(source),'exec'),{'__file__':str(R/'art/border_rider/game_ready_r138/render_batched.py')})
