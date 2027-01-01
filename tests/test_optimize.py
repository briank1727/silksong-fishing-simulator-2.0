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
    from silkfish.optimize import leave_rules
    out = optimize(STOPS, DATA, preset=Preset(sims=40, seconds=0.2, restarts=1, final_sims=100), target=target)
    assert len(out.plan) == target
    assert (out.result.caught[out.result.success].sum(1) == target).all()
    assert len(leave_rules(STOPS, DATA, out.plan, 'mean', n_sims=50)) == len(set(out.plan.values()))


def test_infeasible_route_is_refused():
    stops = resolve(Route([Stop('shellwood_01')]), DATA)[0]
    with pytest.raises(Infeasible):
        optimize(stops, DATA, preset=Preset(10, 0.1, 1, 10))


def test_unplanned_and_leave_ranking():
    from silkfish.optimize import leave_rules, unplanned
    out = optimize(STOPS, DATA, preset=Preset(sims=40, seconds=0.5, restarts=1, final_sims=500))
    rows = unplanned(STOPS, DATA, out)
    reachable = frozenset().union(*(s.species for s in STOPS))
    assert {r['species'] for r in rows} == reachable - set(out.plan)
    assert all(0 <= r['luck'] <= 1 and r['rooms'] for r in rows)
    assert [r['luck'] for r in rows] == sorted((r['luck'] for r in rows), reverse=True)
    rows = leave_rules(STOPS, DATA, out.plan, 'mean', n_sims=300)
    assert len(rows) == len(set(out.plan.values()))
    assert [r['saved'] for r in rows] == sorted((r['saved'] for r in rows), reverse=True)
    assert rows[0]['saved'] > 0


def test_leave_rule_names_the_rare_fish_only_when_the_skip_is_worth_saving():
    from silkfish.optimize import chances, leave_rules
    lopsided = next(s for s in STOPS if len(s.species) > 1 and max(chances(s).values()) > 6 * min(chances(s).values()))
    ch = chances(lopsided)
    rare, common = min(ch, key=ch.get), max(ch, key=ch.get)
    (row,) = leave_rules([lopsided], DATA, {rare: 0, common: 0}, 'mean')
    assert row['any']  # the last stop: nothing left to save the skip for, so leave whichever is missing

    later, slow = min(((s, sp) for s in STOPS for sp, c in chances(s).items()
                       if sp not in lopsided.species and not s.can_run_dry), key=lambda x: chances(x[0])[x[1]])
    rows = leave_rules([lopsided, later], DATA, {rare: 0, common: 0, slow: 1}, 'mean')
    row = next(r for r in rows if r['scene'] == lopsided.scene)
    assert row['species'] == [rare] and not row['any']  # a slow fish is ahead: don't spend the skip on the common one

    equal = resolve(Route([Stop('bone_east_lavachallenge', 'lava')]), DATA)[0][0]
    ch = chances(equal)
    plan = dict.fromkeys(ch, 0)
    (row,) = leave_rules([equal], DATA, plan, 'mean')
    assert row['any'] and len(row['species']) == len(plan) and row['saved'] > 5  # the last lava fish is slow


def test_times_follow_the_leave_rules():
    from types import SimpleNamespace
    from silkfish.optimize import chances, play_by_rules, quick_rules
    plan = greedy(STOPS, random.Random(0))
    out = SimpleNamespace(plan=plan)
    play_by_rules(STOPS, DATA, out, 'mean', 0.5, 1000)
    ev = Evaluator(STOPS, DATA, 1000, seed=2)
    rules = {r['stop']: (r['saved'], r['species']) for r in out.leave}
    assert out.feasible and out.result.total.mean() == pytest.approx(ev.run(plan, rules).total.mean())
    carry_on = ev.run(plan)
    assert out.result.stat('mean') < carry_on.stat('mean')
    assert ev.run(plan, quick_rules([chances(s) for s in STOPS], plan)).stat('mean') < carry_on.stat('mean')


def test_a_skip_is_saved_for_a_pool_that_can_run_dry():
    from types import SimpleNamespace
    from silkfish.optimize import chances, play_by_rules
    stops = [s for s in resolve(Route([Stop('aqueduct_06'), Stop('greymoor_15b'), Stop('dock_08', 'lava')]), DATA)[0] if s.species]
    dry = next(k for k, s in enumerate(stops) if s.can_run_dry and s.lure == 'lava')
    plan = dict.fromkeys(stops[dry].species, dry)
    for k, s in enumerate(stops):
        if k != dry:
            plan.update(dict.fromkeys(sorted(s.species - set(plan), key=chances(s).get)[-2:], k))
    loose, strict = SimpleNamespace(plan=plan), SimpleNamespace(plan=plan)
    play_by_rules(stops, DATA, loose, 'mean', 0.0, 2000)
    play_by_rules(stops, DATA, strict, 'mean', 1.0, 2000)
    assert not any(r.get('reserve') for r in loose.leave)
    assert strict.leave[0]['stop'] == dry and strict.leave[0]['reserve']
    assert strict.result.success_rate > loose.result.success_rate
