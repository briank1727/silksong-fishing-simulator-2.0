"""Extract every fishing pool from the game's scene bundles (needs UnityPy: pip install UnityPy).
Writes data/pools.json. Run build_fishing_data.py afterwards to regenerate docs/pools.csv.
Usage: python extract_pools.py [StandaloneWindows64 folder]"""
import glob, hashlib, json, math, os, sys, warnings
import UnityPy

warnings.filterwarnings('ignore')
UnityPy.config.FALLBACK_UNITY_VERSION = '6000.0.61f1'  # bundles strip their version; matches ProjectSettings
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # the repo folder: data/ and docs/ live here
DEFAULT_AA = os.path.join(ROOT, '..', 'ExportedProject', 'Assets', 'StreamingAssets', 'aa', 'StandaloneWindows64')
MAP_ZONES = ['NONE', 'TEST_AREA', 'PATH_OF_BONE', 'GREYMOOR', 'SHELLWOOD_THICKET', 'RED_CORAL_GORGE', 'CITY_OF_SONG',
             'THE_SLAB', 'GLOOM', 'DUSTPENS', 'BELLTOWN', 'HUNTERS_NEST', 'BONETOWN', 'MOSS_CAVE', 'PHARLOOM_BAY', 'DOCKS',
             'WILDS', 'WEAVER_SHRINE', 'BONECHURCH', 'MOSSTOWN', 'LIBRARY', 'CLOVER', 'UNDERSTORE', 'COG_CORE', 'PEAK',
             'DUST_MAZE', 'WARD', 'HANG', 'ARBORIUM', 'CRADLE', 'PILGRIMS_REST', 'HALFWAY_HOUSE', 'JUDGE_STEPS', 'MEMORY',
             'CRAWLSPACE', 'WISP', 'SWAMP', 'ABYSS', 'AQUEDUCT', 'SURFACE', 'FRONT_GATE', 'CORAL_CAVERNS', 'KELP_FOREST',
             'BAY_FORT', 'UNDERSEA']  # GlobalEnums.MapZone order


def typetree(obj):
    try:
        return obj.read_typetree()
    except Exception:
        return None


def zone_defaults(aa):
    """Global Reelbug Settings: map zone index -> default ReelbugGroup path id."""
    env = UnityPy.load(os.path.join(aa, 'globalsettings_assets_all.bundle'))
    for obj in env.objects:
        if obj.type.name == 'MonoBehaviour':
            t = typetree(obj)
            if t and 'mapZoneDefaultGroups' in t:
                return {MAP_ZONES[i]: g['m_PathID'] for i, g in enumerate(t['mapZoneDefaultGroups']) if g['m_PathID']}
    raise SystemExit('Global Reelbug Settings not found')


def logic_fingerprint(fsm):
    """Short hash of an FSM's states, actions and settings, to tell identical copies apart from edited ones."""
    states = [(st['name'], [tr['toState'] for tr in st['transitions']], st['actionData']['actionNames'],
               st['actionData']['byteData'], st['actionData']['paramName']) for st in fsm['states']]
    return hashlib.sha1(json.dumps(states, default=str).encode()).hexdigest()[:8]


def scene_pools(path):
    env = UnityPy.load(path)
    objs = {o.path_id: o for o in env.objects}
    names, parent, scale, rot_z, colliders, fsms, persist, sources, zone = {}, {}, {}, {}, {}, {}, {}, [], None
    for pid, o in objs.items():
        kind = o.type.name
        if kind == 'GameObject':
            names[pid] = o.read().m_Name
        elif kind == 'Transform':
            t = typetree(o)
            parent[t['m_GameObject']['m_PathID']] = t['m_Father']['m_PathID']
            scale[t['m_GameObject']['m_PathID']] = (t['m_LocalScale']['x'], t['m_LocalScale']['y'])
            q = t['m_LocalRotation']
            rot_z[t['m_GameObject']['m_PathID']] = math.degrees(2 * math.atan2(q['z'], q['w']))  # 2D: z-axis only
        elif kind == 'BoxCollider2D':
            t = typetree(o)
            colliders[t['m_GameObject']['m_PathID']] = t['m_Size']['x']
        elif kind == 'MonoBehaviour':
            t = typetree(o)
            if not t:
                continue
            go = t['m_GameObject']['m_PathID']
            if 'rejectReelbugLure' in t:
                sources.append((go, t))
            elif isinstance(t.get('fsm'), dict) and t['fsm'].get('name') == 'Corpse Splash':
                fsms[go] = t
            elif 'itemData' in t and isinstance(t['itemData'], dict) and isinstance(t['itemData'].get('Value'), int) \
                    and 'IsSemiPersistent' in t['itemData']:
                persist[go] = t['itemData']['IsSemiPersistent']
            elif 'mapZone' in t and 'overrideParticlesWith' in t:  # CustomSceneManager
                zone = MAP_ZONES[t['mapZone']]
    # Transform parent ids point at Transforms, not GameObjects: map them back
    tf_to_go = {}
    for pid, o in objs.items():
        if o.type.name == 'Transform':
            tf_to_go[pid] = typetree(o)['m_GameObject']['m_PathID']

    def world_scale_x(go):
        s = 1.0
        while go:
            s *= abs(scale.get(go, (1, 1))[0])
            go = tf_to_go.get(parent.get(go, 0), 0)
        return s

    def world_angle_z(go):
        a = 0.0
        while go:
            a += rot_z.get(go, 0.0)
            go = tf_to_go.get(parent.get(go, 0), 0)
        a = a % 360
        return min(a, 360 - a)

    def descendants_or_self(go):
        kids = {go}
        changed = True
        while changed:
            changed = False
            for g, p in parent.items():
                if tf_to_go.get(p) in kids and g not in kids:
                    kids.add(g)
                    changed = True
        return kids

    pools = []
    for go, src in sources:
        # ReelbugSource.Awake: FindFsmByName(gameObject, "Corpse Splash", children: true)
        splash_go = next((g for g in descendants_or_self(go) if g in fsms), None)
        kind = 'lava' if 'isLavaFall' in src else 'water' if 'isFlowHazard' in src else 'other'
        # SurfaceWaterRegion.angled is set at runtime from the rotation, so it isn't in the scene data
        blocked = [why for key, why in (('isLavaFall', 'lava fall'), ('isFlowHazard', 'flowing hazard water')) if src.get(key)]
        if kind == 'water' and world_angle_z(go) > 0.1:  # SurfaceWaterRegion.Start: angled if eulerAngles.z != 0
            blocked.append('angled water')
        pool = {'scene': os.path.basename(path)[:-7], 'object': names.get(go, '?'), 'map_zone': zone, 'kind': kind,
                'blocked_by': blocked,
                'table_id': src['reelbugGroup']['m_PathID'] or None,
                'one_off_table_id': src['reelbugGroupPersistent']['m_PathID'] or None,
                'one_off_chance': src['reelbugGroupPersistentChance'], 'rejects_lure': bool(src['rejectReelbugLure'])}
        if splash_go is not None:
            f = fsms[splash_go]['fsm']['variables']
            ints = {v['name']: v['value'] for v in f['intVariables']}
            bools = {v['name']: v['value'] for v in f['boolVariables']}
            width = colliders.get(splash_go)
            tmpl = fsms[splash_go].get('fsmTemplate', {}).get('m_PathID')
            pool.update({'logic': f'template {tmpl}' if tmpl else logic_fingerprint(fsms[splash_go]['fsm']),
                         'preset_count': ints.get('Value', 0), 'is_ocean': bool(bools.get('Is Ocean', 0)),
                         'large_pool': bool(bools.get('Large Pool', 0)),
                         'width': round(width * world_scale_x(splash_go), 2) if width is not None else None,
                         'uses_template': bool(fsms[splash_go].get('fsmTemplate', {}).get('m_PathID')),
                         'saved': {None: 'no', True: 'semi-persistent', False: 'persistent'}[persist.get(splash_go)]})
        pools.append(pool)
    return pools


def main():
    aa = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AA
    defaults = zone_defaults(aa)
    scenes = sorted(glob.glob(os.path.join(aa, 'scenes_scenes_scenes', '*.bundle')))
    pools = []
    for n, path in enumerate(scenes, 1):
        with open(path, 'rb') as fh:
            if b'rejectReelbugLure' not in fh.read():  # cheap filter: only scenes with a ReelbugSource
                continue
        pools += scene_pools(path)
        print(f'[{n}/{len(scenes)}] {os.path.basename(path)}: {len(pools)} pools so far', flush=True)
    for p in pools:
        p['default_table_id'] = defaults.get(p['map_zone'])
    out = os.path.join(ROOT, 'data', 'pools.json')
    json.dump({'zone_defaults': defaults, 'pools': pools}, open(out, 'w', encoding='utf-8'), indent=1)
    print(f'wrote {out}: {len(pools)} pools')


if __name__ == '__main__':
    main()
