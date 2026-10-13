"""Read-only exact corpus arithmetic; no preflight/copy/worker/decoder."""
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import importlib.util
import json
import math
from pathlib import Path
import corpus_native_guard as g
import transaction as t


def main(args):
    root, out = map(t.canonical_absolute, (args.work_root, args.out))
    if out.exists(): raise RuntimeError('Fresh arithmetic output required')
    out.mkdir(parents=True)
    source = Path(args.producer_source); planner_path = Path(args.planner_source)
    census_path, mapping_path = map(Path, (args.cohorts, args.mapping))
    records_path = root / 'baseline/art-inventory.json'
    paths = [Path(__file__), Path(g.__file__), Path(t.__file__), source, planner_path, census_path, mapping_path, records_path]
    with t.codec_immutable_closure():
        pins = {str(p): g.stamp(p) for p in paths}
        census, mapping, records = (t.codec_read(p) for p in (census_path, mapping_path, records_path))
        assert t.sha(census_path) == 'a8cbef79a3a35e31fe31d5375b01fd2bd81b5f385dd44dac032fad005a726581'
        assert t.sha(mapping_path) == 'e9482581562ffcdba6cdcec94621ea5df86809f99f272f52a96a920d5246d9f0'
        spec = importlib.util.spec_from_file_location('exact_frozen_metadata_planner', planner_path)
        planner = importlib.util.module_from_spec(spec); spec.loader.exec_module(planner)
        plan = planner.build_plan(census, mapping, [{'mode': mode, 'rotation': rotation, 'indexSelector': selector}
            for mode, rotation, selector in ((4, 0, 0), (4, 0, 1), (5, 0, 0))],
            {'cohorts': t.sha(census_path), 'mapping': t.sha(mapping_path)})
        assert plan['counts'] == {'mapped_paths': 983, 'source_sha_groups': 817, 'failed_source_jobs': 338, 'affected_alias_paths': 407}
        class MetadataEvidence:
            generic = {'sources': {'corpus_repair.py': 'planner'}}
            def read(self, role): return {'artInventory': records, 'cohorts': census}[role]
            def named(self, role): assert role == 'planner'; return planner_path
            def original(self, relative, fingerprint):
                path = t.secure(root / 'baseline/art', relative)
                t.codec_stamp(path, fingerprint, records[relative]['bytes']); return path
        recipe = {'maximumBlocksPerStage': 65536, 'diskPolicy': {'temporaryBytes': 128 * 1024 ** 2, 'cacheMaximumBytes': 65536}}
        bounds, jobs = g.resource_phase_bounds(MetadataEvidence(), recipe, mapping)
        assert list(jobs.values()) == plan['jobs'] or sorted(jobs.values(), key=lambda r: (r['role'] == 'mask', r['source_sha256'])) == plan['jobs']
        tree = ast.parse(source.read_bytes())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'resource_phase_bounds')
        namespace = {'math': math, 'Path': Path, 'json': json, 'EVENT_ALLOWANCE': 8 * 1024 ** 2,
            'FRAME_ROW_MAXIMUM_BYTES': 16384, 'require': g.require}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), namespace)
        final_visits = sum(max(0, len((root / 'baseline/art' / p).read_text(encoding='utf-8-sig').splitlines()) - 1)
            for p in records if p.endswith('/frames.tsv'))
        standing = sum(alias['context']['frameContext']['rowCount'] for job in plan['jobs'] for alias in job['aliases']
            if alias['context']['frameContext']['kind'] == 'standing')
        state = {'recipe': recipe, 'mapping': mapping, 'records': records, 'baseline': root / 'baseline/art', 'final_frame_visits': final_visits + standing}
        for key, expected in bounds.items():
            phase, job, stage = key
            actual = namespace['resource_phase_bounds'](phase, state, jobs[job] if job else None, stage)
            assert actual == expected, key
        assert pins == {name: g.stamp(Path(name)) for name in pins}
        closure = {name: {'sha256': row[0], 'bytes': row[1][0]} for name, row in t._codec_closure.files.items()}
    t.write(out / 'receipt.json', {'schema': 'troop_dds_resource_exact_corpus_arithmetic_controls/1', 'passed': True,
        'exactJobsAndAliases': plan['counts'], 'phaseComparisons': len(bounds), 'atlasFrameVisits': final_visits,
        'standingFrameVisits': standing, 'sourceInputsBeforeAfterStable': True,
        'sourceInputs': pins, 'completeReadLockedInputCount': len(closure),
        'actualProducerFunctionCompared': 'captured exact AST resource_phase_bounds',
        'actualPreflightOrCopyOrWorkerOrDecoderExecuted': False, 'fullCorpusApproved': False})
    print(json.dumps({'passed': True, 'phaseComparisons': len(bounds), 'atlas': final_visits, 'standing': standing, 'sha256': t.sha(out / 'receipt.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('work-root', 'out', 'producer-source', 'planner-source', 'cohorts', 'mapping'): parser.add_argument('--' + name, required=True)
    main(parser.parse_args())
