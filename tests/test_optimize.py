import random

import pytest

from silkfish.evaluate import Evaluator
from silkfish.gamedata import TARGET, GameData
from silkfish.optimize import Moves, Preset, coupon, greedy, optimize, report, search_score
from silkfish.route import Infeasible, Route, Stop, resolve

DATA = GameData()
WATER = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps)]
STOPS = [s for s in resolve(Route([Stop(sc) for sc in WATER]), DATA)[0] if s.species]


def valid(plan):
    return len(plan) == TARGET and all(sp in STOPS[k].species for sp, k in plan.items())


def test_coupon_matches_closed_forms():
    assert coupon((0.5,)) == pytest.approx(2, rel=1e-3)          # 1 / p
    assert coupon((0.5, 0.5)) == pytest.approx(3, rel=1e-3)      # (1 / p)(1 + 1/2)
    assert coupon(()) == 0


def test_greedy_gives_a_valid_plan():
    assert valid(greedy(STOPS, random.Random(0)))
    assert valid(greedy(STOPS, random.Random(1), noise=0.5))


def test_neighbours_are_valid_and_different():
    rng = random.Random(2)
    plan, moves = greedy(STOPS, rng), Moves(STOPS)
    for _ in range(2000):
        n = moves.neighbor(plan, rng)
        assert valid(n) and n != plan
        plan = n


def test_search_score_penalizes_missing_success_rate():
    res = Evaluator(STOPS, DATA, 50).run(greedy(STOPS, random.Random(0)))
    base = res.stat('mean')
    assert search_score(res, 'mean', 0.0) == pytest.approx(base)
    assert search_score(res, 'mean', res.success_rate + 0.1) == pytest.approx(base * 1.5)


def test_optimize_is_no_worse_than_greedy():
    quick = Preset(sims=60, seconds=1.5, restarts=2, final_sims=1000)
    out = optimize(STOPS, DATA, objective='mean', min_success=0.95, preset=quick, seed=4)
    assert valid(out.plan) and out.feasible and out.result.success_rate >= 0.95
    assert len(out.restart_scores) == 2 and out.evaluations > 32
    judge = Evaluator(STOPS, DATA, 2000, seed=11)
    ours, start = judge.run(out.plan), judge.run(greedy(STOPS, random.Random(4)))
    assert ours.stat('mean') <= start.stat('mean') * 1.02


def test_report_lists_fished_stops_in_route_order():
    quick = Preset(sims=40, seconds=0.5, restarts=1, final_sims=300)
    out = optimize(STOPS, DATA, preset=quick)
    rows = report(STOPS, out)
    assert [r['stop'] for r in rows] == sorted(set(out.plan.values()))
    assert sum(len(r['species']) for r in rows) == TARGET
    assert all(0 <= r['fished_share'] <= 1 and r['time_p90'] >= 0 for r in rows)


@pytest.mark.parametrize('target', [1, 20, 40])
def test_custom_target(target):
    from silkfish.optimize import skip_savings
    out = optimize(STOPS, DATA, preset=Preset(sims=40, seconds=0.2, restarts=1, final_sims=100), target=target)
    assert len(out.plan) == target
    assert (out.result.caught[out.result.success].sum(1) == target).all()
    assert len(skip_savings(STOPS, DATA, out, 'mean', n_sims=50)) == target


def test_infeasible_route_is_refused():
    stops = resolve(Route([Stop('shellwood_01')]), DATA)[0]
    with pytest.raises(Infeasible):
        optimize(stops, DATA, preset=Preset(10, 0.1, 1, 10))


def test_unplanned_and_skip_ranking():
    from silkfish.optimize import skip_savings, unplanned
    out = optimize(STOPS, DATA, preset=Preset(sims=40, seconds=0.5, restarts=1, final_sims=500))
    rows = unplanned(STOPS, DATA, out)
    reachable = frozenset().union(*(s.species for s in STOPS))
    assert {r['species'] for r in rows} == reachable - set(out.plan)
    assert all(0 <= r['luck'] <= 1 and r['rooms'] for r in rows)
    assert [r['luck'] for r in rows] == sorted((r['luck'] for r in rows), reverse=True)
    skip = skip_savings(STOPS, DATA, out, 'mean', n_sims=300)
    assert sorted(r['species'] for r in skip) == sorted(out.plan)
    assert [r['saved'] for r in skip] == sorted((r['saved'] for r in skip), reverse=True)
    assert skip[0]['saved'] > 0  # some species is worth skipping over just dropping the last one
