# SPDX-License-Identifier: FSL-1.1-ALv2
"""Qualify and publish the exact wheel and sdist tested by the archived main-push package run."""
import argparse
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_construction_parts import (REPO, SOURCE_LANES, download_asset, sha, verified_assets,
                                        verify_run, verify_suite)
from verify_release_candidate import (digest, exact_hex, gh_json, optional_api, read_json, require,
                                      verify_tag, workflow_runs, workflow_state)

VERSION = '0.2.0a13'
TAG = 'uchc-v' + VERSION
ARCHIVES = (f'uchc-{VERSION}-py3-none-any.whl', f'uchc-{VERSION}.tar.gz')
LANGUAGES = ('c', 'cpp', 'fortran', 'java', 'python', 'ruby', 'rust', 'typescript')
CATALOG_TESTS = {f'{test}[{language}]' for language in LANGUAGES for test in (
    'test_every_installed_spelling_is_indexed_and_replays', 'test_every_declaration_reopens_with_its_source_semantics',
    'test_glyphs_are_exactly_the_archived_spelling_participants')}
CATALOG_TESTS.add('test_symbol_alias_and_physical_source_are_independently_qualified')
REJECTED_WITNESSES = [['c', 'block-comment-suffix'], ['python', 'inter-token-crlf'], ['ruby', 'percent-Q-open']]
STACK_SOURCE = '1a5f433f03b4a603776bb1b5187f4005c4fb7119'
LOCK = Path('releases', TAG + '.json')
EVIDENCE = TAG + '-source-evidence.zip'
SUMS = TAG + '.sha256'
NAMES = (*ARCHIVES, EVIDENCE, LOCK.name, SUMS)
RELEASES = f'repos/{REPO}/releases'
WORKFLOW = '.github/workflows/release-language-catalog.yml'
TOOL = 'tools/release_language_catalog.py'
TEST = 'tests/test_language_catalog_release.py'


def lock():
    rec = read_json(LOCK)
    require(set(rec) == {'version', 'source', 'run_id', 'run_attempt', 'artifact_id', 'evidence_sha256', 'archives'}
            and rec['version'] == VERSION and exact_hex(rec['source'], 40), 'unexpected package lock')
    require(all(type(rec[key]) is int and rec[key] > 0 for key in ('run_id', 'run_attempt', 'artifact_id')),
            'invalid Actions identity')
    require(set(rec['archives']) == set(ARCHIVES)
            and all(exact_hex(val, 64) for val in (rec['evidence_sha256'], *rec['archives'].values())),
            'expected both archive digests and the source evidence digest')
    return rec


def witness_counts(source):
    raw = subprocess.check_output(['git', 'show', source + ':tools/language_part_witnesses.json'])
    fixtures = json.loads(raw)
    require(set(fixtures) == set(LANGUAGES) and all(fixtures.values()), 'missing source witness languages')
    return {language: len(rows) for language, rows in fixtures.items()}


def unpack(rec, folder):
    evidence = folder / EVIDENCE
    require(digest(evidence) == rec['evidence_sha256'], 'source evidence differs')
    with ZipFile(evidence) as packed:
        require(len(packed.namelist()) == len(set(packed.namelist())), 'duplicate evidence member')
        witness = json.loads(packed.read('language-part-witnesses.json'))
        require(witness == {'witnesses': witness_counts(rec['source']), 'rejected': REJECTED_WITNESSES,
                            'stack_reader_commit': STACK_SOURCE}, 'pinned parser witness replay differs')
        manifest = packed.read('source-manifest.json')
        source = json.loads(manifest)
        required = {f'uchc_construction/data/{kind}/{language}.json' for kind in ('parts', 'graphs')
                    for language in LANGUAGES}
        required.add('uchc_construction/data/catalog.json')
        require(source['version'] == VERSION and required <= source['files'].keys(),
                'source manifest lacks the eight language resources')
        suites = []
        for kind, name in zip(('wheel', 'sdist'), ARCHIVES, strict=True):
            junit = packed.read(kind + '.xml')
            verify_suite(junit)
            cases = {(c.get('classname'), c.get('name')) for c in ET.fromstring(junit).iter('testcase')}
            catalog_tests = {test for cls, test in cases if 'test_language_parts' in cls.split('.')}
            require(CATALOG_TESTS <= catalog_tests, 'missing installed language catalog tests')
            suites.append(cases)
            data = packed.read('dist/' + name)
            receipt = json.loads(packed.read(kind + '-package.json'))
            require(receipt['source_manifest_sha256'] == sha(manifest) and receipt['files'] == len(source['files'])
                    and 'uchc-parts' in receipt['console_scripts'], 'installed runtime or catalog CLI differs')
            require(sha(data) == rec['archives'][name] and
                    (receipt['status'], receipt['artifact'], receipt['version'], receipt['artifact_sha256']) ==
                    ('passed', name, VERSION, rec['archives'][name]), 'unverified archive installation')
            (folder / name).write_bytes(data)
        require(suites[0] == suites[1], 'wheel and sdist exercised different tests')
    (folder / LOCK.name).write_bytes(LOCK.read_bytes())
    (folder / SUMS).write_text(''.join(f'{digest(folder / n)}  {n}\n' for n in NAMES[:-1]), encoding='ascii')


def metadata(rec):
    return {'tag_name': TAG, 'name': 'UCHC ' + VERSION, 'target_commitish': rec['source'],
            'prerelease': True, 'make_latest': 'false',
            'body': ('Enumerable spellings, lexical families and external declarations for C, C++, Fortran, '
                     'Java, Python, Ruby, Rust and TypeScript. Installed catalog entries reopen their native '
                     'UCHC constructions. '
                     f'Package source {rec["source"]}. Evidence SHA-256 {rec["evidence_sha256"]}.')}


def identity(rec, release):
    expected = metadata(rec)
    require(type(release['id']) is int and release['id'] > 0 and
            release['author']['login'] == 'github-actions[bot]' and
            all(release[k] == expected[k] for k in ('name', 'target_commitish', 'body', 'prerelease')),
            'release ownership, title, source or evidence differs')
    tag = release['tag_name']
    require(tag == TAG or (release['draft'] and tag.startswith('untagged-')),
            'release points at another tag')
    return release


def tag_check(rec, allow_missing):
    verify_tag({'publication': {'repository': REPO}, 'tag': TAG,
                'source': {'commit': rec['source']}}, allow_missing=allow_missing)


def retrieve(rec, folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = f'repos/{REPO}/actions/artifacts/{rec["artifact_id"]}'
    artifact = optional_api(path)
    if artifact and not artifact['expired']:
        verify_run(rec, gh_json(f'repos/{REPO}/actions/runs/{rec["run_id"]}'), artifact)
        with (folder / EVIDENCE).open('wb') as output:
            subprocess.run(['gh', 'api', path + '/zip'], stdout=output, check=True)
    else:
        with urlopen(f'https://api.github.com/{RELEASES}/tags/{TAG}', timeout=30) as response:
            release = identity(rec, json.load(response))
        require(release['draft'] is False, 'expected published evidence')
        tag_check(rec, False)
        matches = [a for a in release['assets'] if a['name'] == EVIDENCE]
        require(len(matches) == 1 and matches[0]['digest'] == 'sha256:' + rec['evidence_sha256'],
                'published evidence digest differs')
        download_asset(matches[0], folder / EVIDENCE)
    unpack(rec, folder)


def api_write(method, path, data):
    result = subprocess.check_output(['gh', 'api', '--method', method, path, '--input', '-'],
                                     input=json.dumps(data), text=True)
    return json.loads(result)


def find_release(rec):
    # REST tag lookup omits some drafts. Cross-check the authenticated listing
    # with GitHub's GraphQL resolver for releases with pending tags.
    pages = json.loads(subprocess.check_output(['gh', 'api', '--paginate', '--slurp',
                       RELEASES + '?per_page=100'], text=True))
    matches = {r['id']: identity(rec, r) for page in pages for r in page
               if r['tag_name'] == TAG or r['name'] == metadata(rec)['name']}
    query = ('query($owner:String!,$repo:String!,$tag:String!){repository(owner:$owner,name:$repo)'
             '{release(tagName:$tag){databaseId}}}')
    owner, repo = REPO.split('/')
    data = json.loads(subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query,
                      '-f', 'owner=' + owner, '-f', 'repo=' + repo, '-f', 'tag=' + TAG], text=True))
    alias = data['data']['repository']['release']
    if alias:
        release_id = alias['databaseId']
        require(type(release_id) is int and release_id > 0, 'invalid pending release ID')
        release = identity(rec, gh_json(f'{RELEASES}/{release_id}'))
        require(release['id'] == release_id, 'pending release ID differs')
        matches[release_id] = release
    require(len(matches) <= 1, 'conflicting release identities')
    return next(iter(matches.values()), None)


def get_release(rec, lock_added):
    # A retry can follow a transient failure even before a draft was created.
    # Only the original lock-adding push may initiate one, and the run is
    # serialized across attempts. Recheck both indexes before a retry creates.
    release = find_release(rec)
    if release:
        return release
    require(lock_added, 'release absent outside the original lock-adding push')
    if os.environ['GITHUB_RUN_ATTEMPT'] != '1':
        for delay in (2, 4, 8):
            time.sleep(delay)
            release = find_release(rec)
            if release:
                return release
    require(optional_api(f'repos/{REPO}/git/ref/tags/{TAG}') is None, 'existing tag has no recognized release')
    return identity(rec, api_write('POST', RELEASES, dict(metadata(rec), draft=True)))


def upload(release_id, asset):
    path = f'https://uploads.github.com/{RELEASES}/{release_id}/assets'
    req = Request(path + '?' + urlencode({'name': asset.name}), data=asset.read_bytes(),
                  headers={'Content-Type': 'application/octet-stream'}, method='POST')
    req.add_unredirected_header('Authorization', 'Bearer ' + os.environ['GH_TOKEN'])
    with urlopen(req, timeout=90) as response:
        row = json.load(response)
    require(row['name'] == asset.name and row['state'] == 'uploaded'
            and row['digest'] == 'sha256:' + digest(asset), 'uploaded bytes differ')


def lanes(head, names):
    policy = {'publication': {'workflow': WORKFLOW, 'required_workflows':
              ['.github/workflows/' + name + '.yml' for name in names]}}
    while True:
        pending, _ = workflow_state(policy, workflow_runs(REPO, head), head)
        if not pending:
            return
        print('Waiting for ' + ', '.join(pending), flush=True)
        time.sleep(15)


def prerequisites(rec):
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run(['git', 'merge-base', '--is-ancestor', rec['source'], head], check=True)
    event = read_json(Path(os.environ['GITHUB_EVENT_PATH']))
    before = event['before']
    require(event['ref'] == 'refs/heads/main' and event['after'] == head and exact_hex(before, 40)
            and before != '0' * 40, 'unexpected publishing event')
    changes = subprocess.check_output(['git', 'diff', '--name-status', before, head], text=True)
    changes = {path: status for status, path in (line.split('\t') for line in changes.splitlines())}
    require(set(changes) <= {WORKFLOW, TOOL, TEST, str(LOCK)} and
            set(changes) & {WORKFLOW, TOOL, str(LOCK)}, 'unexpected publishing diff')
    require(changes.get(str(LOCK)) in (None, 'A'), 'release lock already recorded')
    lanes(rec['source'], SOURCE_LANES)
    names = ['package-completeness', 'unicode-recursive']
    if TOOL in changes:
        names.append('english-full-corpus')
    lanes(head, names)
    return changes.get(str(LOCK)) == 'A'


def public_download(asset, destination):
    url = f'https://github.com/{REPO}/releases/download/{TAG}/{destination.name}'
    require(asset['browser_download_url'] == url, 'unexpected public asset URL')
    for attempt in range(6):
        try:
            with urlopen(url, timeout=90) as src, destination.open('wb') as out:
                shutil.copyfileobj(src, out)
            return
        except HTTPError as error:
            if attempt == 5 or error.code not in (404, 502, 503, 504):
                raise
        except URLError:
            if attempt == 5:
                raise
        time.sleep(2 ** attempt)


def publish(rec, folder):
    lock_added = prerequisites(rec)
    unpack(rec, folder)
    tag_check(rec, True)
    release = get_release(rec, lock_added)
    path = f'{RELEASES}/{release["id"]}'
    release_id = release['id']
    if release['draft']:
        existing = verified_assets(release, folder, NAMES, complete=False)
        for name in NAMES:
            if name not in existing:
                upload(release_id, folder / name)
        for attempt in range(6):
            staged = identity(rec, gh_json(path))
            require(staged['draft'] and staged['id'] == release_id, 'draft changed during upload')
            if verified_assets(staged, folder, NAMES, complete=False) == set(NAMES):
                break
            if attempt == 5:
                raise ValueError('draft is missing verified assets')
            time.sleep(2 ** attempt)
        tag_check(rec, True)
        release = identity(rec, api_write('PATCH', path, dict(metadata(rec), draft=False)))
    require(release['id'] == release_id and release['draft'] is False, 'expected published release')
    for attempt in range(6):
        public = optional_api(f'{RELEASES}/tags/{TAG}')
        if public is not None:
            require(identity(rec, public)['id'] == release_id and public['draft'] is False,
                    'published release ID differs')
            if optional_api(f'repos/{REPO}/git/ref/tags/{TAG}') is not None:
                break
        if attempt == 5:
            raise ValueError('public release and tag did not become visible')
        time.sleep(2 ** attempt)
    tag_check(rec, False)
    verified_assets(public, folder, NAMES, complete=True)
    downloaded = folder / 'redownloaded'
    downloaded.mkdir(exist_ok=True)
    for asset in public['assets']:
        dest = downloaded / asset['name']
        public_download(asset, dest)
        require(digest(dest) == digest(folder / asset['name']), 'published bytes differ: ' + asset['name'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('retrieve', 'publish'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    {'retrieve': retrieve, 'publish': publish}[args.command](lock(), args.folder)
