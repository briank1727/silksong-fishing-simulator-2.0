import pytest

from silkfish.gamedata import GameData
from silkfish.route import Infeasible, Route, RouteError, Stop, check_feasible, resolve

DATA = GameData()


def stops(*specs):
    return resolve(Route([Stop(*s) for s in specs]), DATA)


def test_species_list_is_collectible_fish_only():
    assert len(DATA.species) == 60
    assert 'Mandara' in DATA.species and not any(s.startswith('Junk') or 'Rosary' in s for s in DATA.species)


def test_widest_pool_of_group_is_chosen():
    (s,), _ = stops(('bay_cave_05',))
    assert (s.group['name'], s.pool['object'], s.pool['width']) == ('Bay Kelp Upper', 'Surface Water Region (4)', 49.45)


def test_excluded_pool_falls_back_to_next_widest():
    route = Route([Stop('bay_cave_05', excluded_pools=[['Surface Water Region (4)', 49.45]])])
    (s,), _ = resolve(route, DATA)
    assert s.pool['width'] == 28.98


def test_each_group_in_a_scene_is_its_own_stop():
    found, _ = stops(('bay_cave_01',))
    assert [s.group['name'] for s in found] == ['Bay Kelp Entrance', 'Bay Kelp Upper']


@pytest.mark.parametrize('scene, lure, reason', [
    ('dock_02', 'standard', 'lava needs the Lava Lure'),
    ('shellwood_01', 'lava', 'the Lava Lure only works in lava'),
    ('shellwood_01', 'lifeblood', 'no lifeblood fish here: the Lifeblood Lure would reroll forever'),
    ('abyss_05', 'standard', 'Abyss zone: nothing can be caught'),
    ('bay_ship_01', 'standard', 'rejects the lure'),
])
def test_unusable_scene_is_skipped_with_reason(scene, lure, reason):
    found, skipped = stops((scene, lure))
    assert found == [] and skipped[0][1] == scene and reason in skipped[0][2].values()


def test_lure_decides_species():
    (s,), _ = stops(('bay_cave_02', 'lifeblood'))
    assert s.species == {'Plasmamor', 'Plasmified Gel'}
    (s,), _ = stops(('bay_cave_02', 'standard'))
    assert not s.species & {'Plasmamor', 'Plasmified Gel'} and 'Laoma' in s.species


def test_zero_weight_fish_is_not_reachable():
    (s,), _ = stops(('bone_east_14', 'lava'))  # Lava Fields Right lists Chask at weight 0
    assert 'Chask' not in s.species and 'Shardfin' in s.species


def test_ankle_drip_is_fished_as_water_but_can_run_dry():
    (s,), _ = stops(('sprintmaster_cave', 'standard'))
    assert s.species == {'Salornia', 'Whitewing'} and s.can_run_dry
    assert stops(('sprintmaster_cave', 'lava'))[0] == []


def test_feasibility():
    with pytest.raises(Infeasible, match='only 4 of 36 species. Add more pools'):
        check_feasible(stops(('shellwood_01',))[0])
    every_scene = Route([Stop(sc, 'lava' if any(p['kind'] == 'lava' for p in ps) else 'standard')
                         for sc, ps in DATA.scenes.items()])
    assert len(check_feasible(resolve(every_scene, DATA)[0])) == 55  # 60 minus the 5 lifeblood fish


def test_save_load_roundtrip(tmp_path):
    route = Route([Stop('shellwood_01', 'standard', ["Druid's Eye", 'magnetite dice'])])
    path = tmp_path / 'r.json'
    Route.from_dict(route.to_dict(), DATA).save(path)
    loaded = Route.load(path, DATA)
    assert loaded.stops[0].tools == ['Druid\u2019s Eye', 'Magnetite Dice']  # canonical spelling
    assert set(route.to_dict()) == {'version', 'stops'}  # goal, accuracy and success % are app settings now


def test_older_route_files_with_settings_still_load():
    old = {'version': 1, 'objective': 'p90', 'accuracy': 'fast', 'min_success': 0.9, 'stops': [{'scene': 'shellwood_01'}]}
    assert Route.from_dict(old, DATA).stops[0].scene == 'shellwood_01'


def test_validation_lists_every_problem():
    bad = {'version': 1,
           'stops': [{'scene': 'nowhere'}, {'scene': 'shellwood_01', 'lure': 'gold', 'tools': ['Hammer']},
                     {'scene': 'shellwood_01'}]}
    with pytest.raises(RouteError) as e:
        Route.from_dict(bad, DATA)
    msg = str(e.value)
    for part in ("unknown scene 'nowhere'", 'lure must be', "unknown tool 'Hammer'",
                 'already in the route'):
        assert part in msg


def test_wrong_version_and_bad_json(tmp_path):
    with pytest.raises(RouteError, match='version'):
        Route.from_dict({'version': 2}, DATA)
    p = tmp_path / 'bad.json'
    p.write_text('{oops')
    with pytest.raises(RouteError, match='not valid JSON'):
        Route.load(p, DATA)
