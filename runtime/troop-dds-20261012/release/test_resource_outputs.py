"""Exact terminal-output set control over actual frozen producer ledger bytes."""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import types
import corpus_native_guard as g
import transaction as t


def main(args):
    out = t.canonical_absolute(args.out)
    if out.exists(): raise RuntimeError('Fresh output required')
    out.mkdir(parents=True)
    paths = [Path(__file__), Path(g.__file__), Path(t.__file__), Path(args.resource_source), Path(sys.executable)]
    with t.codec_immutable_closure():
        before = {str(path): g.stamp(path) for path in paths}
        spec = importlib.util.spec_from_file_location('frozen_actual_resource_source', args.resource_source)
        r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
        class Volume:
            def unit(self, unused): return 1024 ** 2
            def free(self, unused): return 64 * 1024 ** 3
            def allocated(self, path): return ((path.stat().st_size + 1024 ** 2 - 1) // 1024 ** 2) * 1024 ** 2
        policy = {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2, 'maximumAdditionalBytes': 32 * 1024 ** 3,
            'finalizerReserveBytes': 1024 ** 3, 'directoryEntryReserveBytes': 1024 ** 2,
            'cacheMaximumBytes': 65536, 'controlReserveBytes': 512 * 1024 ** 2}
        binding = {'sourceCommit': '1' * 40, 'recipeSHA256': '2' * 64, 'sourceBindingsSHA256': '3' * 64, 'fitterBindingSHA256': '4' * 64}
        owned = out / 'owned'; owned.mkdir()
        ledger = r.Ledger(owned, policy, binding, Volume())
        bound = {'logicalBytes': 32 * 1024 ** 2, 'fileSlots': 8, 'directorySlots': 3}
        ledger.admit('shared_tree', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'])
        (owned / 'art').mkdir(); (owned / 'art/preserved.bin').write_bytes(b'controlled art member')
        (owned / 'retained-proof.bin').write_bytes(b'controlled retained proof')
        ledger.settle(); descriptor = ledger.finish(True)
        resource = g.resource_ledger(ledger.path, {'diskPolicy': policy}, binding, {('shared_tree', None, None): bound})
        terminal = owned / 'CORPUS_RECEIPT.json'; terminal.write_text('{"controlled":true}\n')
        outputs = {name: 'role' + str(number) for number, name in enumerate(resource['files']) if not name.startswith('art/')}
        outputs['CORPUS_RECEIPT.json'] = 'actualTerminalCorpusReceipt'
        evidence = types.SimpleNamespace(generic={'outputs': outputs, 'corpusReceipt': 'actualTerminalCorpusReceipt'})
        g.resource_output_membership(evidence, resource)
        checks = [{'name': 'actual-producer-footer-plus-sole-post-footer-terminal-set-GREEN', 'passed': True}]
        for name, mutation in (
            ('uncharged-extra-terminal-output', lambda e: e.generic['outputs'].update({'uncharged.bin': 'unexpected'})),
            ('missing-charged-terminal-output', lambda e: e.generic['outputs'].pop('retained-proof.bin')),
            ('missing-post-footer-corpus-receipt', lambda e: e.generic['outputs'].pop('CORPUS_RECEIPT.json')),
            ('substituted-post-footer-receipt-role', lambda e: e.generic['outputs'].update({'CORPUS_RECEIPT.json': 'anotherReceipt'}))):
            changed = copy.deepcopy(evidence); mutation(changed)
            try: g.resource_output_membership(changed, resource)
            except RuntimeError: checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
            else: raise AssertionError('Accepted negative ' + name)
        changed = copy.deepcopy(resource); changed['files']['CORPUS_RECEIPT.json'] = {'sha256': t.sha(terminal), 'bytes': terminal.stat().st_size, 'allocatedBytes': 1024 ** 2}
        try: g.resource_output_membership(evidence, changed)
        except RuntimeError: checks.append({'name': 'terminal-receipt-improperly-included-before-footer', 'passed': True, 'expectedRefusal': True})
        else: raise AssertionError('Accepted pre-footer receipt')
        assert before == {str(path): g.stamp(path) for path in paths}
    t.write(out / 'receipt.json', {'schema': 'troop_dds_resource_terminal_outputs_controls/1', 'passed': True,
        'count': len(checks), 'checks': checks, 'sourceInputs': before, 'allInputsStable': True,
        'actualProducerLedgerSHA256': descriptor['sha256'], 'actualFitterExecuted': False, 'gameWrites': False,
        'boundary': 'Actual producer ledger/footer and actual consumer terminal membership function; controlled volume/files. No corpus receipt approval or full page proof.'})
    print(json.dumps({'passed': True, 'count': len(checks), 'sha256': t.sha(out / 'receipt.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True); parser.add_argument('--resource-source', required=True)
    main(parser.parse_args())
