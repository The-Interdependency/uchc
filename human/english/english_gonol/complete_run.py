"""Current native inference: six fields and separate source-whole support."""
# === MODULE_BUILD ===
# id: english_complete_native_run
# module_name: complete_run
# module_kind: experiment
# owner: UCHC
# public_surface: experiment, main
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: complete_native_current_entrypoint
# given: native v3 inputs, declared raw source scope and Boolean policy
# then: retain six independent native five-channel results and separate actual source-whole support before reading answers
# === END CONTRACTS ===
import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import csv
from fractions import Fraction
from functools import lru_cache
from itertools import islice
from hashlib import sha256
import importlib
from io import StringIO
import json
from multiprocessing import get_context
from pathlib import Path
import platform
try:
    import resource
except ImportError:
    resource=None
import shutil
import time

from ucns.normal_grid import centered, sequence, star
from .heat_inference import _outcome, _span_index
from .heat_maps import HeatMaps, _CHANNELS
from .inheritance import METRICS, Policy
from .joint_inference import _jobs, _proposals
from .lexical_grid import surfaces
from .swept_inference import _frames


def _hash(path):
    value=sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def _sources():
    result={}
    for name in ('english_gonol','ucns'):
        # Both distributions may be namespace packages. Bind every actual
        # search root in its import order instead of assuming an __init__.py.
        roots=tuple(Path(p) for p in importlib.import_module(name).__path__)
        for slot,root in enumerate(roots):
            for path in sorted(root.rglob('*')):
                if path.is_file() and path.suffix in ('.py','.json'):
                    result[f'{name}/{slot}/{path.relative_to(root)}']=_hash(path)
    return result


def _policy(value):
    names=set(METRICS) if value=='all' else set() if value=='none' else set(value.split(','))
    if names-set(METRICS):raise ValueError('unknown Boolean metric in policy')
    return Policy(**{name:name in names for name in METRICS})


def _resources(workers,budget,reserve):
    if any(type(x) is not int or x<=0 for x in (workers,budget,reserve)):
        raise ValueError('positive workers and memory budgets required')
    try:
        available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines()
                           if x.startswith('MemAvailable:')))*1024
    except (OSError,StopIteration):available=None
    required=(workers*budget+reserve)*1024**2
    return dict(workers=workers,memory_budget_bytes_per_worker=budget*1024**2,
                memory_reserve_bytes=reserve*1024**2,memory_available_bytes=available,
                memory_required_bytes=required)


def _init(maps,samples,channels,policy,rule,scope_sha256,contexts,fields_root,storage):
    global _maps,_samples,_channels,_policy_value,_rule,_scope_sha256,_contexts,_fields_root
    global _storage
    _maps,_samples,_channels,_policy_value,_rule=maps,samples,channels,policy,rule
    _scope_sha256,_contexts,_fields_root=scope_sha256,contexts,Path(fields_root)
    _storage=storage


def _before_write(size):
    """Budget output bytes only; storage never supplies native admission."""
    consumed,budget,reserve,folder=_storage
    lock=consumed.get_lock();lock.acquire()
    try:
        if consumed.value+size>budget:
            raise RuntimeError('declared cumulative output budget exhausted; incomplete records retained')
        if shutil.disk_usage(folder).free<reserve+size:
            raise RuntimeError('declared disk reserve reached; incomplete records retained')
        # ZIP header rewrites are charged again, conservatively.
        consumed.value+=size
    except BaseException:
        lock.release();raise
    # Keep the free-space check and the actual write in the same critical
    # section. The exporter calls this release even when writing fails.
    return lock.release


def _write_json(path,value):
    payload=(json.dumps(value,separators=(',',':'))+'\n').encode()
    release=_before_write(len(payload))
    try:path.write_bytes(payload)
    finally:release()


def _name(channel):
    return 'historical-sum-of-six' if channel is None else _CHANNELS[channel]


def _worker(item):
    """Compute live fields, export observations, then release each full field."""
    from .complete_inference import candidates, trace
    from .complete_records import record_projection, record_source
    from .source_context import comparisons

    index, job = item
    streams = {}
    job_folder = _fields_root / f'job-{index}'
    for channel in _channels:
        name = _name(channel)
        current = candidates(job, _maps, samples=_samples, channel=channel)
        encoded = []
        records = []
        for slot, row in enumerate(current):
            if row is None:
                encoded.append(None)
                records.append(None)
                continue
            evidence = trace(job, _maps, slot, channel=channel)
            if evidence is None:
                raise ValueError('admitted projection lacks live field evidence')
            supported = bool(evidence.supported)
            if row.widths[-1] != float(supported):
                raise ValueError('live primary support differs from native candidate')
            folder = job_folder / 'coordinates' / name / f'proposal-{slot}'
            manifest = record_projection(evidence, folder,before_write=_before_write)
            records.append({
                'proposal': slot,
                'path': str(folder.relative_to(_fields_root)),
                'manifest_sha256': _hash(folder / 'manifest.json'),
                'archive_sha256': manifest['archive']['sha256'],
                'supported': supported,
                'bytes': sum(p.stat().st_size for p in folder.iterdir()),
            })
            encoded.append({
                'available': row.available,
                'nonzero': row.nonzero,
                'widths': [str(value) for value in row.widths],
            })
            del evidence, manifest
        streams[name] = {'channel': channel, 'rows': encoded, 'field_records': records}
        del current

    source_context = None
    if _contexts is not None:
        source_rows = [{'joins': 0, 'supported_joins': 0, 'field_records': []}
                       for _ in job[2]]
        for serial, (slot, evidence) in enumerate(comparisons(job, _contexts)):
            # Existing shared-occurrence support stays separate from every
            # temperature stream. No coordinate-mask reduction enters.
            supported = bool(evidence.field.supported)
            folder = job_folder / 'source-context' / f'join-{serial}'
            manifest = record_source(evidence, folder,before_write=_before_write)
            row = source_rows[slot]
            row['joins'] += 1
            row['supported_joins'] += int(supported)
            row['field_records'].append({
                'proposal': slot,
                'serial': serial,
                'path': str(folder.relative_to(_fields_root)),
                'manifest_sha256': _hash(folder / 'manifest.json'),
                'archive_sha256': manifest['archive']['sha256'],
                'supported': supported,
                'bytes': sum(p.stat().st_size for p in folder.iterdir()),
            })
            del evidence, manifest
        source_context = source_rows
    return {'index': index, 'streams': streams, 'source_context': source_context,
            'scope_sha256': _scope_sha256}


def _projection_record(record,index,job,scope_sha256,policy,rule):
    """Validate a freshly returned geometric observation before recording it."""
    from .complete_inference import NAMES
    if (type(record) is not dict or set(record)!= {'index','rows','scope_sha256'} or
            type(record['index']) is not int or record['index']!=index or
            record['scope_sha256']!=scope_sha256 or type(record['rows']) is not list or
            len(record['rows'])!=len(job[2])):
        raise ValueError('fresh observation does not match the declared native scope')
    required=sum(1<<i for i,name in enumerate(METRICS) if getattr(policy,name))
    all_bits=(1<<len(METRICS))-1;accepted=[]
    eligible=bool(job[5] or job[6])
    for slot,row in enumerate(record['rows']):
        if (row is None)==eligible:raise ValueError('checkpoint eligibility differs from native operands')
        if row is None:continue
        if (type(row) is not dict or set(row)!= {'available','nonzero','widths'} or
                any(type(row[k]) is not int or not 0<=row[k]<=all_bits for k in ('available','nonzero')) or
                row['nonzero']&row['available']!=row['nonzero'] or type(row['widths']) is not list or
                len(row['widths'])!=len(NAMES) or any(type(x) is not str for x in row['widths'])):
            raise ValueError('invalid native checkpoint row')
        try:widths=tuple(Fraction(x) for x in row['widths'])
        except (ValueError,ZeroDivisionError) as error:raise ValueError('invalid checkpoint width') from error
        if any(not 0<=x<=1 for x in widths) or widths[-1] not in (0,1):
            raise ValueError('checkpoint support differs from the declared width/static layout')
        if widths[-1]>0 and row[rule]&required==required:accepted.append(slot)
    return accepted


def _checkpoint(record,index,job,scope_sha256,policy,rule,channels,coupled):
    """Keep coordinate admissions and actual source coupling separate."""
    names=tuple(_name(c) for c in channels)
    if (type(record) is not dict or set(record)!= {'index','streams','source_context','scope_sha256'} or
            type(record['index']) is not int or record['index']!=index or
            record['scope_sha256']!=scope_sha256 or type(record['streams']) is not dict or
            tuple(record['streams'])!=names):
        raise ValueError('fresh structured observation differs from declared scope')
    admitted={}
    for channel,name in zip(channels,names,strict=True):
        stream=record['streams'][name]
        if (set(stream)!= {'channel','rows','field_records'} or stream['channel']!=channel or
                len(stream['field_records'])!=len(job[2])):
            raise ValueError('native coordinate field stream is incomplete')
        raw=dict(index=index,rows=stream['rows'],scope_sha256=scope_sha256)
        admitted[name]=_projection_record(raw,index,job,scope_sha256,policy,rule)
        for row,field in zip(stream['rows'],stream['field_records'],strict=True):
            if row is None:
                if field is not None:raise ValueError('absent native field has an export')
            elif field is None or type(field.get('supported')) is not bool or field['supported']!=(Fraction(row['widths'][-1])>0):
                raise ValueError('exported field differs from live coordinate support')
    source=record['source_context']
    if coupled:
        if type(source) is not list or len(source)!=len(job[2]):raise ValueError('missing source-context result')
        accepted=[]
        for slot,row in enumerate(source):
            if (set(row)!= {'joins','supported_joins','field_records'} or
                    type(row['joins']) is not int or type(row['supported_joins']) is not int or
                    not 0<=row['supported_joins']<=row['joins'] or len(row['field_records'])!=row['joins'] or
                    any(type(f.get('supported')) is not bool for f in row['field_records']) or
                    row['supported_joins']!=sum(f['supported'] for f in row['field_records'])):
                raise ValueError('invalid actual source-context observation')
            if row['supported_joins']>0:accepted.append(slot)
        admitted['source_context']=accepted
    elif source is not None:raise ValueError('undeclared source coupling')
    return admitted


def _size(frame):
    return sum(bool(s.radius)+(_size(s.interior) if s.interior else 0) for s in frame)


@lru_cache(maxsize=512)
def _geometry_size(frame):
    from ucns.normal_grid import normal_vectors
    dimensions=2+len({key for vector in normal_vectors(frame) for key in vector})
    return _size(frame),dimensions


def _largest(selected,proposals):
    result=None
    for index in selected:
        center,siblings,pool,left,right,*_=proposals[index]
        if not pool or not (proposals[index][5] or proposals[index][6]):continue
        for slot,candidate in enumerate(pool):
            root=centered(center,star((*siblings,sequence((*left,candidate,*right)))))
            packets,dimensions=_geometry_size(root)
            # Engineering admission estimate for retained clouds, maps and
            # one export snapshot; measured RSS remains a separate gate.
            estimate=16*(3*packets)*(1+3*dimensions)*16+64*1024**2
            entry=dict(index=index,slot=slot,packets=packets,dimensions=dimensions,
                       estimated_peak_bytes=estimate)
            if result is None or estimate>result['estimated_peak_bytes']:result=entry
    if result is None:raise ValueError('scope has no eligible native comparison')
    return result


def _source_plan(selected,proposals,contexts):
    """Count real incidences and size both complete wholes without a readout."""
    if contexts is None:return dict(joins=0,largest=None)
    from .source_context import _closed,_wholes
    count=0;largest=None
    for index in selected:
        job=proposals[index]
        if not job[5] and not job[6]:continue
        for slot,(_,whole,placements) in enumerate(_wholes(job)):
            right_packets,right_dim=_geometry_size(whole)
            for _,participant in _closed(whole):
                shared_packets,shared_dim=_geometry_size(participant)
                for occurrence in contexts.get(participant,()):
                    left_packets,left_dim=_geometry_size(occurrence.record.geometry)
                    count+=len(placements)
                    packets=left_packets+right_packets-shared_packets
                    dimensions=left_dim+right_dim+shared_dim
                    estimate=256*(packets*dimensions+dimensions**2)+64*1024**2
                    entry=dict(index=index,slot=slot,packets=packets,dimensions=dimensions,
                        source_dimensions=left_dim,lexical_dimensions=right_dim,
                        shared_dimensions=shared_dim,estimated_peak_bytes=estimate)
                    if largest is None or estimate>largest['estimated_peak_bytes']:largest=entry
    return dict(joins=count,largest=largest)


def experiment(database,folder,workers=1,*,output=None,scope='owners',job_limit=None,job_index=None,
               rule='available',policy='all',heat='all',samples=128,run=False,
               ewt=None,gum=None,records_per_corpus=None,
               memory_budget_mib_per_worker=3072,memory_reserve_mib=1024,
               output_budget_mib=2048,disk_reserve_mib=1024):
    """Preflight by default; --run requires the same declared, measured scope.

    Every selected job keeps its complete original proposal pool. ``owners``
    takes the earliest eligible gap per owner/shift; ``all`` retains every job.
    The historical experiment API remains in swept_inference.experiment.
    """
    from .complete_inference import NAMES
    if scope not in ('owners','all') or rule not in ('available','nonzero'):
        raise ValueError('invalid scope or Boolean rule')
    if heat not in ('all','sum',*_CHANNELS):raise ValueError('invalid temperature profile')
    coupled=heat=='all'
    if coupled:
        if ewt is None or gum is None or type(records_per_corpus) is not int or records_per_corpus<=0:
            raise ValueError('current structured profile requires raw --ewt, --gum and positive --records-per-corpus')
    elif any(x is not None for x in (ewt,gum,records_per_corpus)):
        raise ValueError('raw source coupling belongs to the all-coordinate structured profile')
    if type(samples) is not int or samples<2 or samples%2:raise ValueError('positive even sample count required')
    if job_limit is not None and (type(job_limit) is not int or job_limit<=0):raise ValueError('positive job limit required')
    if job_index is not None and (type(job_index) is not int or job_index<0):raise ValueError('nonnegative original job index required')
    if job_index is not None and job_limit is not None:raise ValueError('choose an original job index or a prefix limit')
    permissions=_policy(policy)
    if any(type(x) is not int or x<=0 for x in (output_budget_mib,disk_reserve_mib)):
        raise ValueError('positive cumulative output budget and disk reserve required')
    channels=tuple(range(6)) if coupled else (None if heat=='sum' else _CHANNELS.index(heat),)
    facts=_resources(workers,memory_budget_mib_per_worker,memory_reserve_mib)
    if facts['memory_available_bytes'] is None or facts['memory_available_bytes']<facts['memory_required_bytes']:
        raise RuntimeError('insufficient or unknown available memory for the declared worker budget')
    database,folder=Path(database),Path(folder)
    output=folder/'complete-native' if output is None else Path(output)
    inputs={'database':_hash(database),**{name:_hash(folder/name) for name in
                                         ('frames.csv','arity.csv','records.csv','runs.csv','glyphs.csv')}}
    if coupled:
        for corpus,source in (('ewt',Path(ewt)),('gum',Path(gum))):
            for split in ('train','dev','test'):
                name=f'en_{corpus}-ud-{split}.conllu';inputs[f'{corpus}/{name}']=_hash(source/name)
    sources=_sources();data=_frames(database,folder);jobs=list(_jobs(data))
    branches={b.interior for _,bs in data.values() for b in bs}
    maps=HeatMaps(folder,{p.interior for b in branches for p in b},branches,{c for c,_ in data.values()})
    lookup=_span_index(folder,((j[2],j[3],j[4]) for _,j in jobs))
    proposals=list(_proposals(jobs,lookup,maps));maps.drop_sequences();del lookup
    if scope=='all':selected=list(range(len(jobs)))
    else:
        first={}
        for i,(label,job) in enumerate(jobs):
            if job[5] or job[6]:first.setdefault((label['target'],label['shift']),i)
        selected=sorted(first.values())
    if job_limit is not None:selected=selected[:job_limit]
    if job_index is not None:
        if job_index not in selected:raise ValueError('original job index is outside the declared scope')
        selected=[job_index]
    if not selected:raise ValueError('scope contains no jobs')
    contexts=None;source_records=()
    if coupled:
        from .source_context import records,index,targets
        first=tuple(islice(records(ewt),records_per_corpus))
        second=tuple(islice(records(gum,written=True),records_per_corpus))
        if len(first)!=records_per_corpus or len(second)!=records_per_corpus:
            raise ValueError('declared raw source record scope is unavailable')
        source_records=(*first,*second)
        needed=frozenset().union(*(targets(proposals[i]) for i in selected))
        contexts=index(source_records,needed)
    largest=_largest(selected,proposals)
    source_plan=_source_plan(selected,proposals,contexts)
    memory_estimates=[largest,*(() if source_plan['largest'] is None else (source_plan['largest'],))]
    if max(x['estimated_peak_bytes'] for x in memory_estimates)>facts['memory_budget_bytes_per_worker']:
        raise RuntimeError('declared memory budget is below the retained-geometry estimate')
    coordinate_records=len(channels)*sum(len(proposals[i][2]) for i in selected if proposals[i][5] or proposals[i][6])
    limits=dict(output_budget_bytes=output_budget_mib*1024**2,disk_reserve_bytes=disk_reserve_mib*1024**2,
                workers=workers,memory_budget_bytes_per_worker=facts['memory_budget_bytes_per_worker'],
                memory_reserve_bytes=facts['memory_reserve_bytes'])
    declared=dict(profile='complete-native-structured/1' if coupled else 'complete-native-projection-control/1',scope=scope,job_limit=job_limit,job_index=job_index,
        jobs=selected,proposals=sum(len(proposals[i][2]) for i in selected),rule=rule,
        policy=[name for name in METRICS if getattr(permissions,name)],
        heat_projection='six-independent-coordinates' if coupled else _name(channels[0]),
        channels=channels,coordinate_streams=[_name(c) for c in channels],samples=samples,modes=NAMES,
        coordinate_support='complete_primary',source_context='shared-occurrence-wholes/1' if coupled else None,
        records_per_corpus=records_per_corpus,source_records=len(source_records),
        source_support='any positive actual joined-whole support' if coupled else None,
        inputs=inputs,sources=sources,python=platform.python_version(),largest=largest,
        source_plan=source_plan,coordinate_records=coordinate_records,resource_limits=limits)
    declared=json.loads(json.dumps(declared))
    if (output/'jobs').exists() and any((output/'jobs').iterdir()):
        raise ValueError('prior results are archives, not inference inputs; choose a fresh output scope')
    if output.exists() and (output/'scope.json').exists():
        if json.loads((output/'scope.json').read_text())!=declared:raise ValueError('existing output scope differs')
    elif output.exists() and any(output.iterdir()):raise ValueError('output directory is not an empty complete-native scope')
    storage=output
    while not storage.exists():storage=storage.parent
    if shutil.disk_usage(storage).free<limits['output_budget_bytes']+limits['disk_reserve_bytes']:
        raise RuntimeError('insufficient storage for the declared output budget and disk reserve')
    output.mkdir(parents=True,exist_ok=True)
    context=get_context('spawn')
    used=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
    storage=(context.Value('Q',used),limits['output_budget_bytes'],limits['disk_reserve_bytes'],output)
    _init(maps,samples,channels,permissions,rule,None,contexts,output/'preflight-fields',storage)
    _write_json(output/'scope.json',declared)
    scope_sha256=_hash(output/'scope.json')
    preflight=output/'preflight.json'
    if not run:
        cases=list(dict.fromkeys((x['index'],x['slot']) for x in memory_estimates))
        start=time.monotonic();projection_bytes=source_bytes=0;case_records=[]
        for serial,(index,slot) in enumerate(cases):
            source=proposals[index]
            sample=(*source[:2],(source[2][slot],),*source[3:8],(source[8][slot],))
            _init(maps,samples,channels,permissions,rule,scope_sha256,contexts,
                  output/'preflight-fields'/f'case-{serial}',storage)
            observed=_worker((index,sample))
            _checkpoint(observed,index,sample,scope_sha256,permissions,rule,channels,coupled)
            fields=[f for row in observed['streams'].values() for f in row['field_records'] if f]
            projection_bytes=max(projection_bytes,*(f['bytes'] for f in fields))
            joined=[] if observed['source_context'] is None else [f for row in observed['source_context'] for f in row['field_records']]
            source_bytes=max(source_bytes,*(f['bytes'] for f in joined)) if joined else source_bytes
            case_records.append(dict(index=index,slot=slot,coordinate_records=len(fields),source_joins=len(joined)))
            del observed,fields,joined
        # A measured engineering estimate, not a storage authority. The shared
        # prewrite guard enforces the exact cumulative byte limit during runs.
        estimate=2*(projection_bytes*coordinate_records+source_bytes*source_plan['joins'])+(len(selected)+1)*1024**2
        record=dict(scope_sha256=scope_sha256,resources=facts,
                    measured_largest_seconds=time.monotonic()-start,
                    max_rss_kib=None if resource is None else resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    preflight_cases=case_records,max_projection_record_bytes=projection_bytes,
                    max_source_record_bytes=source_bytes,estimated_run_output_bytes=estimate,
                    output_bytes_charged=storage[0].value,outcome_run=False)
        peak=record['max_rss_kib']
        record['admitted']=(peak is not None and peak*1024<=facts['memory_budget_bytes_per_worker'] and
                            storage[0].value+estimate<limits['output_budget_bytes'])
        _write_json(preflight,record)
        if not record['admitted']:raise RuntimeError('measured native memory or output estimate exceeds the declared budget')
        return record
    if not preflight.exists():raise ValueError('matching measured preflight required before --run')
    measured=json.loads(preflight.read_text())
    if measured.get('scope_sha256')!=scope_sha256:
        raise ValueError('matching measured preflight required before --run')
    if (not measured.get('admitted') or type(measured.get('max_rss_kib')) is not int or
            measured['max_rss_kib']*1024>facts['memory_budget_bytes_per_worker']):
        raise RuntimeError('measured native peak exceeds the declared worker budget')
    if used+measured['estimated_run_output_bytes']>=limits['output_budget_bytes']:
        raise RuntimeError('measured output estimate exceeds the declared cumulative budget')
    facts=_resources(workers,memory_budget_mib_per_worker,memory_reserve_mib)
    if facts['memory_available_bytes'] is None or facts['memory_available_bytes']<facts['memory_required_bytes']:
        raise RuntimeError('available memory changed before native worker launch')
    _write_json(output/'run-resources.json',facts)
    pending=iter((index,proposals[index]) for index in selected)
    (output/'jobs').mkdir(exist_ok=True)
    fresh={}
    started=time.monotonic()
    observed_joins=0
    with ProcessPoolExecutor(workers,mp_context=context,initializer=_init,
                             initargs=(maps,samples,channels,permissions,rule,scope_sha256,contexts,output/'fields',storage)) as pool:
        active={pool.submit(_worker,item) for item in islice(pending,workers)}
        while active:
            done,active=wait(active,return_when=FIRST_COMPLETED)
            for future in done:
                record=future.result()
                admitted=_checkpoint(record,record['index'],proposals[record['index']],scope_sha256,permissions,rule,channels,coupled)
                fresh[record['index']]=admitted
                if coupled:observed_joins+=sum(row['joins'] for row in record['source_context'])
                path=output/'jobs'/f"{record['index']}.json";temporary=path.with_suffix('.tmp')
                _write_json(temporary,record);temporary.replace(path)
                del record
                item=next(pending,None)
                if item is not None:active.add(pool.submit(_worker,item))
    if observed_joins!=source_plan['joins']:raise ValueError('actual source incidence count differs from declared scope')
    current={'database':_hash(database),**{name:_hash(folder/name) for name in
                    ('frames.csv','arity.csv','records.csv','runs.csv','glyphs.csv')}}
    if coupled:
        for corpus,source in (('ewt',Path(ewt)),('gum',Path(gum))):
            for split in ('train','dev','test'):
                name=f'en_{corpus}-ud-{split}.conllu';current[f'{corpus}/{name}']=_hash(source/name)
    if current!=inputs or _sources()!=sources:raise ValueError('source or input changed during execution; raw checkpoints retained')
    # All predictions exist before the first gold answer is consulted.
    counts=Counter()
    with (output/'trials.jsonl').open('w') as stream:
        for index in selected:
            # Grade the live records from this execution, never reloaded disk
            # support. Prior checkpoint files cannot stand in for geometry.
            admitted=fresh[index];label,_=jobs[index]
            observations={}
            for name,slots in admitted.items():
                accepted=[proposals[index][2][i] for i in slots]
                outcome=_outcome(accepted,label['answer']);counts[label['shift'],name,outcome]+=1
                observations[name]=dict(accepted=[surfaces(x) for x in accepted],outcome=outcome)
            line=json.dumps(dict(**label,index=index,independent_results=observations))+'\n'
            release=_before_write(len(line.encode()))
            try:stream.write(line);stream.flush()
            finally:release()
    with StringIO(newline='') as stream:
        writer=csv.writer(stream);fields=('correct','wrong','ambiguous','absent')
        writer.writerow(('shift','independent_result',*fields))
        for shift in (0,1):
            for name in (*(_name(c) for c in channels),*(('source_context',) if coupled else ())):
                writer.writerow((shift,name,*(counts[shift,name,f] for f in fields)))
        payload=stream.getvalue().encode();release=_before_write(len(payload))
        try:(output/'inference.csv').write_bytes(payload)
        finally:release()
    result=dict(jobs=len(selected),proposals=declared['proposals'],seconds=time.monotonic()-started,
                scope_sha256=_hash(output/'scope.json'),source_and_inputs_unchanged=True,
                heat_projection=declared['heat_projection'],coordinate_streams=declared['coordinate_streams'],
                source_context=declared['source_context'],source_joins=observed_joins,
                output_bytes_charged=storage[0].value,outcome_run=True)
    _write_json(output/'completion.json',result);return result


def add_arguments(parser):
    parser.add_argument('--output',type=Path,help='separate checkpoint directory (default: HEAT/complete-native)')
    parser.add_argument('--scope',choices=('owners','all'),default='owners',help='declared complete proposal scope')
    bounds=parser.add_mutually_exclusive_group()
    bounds.add_argument('--job-limit',type=int,help='explicit prefix limit within the declared scope')
    bounds.add_argument('--job-index',type=int,help='one original job index within the declared scope; retains its entire proposal pool')
    parser.add_argument('--rule',choices=('available','nonzero'),default='available')
    parser.add_argument('--policy',default='all',help='all, none, or comma-separated names of the 14 Boolean conditions')
    parser.add_argument('--heat',choices=('all','sum',*_CHANNELS),default='all',help='all retains six independent fields plus source coupling; sum/single coordinates are explicit projection controls')
    parser.add_argument('--ewt',type=Path,help='raw EWT Conllu folder required by current all-coordinate profile')
    parser.add_argument('--gum',type=Path,help='raw GUM Conllu folder required by current all-coordinate profile')
    parser.add_argument('--records-per-corpus',type=int,help='explicit positive original record scope for each raw source')
    parser.add_argument('--run',action='store_true',help='execute after a matching measured preflight; default only preflights')
    parser.add_argument('--memory-budget-mib-per-worker',type=int,default=3072)
    parser.add_argument('--memory-reserve-mib',type=int,default=1024)
    parser.add_argument('--output-budget-mib',type=int,default=2048,help='cumulative record bytes, including manifests; incomplete output is retained on exhaustion')
    parser.add_argument('--disk-reserve-mib',type=int,default=1024)


def dispatch(args):
    result=experiment(args.database,args.folder,args.workers,output=args.output,scope=args.scope,
        job_limit=args.job_limit,job_index=args.job_index,rule=args.rule,policy=args.policy,heat=args.heat,samples=args.samples,
        run=args.run,ewt=args.ewt,gum=args.gum,records_per_corpus=args.records_per_corpus,
        memory_budget_mib_per_worker=args.memory_budget_mib_per_worker,
        memory_reserve_mib=args.memory_reserve_mib,output_budget_mib=args.output_budget_mib,
        disk_reserve_mib=args.disk_reserve_mib)
    print(json.dumps(result,sort_keys=True));return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path);parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=1);parser.add_argument('--samples',type=int,default=128,help='legacy diagnostic draws; the primary field is static')
    add_arguments(parser);return dispatch(parser.parse_args(argv))


if __name__=='__main__':main()
