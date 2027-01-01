"""Simulate a fishing plan along a route, many runs at once.

A plan maps each target species to the index of the stop that should catch it. At each stop you cast until every
species assigned there that you still need is caught, or you have `target` species. With leave rules, each spare fish
(a lucky catch the plan didn't count on) also lets you leave one planned fish behind. A run fails if a pool runs dry
before its assigned species are caught. See docs/Optimizer Plan.md §5.
"""
import random
from dataclasses import dataclass

import numpy as np

from .gamedata import DICE, TARGET, is_large, norm
from build_fishing_data import TIERS, net_sort_order  # noqa: E402  (tools/ is on sys.path via gamedata)
from fish_time import bite_time  # noqa: E402

BANK_SIZE = 4096  # pre-sampled bite times per (fish kind, abundance, setup)
REROLL = 0.5  # Lifeblood Lure: Locket Retry wait
PERCENTILES = {'p75': 75, 'p90': 90, 'p95': 95}
_banks = {}


def bite_bank(fish, abundance, likes, dislikes, bonus):
    """BANK_SIZE samples of fish_time.bite_time for this kind of fish; cached and seeded so runs are repeatable."""
    key = (fish['difficulty'], fish['behaviour'] == 'SnaggedItem', abundance, likes, dislikes, bonus)
    if key not in _banks:
        state = random.getstate()
        random.seed(repr(key))
        f = {'difficulty': key[0], 'behaviour': fish['behaviour'], '_likes': likes, '_dislikes': dislikes}
        _banks[key] = np.array([bite_time(f, abundance, bonus) for _ in range(BANK_SIZE)])
        random.setstate(state)
    return _banks[key]


def fish_banks(fish, tools, bonus):
    """(2, BANK_SIZE) bite times at Med and Low abundance."""
    likes = any(norm(t) in tools for t in fish['likes_tools'])
    dislikes = any(norm(t) in tools for t in fish['dislikes_tools'])
    return np.stack([bite_bank(fish, ab, likes, dislikes, bonus) for ab in ('Med', 'Low')])


def pick_rows(W, u):
    """One weighted pick per row, using uniforms u in [0, 1), with the game's zero-weight quirk (see
    build_fishing_data.pick_chances): each weight <= 0.0001 adds 1 to the total, and that share goes to the last
    fish in .NET sort order."""
    F = W.shape[1]
    zero = W <= 0.0001
    E = np.where(zero, 0.0, W)
    zeros = zero.sum(1)
    rows = np.nonzero(zeros)[0]
    if rows.size:
        last = F - 1 - np.argmax(E[rows, ::-1], 1)  # last index of the max: .NET's stable insertion sort (4-16 items)
        if F == 3 or F > 16:  # other sorts can reorder tied weights, so ask the port
            tied = (E[rows] == E[rows, last][:, None]).sum(1) > 1
            for j in np.nonzero(tied)[0]:
                last[j] = net_sort_order(E[rows[j]].tolist())[-1]
        E[rows, last] += zeros[rows]
    return np.minimum((np.cumsum(E, 1) <= (u * E.sum(1))[:, None]).sum(1), F - 1)


def roll_counts(width, n, rng):
    """Corpse Splash starting fish count, as fish_time.roll_count (np.rint rounds half to even like Python)."""
    w = min(max(width, 5.0), 100.0)
    density = rng.choice([t for t, _ in TIERS], size=n, p=[p for _, p in TIERS])
    return np.rint(w * density * rng.uniform(0.8, 1.2, n)).astype(int)


class _Prepared:
    """Per-stop arrays that don't depend on the plan."""

    def __init__(self, stop, data, col):
        fish = stop.group['fish']
        tools = {norm(t) for t in stop.tools}
        bonus = 5 if DICE in stop.tools else 0  # no open-water bonus, by assumption
        self.gid = stop.group['path_id']
        self.base = np.array([f['weight'] for f in fish], float)
        self.lifeblood = stop.lure == 'lifeblood'
        self.allowed = np.array([self.lifeblood or not f['lifeblood_only'] for f in fish], float)
        self.lb_only = np.array([f['lifeblood_only'] for f in fish])
        self.col = np.array([col[f['name']] if f['collectible'] else -1 for f in fish])
        self.banks = np.stack([fish_banks(f, tools, bonus) for f in fish])  # (F, 2, BANK_SIZE)
        self.width, self.large = stop.pool['width'], is_large(stop.pool)
        one_off = data.groups.get(stop.pool['one_off_table_id'])
        self.p_one_off = min(stop.pool['one_off_chance'], 99) / 99 if one_off else 0.0  # Random.Range(1, 100) <= chance
        if one_off:
            assert len(one_off['fish']) == 1, 'one-off tables hold one item'
            self.one_off_bank = fish_banks(one_off['fish'][0], tools, bonus)


@dataclass
class Result:
    success: np.ndarray      # (N,) no pool ran dry before its assigned species were caught
    total: np.ndarray        # (N,) seconds
    stop_time: np.ndarray    # (N, stops) seconds
    stop_bites: np.ndarray   # (N, stops)
    caught: np.ndarray       # (N, species) bool
    final_weights: dict      # group path_id -> (N, fish) pity weights after the route

    @property
    def success_rate(self):
        return float(self.success.mean())

    @property
    def casts(self):
        """(N,) casts per run: every bite, one-off catches included; Lifeblood rerolls aren't casts."""
        return self.stop_bites.sum(1)

    def stat(self, objective, values=None):
        """Total time (or `values`, e.g. casts) over successful runs: 'mean' or a percentile key; inf if none."""
        t = (self.total if values is None else values)[self.success]
        if not t.size:
            return float('inf')
        return float(t.mean()) if objective == 'mean' else float(np.percentile(t, PERCENTILES[objective]))

    def time_per_cast(self):
        casts = self.casts[self.success].sum()
        return float(self.total[self.success].sum() / casts) if casts else float('inf')

    def score(self, objective, min_success):
        return self.stat(objective) if self.success_rate >= min_success else float('inf')


class Evaluator:
    """Simulates plans with n_sims runs each. Plans scored in one batch share the same luck run-for-run
    (fish counts always, other draws while they stay in step), so differences between them are not just noise.
    target: one number, or one per plan of the batch."""

    def __init__(self, stops, data, n_sims, seed=0, target=TARGET):
        self.stops, self.n, self.seed, self.target = stops, n_sims, seed, target
        self.col = {name: i for i, name in enumerate(data.species)}
        self.prep = [_Prepared(s, data, self.col) for s in stops]
        rng = np.random.default_rng([seed, 1])
        self.counts = [roll_counts(ps.width, n_sims, rng) for ps in self.prep]  # same for every plan

    def check(self, plan):
        for sp, k in plan.items():
            if sp not in self.stops[k].species:
                raise ValueError(f'{sp} cannot be caught at stop {k} ({self.stops[k].scene})')

    def run(self, plan, leave=None):
        """plan: {species name: stop index}."""
        return self.run_many([plan], None if leave is None else [leave])[0]

    def run_many(self, plans, leave=None):
        """leave: per plan, {stop index: (value of leaving, species OK to leave)}. With a spare fish in hand you leave a stop
        when one of its OK species is the only one missing, unless the spares are all worth more at stops ahead."""
        for plan in plans:
            self.check(plan)
        rng = np.random.default_rng([self.seed, 2])
        N, S, P = self.n, len(self.stops), len(plans)
        R = N * P  # row = plan * N + run
        run_of = np.arange(R) % N
        plan_of = np.arange(R) // N
        caught = np.zeros((R, len(self.col)), bool)
        failed = np.zeros(R, bool)
        t = np.zeros(R)
        stop_time, stop_bites = np.zeros((R, S)), np.zeros((R, S), int)
        weights = {}
        need = np.zeros((S, P, len(self.col)), bool)
        for j, plan in enumerate(plans):
            for sp, k in plan.items():
                need[k, j, self.col[sp]] = True
        target = np.broadcast_to(self.target, P)
        if leave is not None:
            may_leave = np.zeros((S, P, len(self.col)), bool)
            for j, rules in enumerate(leave):
                for k, (_, names) in rules.items():
                    may_leave[k, j, [self.col[sp] for sp in names]] = True

        def draw():  # one uniform per run, shared by that run in every plan
            return rng.random(N)

        for k, ps in enumerate(self.prep):
            if not need[k].any():
                continue
            counts = np.tile(self.counts[k], P)
            W = weights.setdefault(ps.gid, np.tile(ps.base, (R, 1)))  # pity is shared by every stop of the group
            one_off_open = np.full(R, ps.p_one_off > 0)
            need_k = need[k]
            if leave is not None:
                to_go = need[k:].any(0)
                # per plan: the species needed at each later stop where leaving is worth more than here
                better = [need[[s for s in rules if s > k and k in rules and rules[s][0] > rules[k][0]], j].astype(np.float32)
                          for j, rules in enumerate(leave)]

            def leaving(c, j, missing):
                """Which rows leave now although a fish is missing."""
                out = (missing.sum(1) == 1) & ~(missing & ~may_leave[k, j]).any(1)
                rows = np.nonzero(out)[0]
                c, j = c[rows], j[rows]
                spare = c.sum(1) + (to_go[j] & ~c).sum(1) - target[j]
                for p in np.unique(j[spare > 0]):
                    if len(better[p]):
                        at = np.nonzero((j == p) & (spare > 0))[0]
                        spare[at] -= ((~c[at]).astype(np.float32) @ better[p].T > 0).sum(1)
                out[rows] = spare > 0
                return out

            def fishing(rows):
                c, j = caught[rows], plan_of[rows]
                missing = need_k[j] & ~c
                stay = missing.any(1)
                if leave is not None:
                    stay &= ~leaving(c, j, missing)
                return stay & (c.sum(1) < target[j]) & ~failed[rows]

            active = np.nonzero(fishing(np.arange(R)))[0]
            while active.size:
                c = counts[active]
                med = c > 6
                alive = med | (c > 1) | ps.large
                failed[active[~alive]] = True  # Depleted before the assigned species came
                fishers = active = active[alive]  # `active` shrinks to the rows that roll a fish this cast
                ab = np.where(med[alive], 0, 1)

                if ps.p_one_off:
                    hit = one_off_open[active] & (draw()[run_of[active]] < ps.p_one_off)
                    rows = active[hit]
                    one_off_open[rows] = False  # spent when rolled, even if it never lands
                    if ps.lifeblood:
                        d = np.full(rows.size, REROLL)  # Locket Retry throws it away; no bite
                    else:
                        d = ps.one_off_bank[ab[hit], (draw()[run_of[rows]] * BANK_SIZE).astype(int)]
                        counts[rows] -= 1
                        stop_bites[rows, k] += 1
                    t[rows] += d
                    stop_time[rows, k] += d
                    active, ab = active[~hit], ab[~hit]

                chosen = np.empty(active.size, int)
                pending = np.arange(active.size)
                while pending.size:
                    r = active[pending]
                    i = pick_rows(W[r] * ps.allowed, draw()[run_of[r]])
                    Wr = W[r] * 1.4  # pity: every fish not picked grows, the picked one resets
                    Wr[np.arange(r.size), i] = ps.base[i]
                    W[r] = Wr
                    ok = ps.lb_only[i] if ps.lifeblood else np.ones(r.size, bool)
                    t[r[~ok]] += REROLL
                    stop_time[r[~ok], k] += REROLL
                    chosen[pending[ok]] = i[ok]
                    pending = pending[~ok]

                d = ps.banks[chosen, ab, (draw()[run_of[active]] * BANK_SIZE).astype(int)]
                t[active] += d
                stop_time[active, k] += d
                stop_bites[active, k] += 1
                counts[active] -= 1
                got = ps.col[chosen]
                caught[active[got >= 0], got[got >= 0]] = True
                active = fishers[fishing(fishers)]

        out = []
        for j in range(P):
            sl = slice(j * N, (j + 1) * N)
            out.append(Result(~failed[sl], t[sl], stop_time[sl], stop_bites[sl], caught[sl],
                              {g: w[sl] for g, w in weights.items()}))
        return out
