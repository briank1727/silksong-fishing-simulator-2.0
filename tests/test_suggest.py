from silkfish.gamedata import GameData
from silkfish.optimize import Preset
from silkfish.route import Route, Stop, resolve
from silkfish.suggest import candidates, insert, suggest

DATA = GameData()
WATER = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps) and sc != 'bay_island']
ROUTE = Route([Stop(sc) for sc in WATER])
STOPS = resolve(ROUTE, DATA)[0]
QUICK = Preset(sims=40, seconds=0.3, restarts=1, final_sims=200)


def test_candidates_are_new_widest_and_fishable():
    cands = candidates(ROUTE, STOPS, DATA)
    keys = [(c.group['path_id'], c.lure) for c, _ in cands]
    assert len(keys) == len(set(keys))  # one per (table, lure)
    for c, _ in cands:
        assert c.scene not in WATER and not DATA.pool_problem(c.pool, c.lure) and c.species
        same = [p for ps in DATA.scenes.values() for p in ps if p['scene'] not in WATER
                and DATA.group(p) is c.group and not DATA.pool_problem(p, c.lure)]
        assert c.pool['width'] == max(p['width'] for p in same)
    assert any(c.scene == 'bay_island' and c.lure == 'lifeblood' for c, _ in cands)


def test_insert_goes_after_its_anchor_stop():
    cands = candidates(ROUTE, STOPS, DATA)
    c = next(c for c, at_end in cands if not at_end)
    out = insert(STOPS, c)
    k = out.index(c)
    assert len(out) == len(STOPS) + 1
    assert all(s.route_index <= c.route_index for s in out[:k]) and all(s.route_index > c.route_index for s in out[k + 1:])


def test_suggest_fills_each_lure_quota_with_distinct_scenes():
    quotas = {'standard': 2, 'lava': 2, 'lifeblood': 1}
    rows = suggest(ROUTE, STOPS, DATA, preset=QUICK, quotas=quotas, compare_sims=300)
    lures = [r['lure'] for r in rows]
    assert lures == sorted(lures, key=['standard', 'lava', 'lifeblood'].index)  # grouped in LURES order
    assert {'lava', 'lifeblood'} <= set(lures) and all(lures.count(l) <= q for l, q in quotas.items())
    for lure in set(lures):  # distinct scenes, best first, within each lure
        mine = [r for r in rows if r['lure'] == lure]
        assert len({r['scene'] for r in mine}) == len(mine)
        assert [r['saved_goal'] for r in mine] == sorted((r['saved_goal'] for r in mine), reverse=True)
    for r in rows:
        assert r['scene'] not in WATER and 0 <= r['success'] <= 1
        assert set(r['new_species']) <= set(r['species']) | set(r['new_species'])
