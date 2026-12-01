"""Focused source-executing ordinary-owner regression checks, with OS doubles.

Constructor and START-order checks compile selected unmodified production AST
entries. Scope validation, telemetry, process/Job operations and lease callbacks
are explicit boundaries. This cannot prove native Job membership, GPU behavior,
complete source closure or renderer quality. Run only under the CPU owner.
"""
import argparse
import ast
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import uuid

PARSER = argparse.ArgumentParser()
PARSER.add_argument('--postimages', required=True, type=Path)
PARSER.add_argument('--canonical-fast', required=True, type=Path)
ARGS, REST = PARSER.parse_known_args()
FAST = ARGS.canonical_fast.resolve()
POST = ARGS.postimages.resolve()
sys.path.insert(0,str(FAST))
# Explicitly load the new pure dependency without changing canonical module
# imports: the real Supervisor's relative-identity assertions remain intact.
_profile_spec=importlib.util.spec_from_file_location('ordinary_profiles',ARGS.postimages.resolve()/'ordinary_profiles.py')
_profile_module=importlib.util.module_from_spec(_profile_spec);sys.modules[_profile_spec.name]=_profile_module
_profile_spec.loader.exec_module(_profile_module)
GIB = 2**30


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


LEASE = load('ordinary_resident_lease', POST/'ordinary_resident_lease.py')
from raw_float_owner_lease import RawGuardianLease


def function(path, name, owner=None):
    tree = ast.parse(path.read_bytes(), str(path))
    body = tree.body
    if owner:
        body = next(n for n in body if isinstance(n, ast.ClassDef) and n.name == owner).body
    return copy.deepcopy(next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == name))


def execute(nodes, scope, filename):
    code = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    exec(compile(code, str(filename), 'exec'), scope)
    return scope


def constructor(path, root, force_raw=False):
    init = function(path, '__init__', 'PilotSupervisor')
    # Envelope and source closure are separate validation boundaries here. The
    # real constructor still owns type checks, selection and binding order.
    validate = ast.parse('''def validate_work_envelope(self):
    self.validation_calls = getattr(self, 'validation_calls', 0) + 1
    if FORCE_RAW or self.raw_guardian is not None:
        self._raw_initial_request = (4*GIB, 6*GIB)
''').body[0]
    cls = ast.ClassDef(name='PilotSupervisor', bases=[], keywords=[], body=[init, validate], decorator_list=[])
    scope = dict(__file__=str(path), Path=Path, math=math, uuid=uuid, threading=threading,
        subprocess=subprocess, time=time, GIB=GIB, FORCE_RAW=force_raw,
        HERE=root/'fast', ROOT=root, WORK=root/'work', CappedJob=object,
        source_pin=lambda p: dict(path=str(p)),
        resource_safety=NS(require_released_hold=lambda *a: {}, DesktopReservePolicy=lambda: object()))
    return execute([cls], scope, path)['PilotSupervisor']


def parent_flags(path, pilot):
    body = function(path, 'run_pilot', 'PilotSupervisor')
    all_nodes = list(ast.walk(body))
    flags = next(n for n in all_nodes if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'flags' for t in n.targets))
    parent = next(n for n in all_nodes if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'parent_job' for t in n.targets))
    selection = next(n for n in all_nodes if isinstance(n, ast.If)
        and isinstance(n.test, ast.Subscript) and isinstance(n.test.value, ast.Name)
        and n.test.value.id == 'parent_job')
    return execute([flags, parent, selection], dict(self=pilot, subprocess=subprocess), path)['flags']


def start_slice(path, pilot, child, job, events):
    method = function(path, 'run_pilot', 'PilotSupervisor')
    # Select the production contiguous assignment-through-START region. Exact
    # entrypoint AST is necessary to prevent a copied test implementation from
    # validating itself; this is not a naming/layout requirement for the API.
    main = next(n for n in method.body if isinstance(n, ast.Try))
    start = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
        and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
        and isinstance(n.value.func.value, ast.Name) and n.value.func.value.id == 'job'
        and n.value.func.attr == 'assign')
    end = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
        and isinstance(n.value, ast.Call) and any(k.arg == 'startedTokenIssued' for k in n.value.keywords))
    block = ast.parse('def selected():\n    pass\n').body[0]
    block.body = main.body[start:end+1] + [ast.Return(value=ast.Name(id='record', ctx=ast.Load()))]

    class Watchdog:
        def __init__(self, *args, **kwargs): pass
        def start(self): events.append('watchdog')
        def heartbeat(self): return None

    scope = dict(self=pilot, child=child, job=job, record={}, cancellation=object(),
        token=pilot.run/'START', AFFINITY=0x5000, time=time, datetime=datetime,
        timezone=timezone, os=os, json=json, hashlib=hashlib,
        resource_safety=NS(ProgressWatchdog=Watchdog))
    return execute([block], scope, path)['selected']()


class OrdinarySupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='ordinary-source-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root/'fast').mkdir(); (self.root/'work').mkdir()
        self.worker = self.root/'fast/worker.py'; self.worker.write_text('# fixture\n')
        self.old = FAST/'supervise.py'; self.new = POST/'supervise.py'

    def test_default_constructor_preserves_caps_and_selection(self):
        for path in (self.old, self.new):
            with self.subTest(path=path):
                p = constructor(path, self.root)(self.root/'work/run', self.worker)
                self.assertEqual((p.budget, p.timeout, p.blender_threads), (6*GIB, 600, 2))
                self.assertFalse(p.adaptive_memory)
                self.assertFalse(p.physical_prestart_credit)
                self.assertIsNone(p.raw_guardian)
                self.assertEqual(p.validation_calls, 1)

    def test_exact_raw_constructor_still_binds_without_ordinary_lease(self):
        raw = object.__new__(RawGuardianLease)
        for path in (self.old, self.new):
            with self.subTest(path=path), patch.object(RawGuardianLease, 'bind_pilot') as bind:
                p = constructor(path, self.root)(self.root/'work/run', self.worker, raw_guardian=raw)
                bind.assert_called_once_with(p)
                self.assertEqual(p._raw_initial_request, (4*GIB, 6*GIB))

    def test_missing_raw_lease_still_refuses(self):
        for path in (self.old, self.new):
            with self.subTest(path=path), self.assertRaises(ValueError):
                constructor(path, self.root, True)(self.root/'work/run', self.worker)

    def test_exact_ordinary_constructor_binds_and_rejects_other_roles(self):
        cls = constructor(self.new, self.root)
        lease = object.__new__(LEASE.OrdinaryResidentLease)
        with patch.object(LEASE.OrdinaryResidentLease, 'bind_pilot') as bind:
            p = cls(self.root/'work/run', self.worker, ordinary_guardian=lease)
            bind.assert_called_once_with(p)
        for ordinary, extra in ((NS(), {}), (lease, dict(raw_guardian=object.__new__(RawGuardianLease))),
                                (lease, dict(raw_a0_authority=NS()))):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                cls(self.root/'work/run', self.worker, ordinary_guardian=ordinary, **extra)

    def test_ordinary_parent_requires_retained_job_without_breakaway(self):
        p = NS(raw_guardian=None, ordinary_guardian=NS(permit_nested_parent=lambda: True),
            probe=NS(startup={'currentJob':dict(inAnyJob=True, memoryLimitsKnown=True, limitFlags=0x2330)}))
        self.assertFalse(parent_flags(self.new, p) & subprocess.CREATE_BREAKAWAY_FROM_JOB)
        p.probe.startup['currentJob']['inAnyJob'] = False
        with self.assertRaises(RuntimeError): parent_flags(self.new, p)
        p.probe.startup['currentJob']['inAnyJob'] = True
        p.ordinary_guardian.permit_nested_parent = lambda: False
        with self.assertRaises(RuntimeError): parent_flags(self.new, p)

    def test_default_and_raw_parent_selection_preserved(self):
        for path in (self.old, self.new):
            p = NS(raw_guardian=NS(permit_nested_parent=lambda: True), ordinary_guardian=None,
                probe=NS(startup={'currentJob':dict(inAnyJob=True, memoryLimitsKnown=True, limitFlags=0x800)}))
            self.assertFalse(parent_flags(path, p) & subprocess.CREATE_BREAKAWAY_FROM_JOB)
            p.raw_guardian = None
            self.assertTrue(parent_flags(path, p) & subprocess.CREATE_BREAKAWAY_FROM_JOB)
            p.probe.startup['currentJob']['limitFlags'] = 0
            with self.assertRaises(RuntimeError): parent_flags(path, p)

    def prestart(self, failure=None):
        events = []; run = self.root/('start-'+str(failure)); run.mkdir()
        def callback(name):
            def call(*args):
                self.assertFalse((run/'START').exists())
                events.append(name)
                if failure == name: raise RuntimeError('controlled '+name+' refusal')
            return call
        p = NS(run=run, raw_guardian=None, raw_a0_authority=None,
            ordinary_guardian=NS(before_start=callback('parent-admission'),
                                 completed_prestart_validation=callback('completed-validation'),
                                 authorize_start=callback('final-start-admission')),
            windows=NS(k=NS(SetProcessAffinityMask=lambda *a: events.append('affinity') or True)),
            _start_gpu_scheduling=lambda *a: None,
            prestart_admission=lambda *a:dict(hostSample={}, physicalCreditBytes=0),
            reason=lambda *a, **k:None, bank_capability=None, adaptive_memory=True,
            probe=NS(snapshot=lambda:{}), deadline=300, clock=lambda:0,
            budget=6*GIB, blender_threads=2, worker_runtime='blender',
            _adaptive_session='a'*32, _adaptive_started=False)
        child = NS(pid=1234, _handle=5678)
        job = NS(assign=lambda c:events.append('assign'), usage=lambda:dict(limitBytes=6*GIB))
        return lambda:start_slice(self.new,p,child,job,events), events, run, p

    def test_parent_admission_and_validation_precede_actual_start_token(self):
        invoke, events, run, pilot = self.prestart()
        result = invoke()
        self.assertEqual(events, ['assign','watchdog','affinity','parent-admission','completed-validation','final-start-admission'])
        self.assertTrue(result['startedTokenIssued'])
        self.assertTrue(pilot._adaptive_started)
        self.assertEqual(json.loads((run/'START').read_text())['affinity'], 0x5000)

    def test_parent_or_validation_refusal_prevents_start(self):
        for failure in ('parent-admission','completed-validation','final-start-admission'):
            invoke, events, run, pilot = self.prestart(failure)
            with self.subTest(failure=failure), self.assertRaises(RuntimeError): invoke()
            self.assertFalse((run/'START').exists()); self.assertFalse((run/'START.pending').exists())
            self.assertFalse(pilot._adaptive_started)

    def test_actual_inner_outer_job_shapes_and_breakaway_refuse(self):
        inner = dict(limitBytes=6*GIB,flags=0x2230,affinity=0x5000,priorityClass=0x4000)
        outer = dict(capBytes=15*GIB//2,processCapBytes=6*GIB,flags=0x2330,affinity=0x5000,priority=0x4000)
        LEASE.inner_limits(inner); LEASE.outer_limits(outer)
        for fn, row, changes in ((LEASE.inner_limits,inner,dict(flags=0x2a30)),
                (LEASE.inner_limits,inner,dict(affinity=3)), (LEASE.inner_limits,inner,dict(priorityClass=0x20)),
                (LEASE.outer_limits,outer,dict(flags=0x2b30)), (LEASE.outer_limits,outer,dict(capBytes=8*GIB)),
                (LEASE.outer_limits,outer,dict(affinity=3)), (LEASE.inner_limits,outer,{}),
                (LEASE.outer_limits,inner,{})):
            with self.subTest(changes=changes), self.assertRaises(RuntimeError): fn(dict(row,**changes))

    def test_no_conflicts_is_accepted_and_reported_refusals_reject(self):
        # Locate the unique actual conflict call after equivalent arm extraction.
        tree=ast.parse((POST/'ordinary_resident_owner.py').read_bytes())
        loops=[n for n in ast.walk(tree) if isinstance(n,ast.While)
               and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='observe_host_conflicts' for x in ast.walk(n))]
        self.assertEqual(len(loops),1);loop=loops[0]
        call_index = next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Expr)
            and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name)
            and n.value.func.id == 'observe_host_conflicts')
        nodes = loop.body[call_index-1:call_index+2]
        # Shared conflict helper deliberately returns without updating observation
        # on an empty OS candidate set. This boundary reproduces that real route.
        def need(ok, why):
            if not ok: raise RuntimeError(why)
        for refused in (None,0,1):
            def observe(*args):
                if refused is not None: args[-1].update(refusedCount=refused)
            scope = dict(observe_host_conflicts=observe, windows=object(), members=object(),
                         supervise=NS(legacy=object()), classifier=object(), need=need)
            if refused == 1:
                with self.assertRaises(RuntimeError): execute(nodes,scope,POST/'ordinary_resident_owner.py')
            else: execute(nodes,scope,POST/'ordinary_resident_owner.py')


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0],*REST], verbosity=2)
