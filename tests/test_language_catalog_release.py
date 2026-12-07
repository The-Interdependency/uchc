# SPDX-License-Identifier: FSL-1.1-ALv2
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import call, patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import release_language_catalog as release


class CatalogReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.rec = {'version': release.VERSION, 'source': 'a' * 40, 'run_id': 5,
                    'run_attempt': 1, 'artifact_id': 9, 'archives': {}, 'evidence_sha256': ''}
        self.junits = {'wheel': ['test_physical_construction', 'test_ordered_construction',
                                 'test_record_construction', 'test_language_parts']}
        self.junits['sdist'] = self.junits['wheel'].copy()
        self.lock = self.folder / 'source' / release.LOCK.name
        self.lock.parent.mkdir()
        self.enterContext(patch.object(release, 'LOCK', self.lock))
        counts = {language: 3 for language in release.LANGUAGES}
        self.enterContext(patch.object(release, 'witness_counts', return_value=counts))
        self.witness = {'witnesses': counts, 'rejected': release.REJECTED_WITNESSES,
                        'stack_reader_commit': release.STACK_SOURCE}
        self.pack()

    def pack(self):
        evidence = self.folder / release.EVIDENCE
        files = {f'uchc_construction/data/{kind}/{lang}.json': 'f' * 64
                 for lang in release.LANGUAGES for kind in ('parts', 'graphs')}
        files['uchc_construction/data/catalog.json'] = 'e' * 64
        manifest = json.dumps({'version': release.VERSION, 'files': files}).encode()
        with ZipFile(evidence, 'w') as z:
            z.writestr('source-manifest.json', manifest)
            z.writestr('language-part-witnesses.json', json.dumps(self.witness))
            for (kind, suites), name in zip(self.junits.items(), release.ARCHIVES, strict=True):
                data = name.encode()
                digest = hashlib.sha256(data).hexdigest()
                self.rec['archives'][name] = digest
                z.writestr('dist/' + name, data)
                z.writestr(kind + '-package.json', json.dumps({'artifact': name, 'version': release.VERSION,
                            'artifact_sha256': digest, 'status': 'passed', 'files': len(files),
                            'source_manifest_sha256': release.sha(manifest), 'console_scripts': ['uchc-parts']}))
                cases = [(s, name) for s in suites
                         for name in (release.CATALOG_TESTS if s == 'test_language_parts' else ('case',))]
                body = ''.join(f'<testcase classname="{s}" name="{name}"/>' for s, name in cases)
                z.writestr(kind + '.xml', f'<testsuite tests="{len(cases)}">{body}</testsuite>')
        self.rec['evidence_sha256'] = release.digest(evidence)
        self.lock.write_text(json.dumps(self.rec))

    def resource(self, draft=True, **changes):
        return release.metadata(self.rec) | {'id': 22, 'draft': draft, 'author': {'login': 'github-actions[bot]'},
                                            'assets': []} | changes

    def test_original_and_tampered_evidence(self):
        release.unpack(release.lock(), self.folder)
        self.assertTrue(all((self.folder / name).is_file() for name in release.NAMES))
        self.rec['archives'][release.ARCHIVES[0]] = '1' * 64
        with self.assertRaisesRegex(ValueError, 'unverified archive'):
            release.unpack(self.rec, self.folder)
        self.rec['evidence_sha256'] = '2' * 64
        with self.assertRaisesRegex(ValueError, 'source evidence'):
            release.unpack(self.rec, self.folder)

    def test_both_installed_catalogs_are_required(self):
        self.junits['sdist'].remove('test_language_parts')
        self.pack()
        with self.assertRaisesRegex(ValueError, 'missing installed language catalog tests'):
            release.unpack(self.rec, self.folder)

    def test_native_parser_gaps_and_wrong_controls_refuse_publication(self):
        for key, value in (('witnesses', {}), ('rejected', release.REJECTED_WITNESSES[1:]),
                           ('stack_reader_commit', 'f' * 40)):
            with self.subTest(key=key), patch.dict(self.witness, {key: value}):
                self.pack()
                with self.assertRaisesRegex(ValueError, 'pinned parser witness replay differs'):
                    release.unpack(self.rec, self.folder)

    def test_readonly_qualification_uses_only_actions(self):
        def actions(path):
            if '/actions/artifacts/' not in path:
                raise PermissionError('HTTP 403: cannot access private drafts')
            return {'expired': False}
        with patch.object(release, 'optional_api', side_effect=actions), \
                patch.object(release, 'gh_json', return_value={}), patch.object(release, 'verify_run'), \
                patch.object(release.subprocess, 'run') as download, patch.object(release, 'unpack'):
            release.retrieve(self.rec, self.folder)
        self.assertEqual(download.call_args.args[0][-1], 'repos/The-Interdependency/uchc/actions/artifacts/9/zip')

    def test_draft_creation_recovers_after_first_attempt_failed_before_any_write(self):
        draft = self.resource(tag_name='untagged-abc')
        with patch.object(release, 'find_release', return_value=None) as find, \
                patch.dict(release.os.environ, {'GITHUB_RUN_ATTEMPT': '2'}), patch.object(release.time, 'sleep'), \
                patch.object(release, 'optional_api', return_value=None), \
                patch.object(release, 'api_write', return_value=draft) as create:
            self.assertEqual(release.get_release(self.rec, True)['id'], 22)
            self.assertEqual(find.call_count, 4)
            with self.assertRaisesRegex(ValueError, 'original lock-adding push'):
                release.get_release(self.rec, False)
        create.assert_called_once_with('POST', release.RELEASES, dict(release.metadata(self.rec), draft=True))

    def test_draft_discovery_uses_pending_tag_and_rejects_conflicts(self):
        draft = self.resource(tag_name='untagged-abc')
        alias = json.dumps({'data': {'repository': {'release': {'databaseId': 22}}}})
        with patch.object(release.subprocess, 'check_output', side_effect=['[[]]', alias]), \
                patch.object(release, 'gh_json', return_value=draft), patch.object(release, 'api_write') as create:
            self.assertEqual(release.get_release(self.rec, False), draft)
            create.assert_not_called()
        for item in (self.resource(target_commitish='0' * 40), self.resource(body='another release'),
                     self.resource(tag_name='unexpected'), self.resource(author={'login': 'someone'}),
                     self.resource(id=23)):
            with self.subTest(item=item), patch.object(release.subprocess, 'check_output',
                    side_effect=[json.dumps([[item]]), alias]), patch.object(release, 'gh_json', return_value=draft), \
                    patch.object(release, 'api_write') as create:
                with self.assertRaises(ValueError):
                    release.get_release(self.rec, True)
                create.assert_not_called()

    def test_download_uses_only_the_canonical_public_address(self):
        name = release.ARCHIVES[0]
        url = f'https://github.com/{release.REPO}/releases/download/{release.TAG}/{name}'
        with patch.object(release, 'urlopen', return_value=io.BytesIO(b'public bytes')) as get:
            release.public_download({'browser_download_url': url}, self.folder / name)
            self.assertEqual((self.folder / name).read_bytes(), b'public bytes')
            with self.assertRaisesRegex(ValueError, 'public asset URL'):
                release.public_download({'browser_download_url': 'https://wrong/' + name}, self.folder / name)
            get.assert_called_once_with(url, timeout=90)

    def test_resume_uses_only_missing_assets_and_publishes_exact_numeric_draft(self):
        release.unpack(self.rec, self.folder)
        assets = [{'id': i + 10, 'name': name, 'state': 'uploaded',
                   'digest': 'sha256:' + release.digest(self.folder / name)} for i, name in enumerate(release.NAMES)]
        draft = self.resource(tag_name='untagged-abc', assets=assets[:1])
        staged = self.resource(assets=assets)
        public = self.resource(draft=False, assets=assets)
        def download(item, path):
            path.write_bytes((self.folder / item['name']).read_bytes())
        with patch.object(release, 'prerequisites', return_value=False), \
                patch.object(release, 'get_release', return_value=draft), patch.object(release, 'tag_check'), \
                patch.object(release, 'gh_json', return_value=staged) as read, \
                patch.object(release, 'api_write', return_value=public) as publish, \
                patch.object(release, 'upload') as upload, patch.object(release, 'public_download', side_effect=download), \
                patch.object(release, 'optional_api', side_effect=[public, {}]):
            release.publish(self.rec, self.folder)
        path = release.RELEASES + '/22'
        read.assert_called_once_with(path)
        publish.assert_called_once_with('PATCH', path, dict(release.metadata(self.rec), draft=False))
        self.assertEqual(upload.call_args_list, [call(22, self.folder / n) for n in release.NAMES[1:]])
        draft['assets'][0]['digest'] = 'sha256:' + '8' * 64
        with patch.object(release, 'prerequisites', return_value=False), \
                patch.object(release, 'get_release', return_value=draft), patch.object(release, 'tag_check'), \
                patch.object(release, 'upload') as upload, patch.object(release, 'api_write') as publish:
            with self.assertRaisesRegex(ValueError, 'existing release asset differs'):
                release.publish(self.rec, self.folder)
            upload.assert_not_called()
            publish.assert_not_called()


if __name__ == '__main__':
    unittest.main()
