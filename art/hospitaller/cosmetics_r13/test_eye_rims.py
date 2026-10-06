"""Closed-loop detection must reject incomplete or ambiguous eye openings."""
import ast
from pathlib import Path
from types import SimpleNamespace as S
import unittest

tree = ast.parse(Path(__file__).with_name('build.py').read_text())
function = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == 'eye_edges')
namespace = {}
exec(compile(ast.Module(body=[function],type_ignores=[]),'eye_edges','exec'),namespace)
eye_edges = namespace['eye_edges']


def fixture():
    points = [(.05,.02),(.13,.025),(.20,.03),(.26,.04),
              (.26,.085),(.20,.075),(.13,.065),(.05,.06)]
    vertices = [S(co=S(x=side*x,y=-.25,z=z)) for side in (1,-1) for x,z in points]
    edges = [(i+offset,(i+1)%8+offset) for offset in (0,8) for i in range(8)]
    # Back-wall candidates branch, unlike the two true closed rim loops.
    vertices.extend(S(co=S(x=.10+i*.02,y=-.20,z=.03)) for i in range(4))
    edges.extend([(16,17),(17,18),(18,16),(18,19)])
    polygons = [S(edge_keys=[edge],normal=S(y=-.5,z=0)) for edge in edges]
    return S(vertices=vertices,polygons=polygons)


class EyeRimTests(unittest.TestCase):
    def test_two_actual_rims_ignore_branched_inset_walls(self):
        edges = eye_edges(fixture())
        self.assertEqual(len(edges),16)
        self.assertTrue(all(max(edge)<16 for edge in edges))

    def test_missing_rim_edge_stops_build(self):
        mesh = fixture()
        mesh.polygons.pop(0)
        with self.assertRaises(AssertionError):
            eye_edges(mesh)

    def test_closed_extra_opening_stops_build(self):
        mesh = fixture()
        mesh.polygons.append(S(edge_keys=[(16,19)],normal=S(y=-.5,z=0)))
        # Remove its diagonal, leaving a third closed loop.
        mesh.polygons = [p for p in mesh.polygons if p.edge_keys != [(18,16)]]
        with self.assertRaises(AssertionError):
            eye_edges(mesh)


if __name__ == '__main__':
    unittest.main()
