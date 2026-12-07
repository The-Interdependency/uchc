# SPDX-License-Identifier: FSL-1.1-ALv2
"""Publish the exact tested a12 archives from the successful package run named in the release lock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# The workflow invokes this script with -I; resolve only this repository's release helper.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_release_candidate import (digest, exact_hex, gh_json, optional_api, read_json,
                                      require, verify_tag, workflow_runs, workflow_state)

REPO = 'The-Interdependency/uchc'
VERSION = '0.2.0a12'
TAG = 'uchc-v' + VERSION
# GitHub returned this draft for the first publication attempt. Its public tag URL
# was temporary; the numeric resource belongs to exactly this package release.
RELEASE_ID = 472200137
TEMPORARY_TAG = 'untagged-ca57709e01e704611043'
RELEASE_PATH = f'repos/{REPO}/releases/{RELEASE_ID}'
UPLOAD_BASE = f'https://uploads.github.com/{RELEASE_PATH}/assets'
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


def notes(rec):
    return ('Language-scoped physical constructions, ordered typed trees and reversible JSON records. '
            f'Package source {rec["source"]}. Evidence SHA-256 {rec["evidence_sha256"]}.')


def verify_identity(rec, release):
    require(release['id'] == RELEASE_ID and release['name'] == 'UCHC ' + VERSION
            and release['author']['login'] == 'github-actions[bot]'
            and release['target_commitish'] == rec['source'] and release['body'] == notes(rec)
            and release['prerelease'] is True, 'release ID, source, title, author or notes differ')
    tags = (TAG, TEMPORARY_TAG) if release['draft'] else (TAG,)
    require(release['tag_name'] in tags, 'unexpected release tag')
    return release


def release_for_publication(rec):
    # Only the publisher reads the private draft. Look up the existing numeric
    # ID on every retry. No path creates a release or a replacement draft.
    for attempt in range(6):
        release = optional_api(RELEASE_PATH)
        if release is not None:
            return verify_identity(rec, release)
        if attempt < 5:
            time.sleep(2 ** attempt)
    raise ValueError(f'expected existing release ID {RELEASE_ID} is unavailable')


def download_asset(asset, dest):
    require(type(asset['id']) is int and asset['id'] > 0, 'release asset ID missing')
    with dest.open('wb') as out:
        subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream',
                        f"repos/{REPO}/releases/assets/{asset['id']}"], stdout=out, check=True)


def retrieve(rec, dest):
    dest.mkdir(parents=True, exist_ok=True)
    # The qualifying job has actions:read. A private draft cannot be observed
    # with that grant, even when its numeric ID is already known.
    url = f'repos/{REPO}/actions'
    artifact = optional_api(f"{url}/artifacts/{rec['artifact_id']}")
    if artifact is not None and not artifact['expired']:
        run = gh_json(f"{url}/runs/{rec['run_id']}")
        verify_run(rec, run, artifact)
        with (dest / EVIDENCE).open('wb') as out:
            subprocess.run(['gh', 'api', f"{url}/artifacts/{rec['artifact_id']}/zip"], stdout=out, check=True)
    else:
        # On later replays the source CI ZIP can expire. Only a publicly visible
        # tagged release may then supply the same immutable evidence ZIP.
        request = Request(f'https://api.github.com/repos/{REPO}/releases/tags/{TAG}',
                          headers={'Accept': 'application/vnd.github+json'})
        with urlopen(request, timeout=30) as response:
            release = verify_identity(rec, json.load(response))
        require(release['draft'] is False, 'expected public prerelease evidence')
        verify_tag(spec(rec), allow_missing=False)
        matching = [asset for asset in release['assets'] if asset['name'] == EVIDENCE]
        require(len(matching) == 1 and matching[0]['digest'] == 'sha256:' + rec['evidence_sha256'],
                'published source evidence differs')
        download_asset(matching[0], dest / EVIDENCE)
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
    triggers = {MANIFEST.as_posix(), PUBLISHER, 'tools/release_construction_parts.py'}
    require(bool(changed & triggers) and changed <= expected, 'unexpected release change set')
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


def upload_asset(release, path):
    require(release['id'] == RELEASE_ID and release['upload_url'] == UPLOAD_BASE + '{?name,label}',
            'unexpected release upload endpoint')
    request = Request(UPLOAD_BASE + '?' + urlencode({'name': path.name}), method='POST',
                      data=path.read_bytes(), headers={'Content-Type': 'application/octet-stream',
                                                      'Accept': 'application/vnd.github+json'})
    request.add_unredirected_header('Authorization', 'Bearer ' + os.environ['GH_TOKEN'])
    try:
        with urlopen(request, timeout=90) as response:
            asset = json.load(response)
    except HTTPError as exc:
        # A lost response or duplicate POST is never grounds to overwrite an asset.
        details = exc.read().decode('utf-8', errors='replace')
        if exc.code == 422:
            errors = json.loads(details).get('errors', [])
            if any(isinstance(error, dict) and error.get('code') == 'already_exists'
                   and error.get('field') == 'name' for error in errors):
                return  # The read-back below must still verify the existing asset's bytes.
        raise RuntimeError(f'upload {path.name}: HTTP {exc.code}: {details[:1024]}') from exc
    require(asset['name'] == path.name and asset['state'] == 'uploaded'
            and asset['digest'] == 'sha256:' + digest(path), 'uploaded asset identity differs')


def publish_draft(rec, release, dest, names):
    verify_identity(rec, release)
    require(release['draft'] is True, 'draft required')
    present = verified_assets(release, dest, names, complete=False)
    for name in names:
        if name not in present:
            upload_asset(release, dest / name)
    for attempt in range(6):
        staged = release_for_publication(rec)
        require(staged['draft'] is True, 'release draft changed during upload')
        staged_names = verified_assets(staged, dest, names, complete=False)
        if staged_names == set(names):
            break
        if attempt == 5:
            raise ValueError('uploaded release assets are incomplete')
        time.sleep(2 ** attempt)
    verify_tag(spec(rec), allow_missing=True)
    update = {'tag_name': TAG, 'target_commitish': rec['source'], 'draft': False,
              'prerelease': True, 'make_latest': 'false'}
    result = json.loads(subprocess.check_output(['gh', 'api', '--method', 'PATCH', RELEASE_PATH,
                         '--input', '-'], input=json.dumps(update), text=True))
    require(verify_identity(rec, result)['draft'] is False, 'release was not published')
    return result


def verify_public(rec, release, dest, names):
    require(verify_identity(rec, release)['draft'] is False, 'expected public prerelease')
    # The published tag lookup can briefly lag the ID returned by the PATCH.
    for attempt in range(6):
        alias = optional_api(f'repos/{REPO}/releases/tags/{TAG}')
        ref = optional_api(f'repos/{REPO}/git/ref/tags/{TAG}')
        if alias is not None:
            require(alias['id'] == RELEASE_ID, 'public tag points to another release')
            if ref is not None:
                break
        if attempt == 5:
            raise ValueError('public release tag or source ref is unavailable')
        time.sleep(2 ** attempt)
    verify_tag(spec(rec), allow_missing=False)
    verified_assets(release, dest, names, complete=True)
    downloaded = dest / 'redownloaded'
    downloaded.mkdir(exist_ok=True)
    for asset in release['assets']:
        path = downloaded / asset['name']
        download_asset(asset, path)
        require(digest(path) == digest(dest / asset['name']), 'published bytes differ: ' + asset['name'])


def publish(rec, dest):
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    subprocess.run(['git', 'merge-base', '--is-ancestor', rec['source'], head], check=True)
    check_lanes(rec['source'], SOURCE_LANES)
    check_lanes(head, publishing_lanes(read_json(Path(os.environ['GITHUB_EVENT_PATH'])), head))
    unpack(rec, dest)
    names = [*ARCHIVES, EVIDENCE, MANIFEST.name, CHECKSUMS]
    release = release_for_publication(rec)
    verify_tag(spec(rec), allow_missing=release['draft'])
    if release['draft']:
        release = publish_draft(rec, release, dest, names)
    verify_public(rec, release, dest, names)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('retrieve', 'publish'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    {'retrieve': retrieve, 'publish': publish}[args.command](lock(), args.folder)
