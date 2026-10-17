"""Proposed direct capsule constructor for unchanged source69 native helpers.

This is a new, separately reviewed adapter. It does not reuse or claim authority
from the complete-release adapter. Every path is still byte-bound by Evidence.
"""
from pathlib import Path
import zipfile
from closed_prefix import require, relative, path_key, RECIPE_SHA, CHANGED_SOURCES


def capsule(guard, state, output, resource, proof, *, art_inventory, before_path, command_output=None, extra_outputs=None, source_authority=None):
    t = guard.t
    paths, inputs, by_path = {}, {}, {}
    def add(path, sha=None, basis='proof-evidence', source=None):
        path = Path(path)
        identity = t.codec_stamp(path, sha)
        key = path_key(path)
        if key in by_path:
            name = by_path[key]
            require(inputs[name]['sha256'] == identity[0], 'capsule aliases divergent bytes')
            return name
        name = 'input' + str(len(paths)).zfill(6)
        source = source or 'evidence/codec/continuation/' + name
        relative(source)
        paths[name] = path
        inputs[name] = {'basis': basis, 'source': source, 'sha256': identity[0], 'bytes': identity[1]}
        by_path[key] = name
        return name
    before = state['before']
    for path, sha in before.items():
        add(path, sha)
    binding_inputs = {path: by_path[path_key(path)] for path in before}
    source_names = {}
    for filename, path in state['source_paths'].items():
        name = add(path, state['recipe']['sourceBindings'][filename])
        if source_authority is not None and source_authority['origin'] == 'historical' and filename in CHANGED_SOURCES:
            inputs[name].update(basis='proof-evidence', historicalSourceExport={
                'sourceCommit': source_authority['sourceCommit'],
                'receiptSHA256': source_authority['sourceExport']['sha256'],
                'member': t.REL + '/conversion/' + filename})
        else:
            inputs[name].update(basis='source-export', source=t.REL + '/conversion/' + filename)
        source_names[filename] = name
    contexts = {}
    for path, sha in state['records'].items():
        name = add(state['baseline'] / path, sha)
        inputs[name].update(basis='baseline-art', source=path)
        contexts[path] = name
    recipe_inputs = {name: add(path, state['recipe']['namedInputs'][name]['sha256'])
                     for name, path in state['named'].items()}
    inputs[recipe_inputs['baselineIndex']].update(basis='baseline-index', source='index.json')
    recipe_name = add(state['recipe_path'], RECIPE_SHA if source_authority is None else source_authority['recipeSHA256'])
    build_path = Path(state['recipe']['fitter']['buildReceipt'])
    build_name = add(build_path, state['recipe']['fitter']['buildReceiptSHA256'])
    build = t.codec_read(build_path)
    fitter_paths = {state['recipe']['fitter']['buildReceipt']: {'sha256': state['recipe']['fitter']['buildReceiptSHA256']}}
    for kind in ('sourceBefore', 'toolchainBefore', 'artifacts', 'capturedExplicitCompileProject'):
        require(not set(fitter_paths) & set(build[kind]), 'capsule fitter inventory collision')
        fitter_paths.update(build[kind])
    fitter_inputs = {path: add(path, value['sha256']) for path, value in fitter_paths.items()}
    for path in build['sourceBefore']:
        inputs[fitter_inputs[path]].update(basis='source-export',
            source=t.REL + '/conversion/fast_bc7_fitter/' + Path(path).name)
    encoder_pin = Path(state['sources']) / 'encoder-pin.json'
    encoder_pin_name = add(encoder_pin)
    inputs[encoder_pin_name].update(basis='source-export', source=t.REL + '/conversion/encoder-pin.json')
    encoder_name = add(state['recipe']['encoder']['path'])
    outputs = {}
    for path, descriptor in resource['files'].items():
        if path == 'RESOURCE_LEDGER.jsonl' or path.startswith('art/'):
            continue  # The new ledger remains writable until its genuine footer.
        require(descriptor['sha256'] is not None and 'mutableStage' not in descriptor,
                'capsule cannot bind mutable cache bytes')
        outputs[path] = add(Path(output) / relative(path), descriptor['sha256'])
    for name, path in (extra_outputs or {}).items():
        require(relative(name) not in outputs, 'extra final-report output collides with snapshot member')
        outputs[name] = add(path)
    initial_options = {str(Path(state['recipe']['candidateInput']) / row['target']).replace('\\', '/'):
                       add(state['root'] / state['recipe']['candidateInput'] / row['target'], row['newSHA256'])
                       for row in t.codec_read(state['named']['mapping'])['files']}
    # DDS streaming bindings distinguish the ZIP container hash from the
    # preserved native member/header identity. No member bytes are extracted.
    geometry = next(row for row in t.codec_read(state['named']['mapping'])['files']
                    if row['source'] == proof['source']['path'])
    dds_bytes = 148 + geometry['width'] * geometry['height']
    require(4 <= geometry['width'] <= 4096 and 4 <= geometry['height'] <= 4096,
            'official capsule native dimensions')
    for option in proof['officialPool']:
        name = outputs['jobs/' + proof['source']['sha256'] + '/' + relative(option['archive'])]
        require(option['container'] == 'zip' and option['member'] == 'payload.dds'
                and option['payload_bytes'] == dds_bytes and inputs[name]['bytes'] <= dds_bytes + 65536,
                'official ZIP cap before central-directory read')
        with zipfile.ZipFile(paths[name]) as archive:
            entry = archive.getinfo('payload.dds')
            require(len(archive.infolist()) == 1, 'official capsule archive member count')
            inputs[name].update(storage='zip', member='payload.dds', crc32=entry.CRC,
                ddsSHA256=option['payload_sha256'], ddsBytes=option['payload_bytes'],
                headerSHA256=proof['candidate']['headerSHA256'])
    initial_rows = t.codec_read(state['named']['mapping'])['files']
    for option in proof['selectedOptions']:
        if option['kind'] == 'bound_initial_official_candidate':
            name = initial_options[option['path'].replace('\\', '/')]
            item = next(row for row in initial_rows if row['source'] == proof['source']['path'])
            inputs[name].update(t.codec_raw_binding(paths[name], item))
    dependencies = {path: add(path, value['sha256']) for path, value in proof['dependencies']['files'].items()}
    for name in dependencies.values():
        # Exact portable runtime bytes; source8/build roles are not runtime files.
        require(inputs[name]['basis'] == 'proof-evidence', 'capsule dependency/source basis collision')
    proof_relative = 'jobs/' + proof['source']['sha256'] + '/receipt.json'
    proof_name = outputs[proof_relative]
    generic = {'sources': source_names, 'recipe': recipe_name, 'recipeInputs': recipe_inputs,
        'cohorts': recipe_inputs['cohorts'], 'initialMapping': recipe_inputs['mapping'],
        'before': add(before_path), 'artInventory': add(art_inventory),
        'encoderPin': encoder_pin_name, 'encoder': encoder_name, 'buildReceipt': build_name,
        'fitterInputs': fitter_inputs, 'contexts': contexts, 'outputs': outputs,
        'initialOptions': initial_options, 'jobPrefix': 'jobs/' + proof['source']['sha256'],
        'outputRelativeRoot': Path(command_output or output).relative_to(Path(state['recipe']['outputRoot'])).as_posix()}
    if source_authority is not None:
        export = source_authority['sourceExport']
        generic['sourceExport'] = add(export['path'], export['sha256'])
        require(inputs[generic['sourceExport']]['bytes'] == export['bytes'], 'source export receipt exact length')
    package = {'kind': guard.KIND, 'generic': generic, 'namedInputs': inputs,
        'producerProof': proof_name, 'baselineIndexSHA256': state['recipe']['namedInputs']['baselineIndex']['sha256'],
        'dependencyInputs': {proof_name: dependencies}, 'bindingInputs': {proof_name: binding_inputs}}
    if source_authority is not None:
        package['sourceAuthority'] = source_authority
    return paths, inputs, package


def native_trace_view(resource):
    """Explicit view of unchanged worker protocol, never an old full-run claim."""
    require(resource['mode'] in ('allocated_batch_stored_traces', 'allocated_continuation_stored_traces'),
            'unknown independently parsed resource mode')
    return dict(resource, mode='allocated_batch_stored_traces',
                sourceLedgerMode=resource['mode'], historicalWholeRunAccepted=False)
