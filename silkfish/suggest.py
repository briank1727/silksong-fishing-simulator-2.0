"""Suggest pools to add to the route: screen every pool the route doesn't visit with the greedy estimate, then verify
the best few with the full optimizer, compared on shared luck. See docs/Optimizer Plan.md §12."""
import random
from collections import Counter

from .evaluate import Evaluator
from .gamedata import LURES, TARGET
from .optimize import PRESETS, chances, coupon, greedy, optimize, quick_rules
from .route import FishingStop, check_feasible

QUOTAS = {'standard': 5, 'lava': 3, 'lifeblood': 1}  # candidates verified per lure: many runs lack the rarer lures
COMPARE_SIMS = 5000  # runs for the final shared-luck comparison


def candidates(route, stops, data):
    """One candidate stop per (catch table, lure): the widest fishable pool in a scene the route doesn't visit.
    It takes the loadout of the last route stop in the same map zone and goes right after it; with no stop in that
    zone, it takes the route's most common loadout and goes at the end."""
    zone_of = {s.scene: data.scenes[s.scene][0]['map_zone'] for s in route.stops}
    last_in_zone = {zone_of[s.scene]: i for i, s in enumerate(route.stops)}
    common = Counter((s.lure, tuple(sorted(s.tools))) for s in route.stops).most_common(1)[0][0][1]
    best = {}
    for scene, pools in data.scenes.items():
        if scene in zone_of:
            continue
        for p in pools:
            anchor = last_in_zone.get(p['map_zone'])
            tools = route.stops[anchor].tools if anchor is not None else common
            for lure in LURES:
                if data.pool_problem(p, lure):
                    continue
                key = (data.group(p)['path_id'], lure)
                if key not in best or p['width'] > best[key][0]['width']:
                    best[key] = (p, lure, frozenset(tools), anchor)
    out = []
    for p, lure, tools, anchor in best.values():
        g = data.group(p)
        species = data.species_in(g, lure)
        if species:
            at = len(route.stops) - 1 if anchor is None else anchor
            out.append((FishingStop(at, p['scene'], p, g, lure, tools, species), anchor is None))
    return out


def insert(stops, cand):
    """The stops with cand placed after the last stop of its route index (pity carries over in this order)."""
    pos = max((k + 1 for k, s in enumerate(stops) if s.route_index <= cand.route_index), default=0)
    return stops[:pos] + [cand] + stops[pos:]


def estimate(stops, target=TARGET):
    """Greedy plan's expected bites (coupon estimate, no pity): a fast screen, not a time."""
    plan, ch = greedy(stops, random.Random(0), target=target), [chances(s) for s in stops]
    by_stop = {}
    for sp, k in plan.items():
        by_stop.setdefault(k, []).append(ch[k][sp])
    return sum(coupon(tuple(sorted(ps))) for ps in by_stop.values())


def suggest(route, stops, data, objective='mean', min_success=0.95, preset=None, quotas=None,
            compare_sims=COMPARE_SIMS, progress=None, target=TARGET):
    """Rows for the best candidates of each lure (QUOTAS), grouped by lure, best saving first. progress(fraction, message) is called between steps."""
    check_feasible(stops, target)
    pr = preset or PRESETS['fast']
    cands = candidates(route, stops, data)
    base = estimate(stops, target)
    screened = []
    for n, (c, at_end) in enumerate(cands):
        screened.append((base - estimate(insert(stops, c), target), c, at_end))
        if progress and n % 10 == 0:
            progress(0.2 * n / max(len(cands), 1), f'Screening {len(cands)} candidate pools…')
    quotas = QUOTAS if quotas is None else quotas
    top, seen = [], set()
    for t in sorted(screened, key=lambda t: -t[0]):  # one per scene and lure, so one room doesn't crowd out the rest
        key = (t[1].scene, t[1].lure)
        if key not in seen and sum(x[1].lure == t[1].lure for x in top) < quotas.get(t[1].lure, 0):
            top.append(t)
            seen.add(key)

    # optimize the route alone and with each candidate, then score every plan on one shared set of luck
    combined = list(stops)
    for _, c, _ in top:
        combined = insert(combined, c)
    pos = {id(s): k for k, s in enumerate(combined)}
    plans = []
    for n, routes in enumerate([stops] + [insert(stops, c) for _, c, _ in top]):
        if progress:
            progress(0.2 + 0.75 * n / (len(top) + 1), 'Optimizing the route' + (' alone…' if n == 0 else f' with candidate {n} of {len(top)}…'))
        out = optimize(routes, data, objective, min_success, preset=pr, seed=n, target=target)
        plans.append({sp: pos[id(routes[k])] for sp, k in out.plan.items()})
    if progress:
        progress(0.95, 'Comparing on shared luck…')
    ch = [chances(s) for s in combined]
    alone, *withs = Evaluator(combined, data, compare_sims, seed=11, target=target).run_many(
        plans, [quick_rules(ch, p) for p in plans])
    rows = []
    for (est, c, at_end), res, plan in zip(top, withs, plans[1:]):
        k = pos[id(c)]
        rows.append({
            'scene': c.scene, 'pool': c.pool['object'], 'width': c.pool['width'], 'group': c.group['name'],
            'lure': c.lure, 'tools': sorted(c.tools), 'after': None if at_end else c.route_index,
            'species': sorted(sp for sp, kk in plan.items() if kk == k),
            'new_species': sorted(c.species - frozenset().union(*(s.species for s in stops))),
            'est_bites_saved': est, 'success': res.success_rate,
            'saved_mean': alone.stat('mean') - res.stat('mean'),
            'saved_goal': alone.stat(objective) - res.stat(objective),
        })
    return sorted(rows, key=lambda r: (list(LURES).index(r['lure']), -r['saved_goal']))
