"""Search for the plan (species -> stop) with the best simulated time. See docs/Optimizer Plan.md §7.

1. Greedy start: repeatedly give the stop with the most species per expected bite its best uncovered species.
2. Simulated annealing: each step scores the current plan and BATCH-1 neighbours in one batch, then moves to the
   best neighbour (always if better, sometimes if worse while the temperature is high).
3. Restarts: the time budget is split across restarts; restarts after the first begin from a randomized greedy plan.
4. Final check: the best plans found are re-simulated with many more runs; the best one meeting the success rate wins.
"""
import math
import random
import time
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from .evaluate import Evaluator
from .gamedata import TARGET
from .route import check_feasible
from build_fishing_data import bite_stats, pick_chances  # noqa: E402  (tools/ is on sys.path via gamedata)

BATCH = 16          # plans per simulation batch (current + neighbours)
ARCHIVE = 6         # best distinct plans re-checked at the end
FAIL_PENALTY = 5    # search score = time * (1 + FAIL_PENALTY * success shortfall), so it can cross bad regions


@dataclass(frozen=True)
class Preset:
    sims: int        # runs per plan during the search
    seconds: float   # search time budget
    restarts: int
    final_sims: int  # runs per plan in the final check


PRESETS = {
    'fast': Preset(100, 5, 2, 2000),
    'normal': Preset(300, 30, 4, 10000),
    'accurate': Preset(1000, 180, 8, 50000),
}


@dataclass
class Outcome:
    plan: dict           # species -> stop index
    result: object       # evaluate.Result from the final check
    feasible: bool       # meets min_success
    evaluations: int
    restart_scores: list = field(default_factory=list)  # best search score of each restart


def chances(stop):
    """Per-landed-bite chance of each species this stop can give, from a fresh pity state."""
    fish = stop.group['fish']
    if stop.lure == 'lifeblood':  # rerolls keep the lifeblood fish's ratios (Fishing Mechanics §3.4)
        total = sum(f['weight'] for f in fish if f['lifeblood_only'])
        return {f['name']: f['weight'] / total for f in fish if f['name'] in stop.species}
    ch = pick_chances([0.0 if f['lifeblood_only'] else f['weight'] for f in fish])
    return {f['name']: c for f, c in zip(fish, ch) if f['name'] in stop.species}


@lru_cache(maxsize=100_000)
def coupon(ps):
    """Expected bites to see every species in ps (per-bite chances), Poisson approximation, no pity."""
    if not ps:
        return 0.0
    p = np.array(ps)
    t = np.linspace(0, 40 / p.min(), 1500)
    return float(np.trapezoid(1 - np.prod(1 - np.exp(-np.outer(t, p)), axis=1), t))


def greedy(stops, rng, noise=0.0, target=TARGET):
    ch = [chances(s) for s in stops]
    room = [bite_stats(s.pool)[1] if s.can_run_dry else math.inf for s in stops]
    plan, assigned = {}, [[] for _ in stops]
    while len(plan) < target:
        best = None
        for strict in (True, False):  # first only fish a dry-able pool for half its expected bites
            for k in range(len(stops)):
                cand = sorted((sp for sp in ch[k] if sp not in plan), key=lambda sp: -ch[k][sp])
                base = coupon(tuple(sorted(ch[k][sp] for sp in assigned[k])))
                for m in range(1, min(len(cand), target - len(plan)) + 1):
                    cost = coupon(tuple(sorted(ch[k][sp] for sp in assigned[k] + cand[:m])))
                    if strict and cost > 0.5 * room[k]:
                        break
                    value = m / max(cost - base, 1e-9) * math.exp(noise * rng.gauss(0, 1))
                    if best is None or value > best[0]:
                        best = (value, k, cand[:m])
            if best:
                break
        _, k, chosen = best
        assigned[k] += chosen
        plan.update(dict.fromkeys(chosen, k))
    return plan


class Moves:
    """Random valid neighbours of a plan."""

    def __init__(self, stops):
        self.where = {}
        for k, s in enumerate(stops):
            for sp in s.species:
                self.where.setdefault(sp, []).append(k)

    def _stop_for(self, sp, fished, rng, exclude=None):
        options = [k for k in self.where[sp] if k != exclude]
        if not options:
            return None
        preferred = [k for k in options if k in fished]
        return rng.choice(preferred if preferred and rng.random() < 0.7 else options)

    def neighbor(self, plan, rng):
        for _ in range(20):
            p, fished = dict(plan), set(plan.values())
            move = rng.random()
            if move < 0.45:  # move one species to another stop
                sp = rng.choice(list(p))
                k = self._stop_for(sp, fished, rng, exclude=p[sp])
                if k is not None:
                    p[sp] = k
            elif move < 0.65:  # swap a target species for one not targeted
                spare = [sp for sp in self.where if sp not in p]
                if spare:
                    del p[rng.choice(list(p))]
                    new = rng.choice(spare)
                    p[new] = self._stop_for(new, fished, rng)
            elif move < 0.85:  # close a stop: send its species elsewhere where possible
                k = rng.choice(sorted(fished))
                for sp in [sp for sp, kk in p.items() if kk == k]:
                    other = self._stop_for(sp, fished - {k}, rng, exclude=k)
                    if other is not None:
                        p[sp] = other
            else:  # merge into one stop every target species it can give
                k = rng.choice(sorted({k for sp in p for k in self.where[sp]}))
                for sp in p:
                    if k in self.where[sp]:
                        p[sp] = k
            if p != plan:
                return p
        return dict(plan)


def search_score(res, objective, min_success):
    s = res.stat(objective)
    if not math.isfinite(s):
        return 1e12
    return s * (1 + FAIL_PENALTY * max(0.0, min_success - res.success_rate))


def optimize(stops, data, objective='mean', min_success=0.95, accuracy='normal', seed=0, progress=None,
             preset=None, target=TARGET):
    """progress(fraction done, best search score) is called after every batch."""
    check_feasible(stops, target)
    pr = preset or PRESETS[accuracy]
    rng = random.Random(seed)
    ev = Evaluator(stops, data, pr.sims, seed, target)
    moves = Moves(stops)
    archive = {}  # plan key -> (search score, plan)
    evaluations, restart_scores = 0, []
    start = time.monotonic()
    per = pr.seconds / pr.restarts
    for r in range(pr.restarts):
        cur = greedy(stops, rng, noise=0.0 if r == 0 else 0.5, target=target)
        r_start, best_here, T0 = time.monotonic(), math.inf, None
        while True:
            cands = [cur] + [moves.neighbor(cur, rng) for _ in range(BATCH - 1)]
            scores = [search_score(x, objective, min_success) for x in ev.run_many(cands)]
            evaluations += len(cands)
            for c, s in zip(cands, scores):
                key = frozenset(c.items())
                if key not in archive or s < archive[key][0]:
                    archive[key] = (s, c)
            if len(archive) > 200:
                archive = dict(sorted(archive.items(), key=lambda kv: kv[1][0])[:50])
            best_here = min(best_here, *scores)
            cur_score = scores[0]  # re-scored every batch, on the same luck as its neighbours
            T0 = T0 or 0.02 * cur_score
            frac = (time.monotonic() - r_start) / per
            if frac >= 1:
                break
            T = T0 * 0.01 ** frac
            j = 1 + int(np.argmin(scores[1:]))
            if scores[j] <= cur_score or rng.random() < math.exp(-(scores[j] - cur_score) / T):
                cur = cands[j]
            if progress:
                progress(min(1.0, (time.monotonic() - start) / pr.seconds), min(v[0] for v in archive.values()))
        restart_scores.append(best_here)

    final = Evaluator(stops, data, pr.final_sims, seed + 1, target)
    checked = [(final.run(p), p) for _, p in sorted(archive.values(), key=lambda v: v[0])[:ARCHIVE]]
    ok = [c for c in checked if c[0].success_rate >= min_success]
    res, plan = (min(ok, key=lambda c: c[0].stat(objective)) if ok
                 else max(checked, key=lambda c: c[0].success_rate))
    return Outcome(plan, res, bool(ok), evaluations, restart_scores)


def report(stops, outcome):
    """Per fished stop, in route order, with stats over the successful runs."""
    res, rows = outcome.result, []
    ok = res.success
    for k in sorted(set(outcome.plan.values())):
        s = stops[k]
        bites, secs = res.stop_bites[ok, k], res.stop_time[ok, k]
        rows.append({
            'stop': k, 'route_index': s.route_index, 'scene': s.scene, 'pool': s.pool['object'],
            'width': s.pool['width'], 'group': s.group['name'], 'lure': s.lure,
            'species': sorted(sp for sp, kk in outcome.plan.items() if kk == k),
            'fished_share': float((bites > 0).mean()) if bites.size else 0.0,
            'bites_mean': float(bites.mean()) if bites.size else 0.0,
            'time_mean': float(secs.mean()) if secs.size else 0.0,
            'time_p90': float(np.percentile(secs, 90)) if secs.size else 0.0,
        })
    return rows


def unplanned(stops, data, outcome):
    """Species the route can give that the plan doesn't target: the stops that have them (with route number), and how
    often a successful run catches them anyway by luck."""
    res, fished = outcome.result, set(outcome.plan.values())
    ok = res.success
    rows = []
    for sp in sorted(frozenset().union(*(s.species for s in stops)) - set(outcome.plan)):
        rooms = [f"#{s.route_index + 1} {s.scene}" + (' (fished)' if k in fished else '')
                 for k, s in enumerate(stops) if sp in s.species]
        luck = float(res.caught[ok, data.species.index(sp)].mean()) if ok.any() else 0.0
        rows.append({'species': sp, 'rooms': list(dict.fromkeys(rooms)), 'luck': luck})
    return sorted(rows, key=lambda r: (-r['luck'], r['species']))


SKIP_SIMS = 1000  # shortcut: one batch of (target + 1) plans x 1000 runs; raise it if the skip ranking looks noisy


def skip_savings(stops, data, outcome, objective, n_sims=SKIP_SIMS, seed=7):
    """After one lucky unplanned catch you need one planned species fewer. Carrying on with the plan then stops
    at the target, dropping whatever comes last. For each planned species: time saved (by `objective`) by deliberately
    skipping it instead. All options share one batch, so they're compared on the same luck."""
    plan = outcome.plan
    names = sorted(plan, key=lambda sp: (plan[sp], sp))
    ev = Evaluator(stops, data, n_sims, seed, target=len(plan) - 1)  # the bonus fish already counts toward the target
    keep, *skips = ev.run_many([plan] + [{k: v for k, v in plan.items() if k != sp} for sp in names])
    base = keep.stat(objective)
    rows = [{'species': sp, 'route_index': stops[plan[sp]].route_index, 'scene': stops[plan[sp]].scene,
             'saved': base - r.stat(objective)} for sp, r in zip(names, skips)]
    return sorted(rows, key=lambda r: -r['saved'])
