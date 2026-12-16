"""Build the language-scoped spelling inventory from the exact upstream sources.

Run with --cache-dir DIR to fetch missing pinned bytes, --offline to disallow
network, and --check to verify checked-in output. No parser is used at runtime.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'shared/uchc_construction/data/parts'
PINS = Path(__file__).with_name('language_part_sources.json')
WITNESSES = Path(__file__).with_name('language_part_witnesses.json')
sys.path.insert(0, str(ROOT / 'shared'))
from uchc_construction import SUPPORTED_LANGUAGES, spelling_slots  # noqa: E402
from uchc_halving import archive_key  # noqa: E402


def retrieve(language, pin, asset, cache, offline):
    """The cache layout also accepts content-pinned Stack grammar caches."""
    relative = 'grammar.json' if asset['path'] == pin['path'] else asset['path']
    path = cache / (language + '-' + pin['commit']) / relative
    if path.is_file():
        content = path.read_bytes()
    else:
        if offline:
            raise ValueError(f'{language}: missing offline artifact {path}')
        repo = pin['repository'].removeprefix('https://github.com/')
        url = f"https://raw.githubusercontent.com/{repo}/{pin['commit']}/{asset['path']}"
        with urlopen(url, timeout=60) as response:
            content = response.read()
    if sha256(content).hexdigest() != asset['sha256']:
        raise ValueError(f'{language}: wrong bytes for {asset["path"]}')
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return content


def pointer(language, path):
    return language + ''.join('/' + str(step).replace('~', '~0').replace('/', '~1') for step in path)


def grammar_units(value, path):
    if isinstance(value, list):
        for i, child in enumerate(value):
            yield from grammar_units(child, (*path, i))
    elif isinstance(value, dict):
        if isinstance(value.get('type'), str):
            yield path, value
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                yield from grammar_units(child, (*path, key))


def c_table(source, declaration, *, required=True):
    match = re.search(r'^' + declaration + r' = \{\n(.*?)^\};', source, flags=re.M | re.S)
    if match is None and required:
        raise ValueError(f'missing generated parser declaration {declaration}')
    return match.group(1) if match else ''


def generated_lexicon(source):
    names = c_table(source, r'static const char \* const ts_symbol_names\[\]')
    # The emitted display names in the eight pinned files use JSON-compatible
    # string escapes and C's escaped question mark (to avoid trigraphs).
    symbols = {key: json.loads(value.replace('\\?', '?')) for key, value in
               re.findall(r'^  \[(\w+)\] = ("(?:[^"\\]|\\.)*"),$', names, re.M)}
    metadata = c_table(source, r'static const TSSymbolMetadata ts_symbol_metadata\[\]')
    entries = re.findall(r'^  \[(\w+)\] = \{(.*?)\n  \},', metadata, re.S | re.M)
    anonymous = {symbols[key] for key, fields in entries
                 if '.visible = true,' in fields and '.named = false,' in fields}
    if not anonymous or len(entries) != len(symbols):
        raise ValueError('incomplete generated parser names or symbol metadata')
    # The enum definition does not use '='.
    enum_match = re.search(r'^enum ts_external_scanner_symbol_identifiers \{\n(.*?)^\};', source, re.M | re.S)
    enum = enum_match.group(1) if enum_match else ''
    ordinals = {key: int(i) for key, i in re.findall(r'(ts_external_token_\w+) = (\d+)', enum)}
    mapping = c_table(source, r'static const TSSymbol ts_external_scanner_symbol_map\[EXTERNAL_TOKEN_COUNT\]', required=False)
    external = {ordinals[key]: (key, target, symbols[target]) for key, target in
                re.findall(r'\[(ts_external_token_\w+)\] = (\w+),', mapping)}
    return anonymous, external


def exact_pattern(pattern, flags):
    """Recover a singleton or a finite product of ASCII case pairs without guessing regex semantics."""
    if flags or not pattern:
        return None
    i, slots = 0, []
    while i < len(pattern):
        match = re.match(r'\[([a-zA-Z])([a-zA-Z])\]', pattern[i:])
        if match and match[1].swapcase() == match[2]:
            slots.append(match[1].lower() + match[1].upper())
            i += len(match[0])
        elif pattern[i] == '\\' and i + 1 < len(pattern) and pattern[i + 1] in r'.^$*+?{}[]()|\/':
            slots.append(pattern[i + 1])
            i += 2
        elif pattern[i] not in '.^$*+?{}[]()|' and pattern[i] != '\\':
            slots.append(pattern[i])
            i += 1
        else:
            return None
    return slots


def family_id(language, kind, recipe):
    raw = json.dumps(recipe, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode('ascii')
    return f'{language}/families/{kind}/{sha256(raw).hexdigest()}'


def build(language, pin, witnesses, cache, offline):
    grammar = json.loads(retrieve(language, pin, pin, cache, offline))
    parser = retrieve(language, pin, pin['parser'], cache, offline).decode('utf-8')
    generated_names, external_names = generated_lexicon(parser)
    license_bytes = retrieve(language, pin, pin['license'], cache, offline)
    if pin['scanner']:
        retrieve(language, pin, pin['scanner'], cache, offline)
    for header in pin['headers']:
        retrieve(language, pin, header, cache, offline)
    parts, patterns, tokens, aliases = (defaultdict(list) for _ in range(4))
    addresses = {}
    # Priority labels in precedences and rule/symbol names are grammar metadata.
    for group in ('rules', 'extras', 'externals', 'reserved'):
        for path, spec in grammar_units(grammar.get(group, []), (group,)):
            kind = spec['type']
            use = {'address': pointer(language, path), 'production': path[1] if group == 'rules' else None,
                   'kind': kind}
            addresses[use['address']] = spec
            if kind == 'STRING' and spec['value']:
                parts[spec['value']].append(use)
            elif kind == 'ALIAS' and not spec['named']:
                # A display name need not be possible input to the aliased
                # production. Keep the source expression, independent of any
                # physical spelling with the same text.
                expression = json.dumps(spec['content'], sort_keys=True, ensure_ascii=False, separators=(',', ':'))
                aliases[(spec['value'], expression)].append(use)
            elif kind == 'PATTERN':
                patterns[(spec['value'], spec.get('flags', ''))].append(use)
            elif kind in ('TOKEN', 'IMMEDIATE_TOKEN'):
                expression = json.dumps(spec['content'], sort_keys=True, ensure_ascii=False, separators=(',', ':'))
                tokens[(kind, expression)].append(use)
    declared_names = parts.keys() | {name for name, _ in aliases}
    if generated_names - declared_names:
        raise ValueError(f'{language}: missing generated anonymous parser names: {sorted(generated_names - declared_names)}')

    families = []
    for (pattern, flags), uses in sorted(patterns.items()):
        family = {'id': family_id(language, 'pattern', [pattern, flags]),
                  'kind': 'pattern', 'pattern': pattern, 'flags': flags, 'uses': uses}
        slots = exact_pattern(pattern, flags)
        if slots is not None:
            # The complete family is the Cartesian product of these slots. Store
            # one real spelling eagerly; case variants need no duplicate frame archive.
            family['choices'] = slots
            representative = ''.join(slot[0] for slot in slots)
            family['representative'] = representative
            for use in uses:
                parts[representative].append(dict(use, kind='pattern-representative'))
        families.append(family)
    for (kind, expression), uses in sorted(tokens.items()):
        recipe = json.loads(expression)
        families.append({'id': family_id(language, kind.lower(), recipe), 'kind': kind.lower(),
                         'expression': recipe, 'uses': uses})

    for (name, expression), uses in sorted(aliases.items()):
        recipe = json.loads(expression)
        families.append({'id': family_id(language, 'anonymous_alias', [name, recipe]),
                         'kind': 'anonymous_alias', 'display_name': name, 'expression': recipe, 'uses': uses})

    external = []
    for i, spec in enumerate(grammar.get('externals', [])):
        name = spec.get('name', spec.get('value'))
        # External enum names describe the scanner interface. A generated
        # parser symbol can have a different display name because of aliasing.
        scanner_enum, symbol, display = external_names[i]
        if spec['type'] == 'SYMBOL' and scanner_enum != 'ts_external_token_' + name:
            raise ValueError(f'{language}: external symbol {name!r} disagrees with scanner enum')
        if spec['type'] == 'STRING' and display != name:
            raise ValueError(f'{language}: external literal {name!r} disagrees with generated parser')
        address = pointer(language, ('externals', i))
        external.append({'id': address, 'name': name, 'kind': spec['type'], 'ordinal': i, 'address': address,
                         'scanner_enum': scanner_enum, 'parser_symbol': symbol, 'parser_display_name': display})
    if len(external_names) != len(external):
        raise ValueError(f'{language}: external declaration count differs')
    witness_ids = set()
    for row in witnesses:
        address = row['address']
        if address not in addresses:
            raise ValueError(f'{language}: unknown witness grammar address {address!r}')
        spelling = row['spelling']
        if not isinstance(spelling, str) or not spelling:
            raise ValueError(f'{language}: empty or invalid source witness spelling')
        witness = row['witness']
        if not witness or witness in witness_ids:
            raise ValueError(f'{language}: missing or duplicate witness ID {witness!r}')
        witness_ids.add(witness)
        raw = row['source'].encode('utf-8')
        start, end = row['span']
        if not (0 <= start < end <= len(raw)) or raw[start:end] != spelling.encode('utf-8'):
            raise ValueError(f'{language}: witness {witness!r} differs from the supplied source span')
        use = {key: val for key, val in row.items() if key != 'spelling'}
        parts[spelling].append(dict(use, kind='source-witness'))

    source = dict(pin)
    source['qualified_visible_anonymous_names'] = sorted(generated_names)
    result = {'schema': 1, 'language': language, 'source': source,
              'parts': [{'spelling': spelling, 'root': archive_key(spelling_slots(language, spelling)), 'uses': uses}
                        for spelling, uses in sorted(parts.items())],
              'families': families, 'externals': external}
    return result, license_bytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache-dir', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    pins = json.loads(PINS.read_bytes())
    witnesses = json.loads(WITNESSES.read_bytes())
    if set(pins) != set(SUPPORTED_LANGUAGES) or set(witnesses) != set(pins):
        raise ValueError('input language inventory differs from the supported languages')
    outputs = {}
    for language, pin in pins.items():
        catalog, license_data = build(language, pin, witnesses[language], args.cache_dir, args.offline)
        data = (json.dumps(catalog, sort_keys=True, ensure_ascii=True, indent=2) + '\n').encode('ascii')
        outputs[DATA / (language + '.json')] = data
        outputs[ROOT / 'LICENSES/language-parts' / (language + '.txt')] = license_data
        print(f'{language}: {len(catalog["parts"])} parts, {len(catalog["families"])} families, '
              f'{len(catalog["externals"])} external declarations', flush=True)
    for path, data in outputs.items():
        if args.check:
            if path.read_bytes() != data:
                raise ValueError(f'distribution data differs: {path}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


if __name__ == '__main__':
    main()
