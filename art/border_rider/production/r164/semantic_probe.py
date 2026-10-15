"""Independent red-upper/blue-lower render of the actual isolated lower pass.

Diagnostic only: its images cannot be finished/packed as a release bank.
The production frame evaluation and camera-visibility guard execute unchanged.
"""
import sys,hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
block=args[0] if args else 'moving_aim_0'
source=O/'render.py';code=source.read_text()
code=code.replace("('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')","'semantic'")
code=code.replace("for layer,ids in (('lower',False),('upper',False),('lower',True),('upper',True)):","for layer,ids in (('lower',False),):")
prefix='''
def class_material(name,color):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear()
    out=m.node_tree.nodes.new('ShaderNodeOutputMaterial');em=m.node_tree.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=color;em.inputs['Strength'].default_value=1;m.node_tree.links.new(em.outputs[0],out.inputs['Surface']);return m
red=class_material('R164_Class_Upper',(1,0,0,1));blue=class_material('R164_Class_Lower',(0,0,1,1))
def class_pass(dest):
    old={o:[s.material for s in o.material_slots] for o in active}
    for o in active:
        for s in o.material_slots:s.link='OBJECT';s.material=red if o in upper else blue
    sc.cycles.samples=1;rs.set_view(sc,'Raw');gk.render_png(cam.cam,dest,(W,H))
    for o in active:
        for j,m in enumerate(old[o]):o.material_slots[j].material=m
'''
code=code.replace("benchmark='benchmark' in args",prefix+"\nbenchmark='benchmark' in args")
needle="gk.render_png(cam.cam,dest,(W,H));lv.verify_after_render"
assert code.count(needle)==1
code=code.replace(needle,"class_pass(dest);lv.verify_after_render")
code=code.replace("complete=not benchmark and 'proof' not in args","complete=False")
sys.argv=['blender','--',block]
exec(compile(code,str(source),'exec'),{'__file__':str(source)})
p=O/'_work/semantic'/block/'frames.json';d=json.loads(p.read_bytes());d.update(diagnostic='Independent red upper / blue lower semantic labels; not beauty or a releasable bank',semantic_wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),injected_recipe_sha256=hashlib.sha256(code.encode()).hexdigest())
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
