"""Actual ordinary classifier and retained observation with explicit OS doubles.

No Windows API/process/Job construction or process census occurs. The production
adapter class and legacy name-classifier function are compiled from their exact
AST entries. The actual maintained retained helper runs with controlled process
identity, membership and terminal-proof values; these are not native guarantees.
"""
import argparse
import ast
import copy
import importlib.util
from pathlib import Path
import re
import sys
from types import SimpleNamespace as NS
import unittest

PARSER=argparse.ArgumentParser()
PARSER.add_argument('--postimages',type=Path,required=True)
PARSER.add_argument('--canonical-fast',type=Path,required=True)
PARSER.add_argument('--baseline',action='store_true')
ARGS,REST=PARSER.parse_known_args()
POST=ARGS.postimages.resolve();FAST=ARGS.canonical_fast.resolve()
sys.path.insert(0,str(FAST))
from raw_float_a0_entry import observe_host_conflicts

def selected(path,name,kind):
    tree=ast.parse(path.read_bytes(),str(path));node=next(n for n in tree.body if isinstance(n,kind) and n.name==name)
    scope=dict(re=re);exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(node)],type_ignores=[])),str(path),'exec'),scope)
    return scope[name]
LEGACY=NS(conflicts=selected(FAST.parent/'cataphract-low-memory-pilot-20261029/supervise.py','conflicts',ast.FunctionDef))
CLASSIFIER=selected(POST/'ordinary_resident_owner.py','OrdinaryConflictClassifier',ast.ClassDef)

class RetainedBoundary:
    def __init__(self,owned=()):
        self.proofs=list(owned);self.job=NS(handle=99)
        self.api=NS(identity=lambda handle:next(p.identity for p in self.proofs if p.handle==handle),
            member_snapshot=lambda handle,job:dict(querySucceeded=True,inJob=True,win32Error=0))
    def held_conflict_snapshot(self):return ()
    def capture(self):return self.proofs
    def held_terminal_conflict(self,held,pid):return None

def observe(classifier,rows,owned=()):
    report={};observe_host_conflicts(NS(processes=lambda:rows),classifier,RetainedBoundary(owned),report)
    return report

class OrdinaryConflictTests(unittest.TestCase):
    def test_skyrim_exact_case_insensitive(self):
        rows=[(1,'SkyrimSE.exe'),(2,'skyrimse.EXE'),(3,'SKYRIMSE.EXE')]
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows),rows)
    def test_collector_spider_and_marvel_patterns(self):
        rows=list(enumerate(('Spider-Man.exe','SpiderMan2.exe','MarvelsSpiderMan.exe','Marvel-SpiderRemastered.exe'),1))
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows),rows)
    def test_near_misses_do_not_expand_unknown_game_scope(self):
        rows=list(enumerate(('SkyrimSELauncher.exe','SkyrimSE.exe.backup','SkyrimSE.txt','Spider.exe','SpyderMan.exe','Marvels.exe','firefox.exe'),1))
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows),[])
    def test_original_legacy_rows_and_owned_argument_preserved(self):
        rows=list(enumerate(('blender.exe','Stronghold Crusader Definitive Edition.exe','shcde-test.exe','SkyrimSE.exe'),1))
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows),rows)
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows,4),rows[:3])
        self.assertEqual(CLASSIFIER(LEGACY).conflicts(rows,1),rows[1:])
        self.assertEqual(LEGACY.conflicts(rows),rows[:3])
    def test_actual_retained_observer_refuses_foreign_known_games(self):
        for name in ('SkyrimSE.exe','Spider-Man.exe','MarvelsSpiderMan.exe'):
            with self.subTest(name=name):
                report=observe(CLASSIFIER(LEGACY),[(43,name)])
                self.assertEqual(report['refusedCount'],1);self.assertEqual(report['candidates'][0]['classification'],'outside-retained-set')
    def test_actual_retained_observer_exempts_only_exact_owned_renderer(self):
        proof=NS(handle=42,identity=dict(pid=42,creationFileTime=4200),poll=lambda:None)
        report=observe(CLASSIFIER(LEGACY),[(42,'blender.exe'),(43,'SkyrimSE.exe')],[proof])
        self.assertEqual(report['refusedCount'],1)
        self.assertTrue(report['candidates'][0]['exempted']);self.assertFalse(report['candidates'][1]['exempted'])
    def test_unknown_or_unverified_renderer_cannot_gain_exemption(self):
        report=observe(CLASSIFIER(LEGACY),[(42,'blender.exe')])
        self.assertEqual(report['refusedCount'],1)
        self.assertEqual(observe(CLASSIFIER(LEGACY),[(42,'SkyrimSELauncher.exe')]),{})

if __name__=='__main__':
    if ARGS.baseline:
        report=observe(LEGACY,[(43,'SkyrimSE.exe')])
        if report.get('refusedCount',0)==0:
            print('EXPECTED_RED runtime legacy ignores observed SkyrimSE.exe',flush=True);raise SystemExit(1)
        raise SystemExit('Baseline unexpectedly refuses SkyrimSE; refresh exact control')
    unittest.main(argv=[sys.argv[0]]+REST,verbosity=2)
