import math
import random

import numpy as np
import pytest

from silkfish.evaluate import Evaluator, bite_bank, pick_rows
from silkfish.gamedata import TARGET, GameData
from silkfish.route import Route, Stop, check_feasible, resolve
import build_fishing_data
import fish_time

DATA = GameData()


def route_stops(*specs):
    return resolve(Route([Stop(*s) for s in specs]), DATA)[0]


def test_old_self_checks():
    build_fishing_data.self_check()
    fish_time.self_check()


@pytest.mark.parametrize('w', [
    [0.5, 0.5, 0.0],               # Bay Mansion Basement without Lifeblood: 3-item sort flips the tie -> 75 / 25
    [0.0, 1, 0.2, 1, 1, 1],        # Lava Fields Right
    [1.0, 1.0, 0.0, 0.3],
    [0.3, 0.3, 0.0, 0.3],          # Bay Raft
    [0.2, 0.7, 0.1],
])
def test_pick_rows_matches_game(w):
    n = 200_000
    picks = pick_rows(np.tile(np.array(w, float), (n, 1)), np.random.default_rng(1).random(n))
    freq = np.bincount(picks, minlength=len(w)) / n
    assert np.allclose(freq, build_fishing_data.pick_chances(w), atol=0.005)


@pytest.mark.parametrize('difficulty, abundance, expected', [
    ('Junk', 'Med', 12.5), ('Easy', 'Med', 15.1), ('Normal', 'Med', 14.5), ('Hard', 'Med', 14.9),
    ('Junk', 'Low', 15.3), ('Easy', 'Low', 20.4), ('Normal', 'Low', 19.8), ('Hard', 'Low', 20.2),
])
def test_bite_times_match_mechanics_doc(difficulty, abundance, expected):
    # Fishing Mechanics.md §9, B = 0
    bank = bite_bank({'difficulty': difficulty, 'behaviour': 'Flip'}, abundance, False, False, 0)
    assert abs(bank.mean() - expected) < 0.5


def test_matches_fish_time_trial():
    """Catching one Mandara in a fresh large pool: the vectorized run agrees with the original simulator."""
    (stop,) = route_stops(('shellwood_14',))
    n = 8000
    ours = Evaluator([stop], DATA, n, seed=3).run({'Mandara': 0})
    random.seed(3)
    fish = fish_time.prepare([dict(f) for f in stop.group['fish']], set())
    theirs = [fish_time.trial(stop.pool, fish, None, 0, {'mandara'}, 1, False, 0)[0] for _ in range(n)]
    assert ours.success_rate == 1
    assert abs(ours.stat('mean') / np.mean(theirs) - 1) < 0.05


def test_full_route_reaches_36_on_large_pools():
    scenes = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps)]
    stops = [s for s in resolve(Route([Stop(sc) for sc in scenes]), DATA)[0] if not s.can_run_dry and s.species]
    check_feasible(stops)
    plan = {}
    for k, s in enumerate(stops):
        for sp in sorted(s.species):
            if len(plan) < TARGET:
                plan.setdefault(sp, k)
    res = Evaluator(stops, DATA, 200).run(plan)
    assert res.success_rate == 1
    assert (res.caught.sum(1) == TARGET).all()
    assert np.isfinite(res.total).all() and res.stat('p90') >= res.stat('mean') > 0


def test_pity_carries_over_between_stops_of_one_group():
    # Both are Bay Kelp Upper. With the Standard lure its lifeblood fish are never picked, so their pity weight
    # grows on every roll at either stop: weight = base * 1.4 ** (rolls at stop 0 + rolls at stop 1).
    stops = route_stops(('bay_cave_04',), ('bay_cave_05',))
    assert stops[0].group is stops[1].group
    res = Evaluator(stops, DATA, 500, seed=5).run({'Sea Gel': 0, 'Laoma': 1})
    fish = [f['name'] for f in stops[0].group['fish']]
    lb = fish.index('Plasmified Gel')
    (W,) = res.final_weights.values()
    rolls = np.log(W[:, lb] / stops[0].group['fish'][lb]['weight']) / math.log(1.4)
    assert np.allclose(rolls, res.stop_bites.sum(1))
    assert (res.stop_bites[:, 1] > 0).any()  # some runs did fish the second stop


def test_small_pool_can_run_dry():
    (stop,) = route_stops(('shellwood_19',))  # Shellwood High, about 8 bites before it is Depleted
    assert stop.can_run_dry
    res = Evaluator([stop], DATA, 2000, seed=7).run({'Mandara': 0, 'Splinterswim': 0, 'Scutter': 0})
    assert 0 < res.success_rate < 1
    assert res.stat('mean') == pytest.approx(res.total[res.success].mean())
    assert res.score('mean', 0.999) == float('inf')


def test_lifeblood_lure_lands_only_lifeblood_fish():
    (stop,) = route_stops(('bay_cave_02', 'lifeblood'))
    plan = {'Plasmamor': 0, 'Plasmified Gel': 0}
    res = Evaluator([stop], DATA, 300).run(plan)
    cols = [DATA.species.index(s) for s in plan]
    assert res.caught[:, cols].all() and res.caught.sum(1).max() == 2


def test_one_off_is_spent_and_never_counts():
    (stop,) = route_stops(('hang_09',))  # Citadel Towers High, Shard Pouch one-off at 25% per cast
    res = Evaluator([stop], DATA, 300).run({'Engel': 0})
    assert res.success_rate == 1 and res.caught.sum(1).max() <= 2  # only Gildspindle / Engel are collectible here
    assert res.caught[:, DATA.species.index('Engel')].all()  # runs that rolled the one-off keep fishing


def test_rejects_species_the_stop_cannot_give():
    (stop,) = route_stops(('shellwood_01',))
    with pytest.raises(ValueError, match='Laoma cannot be caught at stop 0'):
        Evaluator([stop], DATA, 10).run({'Laoma': 0})


def test_leave_rule_only_leaves_the_named_fish():
    stops = route_stops(('bay_cave_05',))
    k = next(i for i, s in enumerate(stops) if {'Sea Gel', 'Sorsha'} <= s.species)
    plan = {'Sea Gel': k, 'Sorsha': k}
    rules = [{}, {k: (1, ['Sorsha'])}, {k: (1, list(plan))}]
    gel, sorsha = (DATA.species.index(s) for s in plan)
    full, named, any_one = Evaluator(stops, DATA, 500, target=1).run_many([plan] * 3, rules)
    assert all(r.caught.sum(1).max() == 1 for r in (full, named, any_one))  # the target ends fishing first
    none, one = Evaluator(stops, DATA, 500, target=2).run_many([plan] * 2, [{}, rules[1]])
    lucky = one.caught.sum(1) - one.caught[:, [gel, sorsha]].sum(1)
    assert (one.caught.sum(1) == 2).all()
    left = ~one.caught[:, sorsha]
    assert left.any() and (lucky[left] > 0).all()  # only a lucky fish pays for leaving
    assert one.stat('mean') <= none.stat('mean')


def test_a_skip_is_kept_for_a_better_pool_ahead():
    stops = route_stops(('shellwood_01',), ('greymoor_08',), ('bay_cave_05',))
    last = next(i for i, s in enumerate(stops) if s.scene == 'bay_cave_05' and 'Sorsha' in s.species)
    plan = {'Mandara': 0, 'Raggle': 1, 'Sorsha': last}
    ev = Evaluator(stops, DATA, 1000, target=2)  # one fish fewer than planned: a spare from the start
    now, later = ev.run_many([plan] * 2, [{0: (2, ['Mandara']), 1: (1, ['Raggle'])}, {0: (1, ['Mandara']), 1: (2, ['Raggle'])}])
    assert not now.stop_bites[:, 0].any()  # best pool: the spare is spent right away
    assert later.stop_bites[:, 0].all()  # a better pool is ahead: keep the spare and fish this one


def test_target_per_plan():
    stops = route_stops(('shellwood_01',), ('greymoor_08',))
    one, two = Evaluator(stops, DATA, 200, target=[1, 2]).run_many([{'Mandara': 0, 'Raggle': 1}] * 2)
    assert one.total.mean() < two.total.mean() and not one.stop_bites[one.caught.sum(1) == 1, 1].any()


def test_same_seed_same_result():
    stops = route_stops(('shellwood_01',), ('greymoor_08',))
    plan = {'Mandara': 0, 'Raggle': 1}
    a, b = (Evaluator(stops, DATA, 200, seed=9).run(plan) for _ in range(2))
    assert np.array_equal(a.total, b.total)


def test_cast_stats():
    stops = route_stops(('shellwood_01',), ('greymoor_08',))
    res = Evaluator(stops, DATA, 500, seed=2).run({'Mandara': 0, 'Raggle': 1})
    ok = res.success
    assert (res.casts == res.stop_bites.sum(1)).all() and (res.casts[ok] >= 1).all()
    assert res.stat('mean', res.casts) == pytest.approx(res.casts[ok].mean())
    assert res.stat('mean', res.casts) <= res.stat('p90', res.casts) <= res.stat('p95', res.casts)
    assert res.time_per_cast() == pytest.approx(res.total[ok].sum() / res.casts[ok].sum())
    assert 10 < res.time_per_cast() < 25  # Fishing Mechanics §9: about 12-20 s a bite
