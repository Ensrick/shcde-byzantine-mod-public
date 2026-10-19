"""Publish a source-build static ABI control from unchanged closed JSON records.
Metadata only: no DLL reads, target invocation, process launch or assembly load.
The final consumer revalidates the raw report/execution against its current stack.
"""
import argparse
import pathlib
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import transaction as t


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True)
    parser.add_argument('--input', required=True)
    parser.add_argument('--input-sha256', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    root = t.canonical_absolute(args.root)
    source = t.canonical_absolute(args.input)
    output = t.canonical_absolute(args.out)
    if output.exists() or not output.parent.is_dir():
        raise RuntimeError('Exclusive output in an existing owned directory required')
    data = t.source_build_pinned_json(source, args.input_sha256)
    required = {'schema', 'sourceRecipe', 'rawReport', 'execution', 'providers',
                'stack', 'installationStackBaseline', 'sourceBindings'}
    candidate = type(data) is dict and data.get('schema') == 'troop_dds_source_abi_adapter_inputs/2'
    if candidate:
        required |= {'originalArtBaseline', 'candidateStackContext'}
    if (type(data) is not dict or set(data) != required
            or data['schema'] != ('troop_dds_source_abi_adapter_inputs/2' if candidate
                                  else 'troop_dds_source_abi_adapter_inputs/1')):
        raise RuntimeError('Explicit actual ABI adapter inputs required')
    recipe = t.source_build_document(root, data['sourceRecipe'])
    report = t.source_build_document(root, data['rawReport'])
    execution = t.source_build_document(root, data['execution'])
    selected = None
    if candidate:
        _, selected = t.source_candidate_stack_context(root, data['candidateStackContext'],
            data['originalArtBaseline'], data['installationStackBaseline'], recipe, data['sourceBindings'], data['stack'])
    facts = t.source_static_abi_facts(report, execution, data['providers'], data['stack'],
                                     recipe, data['rawReport']['sha256'])
    if selected is not None:
        t.source_candidate_abi_paths(report, facts, selected)
    physical_report = t.secure(root, data['rawReport']['source'])
    original = t.ntpath.normcase(t.ntpath.normpath(str(physical_report)))
    if original != facts['rawReportOriginalPath']:
        raise RuntimeError('Adapter must read the actual --json original physical report before packaging')
    actual_adapter = t.sha(pathlib.Path(__file__))
    actual_validator = t.sha(pathlib.Path(t.__file__))
    if (data['sourceBindings'][t.SOURCE_BUILD_ABI_ADAPTER]['exportSHA256'] != actual_adapter
            or data['sourceBindings'][t.REL + '/release/transaction.py']['exportSHA256'] != actual_validator):
        raise RuntimeError('Adapter/validator source differs from explicit export bindings')
    control = {'schema': 'troop_dds_source_static_abi_control/1',
               'evidenceKind': 'actual-closed-AbiCheck-report',
               'installationStackIndexSHA256': data['installationStackBaseline']['indexSHA256'],
               'adapterSourceSHA256': actual_adapter, 'validatorSourceSHA256': actual_validator,
               'rawReport': data['rawReport'], 'execution': data['execution'], 'facts': facts}
    if selected is not None:
        control.update(schema='troop_dds_source_static_abi_control/2',
                       candidateStackContextSHA256=data['candidateStackContext']['sha256'])
        if t.source_candidate_stack_context(root, data['candidateStackContext'],
                data['originalArtBaseline'], data['installationStackBaseline'], recipe,
                data['sourceBindings'], data['stack'])[1] != selected:
            raise RuntimeError('Candidate context changed at adapter closure')
    for key in ('sourceRecipe', 'rawReport', 'execution'):
        t.source_build_document(root, data[key])
    t.source_build_pinned_json(source, args.input_sha256)
    if actual_adapter != t.sha(pathlib.Path(__file__)) or actual_validator != t.sha(pathlib.Path(t.__file__)):
        raise RuntimeError('Adapter/validator source changed at closure')
    raw = (t.json.dumps(control, indent=2) + '\n').encode('utf-8')
    if len(raw) > 1024 * 1024:
        raise RuntimeError('Canonical ABI metadata output bound exceeded')
    with output.open('xb') as stream:
        stream.write(raw)


if __name__ == '__main__':
    main()
