# ratios: loc_comments=209:33 imports_exports=11:11 calls_definitions=84:19
"""UCHC ordinal disc placement. Run `uchc-halving bull` or import construct_text.

Each scalar disc stack carries its ordinal rays and its exact recursive
additive resultant. Completed words retain their interiors.
"""
# === CONTRACTS ===
# id: uchc_recursive_halving
#   given: an ordered nonempty sequence of scalar or closed participants and exact frame radius R
#   then: zero-based occurrence i has radius R/2**(n-i), with recoverable order and interiors
# id: uchc_recursive_additive_result
#   given: a scalar word or a sequence of completed children
#   then: the same object carries a placed endpoint and an additive resultant, both derived from geometry
# id: uchc_named_angular_carrier
#   given: a domain supplies a frozen clockwise registry with SPACE at zero
#   then: bind the native UCNS Carrier before scalar admission and isolate its classes and archives
# === END CONTRACTS ===
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, distribution
import json
from math import gcd
from pathlib import Path
import sys
from threading import Lock
from types import ModuleType

PROFILE = 'uchc.ordinal-halving/1'

UCNS_COMMIT = '71bd38aec68d705d8f7b7edfaa3104c5c0191e45'
NATIVE_SOURCES = {
    'ordinal_affixiation': 'fa203f7d88883fa2f70058c7d6f999e6d90342041e9b6d4f938e58c9ba23c308',
    'scalar_bearing': 'e2f31f51676974b1d40379c7ff211926c86d9d6a9f37bd8c36c14dff17215013',
    'direct_mobius': 'd8d1360c753dac7431071e007c5105a21b5396dd9e2f7e5ba4089d99e056a5bf',
    'origin_lines': '04ff13fa2f5b1b82844ec87b5f9b3fb666b83887375045d5a171b73e82777444',
    'attachment_stack': '759cced147be8e7d701ff8556313f1009b6f23e4c56ccc2244b44ed77ef236aa',
    'attachment_codec': '788ba35df6f6702d4faea0a169febbb9fdfd81419960456a1a021ed5aa6e7bc3',
}
_NATIVE_LOAD_LOCK = Lock()


@dataclass(frozen=True)
class BearingProfile:
    """Domain inputs for a private instance of the verified UCNS stack."""
    identifier: str
    title: str
    corpus: str
    inventory_sha256: str
    clockwise: tuple[str, ...]

    def describe(self):
        return {'profile': self.identifier, 'name': self.title, 'corpus': self.corpus,
                'inventory_sha256': self.inventory_sha256,
                'clockwise_utf8_sha256': sha256(''.join(self.clockwise).encode()).hexdigest(),
                'positions': len(self.clockwise), 'outside': 'unicode-scalar'}


def _bind_carrier(package, module, profile):
    """Link a profile-local bearing provider before the native stack imports it."""
    raw = module.unicode_scalar_turn
    carrier = package.ordinal_affixiation.Carrier(profile.clockwise, profile.identifier)
    if carrier.identities[0] != ' ':
        raise ValueError('SPACE_ORIGIN_REQUIRED')
    if gcd(len(carrier.identities), module.UNICODE_SCALAR_MODULUS) != 1:
        raise ValueError('CARRIER_AND_SCALAR_GRIDS_MUST_ONLY_SHARE_SPACE')
    for character in carrier.identities:
        module.scalar_value(character)
    members = frozenset(carrier.identities)

    def turn(character):
        module.scalar_value(character)
        return carrier.turn(character) if character in members else raw(character)

    # Only this fresh, private namespace receives the registry. Both branches
    # use the pinned UCNS producer. Never change the shared Unicode instance.
    raw_inverse = module.scalar_from_turn
    by_turn = {carrier.turn(c): c for c in carrier.identities}

    def inverse(angle):
        # The two exact grids intersect only at SPACE. Reject old bearings
        # for reassigned members so that admitted turns have one inverse.
        if not isinstance(angle, module.Fraction):
            raise ValueError('exact turn required')
        angle %= 1
        if angle in by_turn:
            return by_turn[angle]
        character = raw_inverse(angle)
        if character in members:
            raise ValueError('SCALAR_BEARING_REASSIGNED')
        return character

    module.scalar_from_turn = inverse
    module.unicode_scalar_turn = turn
    package.carrier = carrier


@lru_cache(maxsize=None)
def _load_native(sources: tuple, profile=None) -> ModuleType:
    # All closure bytes have already been verified; no ambient ucns imports.
    name = "_uchc_halving_native_" + sha256(b''.join(data for _, data in sources)).hexdigest()
    if profile is not None:
        name += '_' + sha256(json.dumps(profile.describe(), sort_keys=True).encode()).hexdigest()
    package = ModuleType(name)
    package.__path__ = []
    sys.modules[name] = package
    try:
        for local_name, source in sources:
            full_name = name + '.' + local_name
            module = ModuleType(full_name)
            module.__file__ = 'src/ucns/' + local_name + '.py'
            module.__package__ = name
            sys.modules[full_name] = module
            exec(compile(source, module.__file__, "exec"), module.__dict__)
            if profile is not None and local_name == 'scalar_bearing':
                _bind_carrier(package, module, profile)
            setattr(package, local_name, module)
    except BaseException:
        for key in tuple(sys.modules):
            if key == name or key.startswith(name + '.'):
                sys.modules.pop(key, None)
        raise
    return package


def _native(ucns_source_root, profile=None):
    if ucns_source_root is None:
        try:
            directory = Path(distribution('ucns').locate_file('ucns'))
        except PackageNotFoundError as exc:
            raise ValueError('Install uchc[halving] or pass ucns_source_root') from exc
    else:
        directory = Path(ucns_source_root) / 'src/ucns'
    sources = []
    for name, expected in NATIVE_SOURCES.items():
        try:
            source = (directory / (name + '.py')).read_bytes()
        except OSError as exc:
            raise ValueError('UCNS_UNICODE_PRODUCER_REQUIRED') from exc
        if sha256(source).hexdigest() != expected:
            raise ValueError("UCNS_UNICODE_PRODUCER_DRIFT")
        sources.append((name, source))
    # lru_cache alone allows concurrent cache misses. Serialize initialization
    # so every returned object belongs to the same native class identities.
    with _NATIVE_LOAD_LOCK:
        return _load_native(tuple(sources), profile)


def authority(*, profile=None):
    result = {'repository': 'The-Interdependency/ucns', 'commit': UCNS_COMMIT,
              'source_sha256s': dict(NATIVE_SOURCES)}
    if profile is not None:
        result['bearing'] = profile.describe()
    return result


def _name(profile):
    return PROFILE if profile is None else profile.identifier


def construct_glyph(character, *, ucns_source_root=None, profile=None):
    """Admit one exact scalar at its selected SPACE-relative bearing."""
    return _native(ucns_source_root, profile).attachment_stack.Scalar(character)


def construct_text(text, *, source='uchc:text', placement_radius=1, ucns_source_root=None, profile=None):
    """Close the supplied scalar occurrences verbatim, including any whitespace."""
    if not isinstance(text, str) or not text:
        raise ValueError('NONEMPTY_TEXT_REQUIRED')
    native = _native(ucns_source_root, profile).attachment_stack
    return native.stack(text, tuple(map(native.Scalar, text)), relation=_name(profile) + ':text',
                        source=source, radius=placement_radius)


def construct_sequence(objects, *, source='uchc:sequence', placement_radius=1,
                       bearing='root-endpoint-v1', ucns_source_root=None, profile=None):
    """Affixiate closed interiors or scalar occurrences at another declared scale."""
    native = _native(ucns_source_root, profile).attachment_stack
    if bearing not in native.POLICIES:
        raise ValueError('UNKNOWN_CLOSED_BEARING')
    if not isinstance(objects, tuple) or not objects:
        raise ValueError('NONEMPTY_IMMUTABLE_PARTICIPANTS_REQUIRED')
    parts = tuple(obj if isinstance(obj, native.Scalar) else native.Closed(obj, bearing)
                  for obj in objects)
    return native.stack('sequence', parts, relation=_name(profile) + ':sequence',
                        source=source, radius=placement_radius)


def resultant(obj, *, ucns_source_root=None, profile=None):
    """Return the exact endpoint expression of a closed stack."""
    if not isinstance(obj, _native(ucns_source_root, profile).attachment_stack.DiskStack):
        raise TypeError('CLOSED_DISC_STACK_REQUIRED')
    return obj.endpoint


def additive_resultant(obj, *, ucns_source_root=None, profile=None):
    """Return the full native vector the object contributes to another addition."""
    if not isinstance(obj, _native(ucns_source_root, profile).attachment_stack.DiskStack):
        raise TypeError('CLOSED_DISC_STACK_REQUIRED')
    return obj.additive_resultant


def read_geometry(products, *, ucns_source_root=None, profile=None):
    """Recover the ordered interior from normalized products alone."""
    lines = _native(ucns_source_root, profile).origin_lines
    return lines.observe(lines.read_products(products))


def closed_record(obj, *, ucns_source_root=None, profile=None):
    """Retain measured local rays and their interiors without a source graph."""
    native = _native(ucns_source_root, profile)
    if not isinstance(obj, native.attachment_stack.DiskStack):
        raise TypeError('CLOSED_DISC_STACK_REQUIRED')
    return {'profile': _name(profile), 'record_version': 3,
            'geometry': native.attachment_codec.export_graph(obj)}


def replay_closed(record, *, ucns_source_root=None, profile=None):
    """Recover ordinal positions by radius and scalar values by local turn."""
    if (type(record) is not dict or set(record) != {'profile', 'record_version', 'geometry'}
            or record['profile'] != _name(profile) or type(record['record_version']) is not int
            or record['record_version'] != 3):
        raise ValueError('HALVING_RECORD_FORMAT_MISMATCH')
    native = _native(ucns_source_root, profile)
    stack = native.attachment_stack

    root = native.attachment_codec.replay_graph(record['geometry'])
    built, todo = {}, [(root, False)]
    while todo:
        frame, ready = todo.pop()
        if id(frame) in built:
            continue
        if not isinstance(frame, stack.DiskStack):
            raise ValueError('ORDINAL_STACK_REQUIRED')
        if not ready:
            todo.append((frame, True))
            todo.extend((p.interior, False) for p in frame.participants if isinstance(p, stack.Closed))
            continue
        if all(isinstance(p, stack.Scalar) for p in frame.participants):
            text = ''.join(stack.recover_scalar_rays(frame.rays))
            built[id(frame)] = stack.stack(text, frame.participants,
                                          relation=_name(profile)+':text', radius=frame.radius)
            continue
        parts = []
        for part in frame.participants:
            if isinstance(part, stack.Scalar):
                parts.append(part)
            elif isinstance(part, stack.Closed):
                parts.append(stack.Closed(built[id(part.interior)], part.bearing))
            else:
                raise ValueError('UNICODE_OPERAND_REQUIRED')
        built[id(frame)] = stack.stack('sequence', tuple(parts), relation=_name(profile)+':sequence',
                                       radius=frame.radius)
    return built[id(root)]


def recover_geometry(geometry, *, ucns_source_root=None, profile=None):
    """Invert normalized products, then verify all rays and motion.

    The root radius is measured separately. Child frames must be unit frames
    using the default root-endpoint binding. A line-only frame cannot reveal
    whether its caller called it a word or a sequence.
    """
    from fractions import Fraction
    native = _native(ucns_source_root, profile)
    lines = native.origin_lines
    stack = native.attachment_stack
    try:
        if type(geometry) is not dict or type(geometry['radius']) is not list:
            raise ValueError('INVALID_FRAME')
        pair = geometry['radius']
        if len(pair) != 2 or any(type(x) is not int or x <= 0 for x in pair):
            raise ValueError('INVALID_RADIUS')
        radius = Fraction(*pair)
        obs = lines.observe(lines.read_products(geometry['origins']))
        work, frames, words = [(obs, False)], [], {}
        while work:
            node, ready = work.pop()
            if node[0] == 'line':
                frames.append(stack.Scalar(lines.character(*node[1:])))
            elif node[0] != 'stack' or not node[1]:
                raise ValueError('NONEMPTY_STACK_REQUIRED')
            elif not ready:
                work.append((node, True))
                work.extend((child, False) for child in reversed(node[1]))
            else:
                n = len(node[1])
                parts = tuple(frames[-n:])
                del frames[-n:]
                opts = dict(ucns_source_root=ucns_source_root, profile=profile,
                            placement_radius=radius if node is obs else 1)
                if all(isinstance(p, stack.Scalar) for p in parts):
                    key = tuple(p.turn for p in parts)
                    if key not in words:
                        words[key] = construct_text(''.join(p.identity for p in parts), **opts)
                    frames.append(words[key])
                else:
                    frames.append(construct_sequence(parts, **opts))
        if len(frames) != 1 or not isinstance(frames[0], stack.DiskStack):
            raise ValueError('ROOT_STACK_REQUIRED')
        result = frames[0]
        if json.dumps(result.record(), sort_keys=True) != json.dumps(geometry, sort_keys=True, allow_nan=False):
            raise ValueError('GEOMETRY_MISMATCH')
        return result
    except (KeyError, TypeError, IndexError, ArithmeticError, AttributeError) as exc:
        raise ValueError('INVALID_GEOMETRY') from exc
