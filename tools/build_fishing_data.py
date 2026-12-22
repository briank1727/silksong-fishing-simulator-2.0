"""Build the fishing reference data from UABEA JSON dumps.
Reads ../FSMDump (catch tables), ../reelbugreferences (fish), ../reelbugs (fish items) and ../toolitems (tools),
plus the decrypted English text sheets data/EN_*.txt for in-game names.
Usage: python build_fishing_data.py"""
import glob, html, json, os, random, re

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


def write_pools(data):
    path = os.path.join(ROOT, 'data', 'pools.json')
    if not os.path.exists(path):
        return 0
    src = json.load(open(path, encoding='utf-8'))
    by_id = {g['path_id']: name for name, g in data.items()}
    pools = [p for p in src['pools'] if p.get('width') is not None]
    skipped = len(src['pools']) - len(pools)
    lines = ['# Fishing pools\n',
             'Every water and lava surface you can cast into, generated from the scene bundles by `extract_pools.py`. '
             'See [Fishing Mechanics.md](Fishing%20Mechanics.md) §4 for the rules behind these columns.\n',
             '- **Table**: the catch table in [Catch Tables.md](Catch%20Tables.md). "(zone default)" means the pool has no '
             'table of its own and uses its map zone\'s default.',
             '- **Fish limit**: the starting fish count, rolled from the pool\'s width when the room loads. Shown as range '
             '(average). Widths are clamped to 5–100 first, so every pool wider than 100 rolls 24–120.',
             '- **Bites at Medium**: the average number of bites while more than 6 fish are left (shorter waits). '
             '**Bites total**: the average number of bites before the pool depletes; "∞" for large pools, which never '
             'deplete.',
             '- Counts are kept when you leave the room and reset when you die. Depleted water pools also refill after '
             'resting at a bench in the same room.',
             f'- {skipped} objects with fishing settings but no pool (hazard colliders such as "damager") are left out.\n']
    pools.sort(key=lambda p: (p['map_zone'] or '', p['scene'], p['object']))
    zone = object()  # sentinel: a scene without a CustomSceneManager has map_zone None
    for p in pools:
        if p['map_zone'] != zone:
            zone = p['map_zone']
            lines += [f"\n## {zone or 'No map zone set'}\n",
                      '| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |',
                      '|---|---|---|---|---|---|---|---|---|---|']
        table = by_id.get(p['table_id']) if p['table_id'] else f"{by_id.get(p['default_table_id'], '?')} (zone default)"
        one_off = '—'
        if p['one_off_table_id']:
            one_off = f"{by_id.get(p['one_off_table_id'], '?')} ({min(p['one_off_chance'], 99) / 99:.0%} per cast)"
        notes = []
        if p['rejects_lure']:
            notes.append('**no fishing** (rejects the lure)')
        if p['blocked_by']:
            notes.append(f"**no fishing** ({', '.join(p['blocked_by'])})")
        if p['map_zone'] == 'ABYSS':
            notes.append('**no fishing** (Abyss zone)')
        if p['scene'] in NO_ROD_SCENES:
            notes.append(f"**no fishing** ({NO_ROD_SCENES[p['scene']]})")
        if is_large(p):
            notes.append('large pool')
        lo, hi, mean = fish_limit(p)
        medium, total = bite_stats(p)
        limit = f'{lo}' if lo == hi else f'{lo}–{hi} ({mean:.1f})'
        lines.append(f"| {p['scene']} | {p['object']} | {p['kind']} | {table} | {one_off} | {p['width']:g} | {limit} "
                     f"| {medium:.1f} | {'∞' if total is None else f'{total:.1f}'} | {'; '.join(notes) or '—'} |")
    open(os.path.join(ROOT, 'docs', 'Pools.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return len(pools)


def main():
    self_check()
    groups, fish, items, tools = load_dumps()
    names = load_names()
    missing = {e['Reelbug']['m_PathID'] for g in groups.values() for e in g['reelbugGroup']['Array']} - set(fish)
    assert not missing, f'catch tables point at fish that were not exported: {sorted(missing)}'

    data, md = {}, []
    md.append('# Catch tables (base chances)\n')
    md.append('Generated by `build_fishing_data.py`. Chances are for a **fresh pity state** (the first roll after '
              'loading from the main menu). See [Fishing Mechanics.md](Fishing%20Mechanics.md) §3 for the pity system '
              'and the zero-weight quirk.\n')
    md.append('- **Standard / Lava**: the Standard lure, or the Lava Lure in lava (no fish needs the Lava Lure). '
              'Lifeblood fish can\'t be caught, and each one adds +1 weight to the heaviest fish.')
    md.append('- **Lifeblood Lure**: shown only for tables that contain lifeblood fish. It\'s the chance of each fish '
              'you actually **land**, after the 0.5 s rerolls. "First roll" is how often the very first roll is '
              'already a lifeblood fish.')
    md.append('- **Junk** fish give no collectible. A **NoReelbugs** result means nothing bites (the pool counts as '
              'depleted).\n')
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
        md.append(f"\n## {g['m_Name']}\n")
        if '_lifeblood_first_roll' in ch:
            md.append(f"Lifeblood Lure first roll: {ch['_lifeblood_first_roll']:.0%}.\n")
        md.append('| Fish | Difficulty | Rarity | Weight | ' + ' | '.join(cols) + ' |')
        md.append('|---|---|---|---|' + '---|' * len(cols))
        for f in data[g['m_Name']]['fish']:
            tag = ' (lifeblood)' if f['lifeblood_only'] else (' (NoReelbugs)' if f['behaviour'] == 'NoReelbugs' else '')
            cells = ' | '.join(f"{c:.1%}" for c in f['chance'].values())
            md.append(f"| {f['name']}{tag} | {f['difficulty']} | {f['rarity'] or '—'} | {f['weight']:g} | {cells} |")
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    json.dump(data, open(os.path.join(ROOT, 'data', 'groups.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(ROOT, 'docs', 'Catch Tables.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')

    index = {}
    for tname, g in data.items():
        for f in g['fish']:
            if f['behaviour'] == 'Boss':
                continue
            best = max(f['chance'].values())
            row = index.setdefault(f['name'], {'f': f, 'tables': []})
            row['tables'].append(f"{tname} ({best:.0%})")
    lines = ['# Fish index\n', 'Every fish, its details, and the catch tables it appears in. The percentage is the '
             'fish\'s base chance in that table with the best lure for it (Lifeblood Lure for lifeblood fish).\n',
             '| Fish | Difficulty | Rarity | Lure | Tool affinity | Tables |', '|---|---|---|---|---|---|']
    for k, row in sorted(index.items()):
        f = row['f']
        aff = '; '.join(filter(None, [f"likes {', '.join(f['likes_tools'])}" if f['likes_tools'] else '',
                                      f"dislikes {', '.join(f['dislikes_tools'])}" if f['dislikes_tools'] else '']))
        lines.append(f"| {k} | {f['difficulty']} | {f['rarity'] or '—'} | {'Lifeblood' if f['lifeblood_only'] else 'any'} "
                     f"| {aff or '—'} | {', '.join(row['tables'])} |")
    open(os.path.join(ROOT, 'docs', 'Fish Index.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    n_pools = write_pools(data)
    print(f'{len(groups)} groups, {len(fish)} fish, {len(items)} fish items, {len(tools)} tools, {len(names)} text entries, {n_pools} pools')


if __name__ == '__main__':
    main()
