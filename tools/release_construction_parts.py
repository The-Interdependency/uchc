# SPDX-License-Identifier: FSL-1.1-ALv2
"""Publish the exact tested a12 archives from the successful package run named in the release lock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

# The workflow invokes this script with -I; resolve only this repository's release helper.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_release_candidate import (digest, exact_hex, gh_json, optional_api, read_json,
                                      require, verify_tag, workflow_runs, workflow_state)

REPO = 'The-Interdependency/uchc'
VERSION = '0.2.0a12'
TAG = 'uchc-v' + VERSION
MANIFEST = Path('releases', TAG + '.json')
ARCHIVES = (f'uchc-{VERSION}-py3-none-any.whl', f'uchc-{VERSION}.tar.gz')
EVIDENCE = TAG + '-source-evidence.zip'
CHECKSUMS = TAG + '.sha256'
PACKAGE = '.github/workflows/package-completeness.yml'
PUBLISHER = '.github/workflows/release-construction-parts.yml'
SOURCE_LANES = ('package-completeness', 'english-full-corpus', 'english-ordinal-geometry',
                'english-recursive-attachment', 'english-structural-profile', 'polyglot-identity',
                'unicode-recursive', 'work-graphs')
PUBLISH_LANES = ('package-completeness', 'unicode-recursive')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lock():
    rec = read_json(MANIFEST)
    require(set(rec) == {'version', 'source', 'run_id', 'run_attempt', 'artifact_id', 'evidence_sha256', 'archives'}
            and rec['version'] == VERSION and exact_hex(rec['source'], 40), 'invalid source or version')
    require(all(type(rec[key]) is int and rec[key] > 0 for key in ('run_id', 'run_attempt', 'artifact_id')),
            'invalid Actions identity')
    require(set(rec['archives']) == set(ARCHIVES)
            and all(exact_hex(val, 64) for val in [rec['evidence_sha256'], *rec['archives'].values()]),
            'both exact package digests and the evidence digest are required')
    return rec


def verify_run(rec, run, artifact):
    require((run['id'], run['run_attempt'], run['head_sha'], run['event'], run['head_branch'],
             run['path'], run['status'], run['conclusion'], run['repository']['full_name']) ==
            (rec['run_id'], rec['run_attempt'], rec['source'], 'push', 'main',
             PACKAGE, 'completed', 'success', REPO), 'wrong or unsuccessful source run')
    origin = artifact['workflow_run']
    require((artifact['id'], artifact['name'], artifact['expired'], artifact['digest'],
             origin['id'], origin['head_sha'], origin['head_branch']) ==
            (rec['artifact_id'], 'uchc-package-completeness', False, 'sha256:' + rec['evidence_sha256'],
             rec['run_id'], rec['source'], 'main'), 'wrong or expired source artifact')


def verify_suite(data):
    root = ET.fromstring(data)
    cases = list(root.iter('testcase'))
    modules = ('test_physical_construction', 'test_ordered_construction', 'test_record_construction')
    require(all(any(module in case.get('classname', '').split('.') for case in cases)
                for module in modules), 'missing installed construction regression suite')
    totals = {key: sum(int(suite.get(key, 0)) for suite in root.iter('testsuite'))
              for key in ('tests', 'skipped', 'errors', 'failures')}
    require(totals == {'tests': len(cases), 'skipped': 0, 'errors': 0, 'failures': 0}
            and all(case.find(name) is None for case in cases for name in ('skipped', 'error', 'failure')),
            'incomplete installed tests')
    return len(cases)


def unpack(rec, dest):
    archive = dest / EVIDENCE
    require(digest(archive) == rec['evidence_sha256'], 'package evidence digest mismatch')
    with zipfile.ZipFile(archive) as packed:
        require(len(packed.namelist()) == len(set(packed.namelist())), 'duplicate evidence member')
        counts = [verify_suite(packed.read(kind + '.xml')) for kind in ('wheel', 'sdist')]
        require(counts[0] == counts[1], 'installed archive test counts differ')
        for kind, name in zip(('wheel', 'sdist'), ARCHIVES, strict=True):
            data = packed.read('dist/' + name)
            receipt = json.loads(packed.read(kind + '-package.json'))
            require(sha(data) == rec['archives'][name] and
                    (receipt['artifact_sha256'], receipt['artifact'], receipt['version'], receipt['status']) ==
                    (sha(data), name, VERSION, 'passed'), 'archive differs from the tested installation')
            (dest / name).write_bytes(data)
    (dest / MANIFEST.name).write_bytes(MANIFEST.read_bytes())
    assets = [*ARCHIVES, EVIDENCE, MANIFEST.name]
    (dest / CHECKSUMS).write_text(''.join(f'{digest(dest / n)}  {n}\n' for n in assets), encoding='ascii')


def spec(rec):
    return {'publication': {'repository': REPO}, 'source': {'commit': rec['source']}, 'tag': TAG}


def release_by_tag():
    endpoint = f'repos/{REPO}/releases'
    release = optional_api(endpoint + '/tags/' + TAG)
    if release is None:
        # The public tag lookup can omit a draft created by an interrupted job.
        drafts = json.loads(subprocess.check_output([
            'gh', 'api', '--paginate', '--slurp', endpoint + '?per_page=100'], text=True))
        matching = [item for page in drafts for item in page if item['tag_name'] == TAG]
        require(len(matching) <= 1, 'conflicting drafts for the release tag')
        if matching:
            release = gh_json(endpoint + '/' + str(matching[0]['id']))
    return release


def retrieve(rec, dest):
    dest.mkdir(parents=True, exist_ok=True)
    release = release_by_tag()
    verify_tag(spec(rec), allow_missing=release is None or release['draft'])
    if release is None or release['draft']:
        url = f'repos/{REPO}/actions'
        run = gh_json(f"{url}/runs/{rec['run_id']}")
        artifact = gh_json(f"{url}/artifacts/{rec['artifact_id']}")
        verify_run(rec, run, artifact)
        with (dest / EVIDENCE).open('wb') as out:
            subprocess.run(['gh', 'api', f"{url}/artifacts/{rec['artifact_id']}/zip"], stdout=out, check=True)
    else:
        subprocess.run(['gh', 'release', 'download', TAG, '--repo', REPO, '--pattern', EVIDENCE,
                        '--dir', str(dest)], check=True)
    unpack(rec, dest)


def check_lanes(head, names):
    lanes = ['.github/workflows/' + name + '.yml' for name in names]
    policy = {'publication': {'workflow': PUBLISHER, 'required_workflows': lanes}}
    while True:
        pending, passed = workflow_state(policy, workflow_runs(REPO, head), head)
        if not pending:
            return passed
        print('Waiting for', ', '.join(pending), flush=True)
        time.sleep(15)


def publishing_lanes(event, head):
    before = event['before']
    require(event['ref'] == 'refs/heads/main' and event['after'] == head
            and exact_hex(before, 40) and before != '0' * 40, 'unexpected publishing push')
    changed = set(subprocess.check_output(['git', 'diff', '--name-only', before, head], text=True).splitlines())
    expected = {MANIFEST.as_posix(), PUBLISHER, 'tools/release_construction_parts.py',
                'tools/verify_construction_consumer.py', 'tests/test_construction_release.py'}
    require(MANIFEST.as_posix() in changed and changed <= expected, 'unexpected release change set')
    return (*PUBLISH_LANES, 'english-full-corpus') if any(p.startswith('tools/') for p in changed) else PUBLISH_LANES


def verified_assets(release, dest, names, *, complete):
    assets = {item['name']: item for item in release['assets']}
    require(len(assets) == len(release['assets']) and assets.keys() <= set(names),
            'unexpected or repeated release assets')
    for name, item in assets.items():
        require(item['state'] == 'uploaded' and item['digest'] == 'sha256:' + digest(dest / name),
                'existing release asset differs: ' + name)
    if complete:
        require(assets.keys() == set(names), 'incomplete release assets')
    return assets.keys()


def publish(rec, dest):
    # On every retry, verify the live prerequisite states before exposing any bytes.
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run(['git', 'merge-base', '--is-ancestor', rec['source'], head], check=True)
    check_lanes(rec['source'], SOURCE_LANES)
    check_lanes(head, publishing_lanes(read_json(Path(os.environ['GITHUB_EVENT_PATH'])), head))
    unpack(rec, dest)
    names = [*ARCHIVES, EVIDENCE, MANIFEST.name, CHECKSUMS]
    release = release_by_tag()
    verify_tag(spec(rec), allow_missing=release is None or release['draft'])
    notes = ('Language-scoped physical constructions, ordered typed trees and reversible JSON records. '
             f'Package source {rec["source"]}. Evidence SHA-256 {rec["evidence_sha256"]}.')
    if release is None:
        subprocess.run(['gh', 'release', 'create', TAG, '--draft', '--repo', REPO,
                        '--target', rec['source'], '--prerelease', '--latest=false',
                        '--title', 'UCHC ' + VERSION, '--notes', notes], check=True)
        release = release_by_tag()
        require(release is not None, 'cannot identify the release draft')
    if release['draft']:
        require(release['tag_name'] == TAG and release['prerelease'] and release['body'] == notes
                and release['target_commitish'] == rec['source'], 'unexpected existing release draft')
        present = verified_assets(release, dest, names, complete=False)
        for name in names:
            if name not in present:
                subprocess.run(['gh', 'release', 'upload', TAG, str(dest / name), '--repo', REPO], check=True)
        staged = gh_json(f"repos/{REPO}/releases/{release['id']}")
        require(staged['draft'] and staged['target_commitish'] == rec['source'] and staged['body'] == notes,
                'release draft changed during upload')
        verified_assets(staged, dest, names, complete=True)
        # GitHub creates the tag at the declared source when it publishes the draft.
        subprocess.run(['gh', 'release', 'edit', TAG, '--repo', REPO, '--draft=false', '--prerelease', '--latest=false'],
                       check=True)
        release = gh_json(f'repos/{REPO}/releases/tags/{TAG}')
    require(release['tag_name'] == TAG and release['prerelease'] and not release['draft'],
            'existing release identity differs')
    verify_tag(spec(rec), allow_missing=False)
    verified_assets(release, dest, names, complete=True)
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['gh', 'release', 'download', TAG, '--repo', REPO, '--dir', folder], check=True)
        for name in names:
            require(digest(Path(folder) / name) == digest(dest / name), 'published bytes differ: ' + name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('retrieve', 'publish'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    {'retrieve': retrieve, 'publish': publish}[args.command](lock(), args.folder)
