"""Write complete observed fields; records never authorize inference.

Each call creates a new directory containing ``manifest.json`` and
``arrays.npz``. The JSON object graph preserves exact native frames, paths,
counts, scale phases and construction recipes. Numerical arrays retain their
dtype and shape in a compressed, pickle-free NPZ. Raw five-channel packets are
stored losslessly as coefficients and amplitudes: ``C[n,j,d] = q[n,j]*A[n,d]``.
Opaque runtime context tokens are omitted; their geometric constructions and
maps are retained. This output adapter supplies neither a reader nor admission.
An optional ``before_write(byte_count)`` storage guard runs before each emitted
write. It may return a release callback held until the actual write completes.
JSON uses blocks of at most 64 KiB; rewritten ZIP headers are charged again.
A failed guard leaves partial output without a completed manifest.
"""
# === MODULE_BUILD ===
# id: english_complete_records
# module_name: complete_records
# module_kind: adapter
# summary: Export complete native inference observations without changing admission
# owner: UCHC
# public_surface: record_projection, record_source
# internal_surface: _Record, _GuardedWriter, _write_json, _write, _file_hash
# tests: external bounded export and no-overwrite evidence
# rollout: current structured driver writes observation records
# rollback: omit observation export while retaining live inference
# auth_boundary: none
# storage_boundary: write
# network_boundary: none
# user_data_boundary: write
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: complete_observation_export
# given: a live complete projection or source-context observation and a new directory
# then: preserve its exact native constructions and every numerical array without replacing or recomputing its admission decision
# id: complete_record_boundary
# given: an existing output path or an unsupported payload
# then: refuse without overwriting a prior record or accepting it as inference authority
# === END CONTRACTS ===
from dataclasses import fields, is_dataclass
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from ucns.native_five_field import CHANNELS
from ucns.normal_grid import Spoke


_TYPES = {
    'english_gonol.complete_inference': {'Evidence', 'Context'},
    'english_gonol.source_context': {'ContextEvidence', 'SourceOccurrence', 'SourceRecord'},
    'ucns.native_five_field': {'PacketCloud', 'Observer', 'SpaceJoin', 'Interference', '_SpaceInputs'},
    'ucns.native_observables': {'AffinePlacement'},
    'ucns.affine_join': {'SharedCharts', 'SharedSupport'},
}


class _Record:
    def __init__(self):
        self.objects = {}
        self.arrays = {}
        self.array_metadata = {}
        self.seen = {}

    def value(self, value):
        """Encode only the explicit observational schema; never pickle objects."""
        if value is None or type(value) in (str, bool, int):
            return value
        if isinstance(value, np.generic):
            return self.value(value.item())
        if type(value) is float:
            if not math.isfinite(value):
                raise ValueError('nonfinite observation scalar')
            return value
        if type(value) is Fraction:
            return {'rational': [value.numerator, value.denominator]}
        if isinstance(value, np.ndarray):
            key = ('array', id(value))
            if key not in self.seen:
                if value.dtype.kind not in 'biufc':
                    raise ValueError('numerical observation arrays required')
                name = f'a{len(self.arrays)}'
                self.seen[key] = name
                self.arrays[name] = value
                self.array_metadata[name] = {
                    'dtype': value.dtype.str,
                    'shape': list(value.shape),
                }
            return {'array': self.seen[key]}
        if type(value) is tuple:
            if value and all(type(item) is Spoke for item in value):
                return self.object(value, 'ucns.normal_grid.frame', lambda: {
                    'spokes': [{'turn': self.value(s.turn), 'radius': self.value(s.radius),
                                'interior': self.value(s.interior), 'vector': self.value(s.vector)}
                               for s in value]})
            return {'tuple': [self.value(item) for item in value]}
        if type(value) is list:
            return [self.value(item) for item in value]
        cls = type(value)
        if is_dataclass(value) and cls.__name__ in _TYPES.get(cls.__module__, ()):
            return self.object(value, f'{cls.__module__}.{cls.__name__}', lambda: {
                field.name: self.value(getattr(value, field.name))
                for field in fields(value) if field.name != 'context'})
        raise TypeError(f'unsupported observation value: {cls.__module__}.{cls.__name__}')

    def object(self, value, kind, members):
        key = ('object', id(value))
        if key not in self.seen:
            name = f'o{len(self.objects)}'
            self.seen[key] = name
            self.objects[name] = {'type': kind}
            self.objects[name]['fields'] = members()
        return {'object': self.seen[key]}


def _file_hash(path):
    digest = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


class _GuardedWriter:
    """Guard actual unbuffered writes; optional release runs after each write."""
    def __init__(self, stream, before_write):
        self.stream = stream
        self.before_write = before_write
        self.failure = None

    def write(self, data):
        if self.failure is not None:
            raise self.failure
        if not data:
            return 0
        try:
            release = self.before_write(len(data)) if self.before_write is not None else None
            if release is not None and not callable(release):
                raise TypeError('before_write must return a release callback or None')
            try:
                view = memoryview(data)
                written = 0
                while written < len(view):
                    count = self.stream.write(view[written:])
                    if count is None or count <= 0:
                        raise OSError('incomplete observation write')
                    written += count
                return written
            finally:
                if release is not None:
                    release()
        except BaseException as error:
            self.failure = error
            raise

    def __getattr__(self, name):
        return getattr(self.stream, name)


def _write_json(manifest, path, before_write):
    encoder = json.JSONEncoder(sort_keys=True, separators=(',', ':'), allow_nan=False)
    pending = bytearray()
    with path.open('xb', buffering=0) as raw:
        stream = _GuardedWriter(raw, before_write)
        for fragment in encoder.iterencode(manifest):
            pending.extend(fragment.encode('utf8'))
            while len(pending) >= 65536:
                stream.write(pending[:65536])
                del pending[:65536]
        pending.extend(b'\n')
        if pending:
            stream.write(pending)


def _write(evidence, folder, *, kind, summary, before_write):
    if before_write is not None and not callable(before_write):
        raise TypeError('before_write must be callable or None')
    record = _Record()
    root = record.value(evidence)
    manifest = {
        'schema': 'uchc.complete-native-observation/1',
        'kind': kind,
        'standing': 'output observation only; no admission or cache-reuse authority',
        'encoding': {
            'objects': 'typed object references preserve shared payloads; occurrence paths retain multiplicity',
            'rational': '[numerator, denominator], exact integers',
            'tuple': 'ordered tuple; an empty interior remains an empty tuple',
            'arrays': 'NPZ named numerical arrays; load with allow_pickle=False',
            'five_channel_packets': 'coefficients[n,j] * amplitudes[n,d], in recorded channel order',
            'omitted': ['opaque runtime context tokens'],
        },
        'channels': list(CHANNELS) if kind == 'temperature-projection' else None,
        'summary': summary,
        'root': root,
        'objects': record.objects,
        'arrays': record.array_metadata,
    }
    # Validate the complete JSON graph before creating an output directory.
    json.dumps(manifest, allow_nan=False)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    archive = folder / 'arrays.npz'
    # Snapshot/compress one array at a time rather than duplicating the whole
    # retained field in memory or expanding all five packet channels.
    with archive.open('xb', buffering=0) as raw:
        with ZipFile(_GuardedWriter(raw, before_write), mode='w',
                     compression=ZIP_DEFLATED, allowZip64=True) as zipped:
            for name, value in record.arrays.items():
                snapshot = np.array(value, copy=True, order='C')
                if not np.isfinite(snapshot).all():
                    raise ValueError('finite numerical observation arrays required')
                record.array_metadata[name]['sha256_c_order_bytes'] = sha256(snapshot).hexdigest()
                with zipped.open(name + '.npy', mode='w', force_zip64=True) as stream:
                    np.lib.format.write_array(stream, snapshot, allow_pickle=False)
                del snapshot
    manifest['archive'] = {'path': archive.name, 'sha256': _file_hash(archive),
                           'bytes': archive.stat().st_size}
    # A failed write has no completed manifest. Never overwrite or resume it.
    partial = folder / 'manifest.json.partial'
    _write_json(manifest, partial, before_write)
    (folder / 'manifest.json').hardlink_to(partial)
    partial.unlink()
    return manifest


def record_projection(evidence, folder, *, before_write=None):
    """Store one declared temperature's complete contexts in a new directory.

    ``evidence`` must be a live ``complete_inference.Evidence``. The manifest
    includes source and carried clouds, observers, actual maps, exact recipes,
    raw channel factors, residual/primary fields, masks, energies and margins.
    This exporter neither combines temperature coordinates nor reads records.
    ``before_write(n)`` may refuse before storage, or return a release callback
    called after that unbuffered write. Failure leaves no completed manifest.
    """
    from .complete_inference import Evidence
    if type(evidence) is not Evidence:
        raise TypeError('expected complete projection Evidence')
    return _write(evidence, folder, kind='temperature-projection', before_write=before_write, summary={
        'heat_projection': evidence.heat_projection,
        'channel': evidence.channel,
        'contexts': [{'name': row.name, 'supported': bool(row.field.supported)}
                     for row in evidence.contexts],
    })


def record_source(evidence, folder, *, before_write=None):
    """Store one actual source/lexical shared-occurrence result separately.

    Preserve both complete native wholes, the shared child, every occurrence
    path and source address, attachment/join maps, complete support packets,
    observer and directional readout. Source provenance is not a field weight.
    ``before_write`` has the same storage-only contract as record_projection.
    """
    from .source_context import ContextEvidence
    if type(evidence) is not ContextEvidence:
        raise TypeError('expected source-context ContextEvidence')
    return _write(evidence, folder, kind='source-context-shared-occurrence', before_write=before_write, summary={
        'supported': bool(evidence.field.supported),
        'source_file': evidence.source.record.file,
        'source_line': evidence.source.record.line,
        'source_ordinal': evidence.source.record.ordinal,
    })
