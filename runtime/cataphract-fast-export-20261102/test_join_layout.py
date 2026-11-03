"""Pure numeric contract tests; not a native Blender join qualification."""
import copy
import unittest
from unittest.mock import patch

import numpy as np

from join_layout import compile_layout, exact_topology, identity_layout, matches_topology, MAX_BYTES


def topology(name, ordinal, count, edges, vertices, loop_edges, starts, sizes, dtype=np.int32):
    return dict(name=name, ordinal=ordinal, vertex_count=count,
        edge_vertices=np.asarray(edges,dtype=dtype).reshape(-1,2),
        loop_vertices=np.asarray(vertices,dtype=dtype), loop_edges=np.asarray(loop_edges,dtype=dtype),
        face_starts=np.asarray(starts,dtype=dtype), face_counts=np.asarray(sizes,dtype=dtype))


def fixture():
    quad=topology("quad",3,4,[[0,1],[1,2],[2,3],[3,0]],[0,1,2,3],[0,1,2,3],[0],[4])
    tri=topology("triangle",8,3,[[0,1],[1,2],[2,0]],[0,1,2],[0,1,2],[0],[3],np.int64)
    joined=topology("joined",0,7,[[6,2],[5,0],[4,1],[0,3],[2,4],[3,5],[1,6]],
        [5,0,3,6,2,4,1],[1,3,5,0,4,2,6],[0,3],[3,4])
    return [quad,tri],joined,np.array([8,3],np.int32),np.array([1,2,0,2,3,0,1],np.int64)


def compiled(parts=None):
    members,joined,faces,loops=parts or fixture()
    return compile_layout(members,joined,face_source=faces,corner_source_loop=loops)


class Tests(unittest.TestCase):
    def test_warm_topology_match_hashes_cold_validated_bytes_without_rechecking_faces(self):
        member=fixture()[0][0];key=exact_topology(member);compiled_key=compiled().source_topology_keys[3]
        with patch("join_layout._check",side_effect=AssertionError("Cold connectivity must not repeat")):
            self.assertTrue(matches_topology(member,key))
            self.assertTrue(matches_topology(member,compiled_key))

    def test_warm_topology_match_rejects_any_changed_edge_loop_winding_dtype_or_count(self):
        original=fixture()[0][0];key=exact_topology(original)
        for change in ("edge","loop","winding","dtype","count"):
            member=copy.deepcopy(original)
            if change=="edge":member["edge_vertices"][0]=[1,0]
            elif change=="loop":member["loop_edges"][0]=1
            elif change=="winding":member["loop_vertices"][:]=member["loop_vertices"][::-1]
            elif change=="dtype":member["loop_edges"]=member["loop_edges"].astype(np.int64)
            else:member["vertex_count"]+=1
            with self.subTest(change=change):self.assertFalse(matches_topology(member,key))

    def test_warm_topology_match_refuses_malformed_types_key_or_budget(self):
        member=fixture()[0][0];key=exact_topology(member)
        for bad in (None,"x"*64,key.upper(),"0"*63):
            with self.assertRaises(ValueError):matches_topology(member,bad)
        member["loop_edges"]=member["loop_edges"].astype(float)
        with self.assertRaises(ValueError):matches_topology(member,key)
        with self.assertRaises(ValueError):matches_topology(fixture()[0][0],key,maximum_bytes=1)

    def test_native_reorder_and_cyclic_rotation_compile_all_four_domains(self):
        layout=compiled()
        expected={
            "POINT":[[8,2],[3,1],[3,3],[8,0],[3,0],[8,1],[3,2]],
            "EDGE":[[3,2],[8,1],[3,0],[8,2],[3,3],[8,0],[3,1]],
            "FACE":[[8,0],[3,0]],
            "CORNER":[[8,1],[8,2],[8,0],[3,2],[3,3],[3,0],[3,1]]}
        for domain,values in expected.items(): np.testing.assert_array_equal(layout.maps[domain],values)
        self.assertEqual(layout.source_names,{3:"quad",8:"triangle"})
        self.assertEqual(layout.allocated_bytes,23*8)
        self.assertLessEqual(layout.peak_array_bytes,layout.maximum_bytes)

    def test_gather_point_normals_corner_uv_face_material_and_edge_flags(self):
        layout=compiled()
        for domain,shape,dtype in [("POINT",(3,),np.float32),("CORNER",(2,),np.float64),
                ("FACE",(),np.int32),("EDGE",(),np.bool_)]:
            values={ordinal:np.arange(counts[domain]*int(np.prod(shape) if shape else 1),dtype=np.int64)
                .reshape((counts[domain],*shape)).astype(dtype) for ordinal,counts in layout.source_counts.items()}
            result=layout.gather(domain,values)
            self.assertEqual(result.dtype,np.dtype(dtype))
            self.assertEqual(result.shape,(len(layout.maps[domain]),*shape))
            for row,(ordinal,index) in zip(result,layout.maps[domain]):
                self.assertEqual(np.asarray(row).tobytes(),np.asarray(values[int(ordinal)][int(index)]).tobytes())

    def test_gather_preserves_nan_signed_zero_structured_padding_and_endianness(self):
        layout=compiled()
        for dtype in [np.dtype(">f4"),np.dtype({"names":["value"],"formats":["u1"],"offsets":[1],"itemsize":5})]:
            fields={}
            for ordinal,counts in layout.source_counts.items():
                raw=np.arange(counts["POINT"]*dtype.itemsize,dtype=np.uint8)
                if dtype.kind=="f": raw[:]=np.resize(np.array([0x80,0,0,0,0x7f,0xc1,0x23,0x45],np.uint8),len(raw))
                fields[ordinal]=raw.view(dtype)
            output=layout.gather("POINT",fields)
            for dest,(ordinal,index) in enumerate(layout.maps["POINT"]):
                a=output.view(np.uint8).reshape(-1,dtype.itemsize)[dest]
                b=fields[int(ordinal)].view(np.uint8).reshape(-1,dtype.itemsize)[int(index)]
                self.assertEqual(a.tobytes(),b.tobytes())

    def test_maps_and_receipts_are_immutable_and_detached_from_inputs(self):
        parts=fixture();layout=compiled(parts);key=layout.source_topology_keys[3]
        with self.assertRaises(ValueError):layout.maps["POINT"].setflags(write=True)
        with self.assertRaises(TypeError):layout.maps["POINT"]=None
        with self.assertRaises(TypeError):layout.source_counts[3]["POINT"]=99
        parts[0][0]["loop_vertices"][0]=3
        self.assertEqual(layout.source_topology_keys[3],key)
        np.testing.assert_array_equal(layout.maps["POINT"][0],[8,2])

    def test_shared_vertices_and_edges_have_one_exact_mapping(self):
        member=topology("shared",4,4,[[0,1],[1,2],[2,0],[2,3],[3,0]],
            [0,1,2,0,2,3],[0,1,2,2,3,4],[0,3],[3,3])
        layout=compile_layout([member],copy.deepcopy(member),face_source=np.array([4,4],np.int32),
            corner_source_loop=np.arange(6,dtype=np.int32))
        np.testing.assert_array_equal(layout.maps["POINT"][:,1],np.arange(4))
        np.testing.assert_array_equal(layout.maps["EDGE"][:,1],np.arange(5))
        bad=np.array([0,1,2,0,1,2],np.int32)
        with self.assertRaisesRegex(ValueError,"Conflicting joined POINT"):
            compile_layout([member],copy.deepcopy(member),face_source=np.array([4,4],np.int32),corner_source_loop=bad)

    def test_conflicting_edge_mapping_rejected_even_when_vertices_agree(self):
        member=topology("parallel",5,3,[[0,1],[1,2],[2,0],[0,1]],
            [0,1,2]*3,[0,1,2,3,1,2,3,1,2],[0,3,6],[3,3,3])
        joined=copy.deepcopy(member);joined["loop_edges"][3]=0
        with self.assertRaisesRegex(ValueError,"Conflicting joined EDGE"):
            compile_layout([member],joined,face_source=np.array([5]*3,np.int32),corner_source_loop=np.arange(9,dtype=np.int32))

    def test_unknown_negative_and_out_of_range_tags_refuse(self):
        for change in ["ordinal","negative","range"]:
            members,joined,faces,loops=fixture()
            if change=="ordinal":faces[0]=999
            elif change=="negative":loops[0]=-1
            else:loops[0]=3
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,"ordinal|outside"):
                compile_layout(members,joined,face_source=faces,corner_source_loop=loops)

    def test_reversed_winding_and_wrong_face_source_refuse(self):
        members,joined,faces,loops=fixture();loops[:3]=[1,0,2]
        with self.assertRaisesRegex(ValueError,"order/orientation"):
            compile_layout(members,joined,face_source=faces,corner_source_loop=loops)
        members,joined,faces,loops=fixture();faces[:]=3
        with self.assertRaisesRegex(ValueError,"order/orientation"):
            compile_layout(members,joined,face_source=faces,corner_source_loop=loops)

    def test_bad_topology_lengths_indices_degenerate_and_missing_coverage_refuse(self):
        for change in ["index","edge","repeated","gap","count","unused"]:
            members,joined,faces,loops=fixture()
            if change=="index":joined["loop_vertices"][0]=-1
            elif change=="edge":joined["loop_edges"][0]=0
            elif change=="repeated":joined["loop_vertices"][1]=joined["loop_vertices"][0]
            elif change=="gap":joined["face_starts"][1]=4
            elif change=="count":joined["face_counts"][0]=2
            else:members[0]["vertex_count"]+=1;joined["vertex_count"]+=1
            with self.subTest(change=change),self.assertRaises(ValueError):
                compile_layout(members,joined,face_source=faces,corner_source_loop=loops)

    def test_identity_preserves_unused_wire_and_empty_complete_geometry(self):
        member=topology("wire",2,5,[[0,1]],[],[],[],[])
        layout=identity_layout(member)
        np.testing.assert_array_equal(layout.maps["POINT"][:,1],np.arange(5))
        self.assertEqual(layout.maps["EDGE"].tolist(),[[2,0]])
        self.assertEqual(layout.gather("FACE",{2:np.empty(0,np.int16)}).shape,(0,))
        empty=topology("empty",0,0,[],[],[],[],[])
        self.assertEqual(identity_layout(empty).allocated_bytes,0)
        self.assertEqual(exact_topology(empty),identity_layout(empty).joined_topology_key)

    def test_schema_type_duplicate_sources_and_budget_refusals(self):
        for mutate in ["float","list","duplicate","shape","budget"]:
            members,joined,faces,loops=fixture();kwargs={}
            if mutate=="float":members[0]["loop_edges"]=members[0]["loop_edges"].astype(float)
            elif mutate=="list":members[0]["loop_edges"]=members[0]["loop_edges"].tolist()
            elif mutate=="duplicate":members[1]["ordinal"]=3
            elif mutate=="shape":joined["edge_vertices"]=joined["edge_vertices"].ravel()
            else:kwargs["maximum_bytes"]=1
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                compile_layout(members,joined,face_source=faces,corner_source_loop=loops,**kwargs)
        with self.assertRaises(ValueError):identity_layout(fixture()[0][0],maximum_bytes=MAX_BYTES+1)

    def test_gather_refuses_missing_sources_shape_dtype_object_strides_and_budget(self):
        layout=compiled();valid={o:np.zeros((c["POINT"],2),np.float32) for o,c in layout.source_counts.items()}
        cases=[{3:valid[3]},dict(valid),dict(valid),dict(valid),dict(valid)]
        cases[1][8]=np.zeros((3,3),np.float32);cases[2][8]=np.zeros((3,2),np.float64)
        cases[3][8]=np.zeros((3,2),object);cases[4][8]=np.zeros((3,4),np.float32)[:,::2]
        for case in cases:
            with self.assertRaises(ValueError):layout.gather("POINT",case)
        members,joined,faces,loops=fixture()
        small=compile_layout(members,joined,face_source=faces,corner_source_loop=loops,maximum_bytes=2048)
        with self.assertRaisesRegex(ValueError,"budget"):
            small.gather("POINT",{o:np.zeros((c["POINT"],1024),np.uint8) for o,c in small.source_counts.items()})


if __name__=="__main__":unittest.main()
