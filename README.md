# Fishing reference

## Layout

| Folder | What's in it |
|---|---|
| `docs/` | The fishing reference (Markdown), the raw tables (CSV) and the optimizer's design |
| `data/` | Machine-readable data the scripts read and write |
| `tools/` | Scripts that extract and regenerate the data and docs |
| `silkfish/` | The route optimizer: `python -m silkfish` opens the GUI, `python -m silkfish rank …` is the old per-pool ranking |
| `routes/` | Saved routes (created on first save) |
| `results/` | Saved results, one JSON `.txt` per name (created on first save) |
| `tests/` | Optimizer tests: `python -m pytest tests` |

| File | What's in it |
|---|---|
| [docs/Fishing Mechanics.md](docs/Fishing%20Mechanics.md) | How catch chances, pool abundance, wait times and nibbles work, with evidence from the FSM and the C# source |
| [docs/Data Files.md](docs/Data%20Files.md) | What each CSV below holds, column by column |
| [docs/catch_tables.csv](docs/catch_tables.csv) | All 101 non-boss catch tables (ReelbugGroups): each fish's difficulty, rarity, weight and base chance with each lure |
| [docs/fish.csv](docs/fish.csv) | Every fish: difficulty, rarity, required lure, tool affinity, and the tables it appears in |
| [docs/pools.csv](docs/pools.csv) | Every fishing pool: its catch table, one-off catch, width, fish limit, and average bites at Medium and in total |
| [docs/Optimizer Plan.md](docs/Optimizer%20Plan.md) | How the route optimizer (36 unique fish in the least time) works: assumptions, simulation, search, GUI, known limitations |
| [data/groups.json](data/groups.json) | The catch table data in machine-readable form |
| [data/pools.json](data/pools.json) | The pool data in machine-readable form, plus each map zone's default table |
| [tools/build_fishing_data.py](tools/build_fishing_data.py) | Regenerates the CSV files in `docs/` and `groups.json` from the dump folders and `pools.json` |
| [tools/extract_pools.py](tools/extract_pools.py) | Reads every scene bundle directly and writes `pools.json` (needs UnityPy) |
| [tools/fish_time.py](tools/fish_time.py) | Ranks pools by expected fishing time for target fish and your setup, e.g. `python tools/fish_time.py Mandara --dice --tool "Deep Pearl"` (or `python -m silkfish rank …`). Assumes a fresh pool and pity (also after every refill), +10 placement only for pools wider than 20, and counts FSM time only (no cast, fight or reel time) |

## Route optimizer
Finds where to fish along your route to get 36 unique non-junk fish (or another target you set) in the least fishing time. Its assumptions and design are in [docs/Optimizer Plan.md](docs/Optimizer%20Plan.md).
```
pip install numpy        # pytest too, to run the tests
python -m silkfish
```
1. Add the rooms your route passes, in order. Search by scene, area, catch table or fish (e.g. `mandara`, `greymoor raggle`), then double-click a room or press Enter. Each new stop copies the loadout of the row above it.
2. To change equipment for a stretch, select those rows (shift/ctrl-click), set the lure and tools, and click **Apply to selected**. **Fill down** copies one row's loadout to every row below it.
3. Untick any pool that's out of bounds in the **Pools** panel.
4. Pick the target number of fish (default 36), the goal (mean, P75, P90 or P95), the accuracy (fast ≈ 6 s, normal ≈ 30 s, accurate ≈ 3 min) and the minimum success rate in the **Route** tab's toolbar, then click **Run**. The plan opens in the **Results** tab. **Save results…** asks for a name and saves everything shown to `results/<name>.txt` (JSON); **Open results…** shows a saved one again. These four are remembered between sessions (in `settings.json`) and apply to whatever route you open.
5. Optionally click **Suggest pools** in the **Suggestions** tab (about a minute). It lists the best pools outside your route for each lure (5 Standard, 3 Lava, 1 Lifeblood) that would cut fishing time, how much each would save, and where in the route it would go. See [docs/Optimizer Plan.md §12](docs/Optimizer%20Plan.md#12-suggesting-pools).
6. **Play the plan:** at each stop in the results, cast until you have every species in its *Catch* column, then move on. Skip a stop whose species you already caught by chance, and stop fishing at your target (36 by default). Each unplanned fish you catch lets you leave one planned fish behind: the *After a lucky fish* table ranks the pools where that saves the most and says which fish are OK to leave. *Fished* says how often a stop is needed at all.

The times count only the time from lure landing to bite (no casting, fight, reel or walking), and assume you never lose a fish and never die, rest at a bench or save-quit mid-route. See the design doc's [known limitations](docs/Optimizer%20Plan.md#11-known-limitations).

## Updating
The script reads `../FSMDump`, `../reelbugreferences`, `../reelbugs` and `../toolitems` (next to this repo folder), plus the decrypted text sheets in `data/` for in-game names. After exporting more data into those folders, run:
```
python tools/build_fishing_data.py
```
The script recognises assets by their fields, so files from different bundles can share the folder:

| Field in the asset | Treated as |
|---|---|
| `reelbugGroup` | a catch table |
| `catchDifficulty` + `requiredLureType` | a fish |
| `rewardTier` | a fish's collectible item |

Before writing anything, the script checks two things:
- its chance calculation matches a direct simulation of the game's pick code;
- every fish a catch table points to was exported.

**About `data/EN_*.txt`.** These are English text sheets: `Bay` holds the fish names and the Deep Pearl, and `Tools` holds the other tool names. They were decrypted from `ExportedProject/Assets/Resources/languages/` using the key in `StringEncrypt.cs` (AES, ECB mode). If a name ever shows up as its internal asset name, its sheet is probably missing from `data/`. The one boss table and the boss fish are left out of the CSV files on purpose, but they're still in `groups.json`.

## Pool data
`tools/extract_pools.py` doesn't need UABEA exports. It reads the game's bundles directly with [UnityPy](https://github.com/K0lb3/UnityPy) (`pip install UnityPy`):
- the map zone defaults, from `globalsettings_assets_all.bundle`;
- each pool's `ReelbugSource`, Corpse Splash FSM, collider width, rotation and save component, from every scene bundle.

It takes about 10 minutes. By default it reads the bundles in `../ExportedProject/Assets/StreamingAssets/aa/StandaloneWindows64`; pass a different `StandaloneWindows64` folder to read another game version. Then run `python tools/build_fishing_data.py` to rebuild `docs/pools.csv`.

## Special tables
Not every table is an ordinary zone pool:
- **`Item …` tables** (Rosary Strings, Beast Shard, Pristine Core, Shard Pouch) are most likely the one-off catch tables (`reelbugGroupPersistent`).
- **`… Junk Only`** tables hold only junk.
- **`Test …`** tables look like development leftovers.
