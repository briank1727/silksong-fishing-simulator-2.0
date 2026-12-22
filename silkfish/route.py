"""The user's route: load and save it, check it, and turn it into the stops the optimizer can fish."""
import json
from dataclasses import asdict, dataclass, field

from .gamedata import LURES, TARGET, is_large

OBJECTIVES = ('mean', 'p75', 'p90', 'p95')
ACCURACIES = ('fast', 'normal', 'accurate')
VERSION = 1


class RouteError(ValueError):
    """The route file or its contents are invalid."""


class Infeasible(Exception):
    """The route's stops can't give enough species."""


@dataclass
class Stop:
    scene: str
    lure: str = 'standard'
    tools: list = field(default_factory=list)
    excluded_pools: list = field(default_factory=list)  # [object name, width] pairs the user marked out of bounds


@dataclass
class Route:
    stops: list = field(default_factory=list)
    objective: str = 'mean'
    accuracy: str = 'normal'
    min_success: float = 0.95

    def to_dict(self):
        return {'version': VERSION, **asdict(self)}

    @classmethod
    def from_dict(cls, d, data):
        if d.get('version') != VERSION:
            raise RouteError(f"Unsupported route version {d.get('version')!r}; expected {VERSION}.")
        try:
            stops = [Stop(**s) for s in d.get('stops', [])]
            route = cls(stops, d.get('objective', 'mean'), d.get('accuracy', 'normal'), float(d.get('min_success', 0.95)))
        except (TypeError, ValueError) as e:
            raise RouteError(f'Malformed route: {e}') from e
        validate(route, data)
        return route

    def save(self, path):
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(self.to_dict(), fh, indent=1, ensure_ascii=False)

    @classmethod
    def load(cls, path, data):
        try:
            with open(path, encoding='utf-8') as fh:
                d = json.load(fh)
        except json.JSONDecodeError as e:
            raise RouteError(f'{path} is not valid JSON: {e}') from e
        return cls.from_dict(d, data)


def validate(route, data):
    """Raise RouteError listing every problem; also rewrites tool names to their canonical spelling."""
    errors, seen = [], set()
    if route.objective not in OBJECTIVES:
        errors.append(f'objective must be one of {", ".join(OBJECTIVES)}')
    if route.accuracy not in ACCURACIES:
        errors.append(f'accuracy must be one of {", ".join(ACCURACIES)}')
    if not 0 < route.min_success <= 1:
        errors.append('min_success must be above 0 and at most 1')
    for n, s in enumerate(route.stops, 1):
        if s.scene not in data.scenes:
            errors.append(f'stop {n}: unknown scene {s.scene!r}')
        if s.scene in seen:
            errors.append(f'stop {n}: {s.scene} is already in the route (each pool is fished once)')
        seen.add(s.scene)
        if s.lure not in LURES:
            errors.append(f'stop {n}: lure must be one of {", ".join(LURES)}')
        tools = [data.tool_name(t) for t in s.tools]
        errors += [f'stop {n}: unknown tool {t!r}' for t, c in zip(s.tools, tools) if c is None]
        s.tools = [c or t for t, c in zip(s.tools, tools)]
        if not all(isinstance(e, (list, tuple)) and len(e) == 2 for e in s.excluded_pools):
            errors.append(f'stop {n}: excluded_pools must be [object name, width] pairs')
    if errors:
        raise RouteError('\n'.join(errors))


@dataclass(frozen=True)
class FishingStop:
    """One fishing group at one scene: the widest usable pool of that group."""
    route_index: int  # index into Route.stops
    scene: str
    pool: dict
    group: dict
    lure: str
    tools: frozenset
    species: frozenset  # collectible species this stop can give with its lure

    @property
    def can_run_dry(self):
        return not is_large(self.pool)


def is_excluded(stop, pool):
    return any(o == pool['object'] and abs(w - pool['width']) < 0.005 for o, w in stop.excluded_pools)


def resolve(route, data):
    """Turn the route into fishing stops, in route order.
    Returns (stops, skipped); skipped lists (route_index, scene, {pool label: reason}) for scenes with no usable pool."""
    stops, skipped = [], []
    for i, s in enumerate(route.stops):
        best, reasons = {}, {}
        for p in data.scenes[s.scene]:
            label = f"{p['object']} (width {p['width']:g})"
            problem = 'marked out of bounds' if is_excluded(s, p) else data.pool_problem(p, s.lure)
            if problem:
                reasons[label] = problem
                continue
            gid = data.group(p)['path_id']
            if gid not in best or p['width'] > best[gid]['width']:  # dicts keep first-seen group order
                best[gid] = p
        if not best:
            skipped.append((i, s.scene, reasons))
        for p in best.values():
            g = data.group(p)
            stops.append(FishingStop(i, s.scene, p, g, s.lure, frozenset(s.tools), data.species_in(g, s.lure)))
    return stops, skipped


def check_feasible(stops):
    """Species the stops can give; raises Infeasible if fewer than TARGET."""
    reachable = frozenset().union(*(s.species for s in stops))
    if len(reachable) < TARGET:
        raise Infeasible(f'This route can reach only {len(reachable)} of {TARGET} species. '
                         'Add more pools to your route.')
    return reachable
