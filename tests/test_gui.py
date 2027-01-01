import tkinter as tk

import pytest

from silkfish.gamedata import GameData
from silkfish.optimize import Preset
from silkfish.route import Route, Stop

DATA = GameData()


@pytest.fixture(scope='module')
def root():
    # one Tk root per process, as in the real app: creating many in a row intermittently fails to read Tk's
    # own library files on this Python build
    try:
        r = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f'Tk unavailable: {e}')
    r.withdraw()
    yield r
    r.destroy()


@pytest.fixture
def app(root, tmp_path):
    from silkfish.gui import App
    a = App(root, DATA, settings_path=str(tmp_path / 'settings.json'))  # never touch the real settings file
    yield a
    a.destroy()


def add(app, scene):
    app.search_var.set(scene)
    app.match_list.selection_clear(0, 'end')
    if scene in app.matches:
        app.match_list.selection_set(app.matches.index(scene))  # 'dock_02' also matches 'dock_02b'
    app._add()


def test_add_copies_loadout_and_rejects_duplicates(app):
    add(app, 'shellwood_01')
    app.lure_var.set('standard')
    app.tool_vars['Magnetite Dice'].set(True)
    app._apply()
    add(app, 'dock_02')  # inserted after the selection, copying its loadout
    assert [s.scene for s in app.route.stops] == ['shellwood_01', 'dock_02']
    assert app.route.stops[1].tools == ['Magnetite Dice']
    add(app, 'dock_02')
    assert len(app.route.stops) == 2 and 'already in the route' in app.status.get()
    add(app, 'nowhere')
    assert 'No room matches' in app.status.get()


def test_mass_edit_and_fill_down(app):
    for sc in ('shellwood_01', 'dock_02', 'bay_cave_02', 'greymoor_08'):
        add(app, sc)
    app.tree.selection_set(['1', '2'])
    app.lure_var.set('lava')
    for v in app.tool_vars.values():
        v.set(False)
    app.tool_vars['Deep Pearl'].set(True)
    app._apply()
    assert [s.lure for s in app.route.stops] == ['standard', 'lava', 'lava', 'standard']
    app.tree.selection_set(['0'])
    app._fill_down()
    assert all(s.lure == 'standard' and s.tools == [] for s in app.route.stops)


def test_move_remove_and_pool_toggle(app):
    for sc in ('shellwood_01', 'dock_02', 'bay_cave_05'):
        add(app, sc)
    app.tree.selection_set(['2'])
    app._move(-1)
    assert [s.scene for s in app.route.stops] == ['shellwood_01', 'bay_cave_05', 'dock_02']
    pool = max(DATA.scenes['bay_cave_05'], key=lambda p: p['width'])
    app._toggle_pool(1, pool, False)
    assert app.route.stops[1].excluded_pools == [[pool['object'], pool['width']]]
    app._toggle_pool(1, pool, True)
    assert app.route.stops[1].excluded_pools == []
    app.tree.selection_set(['0'])
    app._remove()
    assert [s.scene for s in app.route.stops] == ['bay_cave_05', 'dock_02']


def test_route_save_roundtrip(app, tmp_path):
    add(app, 'shellwood_01')
    app.path = str(tmp_path / 'r.json')
    app._save()
    assert Route.load(app.path, DATA).stops[0].scene == 'shellwood_01'


def test_settings_are_remembered_across_sessions(app, root):
    from silkfish.gui import App, load_settings
    app.obj_var.set('p90')
    app.acc_var.set('fast')
    app.min_var.set(90)
    app.target_var.set(20)
    assert load_settings(app.settings_path) == {'objective': 'p90', 'accuracy': 'fast', 'min_success': 0.9, 'target': 20}
    again = App(root, DATA, settings_path=app.settings_path)  # next launch
    assert (again.obj_var.get(), again.acc_var.get(), again.min_var.get(), again.target_var.get()) == ('p90', 'fast', 90, 20)
    again.destroy()


def test_bad_settings_file_falls_back_to_defaults(tmp_path):
    from silkfish.gui import DEFAULTS, load_settings
    p = tmp_path / 's.json'
    assert load_settings(str(p)) == DEFAULTS  # missing
    p.write_text('{oops')
    assert load_settings(str(p)) == DEFAULTS  # corrupt
    p.write_text('{"objective": "median", "accuracy": "fast", "min_success": 7, "target": 0}')
    assert load_settings(str(p)) == dict(DEFAULTS, accuracy='fast')  # only the valid value kept


def test_run_shows_results_and_skipped_scenes(app):
    water = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps)]
    app.route = Route([Stop(sc) for sc in water] + [Stop('dock_02')])  # dock_02 needs the Lava Lure
    app.preset = Preset(sims=40, seconds=0.5, restarts=1, final_sims=300)
    from silkfish.route import resolve
    stops, skipped = resolve(app.route, DATA)
    s = app._settings()
    app._work(stops, skipped, s['objective'], s['min_success'], s['accuracy'])  # synchronously, not in the thread
    app._poll()
    first = app.res_tree.item(app.res_tree.get_children()[0], 'values')
    assert first[0] in water and first[1] and first[2]  # scene, then catch, then group
    assert 'width' not in first[4] and float(first[5]) > 0  # pool name and width in separate columns
    assert 'Success' in app.totals_var.get()
    assert 's per cast' in app.totals_var.get()
    assert app.unplanned_tree.get_children() and app.leave_tree.get_children()
    assert app.leave_tree.item(app.leave_tree.get_children()[0], 'values')[0] == '1'
    rows = [app.stats_tree.item(i, 'values') for i in app.stats_tree.get_children()]
    assert [r[0] for r in rows] == ['Mean  (goal)', 'P75', 'P90', 'P95']  # goal defaults to mean
    assert all(':' in r[1] and r[2].isdigit() and r[3].isdigit() for r in rows)
    skipped_text = app.skipped_text.get('1.0', 'end')
    assert 'dock_02' in skipped_text and 'Lava Lure' in skipped_text
    assert skipped_text.count('has no usable pool') > 4 and int(app.skipped_text['height']) == 4  # scrolls


def test_results_save_and_reopen(app, monkeypatch, tmp_path):
    import json
    import silkfish.gui as gui
    from silkfish.route import resolve
    water = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps)]
    app.route = Route([Stop(sc) for sc in water])
    app.preset = Preset(sims=40, seconds=0.3, restarts=1, final_sims=300)
    stops, skipped = resolve(app.route, DATA)
    app._work(stops, skipped, 'p90', 0.9, 'fast', 20)
    app._poll()

    def shown():
        return ([app.res_tree.item(i, 'values') for i in app.res_tree.get_children()],
                [app.stats_tree.item(i, 'values') for i in app.stats_tree.get_children()],
                [app.leave_tree.item(i, 'values') for i in app.leave_tree.get_children()], app.totals_var.get())
    before = shown()
    assert before[-1].startswith('20 fish')
    monkeypatch.setattr(gui, 'RESULTS', str(tmp_path))
    monkeypatch.setattr(gui.simpledialog, 'askstring', lambda *a, **k: 'my run: v1')
    app._save_results()
    path = tmp_path / 'my run_ v1.txt'  # characters Windows forbids in file names become _
    saved = json.loads(path.read_text(encoding='utf-8'))
    assert saved['name'] == 'my run: v1' and saved['objective'] == 'p90' and saved['route']['stops']
    assert path.stat().st_size < 200_000  # the histogram is stored as bars, not every run

    app.res_tree.delete(*app.res_tree.get_children())
    app.result_view = None
    monkeypatch.setattr(gui.filedialog, 'askopenfilename', lambda **k: str(path))
    app._open_results()
    assert shown() == before and 'my run: v1' in app.results_name.get()

    old = {k: v for k, v in saved.items() if k != 'leave'} | {'skip': []}  # saved before pools were ranked
    path.write_text(json.dumps(old), encoding='utf-8')
    app._open_results()
    assert 'run again' in app.leave_tree.item(app.leave_tree.get_children()[0], 'values')

    path.write_text('{"version": 99}', encoding='utf-8')
    errors = []
    monkeypatch.setattr(gui.messagebox, 'showerror', lambda *a: errors.append(a))
    app._open_results()
    assert errors and 'Cannot open results' in errors[0][0]


def test_leave_text():
    from silkfish.gui import leave_text
    assert 'save a skip' in leave_text({'species': ['A', 'B'], 'any': True, 'reserve': True})
    assert leave_text({'species': ['A'], 'any': True}) == 'Skip the stop (A)'
    assert leave_text({'species': ['A', 'B'], 'any': True}) == 'When any 1 is left'
    assert leave_text({'species': ['A', 'B'], 'any': False}) == 'If only A or B is left'
    assert leave_text({'species': ['A', 'B', 'C'], 'any': False}) == 'If only A, B or C is left'


def test_suggest_fills_the_suggestions_tab(app, monkeypatch):
    import silkfish.gui as gui
    from silkfish.route import resolve
    water = [sc for sc, ps in DATA.scenes.items() if all(p['kind'] == 'water' for p in ps) and sc != 'bay_island']
    app.route = Route([Stop(sc) for sc in water])
    app.preset = Preset(sims=40, seconds=0.3, restarts=1, final_sims=200)
    real = gui.suggest
    monkeypatch.setattr(gui, 'suggest', lambda *a, **k: real(*a, quotas={'standard': 1, 'lifeblood': 1}, compare_sims=200, **k))
    stops, _ = resolve(app.route, DATA)
    app._suggest_work(stops, 'mean', 0.95)  # synchronously, not in the thread
    app._poll()
    rows = [app.suggest_tree.item(i, 'values') for i in app.suggest_tree.get_children()]
    assert len(rows) == 2 and all(r[-1].endswith(' s') for r in rows)
    assert str(app.tabs.select()) == str(app.suggest_tab)


def test_not_enough_species_is_reported(app):
    from silkfish.route import resolve
    app.route = Route([Stop('shellwood_01')])
    stops, skipped = resolve(app.route, DATA)
    app._work(stops, skipped, 'mean', 0.95, 'fast')
    kind, title, text = app.queue.get_nowait()
    assert kind == 'error' and 'Add more pools' in text


@pytest.fixture
def closing(app, monkeypatch):
    """Stub the window close and the Save? dialog; returns (closed list, set_answer)."""
    import types
    import silkfish.gui as gui
    closed, answer = [], {}
    app.root = types.SimpleNamespace(destroy=lambda: closed.append(True), title=lambda *a: None)

    def ask(*a):
        if 'value' not in answer:
            raise AssertionError('asked about unsaved changes when there were none')
        return answer['value']
    monkeypatch.setattr(gui.messagebox, 'askyesnocancel', ask)
    monkeypatch.setattr(gui.filedialog, 'asksaveasfilename', lambda **k: '')  # user cancels the save dialog
    return closed, lambda v: answer.update(value=v)


def test_close_without_changes_does_not_ask(app, closing):
    closed, _ = closing
    app._close()
    assert closed


def test_close_with_changes_cancel_and_no(app, closing):
    closed, answer = closing
    add(app, 'shellwood_01')
    answer(None)   # Cancel
    app._close()
    assert not closed
    answer(False)  # No: close without saving
    app._close()
    assert closed


def test_close_with_changes_yes_saves_first(app, closing, tmp_path):
    closed, answer = closing
    add(app, 'shellwood_01')
    answer(True)
    app._close()   # no file yet and the save dialog is cancelled: stay open
    assert not closed
    app.path = str(tmp_path / 'r.json')
    app._close()
    assert closed and Route.load(app.path, DATA).stops[0].scene == 'shellwood_01'


def test_settings_change_is_not_a_route_change(app, closing):
    closed, _ = closing
    app.obj_var.set('p95')
    app.min_var.set(80)
    app._close()   # settings are saved on their own, so no question
    assert closed


def search(app, text):
    app.search_var.set(text)
    return app.matches


def test_search_by_scene_area_table_and_fish(app):
    assert 'shellwood_01' in search(app, 'shellwood_0')
    assert set(search(app, 'mandara')) >= {'shellwood_01', 'shellwood_14'} and 'greymoor_03' not in app.matches  # fish
    assert search(app, 'kelp upper') == ['bay_cave_01', 'bay_cave_04', 'bay_cave_05']  # catch table
    assert all(sc.startswith(('greymoor', 'room_crowcourt')) for sc in search(app, 'greymoor raggle'))  # both words
    assert search(app, "lady's veil") == ['bay_cave_10']  # straight apostrophe finds Lady’s Veil
    assert 'bay_ship_01' in search(app, 'bay_ship') and '(no fishing)' in app.match_list.get(
        app.matches.index('bay_ship_01'))
    assert len(search(app, '')) == len(DATA.scenes)


def test_add_several_and_tick_marks(app):
    search(app, 'shellwood_1')
    app.match_list.selection_set(0, 2)
    picked = app.matches[:3]
    app._add()
    assert [s.scene for s in app.route.stops] == picked
    search(app, 'shellwood_1')
    assert all(app.match_list.get(i).startswith('✓') for i in range(3))
    assert not app.match_list.get(3).startswith('✓')


def test_enter_adds_the_only_match(app):
    search(app, 'room_caravan_spa')
    app._add()  # Enter in the search box: nothing selected, one match
    assert [s.scene for s in app.route.stops] == ['room_caravan_spa']
