"""Actual key projection with a named plain snapshot boundary; no native proof."""
import copy
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import compact_packet_keys as subject


def sha(value): return subject.digest(value)


def seal(value, field): return dict(value, **{field: sha(value)})


MATRIX = [[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]]


def field(label, width=3, dtype="float32"):
    return dict(count=3, width=width, dtype=dtype, sha256=sha(label))


def fixture(*, suffix="", pointer="111"):
    attr = subject.PREFIX+pointer
    logical = {name+suffix: "Native_"+name+suffix for name in ("body", "shield_A", "shield_B")}
    coord = "Frame"+suffix
    image = "Paint"+suffix
    def material(label):
        return dict(settings={"use_nodes": True}, full_tree=dict(graph=dict(nodes=[
            dict(type="ShaderNodeTexCoord", coordinate_object=coord),
            dict(type="ShaderNodeAttribute", attribute_name=attr),
            dict(type="ShaderNodeTexImage", image=dict(pointer=image, name=image, packed_sha256=sha("image"),
                source="FILE",filepath="C:/original.png",colorspace="sRGB",alpha_mode="STRAIGHT",
                use_view_as_render=False,dirty=False)),
            dict(type="ShaderNodeBsdfPrincipled", base_color=label)], links=[])))
    objects = {}
    for name, alias in logical.items():
        objects[alias] = dict(type="MESH", data="MeshData"+alias, slots=[["DATA","unused"]],
            data_materials=["unused"], flags=dict(hide_render=True, visible_camera=False, visible_diffuse=True),
            matrix_world=copy.deepcopy(MATRIX), mesh=dict(vertices=field(name.removesuffix(suffix) if suffix else name),
                attributes={attr:dict(type="FLOAT_VECTOR", domain="POINT", fields={"vector":field("coord")}),
                    "UVMap":dict(type="FLOAT2", domain="CORNER", fields={"vector":field("uv",2)})},
                corner_normals=field("normal")))
    objects[coord] = dict(type="EMPTY", data=None, matrix_world=copy.deepcopy(MATRIX))
    objects["camera"] = dict(type="CAMERA", data="NativeCameraData"+suffix, matrix_world=copy.deepcopy(MATRIX),
        slots=[],data_policy={},dof={})
    objects["light"] = dict(type="LIGHT", data="NativeLightData"+suffix, matrix_world=copy.deepcopy(MATRIX),
        slots=[],data_policy={},energy=100.)
    objects["light2"] = dict(type="LIGHT", data="NativeLightData2"+suffix, matrix_world=copy.deepcopy(MATRIX),
        slots=[],data_policy={},energy=50.)
    sampler = dict(samples=64, seed=0, use_animated_seed=False, use_adaptive_sampling=False,
        use_denoising=False, filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS")
    cases = {}
    for case, shield in (("A", "shield_A"), ("B", "shield_B")):
        cases[case] = [dict(object=logical["body"+suffix], materials=["body_mat"], visible_camera=case=="A"),
            dict(object=logical[shield+suffix], materials=[case+"_mat"], visible_camera=case=="B")]
    fields = dict(objects=objects, materials={name:material(name) for name in ("body_mat","A_mat","B_mat","unused")},
        images={image:dict(name=image,bytes=12, sha256=sha("image"), filepath="C:/original.png", fake=False,
            colorspace="sRGB", packed_entry=dict(filepath="C:/original.png"))},
        policy=dict(render=dict(threads=1, threads_mode="FIXED", filepath="C:/scratch/old.exr", engine="CYCLES"),
            cycles=sampler), camera="camera", world=dict(strength=.4),
        compositor=dict(nodes=[dict(name="Output",type="OUTPUT_FILE",settings=dict(base_path="C:/scratch",mute=False),
            slots=[dict(path="rgba_")],format=dict(color_mode="RGBA",color_depth="32"))],links=[]))
    manifest = seal(dict(schema="cat-frozen-catalogue-input/2", fields=fields, cases=cases,
        native=dict(version=[4,4,0],build_hash="05377985c527"), resources=dict(producer_peak=123)),"catalogue_sha256")
    bindings = seal(dict(schema="cat-capture-catalogue-bindings/1", catalogue_sha256=manifest["catalogue_sha256"],
        logical_objects=logical, coordinates=[dict(symbol="coord_0",source="OriginalFrame"+suffix,
            prototype=coord,attribute_name=attr)], color_case_order=["A","B"],
        shadow_output_routes=dict(shadow_A="A",shadow_B="B"), shadow_projection=dict(sha256=sha("projector")),
        native_source_config=dict(canvas=dict(width=384,height=384),ground_z=-.004,shadow=dict(alpha=149,supersample=3))),"sha256")
    records = {name:dict(key="stored_"+name,dtype="<f8",shape=[3,3],bytes=72,
        sha256=sha(name.removesuffix(suffix) if suffix else name)) for name in logical}
    triangles = {name:dict(key="tri_"+name,dtype="<i4",shape=[1,3],bytes=12,sha256=sha("triangle")) for name in logical}
    frame = seal(dict(schema="cat-capture-frame-reference/1",phase=96,source_frame=96,
        matrices={name:copy.deepcopy(MATRIX) for name in logical},coordinate_matrices={attr:copy.deepcopy(MATRIX)},
        point_arrays=records,triangle_arrays=triangles,camera=dict(W=768,H=768,ppm=114.74,R=[1,0,0])),"frame_sha256")
    points = {name:NS(flags=NS(writeable=False)) for name in logical}
    tris = {name:NS(flags=NS(writeable=False)) for name in logical}
    bundle = NS(manifest=manifest,bindings=bindings,frame=frame,points=points,triangles=tris,
        verify_files=lambda:dict(complete=True))
    snapshot = NS(loaded=True,closed=False,bundle=bundle,phase=96,source_frame=96,working_threads=2,
        points=points,triangles=tris,matrices=copy.deepcopy(frame["matrices"]),
        coordinate_matrices={pointer:copy.deepcopy(MATRIX)}, verifies=0)
    def verify(): snapshot.verifies+=1; return dict(complete=True)
    snapshot.verify=verify; snapshot.input_proof=lambda:dict(complete=True)
    return snapshot


def reseal(snapshot):
    b=snapshot.bundle
    for record, name in ((b.manifest,"catalogue_sha256"),(b.frame,"frame_sha256")):
        record.pop(name); record[name]=sha(record)
    b.bindings["catalogue_sha256"]=b.manifest["catalogue_sha256"]
    b.bindings.pop("sha256"); b.bindings["sha256"]=sha(b.bindings)


def entry(case="A",face=3,slot=0):
    return dict(case=case,facing=face,placement=[slot*32,0,32,32],view_axis_offset=float(slot*50),
        depth_offset=float(slot*50),slot=slot)


def film(keys):
    return dict(extent=[128,128],camera=dict(matrix=MATRIX,ortho_scale=3.),
        crop=dict(use_border=False),sampler=copy.deepcopy(keys.sampler),
        render_state=copy.deepcopy(keys.render_template))


def color(keys, case="A"):
    return keys.color_batch([entry(case)],film=film(keys),renderer_semantics=sha("renderer"),
        encoder_semantics=sha("encoder"))[(case,3)]["sha256"]


class KeyTests(unittest.TestCase):
    def test_actual_projection_normalizes_only_sealed_reference_aliases_without_mutating_them(self):
        left,right=fixture(),fixture(suffix=".001",pointer="987654321")
        before=copy.deepcopy((right.bundle.manifest,right.bundle.bindings,right.bundle.frame))
        a,b=subject.CompactPacketKeys(left),subject.CompactPacketKeys(right)
        self.assertEqual(color(a),color(b))
        self.assertEqual(before,(right.bundle.manifest,right.bundle.bindings,right.bundle.frame))
        self.assertNotEqual(left.bundle.bindings["coordinates"][0]["attribute_name"],
            right.bundle.bindings["coordinates"][0]["attribute_name"])

    def test_hidden_body_material_affects_both_cases_but_unused_cosmetic_does_not(self):
        old=fixture(); a=subject.CompactPacketKeys(old)
        changed=fixture(); changed.bundle.manifest["fields"]["materials"]["body_mat"]["settings"]["roughness"]=.1
        reseal(changed); b=subject.CompactPacketKeys(changed)
        self.assertNotEqual(color(a,"A"),color(b,"A")); self.assertNotEqual(color(a,"B"),color(b,"B"))
        unused=fixture(); unused.bundle.manifest["fields"]["materials"]["unused"]["settings"]["roughness"]=.9
        reseal(unused); c=subject.CompactPacketKeys(unused)
        self.assertEqual(color(a),color(c))

    def test_one_design_invalidates_only_its_separate_batch_and_not_shadows(self):
        a=subject.CompactPacketKeys(fixture()); changed=fixture()
        changed.bundle.manifest["fields"]["materials"]["A_mat"]["settings"]["roughness"]=.7
        reseal(changed); b=subject.CompactPacketKeys(changed)
        self.assertNotEqual(color(a,"A"),color(b,"A")); self.assertEqual(color(a,"B"),color(b,"B"))
        self.assertEqual(a.shadow_key("shadow_A",3,encoder_semantics=sha("shadow")),
            b.shadow_key("shadow_A",3,encoder_semantics=sha("shadow")))

    def test_complete_active_batch_is_in_each_key(self):
        a=subject.CompactPacketKeys(fixture()); changed=fixture()
        changed.bundle.manifest["fields"]["materials"]["A_mat"]["settings"]["roughness"]=.7
        reseal(changed); b=subject.CompactPacketKeys(changed)
        def batch(k): return k.color_batch([entry("A"),entry("B",slot=1)],film=film(k),
            renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))
        self.assertNotEqual(batch(a)[("B",3)],batch(b)[("B",3)])

    def test_uv_domain_normals_image_interpretation_coordinates_light_and_policy_are_dependencies(self):
        a=subject.CompactPacketKeys(fixture())
        def uv(s):s.bundle.manifest["fields"]["objects"]["Native_body"]["mesh"]["attributes"]["UVMap"]["domain"]="POINT"
        def normals(s):s.bundle.manifest["fields"]["objects"]["Native_body"]["mesh"]["corner_normals"]["sha256"]=sha("new")
        def image(s):s.bundle.manifest["fields"]["images"]["Paint"]["colorspace"]="Non-Color"
        def coords(s):
            s.bundle.frame["coordinate_matrices"][subject.PREFIX+"111"][0][3]=.1
            s.coordinate_matrices["111"][0][3]=.1
        def light(s):s.bundle.manifest["fields"]["objects"]["light"]["energy"]=101.
        def policy(s):s.bundle.manifest["fields"]["policy"]["cycles"]["max_bounces"]=7
        for edit in (uv,normals,image,coords,light,policy):
            s=fixture(); edit(s); reseal(s)
            with self.subTest(edit=edit.__name__): self.assertNotEqual(color(a),color(subject.CompactPacketKeys(s)))

    def test_project_commit_resource_metadata_and_output_paths_do_not_invalidate_pixels(self):
        a=subject.CompactPacketKeys(fixture()); s=fixture()
        s.bundle.manifest["resources"]={"producer_peak":999,"source_ref":"b"*40}
        s.bundle.manifest["fields"]["policy"]["render"]["filepath"]="C:/newjob/frame.exr"
        s.bundle.manifest["fields"]["compositor"]["nodes"][0]["settings"]["base_path"]="C:/newjob"
        reseal(s); self.assertEqual(color(a),color(subject.CompactPacketKeys(s)))

    def test_unknown_shader_coordinate_namespace_refuses(self):
        s=fixture();s.bundle.manifest["fields"]["materials"]["A_mat"]["full_tree"]["graph"]["nodes"][1]["attribute_name"]=subject.PREFIX+"foreign"
        reseal(s)
        with self.assertRaisesRegex(ValueError,"Unknown native coordinate"):subject.CompactPacketKeys(s)

    def test_unknown_or_inconsistent_inline_image_reference_refuses(self):
        for change in (dict(pointer="foreign"),dict(packed_sha256=sha("different")),dict(unknown=True)):
            s=fixture()
            s.bundle.manifest["fields"]["materials"]["A_mat"]["full_tree"]["graph"]["nodes"][2]["image"].update(change)
            reseal(s)
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,"image"):subject.CompactPacketKeys(s)

    def test_coordinate_reference_collision_or_duplicate_root_refuses(self):
        s=fixture();attributes=s.bundle.manifest["fields"]["objects"]["Native_body"]["mesh"]["attributes"]
        attributes["coordinate:coord_0"]={"other":"distinct field"};reseal(s)
        with self.assertRaisesRegex(ValueError,"merge distinct"):subject.CompactPacketKeys(s)
        s=fixture();s.bundle.bindings["coordinates"].append(copy.deepcopy(s.bundle.bindings["coordinates"][0]));reseal(s)
        with self.assertRaisesRegex(ValueError,"Unique stable"):subject.CompactPacketKeys(s)

    def test_actual_working_thread_role_is_part_of_the_key(self):
        a=subject.CompactPacketKeys(fixture());s=fixture();s.working_threads=1
        self.assertNotEqual(color(a),color(subject.CompactPacketKeys(s)))

    def test_duplicate_native_slots_refuse(self):
        k=subject.CompactPacketKeys(fixture())
        with self.assertRaisesRegex(ValueError,"native slot"):
            k.color_batch([entry("A"),entry("B")],film=film(k),
                renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))

    def test_dynamic_actual_render_camera_lights_and_compositor_are_complete_dependencies(self):
        k=subject.CompactPacketKeys(fixture());old=color(k)
        for path,value in ((["policy","render","engine"],"OTHER"),(["camera","matrix_world",0,3],.2),
                (["lights",0,"energy"],101.),(["world","strength"],.8),
                (["compositor","nodes",0,"format","color_depth"],"16")):
            f=film(k);target=f["render_state"]
            for key in path[:-1]:target=target[key]
            target[path[-1]]=value
            candidate=k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))
            self.assertNotEqual(candidate[("A",3)]["sha256"],old)
        f=film(k);f["render_state"]["camera"].pop("data")
        with self.assertRaisesRegex(ValueError,"Complete actual"):
            k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))
        f=film(k);f["render_state"]["lights"].append(copy.deepcopy(f["render_state"]["lights"][0]))
        self.assertNotEqual(k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),
            encoder_semantics=sha("encoder"))[("A",3)]["sha256"],old)

    def test_lazy_extractor_uses_pinned_actual_receipts_without_mesh_access(self):
        s=fixture();k=subject.CompactPacketKeys(s);fields=s.bundle.manifest["fields"]
        objects=[]
        for name in ("camera","light","light2"):
            row=copy.deepcopy(fields["objects"][name])
            data=NS(name=row.pop("data"),_receipt=row.pop("data_policy"),node_tree=None)
            if row["type"]=="CAMERA":data.dof=NS(_receipt=row.pop("dof"))
            row.pop("slots")
            objects.append(NS(name=name,type=row["type"],data=data,material_slots=[],_object_receipt=row))
        camera,*lights=objects
        image=NS(name="Paint")
        world=NS(node_tree=NS(nodes=[NS(image=image)]))
        output=fields["compositor"]["nodes"][0]
        node=NS(name=output["name"],type=output["type"],_receipt=output["settings"],
            format=NS(_receipt=output["format"]),file_slots=[NS(_receipt=v) for v in output["slots"]])
        scene=NS(camera=camera,objects=objects,world=world,node_tree=NS(nodes=[node],links=[]))
        s.s=scene;s.np=object();s.cam=NS(cam=camera);s.source_lights=lights
        original,working=NS(name="Frame",matrix_world=copy.deepcopy(MATRIX)),NS(name="Frame.001",matrix_world=copy.deepcopy(MATRIX))
        s.coordinates={"111":(original,working)}
        observed=[]
        def object_state(ob,np):
            self.assertIs(np,s.np);observed.append(ob.name);return copy.deepcopy(ob._object_receipt)
        def data_state(ob,aliases):
            self.assertIs(ob,world);self.assertEqual(aliases[id(image)],"Paint")
            self.assertEqual(aliases[id(original)],"Frame");self.assertEqual(aliases[id(working)],"Frame")
            return copy.deepcopy(fields["world"])
        native=NS(pointer=lambda ob:id(ob) if ob is not None else 0,primitive=copy.deepcopy,
            _policy=lambda ob:copy.deepcopy(k.render_template["policy"]),
            _object_state=object_state,scalars=lambda ob:copy.deepcopy(ob._receipt),
            _data_state=data_state,_tree=lambda *args:self.fail("No camera/light shader tree expected"))
        before=copy.deepcopy(fields)
        with patch.object(subject,"_receipt_runtime",return_value=native):
            state=subject.actual_render_state(s)
        expected=copy.deepcopy(k.render_template)
        expected["camera"]["data"]=fields["objects"]["camera"]["data"]
        for row,name in zip(expected["lights"],("light","light2")):row["data"]=fields["objects"][name]["data"]
        self.assertEqual(state,expected);self.assertEqual(observed,["camera","light","light2"])
        f=film(k);f["render_state"]=state
        self.assertEqual(color(k),k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),
            encoder_semantics=sha("encoder"))[("A",3)]["sha256"])
        self.assertEqual(fields,before)
        clone=copy.deepcopy(lights[0]);clone.name="PooledLight";scene.objects.append(clone)
        with patch.object(subject,"_receipt_runtime",return_value=native):
            extra=subject.actual_render_state(s)
        self.assertEqual(len(extra["lights"]),3)
        f["render_state"]=extra
        self.assertNotEqual(color(k),k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),
            encoder_semantics=sha("encoder"))[("A",3)]["sha256"])
        world.node_tree.nodes[0].object=working;working.matrix_world[0][3]=.5
        with patch.object(subject,"_receipt_runtime",return_value=native):
            with self.assertRaisesRegex(ValueError,"rotated coordinate-carrier"):subject.actual_render_state(s)

    def test_actual_receipt_pins_and_callable_paths_are_qualified_without_blender(self):
        pins=subject.receipt_source_pins();self.assertEqual(set(pins),set(subject.RECEIPT_SOURCES))
        native=subject._receipt_runtime();self.assertEqual(native.__name__,"frozen_pose")
        with patch.object(native,"_policy",lambda value: {}):
            with self.assertRaisesRegex(ValueError,"callable binding changed"):subject._receipt_runtime()
        with patch.object(subject,"RECEIPT_SOURCES",dict(frozen_pose="0"*64)):
            with self.assertRaisesRegex(ValueError,"receipt source differs"):subject.receipt_source_pins()
        s=fixture();s.closed=True
        with patch.object(subject,"_receipt_runtime",side_effect=AssertionError("must stay lazy")):
            with self.assertRaisesRegex(ValueError,"Loaded owned snapshot"):subject.actual_render_state(s)

    def test_actual_maintained_raw_depth_slot_removal_has_explicit_admission(self):
        s=fixture();comp=s.bundle.manifest["fields"]["compositor"]
        comp["nodes"].append(dict(name="Fields",type="OUTPUT_FILE",settings=dict(mute=False),
            slots=[dict(path=p) for p in ("z","zaid","team","weight")],format=dict(color_mode="BW")))
        comp["links"]=[["Render Layers",p,"Fields",q] for p,q in
            (("Depth","z"),("CAT_NATIVE_Z","zaid"),("CAT_NATIVE_TEAM","team"),("CAT_NATIVE_WEIGHT","weight"))]
        reseal(s);k=subject.CompactPacketKeys(s);f=film(k);actual=f["render_state"]["compositor"]
        actual["nodes"][-1]["slots"].pop(0);actual["links"].pop(0)
        self.assertFalse(subject.complete_shape(actual,k.render_template["compositor"]))
        self.assertTrue(subject.compositor_shape(actual,k.render_template["compositor"]))
        k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))
        actual["links"][0][1]="Unqualified replacement"
        with self.assertRaisesRegex(ValueError,"Complete actual"):
            k.color_batch([entry()],film=f,renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))

    def test_unknown_schema_or_broken_seal_refuses(self):
        for edit in (lambda s:s.bundle.manifest.update(schema="unknown"),
                lambda s:s.bundle.bindings.update(sha256="a"*64)):
            s=fixture(); edit(s)
            with self.assertRaises(ValueError):subject.CompactPacketKeys(s)

    def test_no_stale_pose_matrix_or_array_reuse_and_expensive_union_is_not_per_key(self):
        s=fixture();k=subject.CompactPacketKeys(s)
        for _ in range(4):color(k)
        self.assertEqual(s.verifies,1)
        s.phase=97
        with self.assertRaisesRegex(ValueError,"unbridged pose"):color(k)
        s.phase=96;s.matrices["body"][0][3]=.1
        with self.assertRaisesRegex(ValueError,"matrices changed"):color(k)
        s.matrices["body"][0][3]=0.;s.points["body"]=NS(flags=NS(writeable=False))
        with self.assertRaisesRegex(ValueError,"numeric ownership"):color(k)

    def test_geometry_shadow_projection_and_encoder_invalidate_shadows(self):
        a=subject.CompactPacketKeys(fixture());s=fixture()
        s.bundle.frame["point_arrays"]["body"]["sha256"]=sha("changed points")
        reseal(s);b=subject.CompactPacketKeys(s)
        self.assertNotEqual(a.shadow_key("shadow_A",3,encoder_semantics=sha("shadow")),
            b.shadow_key("shadow_A",3,encoder_semantics=sha("shadow")))
        self.assertNotEqual(a.shadow_key("shadow_A",3,encoder_semantics=sha("shadow")),
            a.shadow_key("shadow_A",3,encoder_semantics=sha("other encoder")))

    def test_actual_film_facing_placement_renderer_and_encoder_change_keys(self):
        k=subject.CompactPacketKeys(fixture());old=color(k)
        for changed in (dict(renderer_semantics=sha("new renderer")),dict(encoder_semantics=sha("new encoder")),
                dict(film=dict(film(k),camera=dict(ortho_scale=4.))),dict(entries=[entry(face=2)])):
            options=dict(entries=[entry()],film=film(k),renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"));options.update(changed)
            self.assertNotEqual(next(iter(k.color_batch(**options).values()))["sha256"],old)
        bad=film(k);bad["sampler"]["samples"]=16
        with self.assertRaisesRegex(ValueError,"sampler"):k.color_batch([entry()],film=bad,
            renderer_semantics=sha("renderer"),encoder_semantics=sha("encoder"))


if __name__=="__main__":unittest.main()
