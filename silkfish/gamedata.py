"""Catch tables and pools, and which pools a given lure can fish."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
# Reuse the game rules the reference docs are built from, so there is one copy of them
from build_fishing_data import NO_ROD_SCENES, is_large  # noqa: E402
from fish_time import norm  # noqa: E402

LURES = ('standard', 'lava', 'lifeblood')
DICE = 'Magnetite Dice'
TARGET = 36  # default target: unique non-junk species the quest needs


class GameData:
    def __init__(self, root=ROOT):
        by_name = json.load(open(os.path.join(root, 'data', 'groups.json'), encoding='utf-8'))
        self.groups = {g['path_id']: dict(g, name=n) for n, g in by_name.items()}
        raw = json.load(open(os.path.join(root, 'data', 'pools.json'), encoding='utf-8'))['pools']
        # width None: fishing settings on a hazard collider, not a pool
        self.pools = [dict(p, index=i) for i, p in enumerate(raw) if p.get('width') is not None]
        self.scenes = {}
        for p in self.pools:
            self.scenes.setdefault(p['scene'], []).append(p)
        fish = [f for g in self.groups.values() for f in g['fish']]
        self.species = sorted({f['name'] for f in fish if f['collectible']})
        self.tools = sorted({DICE} | {t for f in fish for t in f['likes_tools'] + f['dislikes_tools']})
        self._tool_by_norm = {norm(t): t for t in self.tools}

    def tool_name(self, name):
        """Canonical tool name (curly or straight apostrophes both accepted), or None if unknown."""
        return self._tool_by_norm.get(norm(name))

    def group(self, pool):
        return self.groups.get(pool['table_id'] or pool['default_table_id'])

    def pool_problem(self, pool, lure):
        """Why this lure can't fish this pool, or None if it can."""
        if pool['map_zone'] == 'ABYSS':
            return 'Abyss zone: nothing can be caught'
        if pool['rejects_lure']:
            return 'rejects the lure'
        if pool['blocked_by']:
            return ', '.join(pool['blocked_by'])
        if pool['scene'] in NO_ROD_SCENES:
            return NO_ROD_SCENES[pool['scene']]
        group = self.group(pool)
        if group is None:
            return 'no catch table'
        lava = pool['kind'] == 'lava'  # 'other' (sprintmaster_cave) is fished as water
        if lava and lure != 'lava':
            return 'lava needs the Lava Lure'
        if not lava and lure == 'lava':
            return 'the Lava Lure only works in lava'
        if lure == 'lifeblood' and not any(f['lifeblood_only'] and f['weight'] > 0 for f in group['fish']):
            return 'no lifeblood fish here: the Lifeblood Lure would reroll forever'
        return None

    @staticmethod
    def species_in(group, lure):
        """Collectible species this lure can land from this group."""
        return frozenset(f['name'] for f in group['fish']
                         if f['collectible'] and f['weight'] > 0 and f['lifeblood_only'] == (lure == 'lifeblood'))
