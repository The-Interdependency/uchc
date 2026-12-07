# SPDX-License-Identifier: FSL-1.1-ALv2
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

tool = Path(__file__).resolve().parents[1] / 'tools/release_construction_parts.py'
loader = importlib.util.spec_from_file_location('construction_release', tool)
release = importlib.util.module_from_spec(loader)
loader.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.lock = self.folder / (release.TAG + '.json')
        self.enterContext(patch.object(release, 'MANIFEST', self.lock))
        self.rec = {'version': release.VERSION, 'source': 'b' * 40, 'run_id': 1, 'run_attempt': 2,
                    'artifact_id': 3, 'archives': {}}
        with zipfile.ZipFile(self.folder / release.EVIDENCE, 'w') as archive:
            for kind, name in zip(('wheel', 'sdist'), release.ARCHIVES, strict=True):
                data = kind.encode()
                self.rec['archives'][name] = release.sha(data)
                self.suite = b'''<testsuites><testsuite tests="3">
                    <testcase classname="test_physical_construction.C" />
                    <testcase classname="test_record_construction" />
                    <testcase classname="test_ordered_construction" />
                    </testsuite></testsuites>'''
                archive.writestr(kind + '.xml', self.suite)
                archive.writestr('dist/' + name, data)
                archive.writestr(kind + '-package.json', json.dumps({'archive': 'sample', 'artifact': name,
                    'artifact_sha256': release.sha(data), 'version': release.VERSION, 'status': 'passed'}))
        self.rec['evidence_sha256'] = release.digest(self.folder / release.EVIDENCE)
        self.lock.write_text(json.dumps(self.rec))

    def test_locked_bytes_and_replacements(self):
        release.unpack(release.lock(), self.folder)
        for kind, name in zip(('wheel', 'sdist'), release.ARCHIVES, strict=True):
            self.assertEqual((self.folder / name).read_bytes(), kind.encode())
        for key in ('evidence_sha256', release.ARCHIVES[0], release.ARCHIVES[1]):
            target = self.rec if key == 'evidence_sha256' else self.rec['archives']
            with patch.dict(target, {key: '0' * 64}), self.assertRaisesRegex(ValueError, 'digest|archive'):
                release.unpack(self.rec, self.folder)

    def test_credits_only_successful_main_push_package_run(self):
        run = {'id': 1, 'run_attempt': 2, 'head_sha': self.rec['source'], 'event': 'push',
               'head_branch': 'main', 'path': release.PACKAGE, 'status': 'completed',
               'conclusion': 'success', 'repository': {'full_name': release.REPO}}
        artifact = {'id': 3, 'name': 'uchc-package-completeness', 'expired': False,
                    'digest': 'sha256:' + self.rec['evidence_sha256'],
                    'workflow_run': {'id': 1, 'head_sha': run['head_sha'], 'head_branch': 'main'}}
        release.verify_run(self.rec, run, artifact)
        for field, value in (('event', 'pull_request'), ('head_branch', 'work'), ('head_sha', 'c'*40),
                             ('path', 'other.yml'), ('conclusion', 'failed'), ('run_attempt', 1)):
            with patch.dict(run, {field: value}), self.assertRaisesRegex(ValueError, 'source run'):
                release.verify_run(self.rec, run, artifact)
        with patch.dict(artifact, {'expired': True}), self.assertRaisesRegex(ValueError, 'source artifact'):
            release.verify_run(self.rec, run, artifact)

    def test_omitted_and_skipped_installed_suites_are_refused(self):
        for damaged in (self.suite.replace(b'test_ordered_construction', b'other'),
                        self.suite.replace(b'tests="3"', b'tests="3" skipped="1"'),
                        self.suite.replace(b'tests="3"', b'tests="2"')):
            with self.assertRaisesRegex(ValueError, 'suite|incomplete'):
                release.verify_suite(damaged)

    def test_retry_accepts_only_identical_assets_and_publication_requires_all(self):
        release.unpack(self.rec, self.folder)
        first, second = release.ARCHIVES
        asset = {'name': first, 'state': 'uploaded', 'digest': 'sha256:' + self.rec['archives'][first]}
        draft = {'assets': [asset]}
        self.assertEqual(release.verified_assets(draft, self.folder, release.ARCHIVES, complete=False), {first})
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            release.verified_assets(draft, self.folder, release.ARCHIVES, complete=True)
        with patch.dict(asset, {'digest': 'sha256:' + '0' * 64}), self.assertRaisesRegex(ValueError, 'differs'):
            release.verified_assets(draft, self.folder, release.ARCHIVES, complete=False)
        draft['assets'].append({'name': second, 'state': 'uploaded', 'digest': 'sha256:' + self.rec['archives'][second]})
        self.assertEqual(release.verified_assets(draft, self.folder, release.ARCHIVES, complete=True), {first, second})

    def test_publication_push_scope(self):
        head = 'a' * 40
        event = {'before': 'b' * 40, 'after': head, 'ref': 'refs/heads/main'}
        with patch.object(release, 'MANIFEST', Path('releases', release.TAG + '.json')):
            path = release.MANIFEST.as_posix()
            with patch('subprocess.check_output', return_value=path + '\n'):
                self.assertEqual(release.publishing_lanes(event, head), release.PUBLISH_LANES)
            with patch('subprocess.check_output', return_value=path + '\n' + 'tools/release_construction_parts.py'):
                self.assertIn('english-full-corpus', release.publishing_lanes(event, head))
            with patch('subprocess.check_output', return_value=path + '\n' + 'shared/uchc_construction/records.py'):
                with self.assertRaisesRegex(ValueError, 'change set'):
                    release.publishing_lanes(event, head)
            with patch.dict(event, {'ref': 'refs/heads/other'}), self.assertRaisesRegex(ValueError, 'push'):
                release.publishing_lanes(event, head)

    def test_lock_refuses_unknown_names(self):
        self.rec['archives']['../unknown'] = '0' * 64
        self.lock.write_text(json.dumps(self.rec))
        with self.assertRaisesRegex(ValueError, 'digests'):
            release.lock()
