"""Tkinter GUI: edit a route, run the optimizer, read the plan. Start it with `python -m silkfish`."""
import json
import os
import queue
import re
import threading
import tkinter as tk
import traceback
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

import numpy as np

from .gamedata import LURES, ROOT, TARGET, GameData, norm
from .optimize import PRESETS, optimize, play_by_rules, report, unplanned
from .suggest import suggest
from .route import ACCURACIES, OBJECTIVES, Infeasible, Route, RouteError, Stop, is_excluded, resolve, validate

ROUTES = os.path.join(ROOT, 'routes')
RESULTS = os.path.join(ROOT, 'results')
RESULTS_VERSION = 1
SETTINGS = os.path.join(ROOT, 'settings.json')
DEFAULTS = {'objective': 'mean', 'accuracy': 'normal', 'min_success': 0.95, 'target': TARGET}


def load_settings(path=SETTINGS):
    """Remembered goal, accuracy, minimum success and target; any missing or invalid value falls back to its default."""
    try:
        with open(path, encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    ms, target = d.get('min_success'), d.get('target')
    return {'objective': d.get('objective') if d.get('objective') in OBJECTIVES else DEFAULTS['objective'],
            'accuracy': d.get('accuracy') if d.get('accuracy') in ACCURACIES else DEFAULTS['accuracy'],
            'min_success': ms if isinstance(ms, (int, float)) and 0 < ms <= 1 else DEFAULTS['min_success'],
            'target': target if type(target) is int and target >= 1 else DEFAULTS['target']}


def mmss(seconds):
    return f'{int(seconds // 60)}:{int(round(seconds % 60)):02d}' if np.isfinite(seconds) else '—'


def leave_text(row):
    """When to leave a pool early, for one of optimize.leave_rules' rows."""
    if row.get('reserve'):
        return 'Can run dry: save a skip for it'
    if row['any']:
        return f"Skip the stop ({row['species'][0]})" if len(row['species']) == 1 else 'When any 1 is left'
    return f"If only {' or '.join(', '.join(row['species']).rsplit(', ', 1))} is left"


class App(ttk.Frame):
    def __init__(self, root, data, settings_path=SETTINGS):
        super().__init__(root, padding=6)
        self.settings_path = settings_path
        self.pack(fill='both', expand=True)
        self.root, self.data = root, data
        self.route, self.path = Route(), None
        self.preset = None  # overrides the accuracy preset (tests)
        self.queue, self.worker = queue.Queue(), None
        self.result_view = None  # the shown result as JSON-ready data: what Save results writes
        self.all_scenes = sorted(data.scenes)
        self.scene_index = self._build_scene_index()
        self.matches = []
        self._build()
        s = load_settings(settings_path)
        self.obj_var.set(s['objective'])
        self.acc_var.set(s['accuracy'])
        self.min_var.set(round(s['min_success'] * 100))
        self.target_var.set(s['target'])
        for v in (self.obj_var, self.acc_var, self.min_var, self.target_var):
            v.trace_add('write', lambda *_: self._save_settings())
        self._refresh_table([])
        self._mark_saved()
        root.protocol('WM_DELETE_WINDOW', self._close)

    # ---------- layout ----------
    def _build(self):
        """The three tabs at the top, each with its own toolbar; progress and status along the bottom."""
        self.status = tk.StringVar()
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill='both', expand=True)
        self.route_tab, self.results_tab, self.suggest_tab = (ttk.Frame(self.tabs, padding=6) for _ in range(3))
        self.tabs.add(self.route_tab, text='Route')
        self.tabs.add(self.results_tab, text='Results')
        self.tabs.add(self.suggest_tab, text='Suggestions')
        self._build_route_tab(self.route_tab)
        self._build_results_tab(self.results_tab)
        self._build_suggest_tab(self.suggest_tab)
        bottom = ttk.Frame(self)
        bottom.pack(fill='x', pady=(4, 0))
        self.progress = ttk.Progressbar(bottom, length=200, maximum=100)
        self.progress.pack(side='left')
        ttk.Label(bottom, textvariable=self.status, anchor='w').pack(side='left', fill='x', expand=True, padx=8)

    @staticmethod
    def _toolbar(tab):
        bar = ttk.Frame(tab)
        bar.pack(fill='x', pady=(0, 6))
        return bar

    def _build_route_tab(self, tab):
        bar = self._toolbar(tab)
        for text, cmd in (('New', self._new), ('Open…', self._open), ('Save', self._save),
                          ('Save as…', lambda: self._save(ask=True))):
            ttk.Button(bar, text=text, command=cmd).pack(side='left')
        ttk.Separator(bar, orient='vertical').pack(side='left', fill='y', padx=8)
        self.obj_var, self.acc_var, self.min_var = tk.StringVar(), tk.StringVar(), tk.IntVar()
        self.target_var = tk.IntVar()
        ttk.Label(bar, text='Target fish').pack(side='left')
        ttk.Spinbox(bar, textvariable=self.target_var, from_=1, to=len(self.data.species), width=4).pack(side='left', padx=4)
        ttk.Label(bar, text='Goal').pack(side='left')
        ttk.Combobox(bar, textvariable=self.obj_var, values=OBJECTIVES, width=6, state='readonly').pack(side='left', padx=4)
        ttk.Label(bar, text='Accuracy').pack(side='left')
        ttk.Combobox(bar, textvariable=self.acc_var, values=ACCURACIES, width=9, state='readonly').pack(side='left', padx=4)
        ttk.Label(bar, text='Min success %').pack(side='left')
        ttk.Spinbox(bar, textvariable=self.min_var, from_=50, to=100, width=5).pack(side='left', padx=4)
        self.run_btn = ttk.Button(bar, text='Run', command=self._run)
        self.run_btn.pack(side='left', padx=8)
        body = ttk.Frame(tab)
        body.pack(fill='both', expand=True)
        left = ttk.Frame(body)
        left.pack(side='left', fill='both', expand=True)
        add = ttk.Frame(left)
        add.pack(fill='x')
        ttk.Label(add, text='Search rooms').pack(side='left')
        self.search_var = tk.StringVar()
        self.search_box = ttk.Entry(add, textvariable=self.search_var, width=32)
        self.search_box.pack(side='left', padx=4)
        self.search_box.bind('<Return>', self._add)
        self.search_box.bind('<Down>', self._focus_matches)
        ttk.Button(add, text='Add', command=self._add).pack(side='left')
        self.match_count = tk.StringVar()
        ttk.Label(add, textvariable=self.match_count).pack(side='left', padx=6)
        ttk.Label(left, text='Search by scene, area, catch table or fish (e.g. "greymoor raggle"). Double-click or '
                             'Enter adds a room after the selected stop, copying its loadout; ctrl/shift-click picks '
                             'several. ✓ = already in the route.').pack(anchor='w')
        found = ttk.Frame(left)
        found.pack(fill='x', pady=(2, 6))
        self.match_list = tk.Listbox(found, height=7, selectmode='extended', activestyle='none')
        bar = ttk.Scrollbar(found, command=self.match_list.yview)
        self.match_list['yscrollcommand'] = bar.set
        bar.pack(side='right', fill='y')
        self.match_list.pack(side='left', fill='x', expand=True)
        self.match_list.bind('<Double-1>', self._add)
        self.match_list.bind('<Return>', self._add)
        self.search_var.trace_add('write', lambda *_: self._search())

        cols = ('#', 'scene', 'lure', 'tools')
        self.tree = ttk.Treeview(left, columns=cols, show='headings', selectmode='extended')
        for c, w in zip(cols, (40, 260, 90, 420)):
            self.tree.heading(c, text=c.title())
            self.tree.column(c, width=w, stretch=c == 'tools')
        self.tree.pack(fill='both', expand=True, pady=4)
        self.tree.bind('<<TreeviewSelect>>', self._on_select)
        self.tree.bind('<Delete>', lambda e: self._remove())
        btns = ttk.Frame(left)
        btns.pack(fill='x')
        for text, cmd in (('Remove', self._remove), ('Move up', lambda: self._move(-1)), ('Move down', lambda: self._move(1))):
            ttk.Button(btns, text=text, command=cmd).pack(side='left')
        ttk.Label(btns, text='Shift/Ctrl-click to select several rows').pack(side='left', padx=8)

        right = ttk.Frame(body, padding=(8, 0))
        right.pack(side='left', fill='y')
        lo = ttk.LabelFrame(right, text='Loadout', padding=6)
        lo.pack(fill='x')
        self.lure_var = tk.StringVar(value='standard')
        for lure in LURES:
            ttk.Radiobutton(lo, text=lure.title(), value=lure, variable=self.lure_var).pack(anchor='w')
        ttk.Separator(lo).pack(fill='x', pady=4)
        self.tool_vars = {t: tk.BooleanVar() for t in self.data.tools}
        for t, v in self.tool_vars.items():
            ttk.Checkbutton(lo, text=t, variable=v).pack(anchor='w')
        ttk.Button(lo, text='Apply to selected', command=self._apply).pack(fill='x', pady=(6, 0))
        ttk.Button(lo, text='Fill down from selected', command=self._fill_down).pack(fill='x')
        self.pool_box = ttk.LabelFrame(right, text='Pools (untick = out of bounds)', padding=6)
        self.pool_box.pack(fill='both', expand=True, pady=6)

    def _build_results_tab(self, tab):
        bar = self._toolbar(tab)
        ttk.Button(bar, text='Open results…', command=self._open_results).pack(side='left')
        self.save_results_btn = ttk.Button(bar, text='Save results…', command=self._save_results, state='disabled')
        self.save_results_btn.pack(side='left')
        self.results_name = tk.StringVar()
        ttk.Label(bar, textvariable=self.results_name).pack(side='left', padx=8)
        self.totals_var = tk.StringVar(value='Run the optimizer to see a plan.')
        ttk.Label(tab, textvariable=self.totals_var, font=('TkDefaultFont', 10, 'bold'), wraplength=1100).pack(anchor='w')
        top = ttk.Frame(tab)
        top.pack(fill='x')
        cols = ('stat', 'time', 'seconds', 'casts')
        self.stats_tree = ttk.Treeview(top, columns=cols, show='headings', height=len(OBJECTIVES), selectmode='none')
        for c, head, w in zip(cols, ('Statistic', 'Total time', 'Seconds', 'Casts'), (110, 100, 90, 80)):
            self.stats_tree.heading(c, text=head)
            self.stats_tree.column(c, width=w, anchor='w', stretch=False)
        self.stats_tree.tag_configure('goal', font=('TkDefaultFont', 9, 'bold'))
        self.stats_tree.pack(side='left', anchor='n', pady=4)
        self.canvas = tk.Canvas(top, height=140, background='white', highlightthickness=0)
        self.canvas.pack(side='left', fill='x', expand=True, padx=(8, 0), pady=4)
        self.canvas.bind('<Configure>', lambda e: self._histogram())
        cols = ('scene', 'catch', 'group', '#', 'pool', 'width', 'fished', 'bites', 'mean s', 'p90 s')
        self.res_tree = ttk.Treeview(tab, columns=cols, show='headings', height=10)
        for c, w in zip(cols, (150, 220, 200, 40, 260, 70, 60, 55, 60, 60)):
            self.res_tree.heading(c, text=c.title() if c[0].isalpha() and ' ' not in c else c)
            self.res_tree.column(c, width=w, stretch=c == 'catch', anchor='w')
        self.res_tree.pack(fill='both', expand=True, pady=4)
        ttk.Label(tab, text='Fished = share of runs that fish this stop (others caught its species earlier or already '
                            'reached the target). Times are over successful runs.').pack(anchor='w')
        extras = ttk.Frame(tab)
        extras.pack(fill='both', expand=True, pady=4)
        self.unplanned_tree = self._side_table(
            extras, 'Fish you could catch but the plan skips', (('fish', 'Fish', 150), ('luck', 'Caught by luck', 105),
                                                                ('rooms', 'Rooms on your route', 240)))
        self.leave_tree = self._side_table(
            extras, 'After a lucky fish: leave one behind at the top-ranked pool still ahead.\n'
                    'If a fish not listed is the one missing, catch it and keep the skip.',
            (('rank', 'Rank', 45), ('stop', 'Stop', 170), ('group', 'Group', 125), ('leave', 'OK to leave', 225),
             ('saved', 'Saves', 80)))
        box = ttk.Frame(tab)
        box.pack(fill='x')
        self.skipped_text = tk.Text(box, height=1, wrap='word', foreground='#a33', relief='flat', font='TkDefaultFont',
                                    background=ttk.Style().lookup('TFrame', 'background'), state='disabled')
        scroll = ttk.Scrollbar(box, command=self.skipped_text.yview)
        self.skipped_text['yscrollcommand'] = scroll.set
        scroll.pack(side='right', fill='y')
        self.skipped_text.pack(side='left', fill='x', expand=True)

    def _build_suggest_tab(self, tab):
        bar = self._toolbar(tab)
        self.suggest_btn = ttk.Button(bar, text='Suggest pools', command=self._suggest)
        self.suggest_btn.pack(side='left')
        ttk.Label(bar, text='Uses the route and the Target fish, Goal and Min success % from the Route tab.').pack(side='left', padx=8)
        ttk.Label(tab, wraplength=1150, justify='left', text=(
            'Suggest pools screens every pool in a room your route doesn\'t visit, then re-optimizes the route with each '
            'of the best few per lure (5 Standard, 3 Lava, 1 Lifeblood; Fast accuracy, about a minute in all) and '
            'compares them on the same luck, so you can use the rows for the lures you have. A pool takes the '
            'loadout of your last stop in its map zone and goes right after it; with no stop in that zone it goes at '
            'the end with your most common loadout. Travel isn\'t modelled: add a pool only if reaching it and casting '
            'costs less than its saving.')).pack(anchor='w')
        cols = (('after', 'After stop', 140), ('scene', 'Scene', 150), ('pool', 'Pool', 200), ('width', 'Width', 60),
                ('group', 'Table', 170), ('lure', 'Lure', 70), ('catch', 'Catch there', 260), ('new', 'New species', 70),
                ('success', 'Success', 65), ('mean', 'Saves (mean)', 90), ('goal', 'Saves (goal)', 90))
        self.suggest_tree = ttk.Treeview(tab, columns=[c for c, _, _ in cols], show='headings', selectmode='browse')
        for c, head, w in cols:
            self.suggest_tree.heading(c, text=head)
            self.suggest_tree.column(c, width=w, anchor='w', stretch=c == 'catch')
        self.suggest_tree.pack(fill='both', expand=True, pady=4)
        ttk.Label(tab, text='New species = species no stop on your route can give. Saves = seconds of fishing time '
                            'saved versus your route alone. A negative saving means the pool doesn\'t help.').pack(anchor='w')

    @staticmethod
    def _side_table(parent, title, cols):
        frame = ttk.LabelFrame(parent, text=title, padding=4)
        frame.pack(side='left', fill='both', expand=True, padx=(0, 6))
        tree = ttk.Treeview(frame, columns=[c for c, _, _ in cols], show='headings', height=6, selectmode='none')
        for c, head, w in cols:
            tree.heading(c, text=head)
            tree.column(c, width=w, anchor='w', stretch=c in ('rooms', 'stop'))
        bar = ttk.Scrollbar(frame, command=tree.yview)
        tree['yscrollcommand'] = bar.set
        bar.pack(side='right', fill='y')
        tree.pack(side='left', fill='both', expand=True)
        return tree

    # ---------- route table ----------
    def _selected(self):
        return sorted(int(i) for i in self.tree.selection())

    def _row_values(self, i):
        s = self.route.stops[i]
        excluded = f'  ({len(s.excluded_pools)} pool(s) out of bounds)' if s.excluded_pools else ''
        return i + 1, s.scene + excluded, s.lure, ', '.join(s.tools) or '—'

    def _refresh_table(self, select=None):
        select = self._selected() if select is None else select
        self.tree.delete(*self.tree.get_children())
        for i in range(len(self.route.stops)):
            self.tree.insert('', 'end', iid=str(i), values=self._row_values(i))
        keep = [str(i) for i in select if i < len(self.route.stops)]
        self.tree.selection_set(keep)
        if keep:
            self.tree.see(keep[0])
        self._on_select()
        self._set_title()
        self._search()  # refresh the ✓ marks

    def _build_scene_index(self):
        """scene -> (searchable text, list label). The text holds the scene, its area, catch tables and every
        collectible fish in them, with apostrophes normalized so "lady's veil" finds Lady’s Veil."""
        index = {}
        for sc, pools in self.data.scenes.items():
            groups = [g for g in (self.data.group(p) for p in pools) if g]
            names = sorted({g['name'] for g in groups})
            fish = {f['name'] for g in groups for f in g['fish'] if f['collectible']}
            zone = (pools[0]['map_zone'] or '').replace('_', ' ').title()
            dead = all(self.data.pool_problem(p, lure) for p in pools for lure in LURES)
            label = f"{sc}   ·   {zone or 'no area'}   ·   {', '.join(names) or 'no table'}" + ('   (no fishing)' if dead else '')
            index[sc] = (norm(' '.join([sc, zone, *names, *fish])), label)
        return index

    def _search(self):
        terms = norm(self.search_var.get()).split()
        in_route = {s.scene for s in self.route.stops}
        self.matches = [sc for sc in self.all_scenes if all(t in self.scene_index[sc][0] for t in terms)]
        self.match_list.delete(0, 'end')
        for sc in self.matches:
            self.match_list.insert('end', ('✓ ' if sc in in_route else '    ') + self.scene_index[sc][1])
        self.match_count.set(f'{len(self.matches)} room(s)')

    def _focus_matches(self, _=None):
        if self.matches:
            self.match_list.focus_set()
            self.match_list.selection_clear(0, 'end')
            self.match_list.selection_set(0)
            self.match_list.activate(0)

    def _add(self, _=None):
        picks = [self.matches[i] for i in self.match_list.curselection()]
        if not picks and len(self.matches) == 1:  # Enter in the search box with one match left
            picks = self.matches
        if not picks:
            return self.status.set('No room matches that search.' if not self.matches
                                   else 'Pick a room in the list first.')
        in_route = {s.scene for s in self.route.stops}
        new = [sc for sc in picks if sc not in in_route]
        sel = self._selected()
        at = sel[-1] + 1 if sel else len(self.route.stops)
        above = self.route.stops[at - 1] if at else None
        for n, sc in enumerate(new):
            self.route.stops.insert(at + n, Stop(sc, above.lure, list(above.tools)) if above else Stop(sc))
        if new:
            self._refresh_table([at + len(new) - 1])
        dup = [sc for sc in picks if sc in in_route]
        msg = f"Added {', '.join(new)}." if new else ''
        if dup:
            msg += f" {', '.join(dup)} already in the route (each pool is fished once)."
        self.status.set(msg.strip())

    def _remove(self):
        sel = self._selected()
        for i in reversed(sel):
            del self.route.stops[i]
        self._refresh_table([min(sel[0], len(self.route.stops) - 1)] if sel and self.route.stops else [])

    def _move(self, d):
        sel, stops = self._selected(), self.route.stops
        if not sel or (d < 0 and sel[0] == 0) or (d > 0 and sel[-1] == len(stops) - 1):
            return
        for i in (sel if d < 0 else reversed(sel)):
            stops[i], stops[i + d] = stops[i + d], stops[i]
        self._refresh_table([i + d for i in sel])

    # ---------- loadout and pools ----------
    def _on_select(self, _=None):
        sel = self._selected()
        if sel:
            s = self.route.stops[sel[0]]
            self.lure_var.set(s.lure)
            for t, v in self.tool_vars.items():
                v.set(t in s.tools)
        self._show_pools(sel)

    def _apply(self):
        sel = self._selected()
        if not sel:
            return self.status.set('Select the rows to change first.')
        tools = [t for t, v in self.tool_vars.items() if v.get()]
        for i in sel:
            self.route.stops[i].lure, self.route.stops[i].tools = self.lure_var.get(), list(tools)
        self._refresh_table(sel)
        self.status.set(f'Loadout applied to {len(sel)} stop(s).')

    def _fill_down(self):
        sel = self._selected()
        if not sel:
            return self.status.set('Select the row to copy from first.')
        src = self.route.stops[sel[0]]
        below = self.route.stops[sel[0] + 1:]
        for s in below:
            s.lure, s.tools = src.lure, list(src.tools)
        self._refresh_table(sel)
        self.status.set(f'Copied the loadout of stop {sel[0] + 1} to the {len(below)} stop(s) below it.')

    def _show_pools(self, sel):
        for w in self.pool_box.winfo_children():
            w.destroy()
        if len(sel) != 1:
            ttk.Label(self.pool_box, text='Select one stop to see its pools.').pack(anchor='w')
            return
        i = sel[0]
        stop = self.route.stops[i]
        for p in self.data.scenes[stop.scene]:
            group = self.data.group(p)
            problem = self.data.pool_problem(p, stop.lure)
            text = f"{p['object']}  (width {p['width']:g})\n    {group['name'] if group else 'no table'}"
            if problem:
                text += f"  —  can't fish: {problem}"
            var = tk.BooleanVar(value=not is_excluded(stop, p))
            ttk.Checkbutton(self.pool_box, text=text, variable=var,
                            command=lambda p=p, v=var: self._toggle_pool(i, p, v.get())).pack(anchor='w')

    def _toggle_pool(self, i, pool, usable):
        stop = self.route.stops[i]
        stop.excluded_pools = [e for e in stop.excluded_pools
                               if not (e[0] == pool['object'] and abs(e[1] - pool['width']) < 0.005)]
        if not usable:
            stop.excluded_pools.append([pool['object'], pool['width']])
        self.tree.item(str(i), values=self._row_values(i))  # not a full refresh: that would rebuild this checkbox

    # ---------- files and settings ----------
    def _settings(self):
        """Current settings from the toolbar; ValueError if the success % or target is invalid."""
        try:
            ms = self.min_var.get() / 100
        except tk.TclError:  # spinbox holds non-numbers
            ms = -1
        if not 0 < ms <= 1:
            raise ValueError('Min success % must be a whole number from 1 to 100.')
        try:
            target = self.target_var.get()
        except tk.TclError:
            target = 0
        if target < 1:
            raise ValueError('Target fish must be a whole number of at least 1.')
        return {'objective': self.obj_var.get(), 'accuracy': self.acc_var.get(), 'min_success': ms, 'target': target}

    def _save_settings(self):
        try:
            s = self._settings()
        except ValueError:
            return  # mid-typing in the spinbox; saved once it holds a valid number
        with open(self.settings_path, 'w', encoding='utf-8') as fh:
            json.dump(s, fh, indent=1)

    def _set_title(self):
        self.root.title(f"Silksong fishing route — {os.path.basename(self.path) if self.path else 'untitled'}")

    def _snapshot(self):
        return json.dumps(self.route.to_dict(), sort_keys=True)

    def _mark_saved(self):
        self.saved = self._snapshot()

    def _confirm_discard(self, title):
        """True if it's fine to replace the current route: unchanged, saved now, or the user chose not to save."""
        if self._snapshot() == self.saved:
            return True
        answer = messagebox.askyesnocancel(title, 'The route has unsaved changes. Save them first?')
        if answer is None:
            return False
        return bool(self._save()) if answer else True

    def _close(self):
        if self._confirm_discard('Close'):
            self.root.destroy()

    def _new(self):
        if not self._confirm_discard('New route'):
            return
        self.route, self.path = Route(), None
        self._refresh_table([])
        self._mark_saved()

    def _open(self):
        if not self._confirm_discard('Open route'):
            return
        path = filedialog.askopenfilename(initialdir=ROUTES, filetypes=[('Route', '*.json')])
        if not path:
            return
        try:
            self.route = Route.load(path, self.data)
        except (RouteError, OSError) as e:
            return messagebox.showerror('Cannot open route', str(e))
        self.path = path
        self._refresh_table([])
        self._mark_saved()
        self.status.set(f'Opened {path}.')

    def _save(self, ask=False):
        try:
            validate(self.route, self.data)
        except RouteError as e:
            return messagebox.showerror('Cannot save route', str(e))
        path = self.path
        if ask or not path:
            os.makedirs(ROUTES, exist_ok=True)
            path = filedialog.asksaveasfilename(initialdir=ROUTES, defaultextension='.json',
                                                filetypes=[('Route', '*.json')])
            if not path:
                return
        self.route.save(path)
        self.path = path
        self._mark_saved()
        self._set_title()
        self.status.set(f'Saved {path}.')
        return True

    # ---------- running ----------
    def _run(self):
        if self.worker and self.worker.is_alive():
            return
        try:
            s = self._settings()
        except ValueError as e:
            return messagebox.showerror('Check the settings', str(e))
        try:
            validate(self.route, self.data)
        except RouteError as e:
            return messagebox.showerror('Route has problems', str(e))
        stops, skipped = resolve(self.route, self.data)
        self._set_busy(True)
        self.status.set('Searching…')
        self.worker = threading.Thread(target=self._work, daemon=True,
                                       args=(stops, skipped, s['objective'], s['min_success'], s['accuracy'], s['target']))
        self.worker.start()
        self.after(100, self._poll)

    def _set_busy(self, busy):
        for b in (self.run_btn, self.suggest_btn):
            b.state(['disabled' if busy else '!disabled'])
        self.progress['value'] = 0

    def _suggest(self):
        if self.worker and self.worker.is_alive():
            return
        try:
            s = self._settings()
            validate(self.route, self.data)
        except ValueError as e:  # RouteError is a ValueError
            return messagebox.showerror('Check the route and settings', str(e))
        stops, _ = resolve(self.route, self.data)
        self._set_busy(True)
        self.status.set('Screening candidate pools…')
        self.worker = threading.Thread(target=self._suggest_work, daemon=True,
                                       args=(stops, s['objective'], s['min_success'], s['target']))
        self.worker.start()
        self.after(100, self._poll)

    def _suggest_work(self, stops, objective, min_success, target=TARGET):
        try:
            rows = suggest(self.route, stops, self.data, objective, min_success, preset=self.preset, target=target,
                           progress=lambda f, m: self.queue.put(('status', f, m)))
            self.queue.put(('suggested', rows, objective))
        except Infeasible as e:
            self.queue.put(('error', 'Not enough species', str(e)))
        except Exception:
            self.queue.put(('error', 'Suggest pools failed', traceback.format_exc()))

    def _show_suggestions(self, rows, objective):
        t = self.suggest_tree
        t.delete(*t.get_children())
        for r in rows:
            after = 'end of route' if r['after'] is None else f"#{r['after'] + 1} {self.route.stops[r['after']].scene}"
            t.insert('', 'end', values=(after, r['scene'], r['pool'], f"{r['width']:g}", r['group'], r['lure'],
                                        ', '.join(r['species']) or '—', len(r['new_species']), f"{r['success']:.0%}",
                                        f"{r['saved_mean']:.0f} s", f"{r['saved_goal']:.0f} s"))
        t.heading('goal', text=f'Saves ({objective})')
        self.tabs.select(self.suggest_tab)
        self.status.set(f'Done: {len(rows)} pools checked.' if rows else 'No pool outside your route can be fished.')

    def _work(self, stops, skipped, objective, min_success, accuracy, target=TARGET):
        """Runs off the UI thread; talks to it only through the queue."""
        try:
            out = optimize(stops, self.data, objective, min_success, accuracy, preset=self.preset, target=target,
                           progress=lambda f, s: self.queue.put(('progress', f, s)))
            self.queue.put(('progress', 1.0, 0))
            play_by_rules(stops, self.data, out, objective, min_success, (self.preset or PRESETS[accuracy]).final_sims)
            self.queue.put(('done', stops, skipped, out, objective, min_success, accuracy, unplanned(stops, self.data, out)))
        except Infeasible as e:
            self.queue.put(('error', 'Not enough species', str(e)))
        except Exception:  # surface anything unexpected instead of dying silently in the thread
            self.queue.put(('error', 'Optimizer failed', traceback.format_exc()))

    def _poll(self):
        finished = False
        while not self.queue.empty():
            msg = self.queue.get_nowait()
            if msg[0] == 'progress':
                self.progress['value'] = msg[1] * 100
                self.status.set('Checking the best plans and ranking pools to leave early…' if msg[1] >= 1 else f'Searching… best so far {mmss(msg[2])}')
            elif msg[0] == 'status':
                self.progress['value'] = msg[1] * 100
                self.status.set(msg[2])
            elif msg[0] == 'done':
                self._show_results(*msg[1:])
                finished = True
            elif msg[0] == 'suggested':
                self._show_suggestions(*msg[1:])
                finished = True
            else:
                messagebox.showerror(msg[1], msg[2])
                self.status.set(msg[1])
                finished = True
        if finished:
            self._set_busy(False)
        else:
            self.after(100, self._poll)

    # ---------- results ----------
    def _show_results(self, stops, skipped, out, objective, min_success, accuracy, unplanned_rows):
        r = out.result
        counts, edges = np.histogram(r.total[r.success], bins=30) if r.success.any() else ([], [])
        self._render_results({
            'version': RESULTS_VERSION, 'name': None, 'created': datetime.now().isoformat(timespec='seconds'),
            'route_file': os.path.basename(self.path) if self.path else None, 'route': self.route.to_dict(),
            'objective': objective, 'accuracy': accuracy, 'min_success': min_success, 'target': len(out.plan), 'feasible': out.feasible,
            'success_rate': r.success_rate, 'stops_fished': len(set(out.plan.values())),
            'time_per_cast': r.time_per_cast(), 'evaluations': out.evaluations,
            'stats': {k: {'time': r.stat(k), 'casts': r.stat(k, r.casts)} for k in OBJECTIVES},
            'plan': report(stops, out), 'skipped': skipped, 'unplanned': unplanned_rows, 'leave': out.leave,
            'histogram': {'counts': [int(c) for c in counts], 'edges': [float(e) for e in edges]},
        })
        self.tabs.select(self.results_tab)
        self.status.set('Done.')

    def _render_results(self, v):
        """Fill the Results tab from a result view: a fresh run or a loaded results file."""
        self.result_view = v
        self.save_results_btn.state(['!disabled'])
        route = v['route_file'] or 'an unsaved route'
        self.results_name.set((f"{v['name']}  ·  " if v['name'] else '') + f"{route}  ·  {v['created'].replace('T', ' ')}")
        objective = v['objective']
        # results saved before the target was a setting were all for 36
        text = f"{v.get('target', 36)} fish   ·   Success {v['success_rate']:.1%}   ·   {v['stops_fished']} stops   ·   " \
               f"{v['time_per_cast']:.1f} s per cast   ·   {v['evaluations']} plans searched   ·   " \
               f"goal {objective}, {v['accuracy']} accuracy"
        if not v['feasible']:
            text = f"No plan reached {v['min_success']:.0%} success; this is the safest plan found.\n" + text
        self.totals_var.set(text)
        self.stats_tree.delete(*self.stats_tree.get_children())
        for k in OBJECTIVES:
            name = ('Mean' if k == 'mean' else k.upper()) + ('  (goal)' if k == objective else '')
            st = v['stats'][k]
            self.stats_tree.insert('', 'end', values=(name, mmss(st['time']), f"{st['time']:.0f}", f"{st['casts']:.0f}"),
                                   tags=('goal',) if k == objective else ())
        self.res_tree.delete(*self.res_tree.get_children())
        for row in v['plan']:
            self.res_tree.insert('', 'end', values=(
                row['scene'], ', '.join(row['species']), row['group'], row['route_index'] + 1, row['pool'],
                f"{row['width']:g}", f"{row['fished_share']:.0%}", f"{row['bites_mean']:.1f}",
                f"{row['time_mean']:.0f}", f"{row['time_p90']:.0f}"))
        lines = [f'Stop {i + 1} ({scene}) has no usable pool: ' + '; '.join(f'{k}: {v}' for k, v in reasons.items())
                 for i, scene, reasons in v['skipped']]
        t = self.skipped_text
        t.configure(state='normal', height=min(max(len(lines), 1), 4))  # grows to 4 lines, then scrolls
        t.delete('1.0', 'end')
        t.insert('1.0', '\n'.join(lines))
        t.configure(state='disabled')
        self.unplanned_tree.delete(*self.unplanned_tree.get_children())
        for row in v['unplanned']:
            self.unplanned_tree.insert('', 'end', values=(row['species'], f"{row['luck']:.0%}", ', '.join(row['rooms'])))
        self.leave_tree.delete(*self.leave_tree.get_children())
        for n, row in enumerate(v.get('leave', []), 1):
            self.leave_tree.insert('', 'end', values=(n, f"#{row['route_index'] + 1} {row['scene']}", row['group'],
                                                      leave_text(row), f"{row['saved']:.0f} s"))
        if 'leave' not in v:  # saved when this table still ranked single fish
            self.leave_tree.insert('', 'end', values=('', 'Older results:', 'run again', 'to rank pools', ''))
        self.leave_tree.heading('saved', text=f'Saves ({objective})')
        self._histogram()

    def _save_results(self):
        if not self.result_view:
            return
        name = simpledialog.askstring('Save results', 'Name for these results:', parent=self,
                                      initialvalue=self.result_view['name'] or '')
        name = (name or '').strip()
        if not name:
            return
        path = os.path.join(RESULTS, re.sub(r'[<>:"/\\|?*]', '_', name) + '.txt')
        if os.path.exists(path) and not messagebox.askyesno('Save results', f'{os.path.basename(path)} already exists. Replace it?'):
            return
        os.makedirs(RESULTS, exist_ok=True)
        self.result_view['name'] = name
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(self.result_view, fh, indent=1, ensure_ascii=False)
        self._render_results(self.result_view)
        self.status.set(f'Saved results to {path}.')

    def _open_results(self):
        path = filedialog.askopenfilename(initialdir=RESULTS if os.path.isdir(RESULTS) else ROOT,
                                          filetypes=[('Results', '*.txt')])
        if not path:
            return
        try:
            with open(path, encoding='utf-8') as fh:
                v = json.load(fh)
            if not isinstance(v, dict) or v.get('version') != RESULTS_VERSION:
                raise ValueError('not a results file from this app')
            self._render_results(v)
        except (OSError, ValueError, KeyError, TypeError) as e:
            return messagebox.showerror('Cannot open results', f'{path}: {e}')
        self.tabs.select(self.results_tab)
        self.status.set(f'Opened results {path}.')

    def _histogram(self):
        c = self.canvas
        c.delete('all')
        if not self.result_view or not self.result_view['histogram']['counts']:
            return
        counts, edges = self.result_view['histogram']['counts'], self.result_view['histogram']['edges']
        mean, p90 = self.result_view['stats']['mean']['time'], self.result_view['stats']['p90']['time']
        W, H, pad, base = max(c.winfo_width(), 300), max(c.winfo_height(), 120), 30, 20
        span = (edges[-1] - edges[0]) or 1

        def x(v):
            return pad + (v - edges[0]) / span * (W - 2 * pad)
        top = max(counts)
        for n, lo, hi in zip(counts, edges[:-1], edges[1:]):
            c.create_rectangle(x(lo), H - base - n / top * (H - base - 25), x(hi) - 1, H - base, fill='#7a9cc6', width=0)
        c.create_line(pad, H - base, W - pad, H - base)
        c.create_text(pad, H - base + 10, text=mmss(edges[0]), anchor='w')
        c.create_text(W - pad, H - base + 10, text=mmss(edges[-1]), anchor='e')
        for v, label, color in ((mean, 'mean', '#222'), (p90, 'P90', '#c33')):
            c.create_line(x(v), 12, x(v), H - base, fill=color, dash=(4, 2))
            c.create_text(x(v) + 3, 12, text=f'{label} {mmss(v)}', anchor='nw', fill=color)
        c.create_text(W / 2, H - base + 10, text='total fishing time (successful runs)')


def main():
    root = tk.Tk()
    root.geometry('1250x780')
    App(root, GameData())
    root.mainloop()
