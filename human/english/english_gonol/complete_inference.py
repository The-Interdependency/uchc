"""Static five-channel inference for one declared temperature projection.

Full native coordinates survive within each field. Aggregate temperature is the
historical sum of six counts, not a constitutive six-role field.
"""
# === MODULE_BUILD ===
# id: english_complete_native_inference
# module_name: complete_inference
# module_kind: experiment
# owner: UCHC
# public_surface: NAMES, Candidate, Context, Evidence, trace, evaluate_inheritance, candidates, reference_candidates, select, combinations
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: complete_native_english_primary
# given: native masked proposals, attached exposure and three native carriers
# then: place complete occurrence fields in explicit common SPACE geometry and couple five raw channels before support and Boolean admission
# id: complete_native_legacy_preservation
# given: an explicit complete-native evaluation
# then: retain the original seventeen independent widths in their original positions and keep historical default APIs unchanged
# === END CONTRACTS ===
from dataclasses import dataclass
from fractions import Fraction
from types import MappingProxyType

import numpy as np
from ucns.native_five_field import construct, observer, glue_space, interfere, select as subtrees
from ucns.normal_grid import centered, sequence, star

from . import inherited_selection as legacy
from .inheritance import (METRICS, Policy, Occurrence, _pass, _phase, _structure,
                          _local_space, _Intervals)
from .joint_inference import _local_heat
from .lexical_grid import TURNS
from .swept_inference import _evaluate
from .triple_spin import rebuild

NAMES = (*legacy.NAMES, 'complete_primary')
RULES = legacy.RULES
ALL = legacy.ALL
TOLERANCE = Fraction(1, len(TURNS))


def _projection(channel):
    if channel is not None and (type(channel) is not int or not 0 <= channel < 6):
        raise ValueError('invalid heat channel')
    return sum if channel is None else lambda h: h[channel]


def _field(value):
    result = np.stack((value.primary_front, value.primary_back))
    result.setflags(write=False)
    return result


@dataclass(frozen=True, slots=True, eq=False)
class Context:
    name: str
    joined: object
    field: object


@dataclass(frozen=True, slots=True, eq=False)
class Evidence:
    contexts: tuple
    channel: int | None

    @property
    def heat_projection(self):
        return ('historical-sum-of-six' if self.channel is None
                else f'independent-coordinate-{self.channel}')

    @property
    def supported(self):
        return all(row.field.supported for row in self.contexts)

    def context(self, name):
        return next(row for row in self.contexts if row.name == name)


def _join(name, clouds, observers):
    joined = glue_space(clouds, observers)
    return Context(name, joined, interfere(*joined.clouds, observer=joined.observer))


def trace(job, maps, index, *, channel=None):
    """Retain packets, placements and channels for the declared temperature.

    channel=None explicitly selects the historical sum of six exposure counts;
    channel=0..5 selects one independent coordinate. evidence.heat_projection
    records that choice. Neither constructs a joint six-role source field.

    Contexts are window, definition, centered star, endpoint comparison when
    two endpoints exist, and candidate plus endpoints. The latter two select
    actual definition occurrence subtrees; they never splice a proxy sequence.
    Each carrier's actual candidate SPACE is identified isometrically, retaining
    its entire orthogonal complement in a separate coordinate block.
    """
    project = _projection(channel)
    center, siblings, pool, left, right, before, after, exposures, spans = job
    if not before and not after:
        return None
    word = pool[index]
    focus = len(left)
    parts = (*left, word, *right)
    near_parts = (*before, word, *after)
    start = focus-len(before)
    if start < 0 or parts[start:start+len(near_parts)] != near_parts:
        raise ValueError('detached native window')
    endpoints = tuple(i for i in (start, start+len(near_parts)-1) if i != focus)
    near_span, full_span = (project((a,0,0,b,0,0)) for a,b in spans[index])
    context_data = {name: ([], []) for name in ('window','definition','star')}
    if len(endpoints) == 2:
        context_data['comparison'] = ([], [])
    context_data['overlay'] = ([], [])

    for view in range(3):
        def counts(frame, path):
            return tuple(project(h) for h in _local_heat(rebuild(frame,view+3), maps))

        native_parts = tuple(rebuild(p,view) for p in parts)
        body = sequence(native_parts)
        native_center = rebuild(center,view)
        native_siblings = tuple(rebuild(p,view) for p in siblings)
        branches = (*native_siblings,body)
        root = centered(native_center,star(branches))
        # Both native constructors sort stably. Preserve supplied occurrences,
        # including different exposures on geometrically identical siblings.
        order = sorted(range(len(branches)),
                       key=lambda i: centered(native_center,star((branches[i],)))[1])
        active = order.index(len(branches)-1)+1
        root_heat = (project(maps.center(center)),
                     *(project(exposures[i]) if i < len(siblings) else full_span for i in order))
        body_heat = tuple(project(maps.unit(p)) for p in parts)
        body_heat = (*body_heat[:-1],body_heat[-1]+full_span)

        def body_counts(frame, path):
            return body_heat if not path else counts(frame,path)

        def root_counts(frame, path):
            if not path:
                return root_heat
            if path == (active,):
                return body_heat
            local = counts(frame,path)
            # A zero-radius origin has no displacement packet. Its attached
            # center exposure therefore multiplies the intact center field.
            if path[0] == 0:
                return tuple((1+root_heat[0])*(1+h)-1 for h in local)
            return local

        body_cloud = construct(body,counts=body_counts,ray_tolerance=TOLERANCE)
        body_observer = observer(body,(focus,))
        root_cloud = construct(root,counts=root_counts,references={():active},
                               ray_tolerance=TOLERANCE)
        window = sequence(native_parts[start:start+len(near_parts)])
        window_heat = tuple(project(maps.unit(p)) for p in near_parts)
        window_heat = (*window_heat[:-1],window_heat[-1]+near_span)
        window_cloud = construct(window,counts=lambda f,p: window_heat if not p else counts(f,p),
                                 ray_tolerance=TOLERANCE)
        entries = dict(window=(window_cloud,observer(window,(len(before),))),
                       definition=(body_cloud,body_observer),
                       star=(root_cloud,observer(root,(active,focus))))
        if len(endpoints) == 2:
            entries['comparison'] = (subtrees(body_cloud,prefixes=tuple((i,) for i in endpoints)),
                                     body_observer)
        entries['overlay'] = (subtrees(body_cloud,prefixes=tuple((i,) for i in (focus,*endpoints))),
                              body_observer)
        for name,(cloud,value) in entries.items():
            context_data[name][0].append(cloud)
            context_data[name][1].append(value)
    return Evidence(tuple(_join(name,*data) for name,data in context_data.items()),channel)


def _intrinsic(frame, maps, project, slot=None):
    clouds=[]; observers=[]
    for view in range(3):
        native = rebuild(frame,view)
        cloud = construct(native,counts=lambda f,p: tuple(project(h) for h in
                          _local_heat(rebuild(f,view+3),maps)),ray_tolerance=TOLERANCE)
        if slot is not None:
            cloud = subtrees(cloud,prefixes=((slot,),))
        clouds.append(cloud); observers.append(observer(native))
    return _field(_join('local',clouds,observers).field)


def _observations(frame, depth, heat, field, cells):
    local = _structure(frame,depth,native=True)
    if heat is not None:
        local['heat'] = tuple(heat)
    local.update(interference=field,space_support=cells)
    phase = _phase(field)
    if phase is not None:
        local['phase'] = phase
    return local


@dataclass(frozen=True, slots=True)
class Candidate:
    available: int
    nonzero: int
    widths: tuple

    def admits(self, policy, *, rule, mode='complete_primary'):
        if rule not in RULES:
            raise ValueError('expected available or nonzero')
        required = legacy.bits(policy)
        passed = self.available if rule == 'available' else self.nonzero
        return self.widths[NAMES.index(mode)] > 0 and passed & required == required


def _setup(job,maps,channel,samples,measurement_profile):
    if measurement_profile != 'native':
        raise ValueError('complete-native requires native measurements')
    project = _projection(channel)
    prior = legacy.candidates(job,maps,channel=channel,samples=samples,
                              measurement_profile=measurement_profile)
    spaces = _evaluate(job,maps,_Intervals,project,{})
    return project,prior,spaces


def candidates(job,maps,*,channel=None,samples=128,measurement_profile='native'):
    """Actual complete-native admission; static support is the appended 0/1 value.

    The seventeen leading values remain historical sampled/SPACE widths.
    Complete-native phase and interference participate in the fourteen Boolean
    conditions. All other conditions retain their existing local meaning.
    """
    project,prior,spaces = _setup(job,maps,channel,samples,measurement_profile)
    center,siblings,pool,left,right,*_ = job
    cache={}
    def local_field(frame):
        if frame not in cache:
            cache[frame] = _intrinsic(frame,maps,project)
        return cache[frame]
    results=[]
    for index,(word,old,space) in enumerate(zip(pool,prior,spaces,strict=True)):
        if old is None:
            results.append(None); continue
        evidence = trace(job,maps,index,channel=channel)
        body=sequence((*left,word,*right)); root=centered(center,star((*siblings,body)))
        _,cells=space
        span=job[8][index][1]; span=(span[0],0,0,span[1],0,0)
        outer=legacy._local_masks(_observations(root,0,None,
                     _field(evidence.context('star').field),cells[-1]))
        definition=legacy._local_masks(_observations(body,1,span,
                     _field(evidence.context('definition').field),cells[-2]))
        initial=tuple(a|b for a,b in zip(outer,definition,strict=True))
        def terminals(frame,depth,incoming):
            heat=tuple(project(h) for h in _local_heat(frame,maps))
            local=legacy._local_masks(_observations(frame,depth,maps.unit(frame),
                                     local_field(frame),_local_space(frame,heat)))
            carried=tuple(a|b for a,b in zip(incoming,local,strict=True))
            for spoke in frame:
                if spoke.interior:
                    yield from terminals(spoke.interior,depth+1,carried)
                else:
                    yield carried
        present=active=ALL
        for p,a in terminals(word,2,initial):
            present &= p; active &= a
        results.append(Candidate(present,active,(*old.widths,float(evidence.supported))))
    return tuple(results)


@dataclass(frozen=True, slots=True, eq=False)
class Evaluation:
    root: Occurrence
    legacy: object
    evidence: Evidence


def evaluate_inheritance(job,maps,*,policy=Policy(),edges=None,channel=None,samples=128,
                         measurement_profile='native'):
    """Literal complete occurrence tree, including every primitive local field."""
    if type(policy) is not Policy:
        raise TypeError('expected Policy')
    edges={} if edges is None else dict(edges)
    if any(type(path) is not tuple or not path or
           any(type(i) is not int or i<0 for i in path) or type(value) is not Policy
           for path,value in edges.items()):
        raise ValueError('invalid occurrence edge')
    project,prior,spaces=_setup(job,maps,channel,samples,measurement_profile)
    center,siblings,pool,left,right,_,_,exposures,spans=job
    cache={}
    def local_field(frame,slot=None):
        key=frame,slot
        if key not in cache:
            cache[key]=_intrinsic(frame,maps,project,slot)
        return cache[key]
    result=[]
    for index,(word,old,space) in enumerate(zip(pool,prior,spaces,strict=True)):
        if old is None:
            result.append(None);continue
        evidence=trace(job,maps,index,channel=channel)
        body=sequence((*left,word,*right)); root=centered(center,star((*siblings,body)))
        _,cells=space
        a,b=spans[index][1]; span=(a,0,0,b,0,0)
        seen=set()
        def build(frame,path,depth,heat,parent=None,spoke=None,parent_frame=None,slot=None):
            if parent is None:
                incoming=MappingProxyType(dict.fromkeys(METRICS,()))
            else:
                seen.add(path); incoming=_pass(parent,edges.get(path,policy))
            if path in ((),(3,)):
                name='star' if not path else 'definition'
                local=_observations(frame,depth,heat,_field(evidence.context(name).field),
                                    cells[-1 if not path else -2])
            elif frame:
                counts=tuple(project(h) for h in _local_heat(frame,maps))
                local=_observations(frame,depth,heat,local_field(frame),_local_space(frame,counts))
            else:
                field=local_field(parent_frame,slot)
                local=dict(orientation=spoke.turn,radius=spoke.radius,arity=0,depth=depth,
                           heat=tuple(heat),interference=field,
                           space_support=_local_space((spoke,),(project(heat),)))
                phase=_phase(field)
                if phase is not None:local['phase']=phase
            node=Occurrence(path,frame or spoke,MappingProxyType(local),incoming,())
            if not path:
                children=[build(center,(1,),1,maps.center(center),node)]
                children.extend(build(s,(2,i),1,n,node) for i,(s,n) in
                                enumerate(zip(siblings,exposures,strict=True)))
                children.append(build(body,(3,),1,span,node))
            elif frame:
                children=[build(s.interior,(*path,i),depth+1,n,node,s,frame,i) for i,(s,n) in
                          enumerate(zip(frame,_local_heat(frame,maps),strict=True))]
            else:children=[]
            return Occurrence(path,node.geometry,node.local,incoming,tuple(children))
        tree=build(root,(),0,None)
        if edges.keys()-seen:raise ValueError('edge outside candidate geometry')
        result.append(Evaluation(tree,old,evidence))
    return tuple(result)


def reference_candidates(job,maps,*,channel=None,samples=128,measurement_profile='native'):
    """Literal tree reference for the optimized ancestry fold."""
    rows=evaluate_inheritance(job,maps,channel=channel,samples=samples,
                              measurement_profile=measurement_profile)
    result=[]
    for row in rows:
        if row is None:result.append(None);continue
        word=row.root.children[-1].children[len(job[3])]
        present=active=ALL
        for node in word.walk():
            if not node.children:
                p,a=legacy._masks(node.inherited);present &= p;active &= a
        result.append(Candidate(present,active,(*row.legacy.widths,float(row.evidence.supported))))
    return tuple(result)


def select(job,maps,*,policy,rule,mode='complete_primary',channel=None,samples=128,
           measurement_profile='native'):
    """Return every supported native frame; preserve multiplicity and ambiguity."""
    if rule not in RULES or mode not in NAMES or type(policy) is not Policy:
        raise ValueError('invalid selection configuration')
    rows=candidates(job,maps,channel=channel,samples=samples,measurement_profile=measurement_profile)
    return tuple(x for x,row in zip(job[2],rows,strict=True)
                 if row is not None and row.admits(policy,rule=rule,mode=mode))


def combinations(job,maps,*,mode='complete_primary',channel=None,samples=128,
                 measurement_profile='native'):
    """Exact all-subset admission after complete field construction, before gold."""
    column=NAMES.index(mode)
    rows=candidates(job,maps,channel=channel,samples=samples,measurement_profile=measurement_profile)
    supported=tuple((x,row) for x,row in zip(job[2],rows,strict=True)
                    if row is not None and row.widths[column]>0)
    for required in range(ALL+1):
        yield (required,tuple(x for x,r in supported if r.available&required==required),
               tuple(x for x,r in supported if r.nonzero&required==required))
