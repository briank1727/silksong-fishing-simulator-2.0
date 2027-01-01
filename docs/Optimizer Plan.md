# Route optimizer plan

A tool for speedrunners: given the rooms a route already passes through and the equipment worn at each one, find where to fish, and for which species, to collect **36 unique non-junk fish** in the least expected fishing time.

Status: built. Run `python -m silkfish` to open the GUI. This started as the plan and now describes what was built; §11 lists the known limitations. See [Fishing Mechanics.md](Fishing%20Mechanics.md) for the game rules the simulation follows.

## 1. Assumptions

These are simplifications chosen for now. Each one can be revisited.

| Assumption | Why |
|---|---|
| **You never lose a fish.** Every bite is landed. | Fight outcome isn't modelled. |
| **Time counted:** lure landing → bite: wait, false nibbles, nibbles, and 0.5 s per Lifeblood Lure reroll. | It's everything the FSM lets us calculate. |
| **Time not counted:** casting, hooking, fight, reel, time between casts, travel between pools. Overhead for stopping at a pool is 0. | Not derivable yet. Fight and reel time is a known gap. |
| **No open-water bonus** (+10 interest), ever. | Casting far enough out costs about as much time as the bonus saves. |
| Magnetite Dice (+5) and tool likes and dislikes (±10 interest, wait ×0.7–0.95 or ×1.1–1.2) **do** apply. | |
| **Each pool is fished at most once**, and its fish count is **freshly rolled** when you reach it. | No revisits, deaths, benches or save-quits in the route (for now). |
| **Pity is per fishing group** (catch table) and **carries over** across every stop in the route that uses that group. It never resets during the route. | Pity lives on the shared table asset (§3.3 of the mechanics). Nothing in the route resets it. |
| Junk and one-off catches (rosary strings, Beast Shard, Shard Pouch, Pristine Core) **don't count** toward 36, but each still takes a bite's worth of time. | |
| `sprintmaster_cave` "Ankle Drip Region" counts as **water**. | Confirmed by the user. |
| You already have the rod when the route starts. | The quest gives it to you. |

## 2. Input: the route

The route is an **ordered** list of stops. Order matters because pity carries over between stops that share a group.

Each stop has:
- `scene`: the scene name, e.g. `shellwood_01`.
- `lure`: `standard`, `lava` or `lifeblood`, set by the user. It is never changed by the tool.
- `tools`: any of Magnetite Dice, Deep Pearl, Volt Filament, Memory Crystal, Druid's Eye, Druid's Eyes, Weavelight, Wreath of Purity. These are the only tools that change fishing.
- `excluded_pools`: pools the user marks as out of bounds.

Only scenes the user lists are considered. Routes are saved as JSON in `routes/`. A route file holds only the stops. Older files that also hold `objective`, `accuracy` and `min_success` still open; those fields are ignored.

```json
{"version": 1,
 "stops": [{"scene": "shellwood_01", "lure": "standard",
            "tools": ["Magnetite Dice"], "excluded_pools": []}]}
```

## 3. Choosing pools at a stop

1. **Drop pools that can't be fished:**
   - Abyss zone, pools that reject the lure, angled or flowing-hazard water, and no-rod scenes;
   - pools the user excluded;
   - pools the stop's lure can't fish there: Standard or Lifeblood in lava, Lava Lure in water, or the Lifeblood Lure where the group has no lifeblood fish (it would reroll forever).
2. **Group the remaining pools by fishing group** and keep the **widest pool of each group**. More fish means more bites at Medium abundance, and pools wider than 30 never deplete.
3. If a scene has pools from **several groups**, each group is its own stop, in scene order. Example: `bay_cave_01` has Kelp Entrance and Kelp Upper.
4. The output names the pool's object name and width, so the user can find it in game and check it's reachable. Positions aren't in the data, so the width is how you tell same-named pools apart.

## 4. Feasibility

Before optimizing, the tool collects the species the route's usable stops can give with their loadouts. If there are fewer than 36, it stops with:

> This route can reach only N of 36 species. Add more pools to your route.

## 5. Policy: what the player does at each stop

The optimizer outputs a **plan**: a set of 36 species, each **assigned to one stop** that can produce it.

When you play it:
- At each stop, **keep casting until you've caught every species assigned there** that you still need.
- A species caught by chance anywhere is crossed off. Later stops get shorter, and a stop with nothing left is skipped.
- Fishing ends the moment you have 36 unique species.
- **Leaving early.** Each fish caught beyond what the plan counted on is a *spare*: it lets you leave one planned fish behind. With a spare in hand, you leave a stop when exactly one of its fish is missing, that fish is OK to leave there, and the stop is the highest-ranked one still ahead (with two spares, one of the top two, and so on). See *pools to leave early* in §8 for how stops are ranked. All the times shown follow this rule.

**Success rate.** A run fails if any stop's pool runs dry (Depleted) before its assigned species are caught. Only lava pools and water pools 30 wide or less can run dry.
- The plan's **success rate** is the share of simulated runs with no such failure.
- Plans below the **minimum success rate** (default **95%**, set by the user) are rejected.
- Time statistics are measured over the successful runs.

## 6. Simulation

- Reuses the existing game logic in `tools/fish_time.py` unchanged: the weighted pick with its zero-weight quirk, fish count rolls, wait times, false nibbles and nibbles, Lifeblood rerolls, and one-off rolls.
- **For speed**, bite time depends only on difficulty, Med or Low abundance, likes or dislikes, and the Dice. Each combination's bite times are pre-sampled once and then drawn with numpy. The fish roll, pity, fish count and depletion are still simulated step by step.
- **Shared luck:** plans scored in one batch share their random numbers run for run. Fish counts always match, and the other draws match while the runs stay in step. So differences between them are mostly real, not sampling noise. The final check uses fresh luck the search never saw.
- **Per plan:** success rate, mean, P75, P90 and P95 total time, plus each stop's expected bites and time.

## 7. Optimizer

- **Objective**, chosen by the user: mean, P75, P90 or P95 total time, subject to the minimum success rate.
- **Start:** a greedy plan. It repeatedly gives the stop with the most new species per expected bite its best uncovered species. Expected bites come from a coupon-collector estimate that ignores pity. A pool that can run dry is first only used for half its expected bites.
- **Search:** simulated annealing, scored with the full simulation, so the percentile objectives and the success rate are exact. Each step scores the current plan and 15 neighbours in one batch on the same luck, then moves to the best neighbour (always if better, sometimes if worse while the temperature is high). A neighbour comes from one of these moves:
  - move a species to another stop that can give it;
  - swap a target species for one not targeted;
  - close a stop, sending its species elsewhere;
  - merge, moving to one stop every target species it can give.
- **Success rate during the search:** a plan below the minimum isn't thrown out. Its score is time × (1 + 5 × shortfall), so the search can pass through it. The final check enforces the minimum strictly.
- **Algorithm restarts:** the time budget is split across restarts. Restarts after the first begin from a randomized greedy plan.
- **Leave rules in the search:** the search itself plays every plan without leaving early. With the rules on, it put near-impossible fish in the plan just to leave them behind, searched about 30% fewer plans, and its plans were no faster when played by the final rules.
- **Final check:** the 6 best distinct plans are re-simulated with the final run count, now leaving early by quick rules: each stop's ranking is the expected bites spent on its last fish, from a formula like the coupon estimate. Simulating the rules takes about 5 s, so that's only done for the winner, which is then re-simulated with them to give the times shown. The fastest one meeting the success rate wins. If none meets it, the plan with the highest success rate is returned and marked as not meeting it.
- **Accuracy presets:**

  | Preset | Runs per plan | Search time | Restarts | Final check | Measured total | Plans searched |
  |---|---|---|---|---|---|---|
  | Fast | 100 | 5 s | 2 | 2,000 runs | 6 s | ~1,000 |
  | Normal | 300 | 30 s | 4 | 10,000 runs | 32 s | ~2,900 |
  | Accurate | 1,000 | 180 s | 8 | 50,000 runs | 193 s | ~6,200 |

  Measured on the route through every water scene (132 stops). Results on that route: Fast 822 s mean / 936 s P90 at 97.9% success; Normal 817 s / 931 s at 97.5%; Accurate 811 s / 925 s at 100%.

## 8. GUI (Tkinter)

- **Layout:** three tabs at the top: **Route**, **Results** and **Suggestions**. Each has its own toolbar: Route holds New, Open, Save, Save as, the settings and Run; Results holds Open results and Save results; Suggestions holds Suggest pools. The progress bar and status line run along the bottom, under every tab.
- **Saved results:** Save results asks for a name and writes `results/<name>.txt`: JSON with everything the Results tab shows (totals, statistics, per-stop plan, skipped stops, unplanned fish, pools to leave early, the histogram's bars), plus the route, its file name, the settings and when it was run. Characters Windows forbids in file names become `_`. Open results draws a saved file again without re-running; it refuses files with a different `version`. Files saved when the app still ranked single fish to skip open normally, but need a new run to fill the pool ranking.

- **Route table:** one row per stop showing #, scene, lure and tools. Find rooms with the search box: it matches scene name, area, catch table or fish, and several words must all match (e.g. `greymoor raggle`). The list marks rooms already in the route with ✓ and rooms where nothing can be caught with *(no fishing)*. Double-click, Enter or **Add** adds the picked rooms (ctrl- or shift-click picks several). Remove (or the Delete key), and move up or down. A new stop goes after the selected row and copies that row's loadout.
- **Mass editing:** select several rows (shift- or ctrl-click), set the lure and tick tools, then **Apply to selected**. **Fill down** copies the selected row's loadout to every row below it.
- **Pool panel:** for the selected row, list the scene's pools with their width and group, and say why a pool can't be fished with that row's lure. Untick a pool to mark it out of bounds.
- **Settings:** target number of fish (default 36; wherever this document says 36, or 35 for one fewer, it means this target), objective, accuracy and minimum success rate, then **Run**. These are app settings, not part of the route. They're saved to `settings.json` in the repo folder whenever they change and restored on the next launch. A missing, corrupt or invalid value falls back to its default (36, mean, normal, 95%). Changing a setting doesn't count as an unsaved route change. The optimizer runs in a background thread with a progress bar.
- **Results:**
  - per fished stop: chosen pool (object name and width), group, species to catch, the share of runs that fish it, expected bites, mean and P90 time in seconds;
  - route totals in m:ss: success rate, mean, P75, P90 and P95;
  - casts per run at the mean, P75, P90 and P95 (each its own statistic of the cast counts), and the average time per cast;
  - **fish you could catch but the plan skips:** species the route can give with its loadouts that aren't targeted, how often a successful run catches each one anyway by luck, and the route stops that have it ("(fished)" marks stops the plan fishes);
  - **pools to leave early after a lucky catch:** with one unplanned fish in hand you need only 35 planned ones, so you can leave one behind. The table ranks each fished stop by how much time that saves there, compared with catching the whole plan, using the goal metric. *OK to leave* says which fish may be the missing one: "When any 1 is left" where the odds are similar, "If only X is left" where X is much rarer than the rest (if a common fish is the one missing, keep casting: it's cheap, and the skip is worth more at a slow pool). For each stop it simulates leaving only the rarest fish, then either of the two rarest, and so on, and shows the fastest rule. Rules within 1 s of the fastest count as tied, because differences that small are simulation noise; a tie goes to the rule that covers the most fish whose chances are within 2× of each other. The last stop always says any 1, because fishing ends there with one fish missing either way. All options are simulated in one batch of 4,000 runs on the same luck. Use the skip at the highest-ranked stop still ahead; if a fish that isn't listed is the one missing, catch it and keep the skip. If following the ranking would miss the minimum success rate, pools that can run dry move to the top, marked "Can run dry: save a skip for it", because spending every skip early means catching all their fish;
  - every stop with no usable pool, and why (up to 4 lines, then it scrolls);
  - a histogram of total time with the mean and P90 marked, drawn on a Tk canvas, so matplotlib isn't needed.
- **Save and load** routes as JSON. Closing the window, **New** and **Open** ask *Save changes?* (Yes / No / Cancel) when the route or its settings changed since the last save.

### Reading the results
- **Playing the plan:** at each listed stop, cast until you have every species in its *Catch* column, then leave. If you already have them all (caught by chance earlier), skip the stop. With a lucky fish in hand, leave one behind as the *After a lucky fish* table says. Stop fishing entirely at 36.
- **Fished** is the share of simulated runs that fish that stop at all. A low share means the stop is usually a backup: its species tend to turn up earlier, or you already have 36.
- **Times** are over successful runs and count only the time from lure landing to bite (§1). Your real time adds casting, the fight and the reel, and walking to each pool.

## 9. Code layout

```
fishing/
  README.md
  data/       groups.json, pools.json, EN_*.txt
  docs/       game mechanics, generated tables, this plan
  tools/      build_fishing_data.py, extract_pools.py, fish_time.py
  silkfish/   gamedata.py   loads the data; which pools a lure can fish
              route.py      route file, validation, widest pool per group, feasibility
              evaluate.py   batched simulation of plans
              optimize.py   greedy start, annealing with restarts, final check, per-stop report
              gui.py        Tkinter app;  __main__.py  entry point
  routes/     saved routes (created on first save)
  tests/      python -m pytest tests
```

`python -m silkfish` opens the GUI. `python -m silkfish rank …` runs `tools/fish_time.py`'s per-pool ranking.

The game logic was never copied into `silkfish/`. It stays in `tools/build_fishing_data.py` (pick chances, .NET sort order, fish counts, large pools) and `tools/fish_time.py` (bite time). `silkfish` imports it, so the reference docs and the optimizer always follow the same rules.

## 11. Known limitations

- **Time not modelled:** casting, fight, reel and travel (§1). Only the time from lure landing to bite is optimized.
- **Not supported:** revisiting a pool, and deaths, benches or save-quits during the route. These reset fish counts and pity, so a route that has them will play out differently.
- **Always the widest pool of each group.** That's the best choice unless the widest pool is unreachable, in which case untick it.
- **No open-water bonus** is ever applied (§1), so open-water casts are a bit faster than the plan says.
- **Search gains are modest.** On a route through every water scene, the search beats the greedy start by about 2%. Normal and Accurate mostly buy a higher success rate, not a shorter time.
- **Fast's final check uses only 2,000 runs.** A plan right at the minimum success rate can pass by luck: one Fast plan passed at 95% but came out at 95.6% on an independent 10,000-run check. Use Normal when the success rate matters.
- **Two runs can return different plans** of similar quality, because the search stops on a time budget.
- **Tie order in tables with more than 16 fish** uses a simplified sort. Only the unused `Test Reelbug Junk` table is that large.
- **Tk on this Python install:** creating many Tk windows in one process sometimes fails with "couldn't read file … .tcl". The app creates only one window, and the tests share one.

## 10. Build order

1. ~~Reorganize the folders. The build output was checked byte-for-byte identical before and after the move.~~ Done.
2. ~~`gamedata` and `route`: load the data, filter pools, pick the widest pool per group, check feasibility. Tests.~~ Done: `silkfish/gamedata.py`, `silkfish/route.py`, `tests/test_route.py` (run `python -m pytest tests`).
3. ~~Evaluator: the plan policy, depletion and success rate, pity carried over between stops. Tests: the old self-checks, the policy always ends, and pity carries over.~~ Done: `silkfish/evaluate.py`, `tests/test_evaluate.py`. It agrees with `tools/fish_time.py` within 5%, and its bite times match §9 of the mechanics. One plan on a 132-stop route takes about 0.04 s at 100 sims and 0.09 s at 1,000 sims.
4. ~~Optimizer. Test: it beats the greedy start on a small route.~~ Done: `silkfish/optimize.py`, `tests/test_optimize.py`. Scoring plans in batches brought the cost per plan from about 33 ms to 6 ms (100 sims). On a route through every water scene, judged on independent luck, the search beats the greedy start by about 2% (825 s vs 843 s mean). Normal mostly raises the success rate (99.9% vs about 96% for Fast), not the time.
5. ~~GUI.~~ Done: `silkfish/gui.py`, `silkfish/__main__.py`, `tests/test_gui.py`.
6. ~~README and docs updates.~~ Done: this document now describes what was built, with measured preset times (§7), how to read the results (§8) and known limitations (§11).

## 12. Suggesting pools

**Suggest pools** in the GUI ([silkfish/suggest.py](../silkfish/suggest.py)) looks for pools outside the route that would save time.

1. **Candidates.** One per catch table and lure: the widest pool that lure can fish, in a scene the route doesn't visit. Only the table, width, type and loadout decide a pool's value, so this cuts about 300 pools to about 60. Water pools with lifeblood fish appear twice, once with the Standard lure and once with the Lifeblood Lure.
2. **Loadout and position.** A candidate takes the tools of the route's last stop in the same map zone and goes right after it. With no stop in that zone, it takes the route's most common tools and goes at the end. Position only changes pity order, so other slots aren't tried.
3. **Screen.** For each candidate, the greedy plan's coupon estimate of expected bites (§7) is compared with the route alone. That takes about 0.6 s for 60 candidates. The best of each lure go on: 5 Standard, 3 Lava and 1 Lifeblood, because many runs don't have the Lava or Lifeblood Lure. Each lure's picks come from different scenes, so one room's tables don't crowd out the rest.
4. **Verify.** The route alone and the route with each of the 9 are optimized with the Fast preset. All ten plans are then scored together on one route holding every candidate, over 5,000 runs on shared luck, leaving early by the quick rules (§7). A plan never fishes a candidate stop it doesn't use, so the comparison is fair. It takes about a minute in all. Results are grouped by lure, best saving first, so you can read only the rows for the lures you have.

Output per candidate: where it goes, the pool, its lure, the species the plan catches there, how many species it adds that the route can't give, the success rate, and the seconds saved at the mean and at the goal. Travel isn't modelled, so read the saving as a budget for reaching the pool and casting there.

Limits: the screen ignores pity and bite-time differences, so it can misrank close candidates (step 4 catches this among the ones it keeps). Fast plans vary by about 1–2% between runs, so savings under about 10 s are noise. Adding several pools together isn't searched.
