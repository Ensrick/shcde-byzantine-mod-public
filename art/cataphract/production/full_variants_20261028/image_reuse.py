"""Reuse byte-identical packed textures only in temporary render shader copies.

Original materials/images are never modified or removed. Sampling state and
color-space/alpha interpretation remain separate. This prevents repeated shield
library appends from uploading identical1024px textures dozens of times.
"""
import hashlib
class Images:
    def __init__(self):self.keys={};self.canonical={};self.reused=0
    def image(self,image):
        if image is None or image.source!='FILE' or image.packed_file is None:return image
        pointer=image.as_pointer()
        if pointer not in self.keys:
            self.keys[pointer]=(hashlib.sha256(image.packed_file.data).hexdigest(),tuple(image.size),image.channels,image.is_float,image.colorspace_settings.name,image.alpha_mode,image.use_view_as_render)
        key=self.keys[pointer]
        if key not in self.canonical:self.canonical[key]=image
        result=self.canonical[key]
        if result!=image:self.reused+=1
        return result
    def material(self,material):
        if material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type=='TEX_IMAGE':node.image=self.image(node.image)
