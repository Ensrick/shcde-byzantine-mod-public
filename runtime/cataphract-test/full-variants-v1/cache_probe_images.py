"""Isolated decoded-image-buffer release test; source image data is not deleted."""
from pathlib import Path
import json,sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cache_probe as base

Original=base.TiledCapture
class ReleasedUnusedBuffers(Original):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        used=set();visited=set()
        def tree(node_tree):
            if node_tree is None or node_tree.as_pointer() in visited:return
            visited.add(node_tree.as_pointer())
            for node in node_tree.nodes:
                image=getattr(node,'image',None)
                if image is not None:used.add(image.as_pointer())
                tree(getattr(node,'node_tree',None))
        for material in self.materials.values():tree(material.node_tree)
        if self.s.world:tree(self.s.world.node_tree)
        before=base.memory();loaded_before=sum(bool(i.has_data) for i in bpy.data.images);released=[]
        for image in bpy.data.images:
            if image.source=='FILE' and image.packed_file is not None and image.has_data and image.as_pointer() not in used:
                released.append(image.name);image.buffers_free()
        destination=getattr(self,'policy_evidence_directory',None)
        evidence=Path(destination if destination is not None else sys.argv[sys.argv.index('--evidence')+1])
        policy={'policy':'Free only decoded buffers of packed FILE images absent from all temporary render shader/world trees; retain image datablocks, packed bytes, original graphs and texture files. Needed buffers can reload normally.','render_referenced_images':len(used),'loaded_before':loaded_before,'released_buffers':len(released),'loaded_after':sum(bool(i.has_data) for i in bpy.data.images),'before':before,'after':base.memory(),'released_image_names':released,'not_applied_to_production':not getattr(self,'production_policy',False)}
        (evidence/'image_buffer_policy.json').write_text(json.dumps(policy,indent=2)+'\n',encoding='utf8')
        print('## IMAGE BUFFERS',len(released),'released; render references',len(used),'private_GiB',round(policy['after']['private']/2**30,3),flush=True)
base.TiledCapture=ReleasedUnusedBuffers
if __name__=='__main__':base.main()
