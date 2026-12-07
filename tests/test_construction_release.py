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
            with patch('subprocess.check_output', return_value='tools/release_construction_parts.py'):
                self.assertIn('english-full-corpus', release.publishing_lanes(event, head))
            with patch('subprocess.check_output', return_value='tests/test_construction_release.py'):
                with self.assertRaisesRegex(ValueError, 'change set'):
                    release.publishing_lanes(event, head)
            with patch('subprocess.check_output', return_value=path + '\n' + 'shared/uchc_construction/records.py'):
                with self.assertRaisesRegex(ValueError, 'change set'):
                    release.publishing_lanes(event, head)
            with patch.dict(event, {'ref': 'refs/heads/other'}), self.assertRaisesRegex(ValueError, 'push'):
                release.publishing_lanes(event, head)

    def draft(self, tag_name=release.TAG):
        return {'id': 472200137, 'name': 'UCHC 0.2.0a12', 'tag_name': tag_name, 'draft': True,
                'prerelease': True, 'author': {'login': 'github-actions[bot]'},
                'html_url': 'https://github.com/The-Interdependency/uchc/releases/tag/untagged-ca57709e01e704611043',
                'upload_url': 'https://uploads.github.com/repos/The-Interdependency/uchc/releases/472200137/assets{?name,label}',
                'body': release.notes(self.rec), 'target_commitish': self.rec['source'], 'assets': []}

    def test_read_only_qualification_uses_actions_even_when_draft_access_would_be_forbidden(self):
        original = (self.folder / release.EVIDENCE).read_bytes()
        run = {'id': 1, 'run_attempt': 2, 'head_sha': self.rec['source'], 'event': 'push',
               'head_branch': 'main', 'path': release.PACKAGE, 'status': 'completed',
               'conclusion': 'success', 'repository': {'full_name': release.REPO}}
        artifact = {'id': 3, 'name': 'uchc-package-completeness', 'expired': False,
                    'digest': 'sha256:' + self.rec['evidence_sha256'],
                    'workflow_run': {'id': 1, 'head_sha': self.rec['source'], 'head_branch': 'main'}}
        actions = f'repos/{release.REPO}/actions'
        def read(endpoint):
            if endpoint == release.RELEASE_PATH:
                raise ValueError('GitHub query failed: Resource not accessible by integration (HTTP 403)')
            return {actions + '/artifacts/3': artifact, actions + '/runs/1': run}[endpoint]

        def get_bytes(command, *, stdout, check):
            self.assertTrue(check)
            self.assertEqual(command, ['gh', 'api', actions + '/artifacts/3/zip'])
            stdout.write(original)

        dest = self.folder / 'qualified'
        with patch.object(release, 'optional_api', side_effect=read) as get, \
                patch.object(release, 'gh_json', side_effect=read), patch('subprocess.run', side_effect=get_bytes), \
                patch.object(release, 'urlopen', side_effect=AssertionError('unexpected public lookup')):
            release.retrieve(self.rec, dest)
        self.assertEqual(get.call_args_list[0].args, (actions + '/artifacts/3',))
        self.assertEqual(release.digest(dest / release.EVIDENCE), self.rec['evidence_sha256'])
        for name in release.ARCHIVES:
            self.assertEqual(release.digest(dest / name), self.rec['archives'][name])

    def test_expired_artifact_falls_back_only_to_anonymous_published_tag_and_verified_zip(self):
        import io
        original = (self.folder / release.EVIDENCE).read_bytes()
        asset = {'id': 11, 'name': release.EVIDENCE, 'digest': 'sha256:' + self.rec['evidence_sha256']}
        public = {**self.draft(), 'draft': False, 'assets': [asset]}
        def read_public(request, *, timeout):
            self.assertEqual(request.full_url,
                             f'https://api.github.com/repos/{release.REPO}/releases/tags/{release.TAG}')
            self.assertIsNone(request.get_header('Authorization'))
            return io.BytesIO(json.dumps(public).encode())
        def download(actual, path):
            self.assertEqual(actual, asset)
            path.write_bytes(original)

        dest = self.folder / 'fallback'
        with patch.object(release, 'optional_api', return_value={'expired': True}), \
                patch.object(release, 'urlopen', side_effect=read_public), patch.object(release, 'verify_tag'), \
                patch.object(release, 'download_asset', side_effect=download), patch.dict('os.environ', {'GH_TOKEN': 'test'}):
            release.retrieve(self.rec, dest)
            public['draft'] = True
            with self.assertRaisesRegex(ValueError, 'expected public'):
                release.retrieve(self.rec, dest)
        self.assertEqual(release.digest(dest / release.EVIDENCE), self.rec['evidence_sha256'])

    def test_real_untagged_url_and_temporary_api_tag_recover_through_same_numeric_id(self):
        for tag in (release.TAG, 'untagged-ca57709e01e704611043'):
            draft = self.draft(tag)
            with patch.object(release, 'optional_api', side_effect=[None, draft]) as read, patch('time.sleep'):
                self.assertIs(release.release_for_publication(self.rec), draft)
                self.assertEqual([call.args for call in read.call_args_list], [(release.RELEASE_PATH,)] * 2)
        with patch.object(release, 'optional_api', return_value=None), patch('time.sleep'):
            with self.assertRaisesRegex(ValueError, 'existing release ID'):
                release.release_for_publication(self.rec)

    def test_wrong_numeric_identity_source_notes_owner_and_foreign_temporary_tag_are_rejected(self):
        draft = self.draft()
        for change in ({'id': 100}, {'target_commitish': 'main'}, {'body': 'Other'},
                       {'author': {'login': 'someone'}}, {'name': 'UCHC'}, {'prerelease': False},
                       {'tag_name': 'untagged-abcdef1234'},
                       {'tag_name': 'untagged-ca57709e01e704611043', 'draft': False}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                release.verify_identity(self.rec, {**draft, **change})

    def test_partial_draft_resumes_only_missing_asset_then_patches_same_id_and_tag(self):
        release.unpack(self.rec, self.folder)
        names = [*release.ARCHIVES, release.EVIDENCE, self.lock.name, release.CHECKSUMS]
        assets = [{'name': n, 'state': 'uploaded', 'digest': 'sha256:' + release.digest(self.folder / n)}
                  for n in names]
        old = {**self.draft(), 'assets': assets[1:]}
        full = {**old, 'assets': assets}
        published = {**full, 'draft': False}
        with patch.object(release, 'upload_asset') as upload, patch.object(release, 'verify_tag'), patch('time.sleep'), \
                patch.object(release, 'release_for_publication', side_effect=[old, full]), \
                patch('subprocess.check_output', return_value=json.dumps(published)) as api:
            self.assertEqual(release.publish_draft(self.rec, old, self.folder, names), published)
            upload.assert_called_once_with(old, self.folder / names[0])
            self.assertEqual(api.call_args.args[0], ['gh', 'api', '--method', 'PATCH', release.RELEASE_PATH,
                                                     '--input', '-'])
            self.assertEqual(json.loads(api.call_args.kwargs['input']),
                             dict(tag_name=release.TAG, target_commitish=self.rec['source'],
                                  draft=False, prerelease=True, make_latest='false'))

    def test_asset_upload_bound_to_numeric_host_path_and_returned_digest(self):
        import io
        release.unpack(self.rec, self.folder)
        draft = self.draft()
        path = self.folder / release.ARCHIVES[0]
        result = {'name': path.name, 'state': 'uploaded', 'digest': 'sha256:' + release.digest(path)}
        with patch.dict('os.environ', {'GH_TOKEN': 'inert-test-token'}), \
                patch.object(release, 'urlopen', return_value=io.BytesIO(json.dumps(result).encode())) as post:
            release.upload_asset(draft, path)
            request = post.call_args.args[0]
            self.assertEqual(request.full_url, release.UPLOAD_BASE + '?name=' + path.name)
            self.assertEqual(request.get_method(), 'POST')
            self.assertEqual(request.data, path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'endpoint'):
            release.upload_asset({**draft, 'upload_url': 'https://wrong.invalid/upload'}, path)

    def test_lock_refuses_unknown_names(self):
        self.rec['archives']['../unknown'] = '0' * 64
        self.lock.write_text(json.dumps(self.rec))
        with self.assertRaisesRegex(ValueError, 'digests'):
            release.lock()
