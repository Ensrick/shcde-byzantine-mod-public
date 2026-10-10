"""Offline safety checks for publication; actual GitHub readback is separate."""
import json
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import github_work_items as publisher


class PublicationSafety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = publisher.load_and_check()

    def remote(self):
        refs = {key: {'number': n, 'url': f'https://github.com/{publisher.REPO}/issues/{n}',
                      'title': title, 'state': 'OPEN'}
                for n, (key, title) in enumerate(publisher.definitions(self.data), 5)}
        for key, body in publisher.bodies(self.data, refs).items():
            refs[key]['body'] = body + '\n\nAuthor notes outside the generated section.\n'
        return refs

    def document(self, refs, known):
        return {'targets': [{'id': key, 'title': title,
                             'number': refs[key]['number'] if known else None,
                             'old_title': title if known else None,
                             'expected_managed_sha256': publisher.digest(
                                 publisher.managed(refs[key]['body'], key)) if known else None}
                            for key, title in publisher.definitions(self.data)],
                'source_sha256': 'test-snapshot', 'source_base_commit': 'test-base'}

    def test_urls_pass_and_personal_paths_fail(self):
        publisher.wrap('TEST', ['https://github.com/Ensrick/project/issues/1'])
        for private in ('C:/private/source', r'D:\private\source', '/home/example/source'):
            with self.subTest(private=private), self.assertRaises(RuntimeError):
                publisher.wrap('TEST', [private])

    def test_manual_notes_preserved(self):
        old = 'Before\r\n' + publisher.wrap('TEST', ['old']) + '\r\nAfter\r\n'
        new = publisher.wrap('TEST', ['new'])
        self.assertEqual(publisher.merge(old, 'TEST', new), 'Before\n' + new + '\nAfter\n')

    def test_missing_duplicate_or_reversed_boundaries_refused(self):
        for body in ('<!-- byzantine-work-item: TEST -->',
                     publisher.wrap('TEST', ['old']) * 2,
                     '<!-- byzantine-work-item:end TEST -->\n<!-- byzantine-work-item: TEST -->'):
            with self.subTest(body=body), self.assertRaises(RuntimeError):
                publisher.managed(body, 'TEST')

    def test_duplicate_discovery_refused(self):
        row = {'body': publisher.wrap('TEST', ['body'])}
        with patch.object(publisher, 'gh', return_value=[row, row]), self.assertRaises(RuntimeError):
            publisher.issues()

    def test_all_children_credited_once_with_correct_checkboxes(self):
        rendered = publisher.bodies(self.data, self.remote())
        for parent in self.data['deliverables']:
            for item in parent['items']:
                checked = 'x' if item['status'] in ('accepted', 'moot') else ' '
                token = f'- [{checked}] **{item["id"]} — '
                self.assertEqual(rendered[parent['id']].count(token), 1)

    def test_editor_defect_uses_owned_current_evidence_without_accepting_qa(self):
        data = copy.deepcopy(self.data)
        # Keep this regression scoped to the owned editor deliverable. Other
        # owners' unpublished evidence may deliberately fail the path gate.
        data['deliverables'] = [p for p in data['deliverables'] if p['id'] == 'S-EDITOR']
        item = next(i for p in data['deliverables'] for i in p['items'] if i['id'] == 'S-EDITOR-01')
        item.update(status='QA', evidence='Corrected assets installed; author verdict pending.')
        body = publisher.bodies(data, {})['E-03']
        self.assertIn('Corrected assets installed; author verdict pending.', body)
        self.assertIn('Local work-item state: QA', body)
        self.assertEqual(body.count('- [ ]'), 3)
        self.assertNotIn('No independent reproduction', body)

    def test_unknown_successful_creates_recovered_without_writes(self):
        refs = self.remote()
        document = self.document(refs, known=False)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for key, body in publisher.bodies(self.data, refs).items():
                (directory / f'{key}.md').write_text(body, encoding='utf-8')
            receipt = directory / 'receipt.json'
            with (patch.object(publisher, 'read_plan', return_value=(document, self.data)),
                  patch.object(publisher, 'issues', return_value=refs),
                  patch.object(publisher, 'read_issue', side_effect=lambda n: next(
                      row for row in refs.values() if row['number'] == n)),
                  patch.object(publisher, 'gh', side_effect=AssertionError('Unexpected write')),
                  patch.object(publisher, 'RECEIPT', receipt), patch('builtins.print')):
                publisher.publish(directory)
            self.assertEqual(len(json.loads(receipt.read_text(encoding='utf-8'))['issues']), 29)

    def test_remote_change_refuses_before_any_write(self):
        refs = self.remote()
        document = self.document(refs, known=True)
        refs['U-HOP']['body'] = refs['U-HOP']['body'].replace('## Hoplite', '## User correction')
        with tempfile.TemporaryDirectory() as temporary:
            with (patch.object(publisher, 'read_plan', return_value=(document, self.data)),
                  patch.object(publisher, 'issues', return_value=refs),
                  patch.object(publisher, 'gh', side_effect=AssertionError('Unexpected write')),
                  self.assertRaisesRegex(RuntimeError, 'remote edit')):
                publisher.publish(Path(temporary))

    def test_readback_mismatch_cannot_write_success_receipt(self):
        refs = self.remote()
        document = self.document(refs, known=True)
        refs['U-HOP']['body'] = refs['U-HOP']['body'].replace('## Hoplite', '## Wrong body')
        with tempfile.TemporaryDirectory() as temporary:
            receipt = Path(temporary) / 'receipt.json'
            with (patch.object(publisher, 'read_plan', return_value=(document, self.data)),
                  patch.object(publisher, 'issues', return_value=refs),
                  patch.object(publisher, 'RECEIPT', receipt),
                  self.assertRaisesRegex(RuntimeError, 'readback failed')):
                publisher.verify_plan(Path(temporary), write_receipt=True)
            self.assertFalse(receipt.exists())


if __name__ == '__main__':
    unittest.main()
