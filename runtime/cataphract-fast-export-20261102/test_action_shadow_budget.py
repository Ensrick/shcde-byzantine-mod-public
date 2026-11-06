"""Actual worker call expressions with explicit fake shadow/driver boundaries.

No actor, Python service, subprocess, native Job, DLL or GPU is started.
"""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
import action_export as subject


class WorkerShadowBudgetTests(unittest.TestCase):
    def calls(self, cooperative):
        body=next(node.body for node in ast.parse(Path(subject.__file__).read_bytes()).body
                  if isinstance(node,ast.FunctionDef) and node.name=='main')
        nodes=[node for node in body if isinstance(node,ast.Assign) and
               any(isinstance(target,ast.Name) and target.id in
                   ('shadow_options','runtime_proof','driver') for target in node.targets)]
        calls=[]
        class Client:
            def __new__(cls,*args,**kwargs):
                calls.append(('client',args,kwargs));return NS()
            @staticmethod
            def preflight_runtime(*args,**kwargs):
                calls.append(('preflight',args,kwargs));return NS()
        def exporter(*args,**kwargs):
            kwargs['shadow_factory']();return NS()
        args=NS(cooperative_memory=cooperative,python=Path('python'),dll=Path('shadow_batch.dll'),
            build_manifest=Path('BUILD.json'),start_token=Path('owned/START'),out=Path('owned/attempt'),
            action='lance_walk',bank=Path('owned/bank'),resident_phase_commits=False)
        namespace=dict(args=args,Path=Path,ADAPTIVE_JOB_BYTES=subject.ADAPTIVE_JOB_BYTES,
            ShadowClient=Client,ActionExporter=exporter,catalog={},recipe={},provenance={},
            inventory_cases=lambda:(),shadows=(),Capture=object,original=NS(Writer=object),
            PhaseExporter=object,verify=lambda stage:None,pressure_gate=None,metadata_finish=None,options={})
        exec(compile(ast.Module(body=nodes,type_ignores=[]),subject.__file__,'exec'),namespace)
        return calls,args

    def test_cooperative_budget_reaches_preflight_and_actual_shadow_factory(self):
        calls,args=self.calls(True)
        self.assertEqual([row[0]for row in calls],['preflight','client'])
        self.assertEqual([row[2]for row in calls],[{'max_job_bytes':6*2**30}]*2)
        self.assertEqual(calls[0][1],(args.python,args.dll,args.build_manifest,Path('owned/shadow_preflight')))
        self.assertEqual(calls[1][1],(args.python,args.dll,args.build_manifest,args.out/'shadow'))

    def test_noncooperative_calls_retain_empty_options_and_legacy_defaults(self):
        calls,_=self.calls(False)
        self.assertEqual([row[0]for row in calls],['preflight','client'])
        self.assertEqual([row[2]for row in calls],[{},{}])


if __name__=='__main__':unittest.main()
