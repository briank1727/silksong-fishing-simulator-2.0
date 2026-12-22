"""Rank pools by expected fishing time (FSM time only) to catch target fish.

Assumptions (for comparing pools, not exact room time):
- Fresh start: the pool's count is newly rolled and the table's pity weights are at base.
- Lure placement: +10 interest ("no wall within 10 units") only for pools wider than 20 units.
- Every bite is landed. Casting, hooking, the fight, reeling, recasting and refilling cost 0 s.
- When a pool runs dry it is refilled at once with a new count and pity back at base (as after a menu reset).
Time counted per bite: Lifeblood rerolls (0.5 s each) + wait countdown + false nibbles + nibbles.

Usage: python fish_time.py "Mandara" ["Splinterswim" ...] [--count N] [--lifeblood] [--dice]
                           [--tool "Deep Pearl" ...] [--pool shellwood_19] [--runs 1000]
"""
import argparse
import json
import os
import random as R
import statistics

from build_fishing_data import ROOT, is_large, net_sort_order, NO_ROD_SCENES, pick_chances, TIERS

NIBBLES = {'Junk': ((2, 3), (1, 2)), 'Easy': ((2, 3), (1, 2)), 'Normal': ((1, 4), (.75, 1.75)),
           'Hard': ((1, 5), (.6, 1.75)), 'Boss': ((4, 5), (.6, 1.75))}


def norm(s):
    return s.lower().replace('\u2019', "'").replace('\ufffd', "'")


def pick(weights):
    """Probability.GetRandomItemRootByProbability: zero weights add 1 to the total but own no range."""
    total = sum(w if abs(w) > 0.0001 else 1.0 for w in weights)
    r, acc, idx = R.uniform(0, total), 0.0, -1
    for i in net_sort_order(weights):
        if r >= acc:
            idx = i
        acc += weights[i]
    return idx


def roll_count(pool):
    w = min(max(pool['width'], 5.0), 100.0)
    density = R.choices([t for t, _ in TIERS], [p for _, p in TIERS])[0]
    return round(w * density * R.uniform(0.8, 1.2))  # Python round is banker's, like Unity RoundToInt


def false_nibble_state():
    return {'t': [0, 0], 'm': [0, 0]}


def send_random(st):
    """SendRandomEventV4 [resume, repeat], weights 1:1, eventMax 2, missedMax 2."""
    while True:
        forced = [i for i in (0, 1) if st['m'][i] >= 2]
        i = forced[-1] if forced else R.randrange(2)
        if forced or st['t'][i] < 2:
            n = 1 if forced else st['t'][i] + 1
            st['t'] = [0, 0]
            st['m'] = [x + 1 for x in st['m']]
            st['t'][i], st['m'][i] = n, 0
            return i


def wait_phase(wait, junk):
    """Countdown with false nibbles pausing it; Junk's first false nibble starts the real nibbles."""
    t, st = 0.0, false_nibble_state()
    while True:
        f = R.uniform(5, 20)
        if wait <= f:
            return t + wait
        t, wait = t + f, wait - f
        if junk:
            return t
        wait = max(wait, 1.0)  # False Nibble Pull clamps Wait Time to >= 1
        while send_random(st) == 1:
            t += R.uniform(.75, 1.25)


def bite_time(fish, abundance, bonus):
    if fish['behaviour'] == 'SnaggedItem':
        # shortcut: snag uses a 3-4 s wait and 2-3 nibbles; pause length assumed 1-2 s, read Psalm Cylinder state if it matters
        return R.uniform(3, 4) + sum(R.uniform(1, 2) for _ in range(R.randint(2, 3)))
    likes, dislikes = fish['_likes'], fish['_dislikes']
    b = bonus + (10 if likes else 0) - (10 if dislikes else 0)
    lo, hi = (3, 9) if abundance == 'Med' and R.randint(1, 100) + b > 50 else (10, 22)
    if likes:
        m = R.uniform(0.7, 0.95)
        lo, hi = max(lo * m, 2.0), hi * m
    if dislikes:
        m = R.uniform(1.1, 1.2)
        lo, hi = lo * m, hi * m
    (a, z), (p, q) = NIBBLES[fish['difficulty']]
    return wait_phase(R.uniform(lo, hi), fish['difficulty'] == 'Junk') + sum(R.uniform(p, q) for _ in range(R.randint(a, z)))


def allowed(fish, lifeblood):
    return lifeblood or not fish['lifeblood_only']


def trial(pool, fish, one_off, one_off_chance, targets, need, lifeblood, bonus):
    base = [f['weight'] for f in fish]
    weights = base[:]
    t, got, bites, refills, one_off_open = 0.0, 0, 0, 0, one_off is not None
    count = roll_count(pool)
    while got < need:
        if count > 6:
            abundance = 'Med'
        elif count > 1 or is_large(pool):
            abundance = 'Low'
        else:
            count, refills, weights = roll_count(pool), refills + 1, base[:]
            continue
        if one_off_open and R.randrange(1, 100) <= one_off_chance:
            one_off_open = False  # ReelbugSource marks it caught when rolled, not when landed
            caught = one_off[pick([f['weight'] for f in one_off])]
            if lifeblood:
                t += 0.5  # not a lifeblood fish: Locket Retry throws it away for good
                continue
        else:
            while True:
                i = pick([w if allowed(f, lifeblood) else 0.0 for w, f in zip(weights, fish)])
                weights = [b if k == i else w * 1.4 for k, (w, b) in enumerate(zip(weights, base))]
                caught = fish[i]
                if not lifeblood or caught['lifeblood_only']:
                    break
                t += 0.5  # Locket Retry
        t += bite_time(caught, abundance, bonus)
        count, bites = count - 1, bites + 1
        got += norm(caught['name']) in targets
    return t, bites, refills


def prepare(fish, tools):
    for f in fish:
        f['_likes'] = any(norm(x) in tools for x in f['likes_tools'])
        f['_dislikes'] = any(norm(x) in tools for x in f['dislikes_tools'])
    return fish


def self_check():
    w = [1.0, 0.0, 0.3, 0.3]
    hits = [0] * len(w)
    for _ in range(40000):
        hits[pick(w)] += 1
    assert all(abs(h / 40000 - c) < 0.01 for h, c in zip(hits, pick_chances(w))), hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('targets', nargs='+', help='fish names; any of them counts as a catch')
    ap.add_argument('--count', type=int, default=1, help='how many target catches you want')
    ap.add_argument('--lifeblood', action='store_true', help='Lifeblood Lure (water pools only)')
    ap.add_argument('--dice', action='store_true', help='Magnetite Dice equipped')
    ap.add_argument('--tool', action='append', default=[], help='other equipped tool (repeatable)')
    ap.add_argument('--pool', help='only this scene')
    ap.add_argument('--runs', type=int, default=1000)
    ap.add_argument('--top', type=int, default=15)
    a = ap.parse_args()
    self_check()

    by_name = json.load(open(os.path.join(ROOT, 'data', 'groups.json'), encoding='utf-8'))
    groups = {g['path_id']: g for g in by_name.values()}
    names = {g['path_id']: n for n, g in by_name.items()}
    pools = json.load(open(os.path.join(ROOT, 'data', 'pools.json'), encoding='utf-8'))['pools']
    targets, tools = {norm(t) for t in a.targets}, {norm(t) for t in a.tool}
    known = {norm(f['name']) for g in groups.values() for f in g['fish']}
    missing = targets - known
    if missing:
        raise SystemExit(f"Unknown fish: {', '.join(sorted(missing))}")

    rows = []
    for p in pools:
        if a.pool and p['scene'] != a.pool:
            continue
        if p['blocked_by'] or p['rejects_lure'] or p['map_zone'] == 'ABYSS' or p['scene'] in NO_ROD_SCENES:
            continue
        lifeblood = a.lifeblood and p['kind'] == 'water'  # lava pools always use the Lava Lure
        table = groups.get(p['table_id'] or p['default_table_id'])
        if not table:
            continue
        fish = prepare([dict(f) for f in table['fish']], tools)
        one_off = groups.get(p['one_off_table_id'])
        one_off = prepare([dict(f) for f in one_off['fish']], tools) if one_off else None
        reachable = any(norm(f['name']) in targets and f['weight'] > 0 and allowed(f, lifeblood) for f in fish)
        reachable_once = one_off and any(norm(f['name']) in targets for f in one_off)
        if not reachable and not (reachable_once and a.count == 1 and not lifeblood):
            continue
        if lifeblood and not any(f['lifeblood_only'] and f['weight'] > 0 for f in fish):
            continue  # the Lifeblood Lure would reroll forever
        bonus = (10 if p['width'] > 20 else 0) + (5 if a.dice else 0)
        res = [trial(p, fish, one_off, p['one_off_chance'], targets, a.count, lifeblood, bonus) for _ in range(a.runs)]
        times = sorted(r[0] for r in res)
        rows.append((statistics.mean(times), times[len(times) // 2], times[int(len(times) * 0.9)],
                     statistics.mean(r[1] for r in res), sum(r[2] == 0 for r in res) / a.runs,
                     p['scene'], p['object'], names[table['path_id']] + ('' if p['table_id'] else ' (zone)'), p['width']))

    if not rows:
        raise SystemExit('No fishable pool can give that fish with this setup.')
    rows.sort()
    print(f"Target: {' / '.join(a.targets)} x{a.count}  | lure: {'Lifeblood' if a.lifeblood else 'Standard/Lava'}"
          f"{'  | Magnetite Dice' if a.dice else ''}{'  | tools: ' + ', '.join(a.tool) if a.tool else ''}  | {a.runs} runs per pool\n")
    print(f"{'Scene':<22} {'Table':<28} {'Width':>6} {'Mean s':>7} {'Median':>7} {'90%':>7} {'Bites':>6} {'No refill':>9}")
    for mean, med, p90, bites, norefill, scene, obj, tname, width in rows[:a.top]:
        print(f"{scene:<22} {tname[:28]:<28} {width:>6.1f} {mean:>7.1f} {med:>7.1f} {p90:>7.1f} {bites:>6.1f} {norefill:>8.0%}")
    if len(rows) > a.top:
        print(f"... {len(rows) - a.top} more pools (use --top)")



if __name__ == '__main__':
    main()
