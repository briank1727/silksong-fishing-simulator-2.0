# Silksong Fishing: Catch Chances and Time per Fish

This document explains which fish you'll catch in a given pool and how long each bite takes. It's worked out from the game's decompiled C# and the Linecaster Lure's PlayMaker FSM, and every rule links to the FSM state or source line it comes from.

The hook and the fight that follows aren't covered: you just mash the button, and they don't change which fish you get or how long you wait. All times below run **from the lure landing in the water to the bite**.

## Sources

| Source | What it gives us |
|---|---|
| `Linecaster Lure` → FSM **"Control"** | Pool abundance, the interest roll, wait times, nibbles. Decoded to [FSMDump/Lure FSM.txt](../../FSMDump/Lure%20FSM.txt); line numbers below refer to this file. |
| [ReelbugSource.cs](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs) | Which catch table a pool uses |
| [ReelbugGroup.cs](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs) | The weighted fish roll and the pity system |
| [Reelbug.cs](../../ExportedProject/Assets/Scripts/Assembly-CSharp/Reelbug.cs) | Per-fish data: difficulty, required lure, tool affinities |
| [catch_tables.csv](catch_tables.csv) | Every catch table's fish, weights and base chances (generated from the ReelbugGroup dumps; columns in [Data Files.md](Data%20Files.md)) |

---

## 1. Overview

```
Lure lands in water / lava
 │
 ▼
Roll a fish (§3)  ◄── Lifeblood Lure: if the fish isn't a lifeblood fish, wait 0.5 s and roll again (§3.4)
 │
 ▼
Check pool abundance (§4) and roll interest (§5) → pick a wait time
 │
 ▼
Pick a difficulty preset (§6) → set the number of nibbles
 │
 ▼
Wait (paused during false nibbles, §7) → nibbles → BITE
```

**Time to bite ≈ wait time + false-nibble delays + nibble time** (+ 0.5 s per Lifeblood Lure reroll).

---

## 2. Lures and where you can fish

The current lure is `PlayerData.LinecasterToolState` (Check Type, [L1780](../../FSMDump/Lure%20FSM.txt#L1780)).

| Value | Lure | Fish it can catch |
|---|---|---|
| 0 | Standard | Fish that don't need a particular lure |
| 1 | Lava Lure | Fish that don't need a particular lure. No fish in the game requires it, so its only use is fishing in lava. Works **only in lava**; in water it sinks and catches nothing ([L2537](../../FSMDump/Lure%20FSM.txt#L2537)). Otherwise it behaves exactly like the Standard lure: lifeblood fish get weight 0 (§3.2), and there are no rerolls (§3.4). `Is Lava Lure` is only read where the lure enters a liquid (Water Enter, Lava Enter, Lava Fall Enter), never during the fish roll. |
| 2 | Lifeblood Lure | **Only** lifeblood fish (§3.4). In the code this lure is called "Lifeblood", and in the FSM it's called "Locket". |

**Where nothing can be caught** (Water Enter, [L610](../../FSMDump/Lure%20FSM.txt#L610)):
- Anywhere in the `ABYSS` map zone.
- Water whose `ReelbugSource` has `rejectReelbugLure` set ([ReelbugSource.cs:28](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L28)).
- Water with the Lava Lure, and lava with any other lure.

---

## 3. Which fish you catch

**Get Reelbug Reference** ([L2383](../../FSMDump/Lure%20FSM.txt#L2383)) calls `ReelbugSource.GetReelbug` ([ReelbugSource.cs:57](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L57)).

### 3.1 Which table is used
1. **One-off catch.** Some pools have a `reelbugGroupPersistent` table (the code comments it as "one-off linecaster catches, eg. rosary strings"). Until you've caught from it, each cast rolls `Random.Range(1, 100) <= chance` ([L60](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L60)).
   - Unity's integer `Random.Range` doesn't include the maximum, so the roll is 1–99. The real chance is **chance / 99**, and 100 at a chance of 99 or more.
   - It's marked as caught **the moment it's rolled**, not when you land it (`caughtReelbugPersistent = true` before returning, [L62](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L62)). It never rolls again, so if that bite escapes, or the Lifeblood Lure rerolls it away (§3.4), the one-off is gone.
   - **The loss is permanent.** The flag is saved through a `PersistentBoolItem` on the pool's object ([ReelbugSource.cs:33-47](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L33-L47)). In all 11 one-off pools it has `IsSemiPersistent: 0` (read from the scene bundles), so it survives death, benches and save-quits.
   - **It belongs to the pool, not the table.** The one-off table, its chance and the caught flag are all fields of the pool's `ReelbugSource`. Pools that share a one-off table each have their own flag: rolling Item Rosary String Frayed at bonegrave leaves it available at greymoor_15 and shadow_27.
   - **The same item can also be in the normal table.** At bonegrave, Rosary String Frayed is both the one-off (20.2% per cast) and a normal entry in the Bonegrave table (2.6% at fresh pity). Catching it from the normal table doesn't set the flag, so you can get it there first (about 13% of the time from fresh pity) and still get the one-off copy later. Other one-off items appear in normal tables of other pools, and those copies never run out: Shard Pouch (Lava Dock Mid 13.2%, Lava Dock High 2.5%), Rosary String Medium (Citadel Towers High 3.0%) and Rosary String Frayed (Citadel Towers Low 2.9%).
2. **The pool's own table** (`reelbugGroup`), if it has one.
3. **Otherwise, the map zone's default table** ([L69](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L69)).

### 3.2 The weighted roll ([ReelbugGroup.cs](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs))
Each fish in a table has a weight. Fish that need a lure you don't have get weight 0 ([L45–52](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs#L45-L52)). The weights for every table are listed in [catch_tables.csv](catch_tables.csv).

The pick is made by `Probability.GetRandomItemRootByProbability` ([Probability.cs:83](../../ExportedProject/Assets/Scripts/Assembly-CSharp/Probability.cs#L83)), and it has a quirk:
1. The fish are sorted by weight, lightest first.
2. The roll total is the sum of the weights, but **every weight-0 entry adds 1** to the total. The code's own tooltip says "If probability = 0, it will be considered 1".
3. A weight-0 entry takes up no space in the range, so it can never be picked. Its extra 1 sits past the end of the range, and that part belongs to the **last fish in sorted order**, which is the heaviest.

```
T     = sum of weights + (number of weight-0 entries)
P(i)  = weight_i / T                  for every fish except the heaviest
P(hv) = (weight_hv + zeros) / T       for the heaviest fish
```

**Heaviest means the current weight, pity included.** The sort ([Probability.cs:143](../../ExportedProject/Assets/Scripts/Assembly-CSharp/Probability.cs#L143)) compares the weights used for this roll, so the bonus moves to whichever fish has grown heaviest. Junk is treated like any other fish and can take it: in the four Bay Blue Island tables the heaviest non-lifeblood entry is junk, which gets **87.5%** with a Standard lure (Bay Mansion Basement: 25%).

When two or more fish tie for heaviest, the one that comes last in the table gets the bonus. The sort compares weight only, so ties stay in whatever order .NET's `List.Sort` leaves them: lists of 4–16 items use insertion sort, which keeps equal weights in table order. For exactly 3 items .NET uses a short fixed sequence of swaps instead, and that can flip equal weights; above 16 items it uses introsort, whose tie order is hard to predict (only the unused Test Reelbug Junk table is that large). Two fish with the same base weight that are both skipped grow by the same 1.4×, so a tie lasts until one of them is caught. Every lifeblood table has 4–16 entries.

**The zero is only for the roll.** The lure check writes 0 into `probabilities`, the array used for this roll. The pity weights in `baseProbabilities` are never zeroed, so a lifeblood fish you can't catch keeps growing ×1.4 on every roll ([L66](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs#L66)). If you switch to the Lifeblood Lure on the same table later in the session, that fish starts with the built-up weight (about 29× its base after 10 rolls), so its first catches come fast and with few rerolls.

**Why it matters.** Using a lure that a fish requires but you don't have zeroes that fish's weight, which gives the table's heaviest fish +1. Two tables also have a weight-0 entry built in: Lava Fields Right and Lava Fields_Mid.

**Example: Lava Fields Right**, with weights `0, 1, 0.2, 1, 1, 1`:
- T = 4.2 + 1 = 5.2.
- The last of the four weight-1 fish has an effective weight of 2, so its chance is **38.5%**.
- The other three weight-1 fish get **19.2%** each.

### 3.3 Pity system
After every roll, the chosen fish's weight resets to its base value, and **every other fish's weight is multiplied by 1.4** ([L66](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs#L66)). A fish that hasn't been picked for *k* rolls has weight `base × 1.4^k`.

Example: a table with fish A (base weight 90) and B (base weight 10), while B keeps not coming up:

| Roll | A weight | B weight | P(B) |
|---|---|---|---|
| 1 | 90 | 10 | 10.0% |
| 2 | 90 | 14 | 13.5% |
| 3 | 90 | 19.6 | 17.9% |
| 4 | 90 | 27.4 | 23.4% |
| 5 | 90 | 38.4 | 29.9% |

A resets to 90 each time it's picked, so only B grows. With three or more fish, all the unpicked ones grow together.

What the pity counter covers:
- **It's shared by the table, not the pool.** The weights live on the `ReelbugGroup` asset itself (a ScriptableObject, fields `baseProbabilities` / `probabilities`), so every pool that uses the same table shares one pity state. Changing rooms doesn't reset it.
- **When pity resets depends on the kind of table.** Pity lives only in memory (the fields aren't serialized), so it's lost whenever Unity unloads the table asset and loads it again from the bundle.
  - **Zone default tables** are referenced by the always-loaded Global Reelbug Settings, so they're never unloaded. The game resets them by hand when you quit to the menu: `Reelbugs.ResetProbabilities()` ([GameManager.cs:5605](../../ExportedProject/Assets/Scripts/Assembly-CSharp/GameManager.cs#L5605)) loops over `mapZoneDefaultGroups` only ([Reelbugs.cs:44-59](../../ExportedProject/Assets/Scripts/Assembly-CSharp/GlobalSettings/Reelbugs.cs#L44-L59)). Dying doesn't reset them.
  - **A pool's own table** is referenced only by pools in loaded scenes. It resets when an unused-asset unload runs while none of its pools are loaded. Those unloads happen on quit to menu (single-mode scene load), loading a save (`RunContinueGame`), respawning after death (`ReadyForRespawn`), fast travel, and on any transition when free memory is under 512 MB ([SceneLoad.cs:406-417](../../ExportedProject/Assets/Scripts/Assembly-CSharp/SceneLoad.cs#L406-L417)). Walking room to room normally keeps it.
  - This is inferred from Unity's asset-unloading behaviour and hasn't been tested in-game.
- **Every roll counts**, including Lifeblood Lure rerolls (§3.4).
- **The one-off roll in §3.1 is separate** and doesn't touch the pity counter.
- **Dead code.** There's a "junk ×10 near walls" rule, but `isNearEdge = false;` ([L34](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs#L34)) means it never applies.

### 3.4 Lifeblood Lure rerolls
In Interest Score ([L2071](../../FSMDump/Lure%20FSM.txt#L2071), action 2), the FSM checks `Is Locket Lure = true` and `Attracted To Locket = false`. If both hold, it goes to **Locket Retry** ([L3035](../../FSMDump/Lure%20FSM.txt#L3035)), waits **0.5 s**, and rolls again. `Attracted To Locket` is true only for fish whose required lure is Lifeblood (`Reelbug.GetAttractedToLocket`).

With the Lifeblood Lure, then, you only ever land lifeblood fish. Every fish the pool rolls passes through this check (Get Reelbug Reference → Interest Score), with these edge cases:
- **One-off catches are lost.** A one-off item isn't a lifeblood fish, so it's rerolled away, and since it was already marked as caught (§3.1) it never comes back.
- **No lifeblood fish in the table:** every roll is rejected and the lure rerolls every 0.5 s forever, so nothing bites.
- **Exceptions:** a `KelpPsalmCylinder` snag skips the roll entirely (§3.5). A `NoReelbugs` result is checked first and ends as Depleted. Each failed roll adds 0.5 s and also raises the lifeblood fish's weight by 1.4×, so rerolls rarely run long:

```
expected rerolls ≈ (1 / p) − 1    where p = lifeblood fish weight / (lifeblood + no-requirement fish weight)
```

This is an upper bound, because p grows with each reroll.

**Each reroll costs real time.** Locket Retry's `Wait` has `realTime: False`, so it runs a full 0.5 s on the game clock. The other states in the loop (Get Reelbug Reference, Splash Surface Child Fallback, Interest Score) have no waits and run at once. The rerolls happen before the wait for the bite starts, so their time adds straight onto that cast. Simulated first cast from fresh pity (50,000 runs each):

| Table | Rerolls (mean) | Time added |
|---|---|---|
| Bay Kelp Deep (one lifeblood fish) | 3.7 | 1.9 s |
| Bay Kelp East | 2.4 | 1.2 s |
| Bay Blue Island (mostly lifeblood) | 0.5 | 0.3 s |

Later casts in a session need fewer, because each rejected roll raises the lifeblood fish's pity, while the rejected fish reset when picked.

**Only the Lifeblood Lure rerolls.** The test reads `Is Locket Lure` alone; the Lava Lure is never checked here (§2).

**Which lifeblood fish you land.** A failed reroll multiplies every lifeblood fish's weight by the same 1.4, so their ratios to each other never change. The fish you land is therefore picked in proportion to the lifeblood fish's weights alone. [catch_tables.csv](catch_tables.csv) lists these as the `chance_lifeblood` column.

### 3.5 Special results
- **`NoReelbugs`.** If the fish rolled has the `NoReelbugs` behaviour, the pool is treated as **Depleted** (§4).
- **Snagged item.** A `KelpPsalmCylinder` snag skips §4–§6. It uses a 3–4 s wait and 2–3 nibbles (Psalm Cylinder, [L2747](../../FSMDump/Lure%20FSM.txt#L2747)).

---

## 4. Pool abundance

Each pool stores a fish count in the `Value` variable of its **"Corpse Splash"** FSM. The lure reads it on every roll (Abundance Check, [L1242](../../FSMDump/Lure%20FSM.txt#L1242)):

| Order | Condition | Result |
|---|---|---|
| 1 | Ocean (`Is Ocean`). No pool in the game sets this. | **Med** |
| 2 | Fish left > 6 | **Med**. This includes > 16, which should be High (bug, §8). |
| 3 | Fish left 2–6 | **Low** |
| 4 | `Large Pool`: water wider than 30 units (§4.2) | **Low** |
| 5 | Otherwise (1 or fewer) | **Depleted**: nothing will bite |

How the count drops:
- **One fish per bite** (Hooked, [L833](../../FSMDump/Lure%20FSM.txt#L833): `IntAdd Reelbugs Remaining -1`, then written back to `Corpse Splash.Value`).
- **Ten when the fish are scared away**, down to a minimum of 1. Oceans are exempt ([ReelbugSource.cs:91–110](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugSource.cs#L91-L110)).

So for a normal pool (not ocean, not a large pool) that starts with **S** fish:

| Bites | Abundance |
|---|---|
| bites 1 to S − 6 | Med (only if S > 6) |
| the next 5 bites (count 6 → 2) | Low |
| after S − 1 bites in total | Depleted |

**Large pools** (§4.2) never run out: at 1 fish or fewer they drop to Low instead of Depleted.

Every pool's table, width and fish limit is listed in [pools.csv](pools.csv).

### 4.1 Starting fish count
The count is rolled by the pool's Corpse Splash FSM when the room loads, but **only if the count is 0**. If a saved count exists (§4.3), it's kept. Lava pools use a shared template (decoded in [Corpse Splash Template.txt](../../FSMDump/Corpse%20Splash%20Template.txt)); water pools have their own copy (decoded in [Corpse Splash Water Region.txt](../../FSMDump/Corpse%20Splash%20Water%20Region.txt)). Both roll the count the same way:

1. **Density tier** (`Randomise Abundance`, a weighted pick with weights 0.5 / 1 / 0.5). The FSM names these LOW / MEDIUM / HIGH, but they only set the starting count. They are not the Medium / Low abundance levels the lure checks on every cast (see the table at the top of §4), which depend only on how many fish are left.

   | Density tier (FSM event) | Chance | Fish per unit of width |
   |---|---|---|
   | Sparse (`LOW`) | 25% | 0.3 |
   | Normal (`MEDIUM`) | 50% | 0.7 |
   | Dense (`HIGH`) | 25% | 1.0 |

2. **Width**: the world width of the pool's surface collider (`BoundsBoxCollider`), clamped to **5–100**.
3. **Count** = width × fish per unit × a random **0.8–1.2**, rounded to the nearest whole number (`ConvertFloatToInt`, rounding mode Nearest).

```
min count  = round(width × 0.24)
max count  = round(width × 1.2)
mean count ≈ width × 0.675
```

Example: a pool 20 units wide starts with 5–24 fish, about 13.5 on average.

### 4.2 Large pools
Water pools have one more step in Calculate Reelbugs: `FloatTestToBool Pool Width > 30 → Large Pool`. Any water pool wider than 30 units (after the clamp) is a large pool and never depletes. Lava pools use the template, which has no `Large Pool` variable, so lava always runs out.

### 4.3 When counts are kept or reset
- **Leaving the room keeps the count.** Every pool has a semi-persistent `PersistentIntItem`, which saves the Corpse Splash `Value` when you leave and restores it when you come back ([PersistentIntItem.cs](../../ExportedProject/Assets/Scripts/Assembly-CSharp/PersistentIntItem.cs)).
- **Dying resets every count.** `GameManager.PlayerDead` calls `ResetSemiPersistentItems`, which clears the saved counts, so every pool rerolls the next time its room loads.
- **Quitting resets every count too.** Semi-persistent items are skipped when the game is saved (`SceneData` `OnBeforeSerialize` keeps only items with `IsSemiPersistent` false, [SceneData.cs:128](../../ExportedProject/Assets/Scripts/Assembly-CSharp/SceneData.cs#L128)), so after quitting to the menu and loading the save, every pool rerolls.
- **Resting at a bench can refill depleted water pools.** On the `BENCHREST` event, a water pool with 1 fish or fewer sets its count to 0 (Reset Reelbugs?), so it rerolls on the next room load. Pools with more than 1 fish are left alone. Lava pools have no bench reset. Only pools in a loaded room can receive the event, so this most likely affects only the pools in the room you rest in.


---

## 5. Wait time

The wait time is the countdown from the lure settling in the water to the **first real nibble**, not to the bite. Total time to bite = wait + time added by false nibbles (§7) + the nibbles themselves (§6). §9 adds all three together.

### 5.1 Interest score ([Interest Score, L2071](../../FSMDump/Lure%20FSM.txt#L2071))
```
Interest = RandomInt(1..100) + B

B = +10  no wall within 10 units left or right of the lure   (actions 8–11)
  +  5   Magnetite Dice equipped                              (actions 12–13)
  + 10   this fish is attracted to one of your equipped tools (action 14)
  − 10   this fish is repelled by one of your equipped tools  (action 15)
```
- **Wall check.** It's measured from the lure with horizontal raycasts. A wall within 3 units is meant to give −20, but that's lost to a bug (§8).
- **Tool affinity** comes from each fish's `affinityTools` / `disaffinityTools` lists, so B can differ from fish to fish in the same pool. [fish.csv](fish.csv) lists which tools each fish likes or dislikes. For example, four of the five lifeblood fish (Plasmella, Plasmified Gel, Plasmified Squibble, Watertokk) like the Deep Pearl, and Plasmamor likes the Volt Filament.

### 5.2 Wait range

| Abundance | Condition | Wait range | Mean | Evidence |
|---|---|---|---|---|
| Med | Interest > 50 | 3–9 s | 6 s | [L1979](../../FSMDump/Lure%20FSM.txt#L1979), [L2002](../../FSMDump/Lure%20FSM.txt#L2002) |
| Med | Interest ≤ 50 | 10–22 s | 16 s | [L2017](../../FSMDump/Lure%20FSM.txt#L2017) |
| Low | always | 10–22 s | 16 s | [L2032](../../FSMDump/Lure%20FSM.txt#L2032) |

**Chance of the short wait in a Med pool** (the roll is 1–100, so each point of B is 1%):
```
P(short) = (50 + B) / 100
```

| B | P(short) |
|---|---|
| 0 | 50% |
| +10 | 60% |
| +15 | 65% |
| +25 | 75% |

### 5.3 Tool multipliers
- **Attraction** ([L2881](../../FSMDump/Lure%20FSM.txt#L2881)): both ends of the range are multiplied by a random **0.7–0.95** (mean 0.825). The minimum is clamped to 2 s, but that never binds: the smallest possible minimum is 3 × 0.7 = 2.1 s.
- **Repulsion** ([L2906](../../FSMDump/Lure%20FSM.txt#L2906)): both ends are multiplied by a random **1.1–1.2** (mean 1.15).
- **Both multipliers are uniform.** They come from PlayMaker's `RandomFloat`, which is `Random.Range(min, max)` ([RandomFloat.cs:31](../../ExportedProject/Assets/Scripts/Assembly-CSharp/HutongGames/PlayMaker/Actions/RandomFloat.cs#L31)).
- **One draw scales both ends.** The multiplier is drawn once and applied to the minimum and the maximum, then the wait is drawn uniformly inside the scaled range. The multiplier is uniform but the final wait isn't (it's the product of two uniform draws); its mean is still the multiplier's mean times the unscaled mean.
- **They stack.** A fish attracted by one equipped tool and repelled by another goes through both states, so its range is scaled by both draws (0.77–1.14 overall), while the interest bonuses cancel (+10 − 10).

The actual wait is uniform within the final range (Wait Start, [L2938](../../FSMDump/Lure%20FSM.txt#L2938)).

### 5.4 Expected wait
```
Med:  E[wait] = m × ( P(short) × 6  +  (1 − P(short)) × 16 )
Low:  E[wait] = m × 16
      m = 1, or ≈0.825 with attraction, or ≈1.15 with repulsion
```

---

## 6. Nibbles (by difficulty)

The difficulty comes from the fish's `Catch Difficulty` ([Difficulty, L1395](../../FSMDump/Lure%20FSM.txt#L1395)).

When the wait runs out, the fish nibbles **n** times, with a random pause after each nibble. After the last pause it bites ([Nibble L932](../../FSMDump/Lure%20FSM.txt#L932), [Nibble Pause L910](../../FSMDump/Lure%20FSM.txt#L910)).

| Preset | Nibbles n | Pause | **Expected nibble time** | Evidence |
|---|---|---|---|---|
| Junk | 2–3 | 1–2 s | 3.75 s | [L1422](../../FSMDump/Lure%20FSM.txt#L1422) |
| Easy | 2–3 | 1–2 s | 3.75 s | [L1455](../../FSMDump/Lure%20FSM.txt#L1455) |
| Normal | 1–4 | 0.75–1.75 s | 3.1 s | [L1486](../../FSMDump/Lure%20FSM.txt#L1486) |
| Hard | 1–5 | 0.6–1.75 s | 3.5 s | [L1517](../../FSMDump/Lure%20FSM.txt#L1517) |

```
E[nibble time] = mean(n) × mean(pause)
```

---

## 7. False nibbles

While waiting ([Wait For Reelbug, L2282](../../FSMDump/Lure%20FSM.txt#L2282)):
- **Countdown.** `Wait Time` counts down by 1 per second, and only while the FSM is in this state. When it reaches 0, the nibbles begin.
- **False nibbles.** A separate random 5–20 s timer triggers a **false nibble**. The FSM leaves the waiting state while it happens, so **the countdown pauses**.
- **Bursts.** After each false nibble, `SendRandomEventV4` either resumes waiting or plays another false nibble 0.75–1.25 s later. It's 50/50, but neither result can happen 3 times in a row (`eventMax 2`, `missedMax 2`). A burst adds about **0.75 s** on average ([False Nibble Pause, L2998](../../FSMDump/Lure%20FSM.txt#L2998)).
- **Timer restarts.** The 5–20 s timer starts over every time waiting resumes.

In practice false nibbles add about **+0.4 s** to a Med wait and **+0.7 s** to a Low wait.

**Junk is the exception.** For Junk fish, `False Nibble Is Real Nibble = true` (Junk, [L1422](../../FSMDump/Lure%20FSM.txt#L1422)), so the first false nibble starts the real nibbles:
```
Junk wait = min(wait time, Uniform(5, 20))
```
That makes Junk bite noticeably sooner, especially in Low pools.

---

## 8. Bugs that affect the odds

1. **High abundance can't be reached.** In Abundance Check, `on HIGH ABUNDANCE -> Med Abundance` ([L1243](../../FSMDump/Lure%20FSM.txt#L1243)). The High Abundance state ([L1964](../../FSMDump/Lure%20FSM.txt#L1964)) would give the short wait for interest above 20 (about 80% at B = 0), but it never runs. Pools with more than 16 fish behave like Med.
2. **The near-wall penalty never applies.** Two actions write to the same variable:
   ```
   7.  ConvertBoolToInt  Has Clearance       -> Clearance Score   false=-20 true=0    (wall within 3 units)
   11. ConvertBoolToInt  Has Great Clearance -> Clearance Score   false=0   true=10   (no wall within 10 units)
   17. IntAdd            Interest Score += Clearance Score
   ```
   `ConvertBoolToInt` assigns rather than adds ([ConvertBoolToInt.cs:51](../../ExportedProject/Assets/Scripts/Assembly-CSharp/HutongGames/PlayMaker/Actions/ConvertBoolToInt.cs#L51)), and a wall within 3 units is also within 10. So action 11 always overwrites the −20 with 0.
3. **The junk-near-edge multiplier is dead code** (`isNearEdge = false;`, [ReelbugGroup.cs:34](../../ExportedProject/Assets/Scripts/Assembly-CSharp/ReelbugGroup.cs#L34)).
4. **A weight-0 fish boosts the heaviest fish instead of counting as weight 1.** The tooltip promises that 0 is treated as 1. But the 1 is added only to the roll total, so its share goes to the heaviest fish (§3.2).

---

## 9. Expected time to bite

From the lure landing to the bite, including false nibbles. These are simulated means over 100,000 casts each.

| Pool | B | Junk | Easy | Normal | Hard |
|---|---|---|---|---|---|
| Med | 0 | 12.5 s | 15.1 s | 14.5 s | 14.9 s |
| Med | +10 (open water) | 11.9 s | 14.1 s | 13.5 s | 13.8 s |
| Med | +15 (open water + Magnetite Dice) | 11.6 s | 13.5 s | 12.9 s | 13.3 s |
| Med | +25 (open + Magnetite Dice + attraction*) | 11.0 s | 12.5 s | 11.8 s | 12.2 s |
| Low | any | 15.3 s | 20.4 s | 19.8 s | 20.2 s |

\*The +25 row adds attraction's +10 to the score but leaves out its ×0.825 wait multiplier. With both, a Med, Normal fish at B = +20 averages **10.7 s**. With repulsion and nothing else, a Med, Normal fish averages **16.2 s**.

**Estimating time for a whole pool:**
```
Total ≈ Σ over each fish caught of (time to bite for that fish's difficulty, at the pool's abundance then)
      + the hook, fight and reel time you add yourself
```
Example: a normal pool starting with 10 fish, open water, no tools, all Normal fish.
- The first 4 bites are at Med: 4 × 13.5 s.
- The next 5 bites are at Low: 5 × 19.8 s.
- Total: about **153 s** of waiting before the pool is depleted.

---

## 10. Not verified

- **Bench reset reach.** Which FSMs receive `BENCHREST`, and whether resting refills pools in other rooms, wasn't traced. §4.3 assumes it only reaches the room you're in.
- **Raycast layer.** Layer 8 is assumed to be terrain.
- **One-off save IDs.** All 11 one-off pools store an empty `PersistentBoolItem` ID; the game is assumed to fill it in from the pool's scene and object name. At the 3 lava one-off pools the object holds two save components, and the semi-persistent one is assumed to be the fish count (§3.1).
- **Sort implementation.** The tie rule in §3.2 assumes Unity's runtime uses the .NET reference `List.Sort`.
- **PlayMaker frame cost.** Whether each state change in the Lifeblood reroll loop costs an extra frame (about 0.017 s at 60 fps) wasn't checked (§3.4).
- **In-game testing.** The §9 times come from a simulation of the FSM logic, not from timing the game.
