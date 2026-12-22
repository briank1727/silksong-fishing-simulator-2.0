"""Build the fishing reference data from UABEA JSON dumps.
Reads ../FSMDump (catch tables), ../reelbugreferences (fish), ../reelbugs (fish items) and ../toolitems (tools),
plus the decrypted English text sheets data/EN_*.txt for in-game names.
Usage: python build_fishing_data.py"""
import csv, glob, html, json, os, random, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # the repo folder: data/ and docs/ live here
DUMP_DIRS = [os.path.join(ROOT, '..', d) for d in ('FSMDump', 'reelbugreferences', 'reelbugs', 'toolitems')]
LANG = os.path.join(ROOT, 'data', 'EN_*.txt')
# Enum orders from Reelbug.cs / CollectableItemReelbug.cs
DIFFICULTY = ['Junk', 'Easy', 'Normal', 'Hard']
BEHAVIOUR = ['Flip', 'Plop', 'Flop', 'Roll', 'Coral', 'Item', 'Currency', 'Junk', 'Boss', 'NoReelbugs', 'SnaggedItem']
TIER = ['Common', 'Uncommon', 'Rare']
LIFEBLOOD = 2  # Reelbug.LureTypes.Lifeblood; no fish in the data requires the Lava lure (1)


def load_dumps():
    groups, fish, items, tools = {}, {}, {}, {}
    for path in (p for d in DUMP_DIRS for p in glob.glob(os.path.join(d, '*.json'))):
        try:
            d = json.load(open(path, encoding='utf-8-sig'))
        except (ValueError, UnicodeDecodeError):
            continue
        m = re.search(r'-CAB-[0-9a-f]+-(-?\d+)\.json$', path)
        if not m:
            continue
        pid = int(m.group(1))
        if 'reelbugGroup' in d:
            groups[pid] = d
        elif 'catchDifficulty' in d and 'requiredLureType' in d:
            fish[pid] = d
        elif 'rewardTier' in d:
            items[pid] = d
        elif os.path.basename(os.path.dirname(path)) == 'toolitems' and 'displayName' in d:
            tools[pid] = d
    return groups, fish, items, tools


def net_sort_order(weights):
    """Index order after .NET List.Sort by weight (ArraySortHelper.IntroSort for <= 16 items)."""
    keys = list(range(len(weights)))

    def swap_if_greater(a, b):
        if weights[keys[a]] > weights[keys[b]]:
            keys[a], keys[b] = keys[b], keys[a]
    n = len(keys)
    if n == 2:
        swap_if_greater(0, 1)
    elif n == 3:  # .NET's 3-item network; can reorder equal weights
        swap_if_greater(0, 1); swap_if_greater(0, 2); swap_if_greater(1, 2)
    elif n <= 16:  # insertion sort: stable
        keys.sort(key=lambda i: weights[i])
    else:
        # shortcut: >16 items use introsort with pivots, so ties may land in a different order in-game;
        # only matters for the heaviest tie when a zero weight is present. Port IntroSort if such a table matters.
        keys.sort(key=lambda i: weights[i])
    return keys


def pick_chances(weights):
    """Exact port of Probability.GetRandomItemRootByProbability (no conditions).
    Zero weights still add 1 to the roll total but take no range, so that extra range falls to the
    last entry after the ascending sort (a heaviest fish)."""
    order = net_sort_order(weights)
    total = sum(w if abs(w) > 0.0001 else 1.0 for w in weights)
    chances = [0.0] * len(weights)
    # the roll picks the last sorted entry whose start <= roll, so entry n owns [start_n, start_n+1)
    starts, s = [], 0.0
    for i in order:
        starts.append(s)
        s += weights[i]
    for n, i in enumerate(order):
        if n + 1 < len(order) and starts[n + 1] == starts[n]:
            continue  # a later entry starts at the same point and overrides this one
        hi = starts[n + 1] if n + 1 < len(order) else total
        chances[i] = (hi - starts[n]) / total
    return chances


def simulate(weights, n=200000):
    order = net_sort_order(weights)
    total = sum(w if abs(w) > 0.0001 else 1.0 for w in weights)
    hits = [0] * len(weights)
    for _ in range(n):
        r, acc, idx = random.uniform(0, total), 0.0, -1
        for i in order:
            if r >= acc:
                idx = i
            acc += weights[i]
        hits[idx] += 1
    return [h / n for h in hits]


def self_check():
    assert net_sort_order([1.0, 1.0, 0.0]) == [2, 1, 0]  # 3-item network reverses the tie
    assert fish_limit({'width': 10})[:2] == (2, 12) and abs(fish_limit({'width': 10})[2] - 6.75) < 1e-9 and fish_limit({'width': 500})[:2] == (24, 120)
    assert fish_limit({'width': 1, 'preset_count': 12}) == (12, 12, 12)
    assert bite_stats({'width': 1, 'preset_count': 12, 'kind': 'lava'}) == (6, 11)
    assert bite_stats({'width': 100, 'kind': 'water'})[1] is None
    for w in ([0.5, 0.5, 0.25, 0.15], [0.5, 0.0, 0.25], [1.0, 0.0, 0.0, 0.3], [0.2], [1.0, 1.0, 0.0]):
        exact, sim = pick_chances(w), simulate(w)
        assert all(abs(a - b) < 0.01 for a, b in zip(exact, sim)), (w, exact, sim)


def load_names():
    names = {}
    for path in glob.glob(LANG):
        sheet = os.path.basename(path)[3:-4]  # EN_<Sheet>.txt
        text = open(path, encoding='utf-8').read()
        names.update({(sheet, k): html.unescape(v) for k, v in re.findall(r'<entry name="([^"]+)">(.*?)</entry>', text, re.S)})
    return names


def display_name(asset, names):
    key = asset.get('displayName') or {}
    return names.get((key.get('Sheet'), key.get('Key'))) or asset['m_Name']


def describe(pid, fish, items, tools, names):
    """Everything the tables need about one fish."""
    f = fish[pid]
    item = items.get(f['collectibleItem']['m_PathID'])
    name = display_name(item, names) if item else f['m_Name']
    # empty references (path id 0) are stripped by Reelbug.ValidateAsset in-game
    tool_names = lambda key: [display_name(tools[t['m_PathID']], names) if t['m_PathID'] in tools else f"tool {t['m_PathID']}"
                              for t in f[key]['Array'] if t['m_PathID']]
    return {'fish_id': pid, 'name': name, 'asset': f['m_Name'],
            'difficulty': DIFFICULTY[f['catchDifficulty']], 'behaviour': BEHAVIOUR[f['behaviour']],
            'lifeblood_only': f['requiredLureType'] == LIFEBLOOD,
            'rarity': TIER[item['rewardTier']] if item else None,
            'collectible': bool(item), 'likes_tools': tool_names('affinityTools'), 'dislikes_tools': tool_names('disaffinityTools')}


def table_chances(entries, info):
    """Standard/Lava lure: lifeblood fish get weight 0 (and boost the heaviest fish).
    Lifeblood Lure: non-lifeblood rolls are rerolled; each reroll multiplies every unpicked fish by 1.4, so the
    lifeblood fish keep their ratio and the landed chance is their share of the lifeblood weight."""
    weights = [e['Probability'] for e in entries]
    lb = [i['lifeblood_only'] for i in info]
    standard = pick_chances([0.0 if is_lb else w for w, is_lb in zip(weights, lb)])
    out = {'Standard / Lava': standard}
    if any(lb):
        first = pick_chances(weights)  # nothing is zeroed with the Lifeblood Lure
        lb_total = sum(c for c, is_lb in zip(first, lb) if is_lb)
        out['Lifeblood Lure'] = [c / lb_total if is_lb else 0.0 for c, is_lb in zip(first, lb)]
        out['_lifeblood_first_roll'] = lb_total
    return out


# Corpse Splash template (reelbug_abundance): fish per tile 0.3 / 0.7 / 1.0 picked 25% / 50% / 25%,
# width clamped to 5..100, then x Random(0.8, 1.2), rounded to nearest. Only runs while Value == 0.
TIERS = ((0.3, 0.25), (0.7, 0.5), (1.0, 0.25))
# Pools the player can never fish, by game knowledge rather than data (scene -> reason)
NO_ROD_SCENES = {'bay_pirate_intro': 'you never have the rod here'}


def fish_limit(pool):
    """(min, max, mean) of a pool's starting fish count."""
    if pool.get('preset_count'):
        n = pool['preset_count']
        return n, n, n
    w = min(max(pool['width'], 5.0), 100.0)
    lo, hi = round(w * 0.3 * 0.8), round(w * 1.0 * 1.2)
    return lo, hi, w * sum(t * p for t, p in TIERS)  # the 0.8-1.2 multiplier averages 1


def bite_stats(pool):
    """Average bites a pool gives at Medium (count > 6) and before it depletes (count <= 1), over the random roll.
    Large pools never deplete, so their total is unbounded (None)."""
    if pool.get('preset_count'):
        cases = [(pool['preset_count'], 1.0)]
    else:
        w = min(max(pool['width'], 5.0), 100.0)
        steps = 400  # the 0.8-1.2 multiplier is uniform; sample its midpoints
        cases = [(round(w * t * (0.8 + 0.4 * (k + 0.5) / steps)), p / steps) for t, p in TIERS for k in range(steps)]
    medium = sum(max(0, n - 6) * p for n, p in cases)
    total = None if is_large(pool) else sum(max(0, n - 1) * p for n, p in cases)
    return medium, total


def is_large(pool):
    # only the water-region Corpse Splash sets Large Pool (width > 30 after the 5..100 clamp)
    return pool['kind'] == 'water' and min(max(pool['width'], 5.0), 100.0) > 30


def write_csv(name, header, rows):
    with open(os.path.join(ROOT, 'docs', name), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def no_fishing_reason(p):
    reasons = []
    if p['rejects_lure']:
        reasons.append('rejects the lure')
    if p['blocked_by']:
        reasons.append(', '.join(p['blocked_by']))
    if p['map_zone'] == 'ABYSS':
        reasons.append('Abyss zone')
    if p['scene'] in NO_ROD_SCENES:
        reasons.append(NO_ROD_SCENES[p['scene']])
    return '; '.join(reasons)


def write_pools(data):
    path = os.path.join(ROOT, 'data', 'pools.json')
    if not os.path.exists(path):
        return 0
    src = json.load(open(path, encoding='utf-8'))
    by_id = {g['path_id']: name for name, g in data.items()}
    pools = [p for p in src['pools'] if p.get('width') is not None]  # objects without a pool are hazard colliders
    pools.sort(key=lambda p: (p['map_zone'] or '', p['scene'], p['object']))
    rows = []
    for p in pools:
        lo, hi, mean = fish_limit(p)
        medium, total = bite_stats(p)
        one_off = p['one_off_table_id']
        rows.append([p['map_zone'] or '', p['scene'], p['object'], p['kind'],
                     by_id.get(p['table_id'] or p['default_table_id'], '?'), int(not p['table_id']),
                     by_id.get(one_off, '?') if one_off else '', round(min(p['one_off_chance'], 99) / 99, 4) if one_off else '',
                     f"{p['width']:g}", lo, hi, round(mean, 1), round(medium, 1), '' if total is None else round(total, 1),
                     int(is_large(p)), no_fishing_reason(p)])
    write_csv('pools.csv', ['map_zone', 'scene', 'object', 'type', 'table', 'zone_default', 'one_off_table',
                            'one_off_chance', 'width', 'fish_min', 'fish_max', 'fish_mean', 'bites_medium',
                            'bites_total', 'large_pool', 'no_fishing'], rows)
    return len(pools)


def main():
    self_check()
    groups, fish, items, tools = load_dumps()
    names = load_names()
    missing = {e['Reelbug']['m_PathID'] for g in groups.values() for e in g['reelbugGroup']['Array']} - set(fish)
    assert not missing, f'catch tables point at fish that were not exported: {sorted(missing)}'

    data, rows = {}, []
    for pid, g in sorted(groups.items(), key=lambda kv: kv[1]['m_Name']):
        entries = g['reelbugGroup']['Array']
        info = [describe(e['Reelbug']['m_PathID'], fish, items, tools, names) for e in entries]
        ch = table_chances(entries, info)
        cols = [k for k in ch if not k.startswith('_')]
        data[g['m_Name']] = {'path_id': pid, 'fish': [
            {**i, 'weight': e['Probability'], 'chance': {k: round(ch[k][n], 4) for k in cols}}
            for n, (i, e) in enumerate(zip(info, entries))]}
        if all(i['behaviour'] == 'Boss' for i in info):
            continue  # the one boss table is left out of the readable files (kept in groups.json)
        first = round(ch['_lifeblood_first_roll'], 4) if '_lifeblood_first_roll' in ch else ''
        for f in data[g['m_Name']]['fish']:
            rows.append([g['m_Name'], f['name'], f['difficulty'], f['rarity'] or '', f['behaviour'], int(f['lifeblood_only']),
                         f"{f['weight']:g}", f['chance']['Standard / Lava'], f['chance'].get('Lifeblood Lure', ''), first])
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    json.dump(data, open(os.path.join(ROOT, 'data', 'groups.json'), 'w', encoding='utf-8'), indent=1)
    write_csv('catch_tables.csv', ['table', 'fish', 'difficulty', 'rarity', 'behaviour', 'lifeblood_only', 'weight',
                                   'chance_standard', 'chance_lifeblood', 'lifeblood_first_roll'], rows)

    index = {}
    for tname, g in data.items():
        for f in g['fish']:
            if f['behaviour'] != 'Boss':
                index.setdefault(f['name'], {'f': f, 'tables': []})['tables'].append(tname)
    write_csv('fish.csv', ['fish', 'difficulty', 'rarity', 'lure', 'likes_tools', 'dislikes_tools', 'tables'],
              [[k, r['f']['difficulty'], r['f']['rarity'] or '', 'Lifeblood' if r['f']['lifeblood_only'] else 'any',
                '; '.join(r['f']['likes_tools']), '; '.join(r['f']['dislikes_tools']), '; '.join(r['tables'])]
               for k, r in sorted(index.items())])
    n_pools = write_pools(data)
    print(f'{len(groups)} groups, {len(fish)} fish, {len(items)} fish items, {len(tools)} tools, {len(names)} text entries, {n_pools} pools')


if __name__ == '__main__':
    main()
