"""Actual constructor expressions, with explicit fake RNA/manager boundaries."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent


class Tests(unittest.TestCase):
    def actual_call(self,name):
        tree=ast.parse((HERE/name).read_bytes())
        call=next(n for n in ast.walk(tree)if isinstance(n,ast.Call)
                  and isinstance(n.func,ast.Name)and n.func.id=='ImageResidency')
        calls=[]
        def manager(*args,**kwargs):calls.append((args,kwargs));return 'owned-manager'
        identity=lambda:('owned-main',())
        bpy=NS(data=NS(images='images',materials='materials'),context=NS(scene='scene'))
        cap=NS(images=NS(keys='dimensions'))
        result=eval(compile(ast.Expression(call),str(HERE/name),'eval'),
                    dict(ImageResidency=manager,bpy=bpy,cap=cap,identity=identity))
        self.assertEqual(result,'owned-manager')
        args,kwargs=calls[0]
        self.assertEqual([value()for value in args],['images','dimensions','scene'])
        self.assertIs(kwargs['main_identity'],identity)
        self.assertEqual(kwargs['materials_getter'](),'materials')
        self.assertEqual(kwargs['max_trees'],4096)

    def test_worker_metadata_images_uses_explicit_complete_actor_census(self):
        self.actual_call('action_export.py')

    def test_action_readback_uses_same_explicit_census_and_original_getters(self):
        self.actual_call('action_export_readback.py')


if __name__=='__main__':unittest.main()
