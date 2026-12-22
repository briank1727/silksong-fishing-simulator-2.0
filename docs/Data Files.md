# Data files

The CSV files in this folder hold the raw fishing data. `tools/build_fishing_data.py` generates them, so don't edit them by hand. They open in any spreadsheet app. [Fishing Mechanics.md](Fishing%20Mechanics.md) explains the rules behind the numbers.

Conventions:
- Chances are fractions from 0 to 1, so 0.125 means 12.5%.
- Flags are `1` for yes and `0` for no.
- Lists are separated by `; `.
- An empty cell means "none" or "doesn't apply".
- The one boss table and the boss fish are left out of all three files. They're still in `data/groups.json`.

## catch_tables.csv

One row per fish per catch table (ReelbugGroup). Chances assume a **fresh pity state**, which is the first roll after loading from the main menu (Mechanics §3.3).

| Column | Meaning |
|---|---|
| `table` | Catch table name |
| `fish` | In-game fish name. Junk and items show their asset name. |
| `difficulty` | Junk, Easy, Normal or Hard. Sets the nibble pattern (Mechanics §6). |
| `rarity` | Common, Uncommon or Rare. Empty for junk, which gives no collectible. |
| `behaviour` | The fish's `behaviour` enum. `NoReelbugs` means nothing bites and the pool counts as depleted. `SnaggedItem` is a snag such as a Psalm Cylinder. |
| `lifeblood_only` | 1 if the fish can only be caught with the Lifeblood Lure |
| `weight` | Base weight in the table |
| `chance_standard` | Chance with the Standard lure, or the Lava Lure in lava. Lifeblood fish get weight 0, which adds +1 to the heaviest fish (Mechanics §3.2). |
| `chance_lifeblood` | Chance of each fish you actually **land** with the Lifeblood Lure, after the 0.5 s rerolls (Mechanics §3.4). Empty if the table has no lifeblood fish. |
| `lifeblood_first_roll` | Chance that the very first roll with the Lifeblood Lure is already a lifeblood fish. It's the same on every row of a table. |

## fish.csv

One row per fish.

| Column | Meaning |
|---|---|
| `fish` | In-game fish name |
| `difficulty` | Junk, Easy, Normal or Hard |
| `rarity` | Common, Uncommon or Rare. Empty for junk. |
| `lure` | `Lifeblood` if the fish needs the Lifeblood Lure, otherwise `any` |
| `likes_tools` | Equipped tools that attract this fish: +10 interest, wait ×0.7–0.95 (Mechanics §5) |
| `dislikes_tools` | Equipped tools that repel this fish: −10 interest, wait ×1.1–1.2 |
| `tables` | Catch tables the fish appears in. To get its chance in each one, filter `catch_tables.csv` by `fish`. |

## pools.csv

One row per water or lava surface you can cast into. The data comes from the scene bundles via `tools/extract_pools.py`. Objects that have fishing settings but no pool, such as hazard colliders, are left out.

| Column | Meaning |
|---|---|
| `map_zone` | The scene's map zone. Empty if the scene sets none. |
| `scene` | Scene name |
| `object` | The pool's object name in the scene. When two pools share a name, use `width` to tell them apart. |
| `type` | `water` or `lava` |
| `table` | The catch table the pool uses |
| `zone_default` | 1 if the pool has no table of its own and uses its map zone's default |
| `one_off_table` | The one-off catch table (rosary strings and the like), if the pool has one (Mechanics §3.1) |
| `one_off_chance` | Chance per cast of the one-off catch, until it's rolled once |
| `width` | Surface width in world units. It's clamped to 5–100 before the fish count is rolled. |
| `fish_min`, `fish_max`, `fish_mean` | Range and average of the starting fish count, which is rolled when the room loads (Mechanics §4.1) |
| `bites_medium` | Average number of bites while more than 6 fish are left. These bites have the shorter waits. |
| `bites_total` | Average number of bites before the pool depletes. Empty for large pools, which never deplete. |
| `large_pool` | 1 for water pools wider than 30. These drop to Low but never deplete (Mechanics §4.2). |
| `no_fishing` | Why nothing can be caught here, if that's the case: the pool rejects the lure, the water is a hazard, the Abyss zone, or you never have the rod in that scene |

Fish counts are kept when you leave a room and reset when you die. Depleted water pools also refill after you rest at a bench in the same room (Mechanics §4.3).
