# Fishing pools

Every water and lava surface you can cast into, generated from the scene bundles by `extract_pools.py`. See [Fishing Mechanics.md](Fishing%20Mechanics.md) §4 for the rules behind these columns.

- **Table**: the catch table in [Catch Tables.md](Catch%20Tables.md). "(zone default)" means the pool has no table of its own and uses its map zone's default.
- **Fish limit**: the starting fish count, rolled from the pool's width when the room loads. Shown as range (average). Widths are clamped to 5–100 first, so every pool wider than 100 rolls 24–120.
- **Bites at Medium**: the average number of bites while more than 6 fish are left (shorter waits). **Bites total**: the average number of bites before the pool depletes; "∞" for large pools, which never deplete.
- Counts are kept when you leave the room and reset when you die. Depleted water pools also refill after resting at a bench in the same room.
- 121 objects with fishing settings but no pool (hazard colliders such as "damager") are left out.


## No map zone set

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| aqueduct_05_festival | Surface Water Region NotPlaying | water | White Lake | — | 138.99 | 24–120 (67.5) | 61.5 | ∞ | large pool |

## ABYSS

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| abyss_03 | Lava Box | lava | Lava | — | 42.11 | 10–51 (28.4) | 22.4 | 27.4 | **no fishing** (Abyss zone) |
| abyss_05 | Surface Water Region | water | Pharloom Generic (zone default) | — | 186.11 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (Abyss zone); large pool |
| abyss_05 | Surface Water Region | water | Pharloom Generic (zone default) | — | 186.11 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (Abyss zone); large pool |
| abyss_07 | Surface Water Region | water | Pharloom Generic (zone default) | — | 128.38 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (Abyss zone); large pool |
| abyss_08 | Surface Water Region | water | Pharloom Generic (zone default) | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | **no fishing** (Abyss zone); large pool |
| abyss_09 | Lava Box | lava | Lava Dock Low | — | 8.42 | 2–10 (5.7) | 0.7 | 4.7 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box | lava | Lava Dock Low | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (1) | lava | Lava Dock Low | — | 19.9 | 5–24 (13.4) | 7.5 | 12.4 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (10) | lava | Lava Dock Low | — | 9.25 | 2–11 (6.2) | 1.1 | 5.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (11) | lava | Lava Dock Low | — | 9.25 | 2–11 (6.2) | 1.1 | 5.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (12) | lava | Lava Dock Low | — | 9.25 | 2–11 (6.2) | 1.1 | 5.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (13) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (14) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (15) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (16) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (17) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (18) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (19) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (20) | lava | Lava Dock Low | — | 7.75 | 2–9 (5.2) | 0.4 | 4.2 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (6) | lava | Lava Dock Low | — | 21.14 | 5–25 (14.3) | 8.3 | 13.3 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (7) | lava | Lava Dock Low | — | 21.14 | 5–25 (14.3) | 8.3 | 13.3 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (8) | lava | Lava Dock Low | — | 21.14 | 5–25 (14.3) | 8.3 | 13.3 | **no fishing** (Abyss zone) |
| abyss_09 | Lava Box (9) | lava | Lava Dock Low | — | 9.25 | 2–11 (6.2) | 1.1 | 5.2 | **no fishing** (Abyss zone) |

## AQUEDUCT

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| aqueduct_01 | Surface Water Region | water | Swamp Aqueduct High | — | 278.53 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| aqueduct_03 | Surface Water Region | water | Swamp Aqueduct Low | — | 291.37 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| aqueduct_04 | Surface Water Region | water | Swamp Aqueduct Low | — | 116.94 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| aqueduct_05 | Surface Water Region (1) | water | Swamp Aqueduct High | — | 27.44 | 7–33 (18.5) | 12.5 | 17.5 | — |
| aqueduct_05 | Surface Water Region NoFleaGames | water | White Lake | — | 138.99 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| aqueduct_06 | Surface Water Region | water | Swamp Aqueduct High | — | 59.52 | 14–71 (40.2) | 34.2 | ∞ | large pool |
| aqueduct_08 | Surface Water Region | water | Swamp Aqueduct Low | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |

## BAY_FORT

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bay_fort_01 | Surface Water Region | water | Bay Fort | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_fort_02 | Surface Water Region | water | Bay Fort Inside | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| bay_fort_07 | Surface Water Region | water | Bay Fort | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |

## BELLTOWN

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| belltown_room_spare | Surface Water Region | water | No Reelbugs | — | 2.73 | 1–6 (3.4) | 0.0 | 2.4 | — |

## BONETOWN

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bonegrave | Surface Water Region | water | Bonegrave | Item Rosary String Frayed (20% per cast) | 33.85 | 8–41 (22.8) | 16.8 | ∞ | large pool |

## CITY_OF_SONG

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| arborium_05 | Surface Water Region | water | Memorium Shellwood | — | 48.62 | 12–58 (32.8) | 26.8 | ∞ | large pool |
| arborium_05 | Surface Water Region (1) | water | Memorium Shellwood | — | 10.06 | 2–12 (6.8) | 1.5 | 5.8 | — |
| arborium_05 | Surface Water Region (2) | water | Memorium Shellwood | — | 10.06 | 2–12 (6.8) | 1.5 | 5.8 | — |
| arborium_09 | Surface Water Region | water | Memorium Verdania | — | 25.15 | 6–30 (17.0) | 11.0 | 16.0 | — |
| song_07 | Surface Water Region | water | Citadel Junk Only | — | 15.09 | 4–18 (10.2) | 4.6 | 9.2 | — |
| song_10 | Surface Water Region | water | Citadel Spa | — | 11.74 | 3–14 (7.9) | 2.6 | 6.9 | — |
| song_10 | Surface Water Region (1) | water | Citadel Spa | — | 11.74 | 3–14 (7.9) | 2.6 | 6.9 | — |
| under_07b | Surface Water Region | water | Citadel Fountain | Item Rosary String Medium (35% per cast) | 9.72 | 2–12 (6.6) | 1.4 | 5.6 | — |
| under_07b | Surface Water Region (1) | water | Citadel Fountain | — | 8.33 | 2–10 (5.6) | 0.7 | 4.6 | — |
| under_07b | Surface Water Region (3) | water | Citadel Fountain | — | 9.13 | 2–11 (6.2) | 1.0 | 5.2 | — |
| under_19 | Lava Box (1) | lava | Lava Cauldron | — | 170.34 | 24–120 (67.5) | 61.5 | 66.5 | — |
| under_19b | Lava Box (1) | lava | Lava Cauldron | — | 35.24 | 8–42 (23.8) | 17.8 | 22.8 | — |

## CLOVER

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| clover_01 | Surface Water Region (2) | water | Verdania (zone default) | — | 27.94 | 7–34 (18.9) | 12.9 | 17.9 | — |
| clover_01b | Surface Water Region | water | Verdania (zone default) | — | 27.94 | 7–34 (18.9) | 12.9 | 17.9 | — |
| clover_01b | Surface Water Region (1) | water | Verdania (zone default) | — | 27.94 | 7–34 (18.9) | 12.9 | 17.9 | — |
| clover_02c | Surface Water Region | water | Verdania (zone default) | — | 52.18 | 13–63 (35.2) | 29.2 | ∞ | large pool |
| clover_02c | Surface Water Region (1) | water | Verdania (zone default) | — | 40.2 | 10–48 (27.1) | 21.1 | ∞ | large pool |
| clover_02c | Surface Water Region (3) | water | Verdania (zone default) | — | 34.51 | 8–41 (23.3) | 17.3 | ∞ | large pool |
| clover_02c | Surface Water Region (4) | water | Verdania (zone default) | — | 49.84 | 12–60 (33.6) | 27.6 | ∞ | large pool |
| clover_03 | Surface Water Region | water | Verdania (zone default) | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| clover_04b | Surface Water Region (1) | water | Verdania (zone default) | — | 251.35 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| clover_04b | Surface Water Region (2) | water | Verdania (zone default) | — | 251.35 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| clover_06 | Surface Water Region | water | Verdania (zone default) | — | 84.67 | 20–102 (57.2) | 51.2 | ∞ | large pool |
| clover_10 | Surface Water Region (2) | water | Verdania (zone default) | — | 36.89 | 9–44 (24.9) | 18.9 | ∞ | large pool |
| clover_10 | Surface Water Region (4) | water | Verdania (zone default) | — | 17.6 | 4–21 (11.9) | 6.1 | 10.9 | — |
| clover_16 | Surface Water Region | water | Verdania (zone default) | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| clover_16 | Surface Water Region (1) | water | Verdania (zone default) | — | 35.21 | 8–42 (23.8) | 17.8 | ∞ | large pool |
| clover_16 | Surface Water Region (2) | water | Verdania (zone default) | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| clover_16 | Surface Water Region (4) | water | Verdania (zone default) | — | 23.33 | 6–28 (15.7) | 9.7 | 14.7 | — |
| clover_18 | Surface Water Region | water | Verdania (zone default) | — | 259.14 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| clover_19 | Surface Water Region | water | Verdania (zone default) | — | 39.16 | 9–47 (26.4) | 20.4 | ∞ | large pool |
| clover_21 | Surface Water Region | water | Verdania (zone default) | — | 71.97 | 17–86 (48.6) | 42.6 | ∞ | large pool |

## CRAWLSPACE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| crawl_02 | Surface Water Region | water | Moss Crawl | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |

## DOCKS

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bone_east_01 | Lava Box | lava | Lava Dock High | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_12 | Lava Box | lava | Lava Dock High | — | 48.68 | 12–58 (32.9) | 26.9 | 31.9 | — |
| dock_02 | Lava Box | lava | Lava Dock Mid | — | 168.43 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_02b | Lava Box | lava | Lava Dock Mid | — | 168.43 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_03c | Lava Box | lava | Lava Dock Mid | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_03d | Lava Box | lava | Lava | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_04 | Lava Box | lava | Lava Dock Mid | — | 30.32 | 7–36 (20.5) | 14.5 | 19.5 | — |
| dock_05 | Lava Box | lava | Lava | — | 67.37 | 16–81 (45.5) | 39.5 | 44.5 | — |
| dock_08 | Lava Box | lava | Lava | — | 48.68 | 12–58 (32.9) | 26.9 | 31.9 | — |
| dock_09 | Lava Box | lava | Lava | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_11 | Lava Box | lava | Lava Dock Low | — | 14.27 | 3–17 (9.6) | 4.1 | 8.6 | — |
| dock_12 | Lava Box | lava | Lava Dock Low | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_13 | Lava Box | lava | Lava Dock Low | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_15 | Lava Box | lava | Lava Dock Low | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| dock_16 | Lava Box | lava | Lava Marrow Right | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| room_forge | Lava Box | lava | Lava Dock Mid | Item Beast Shard (10% per cast) | 67.37 | 16–81 (45.5) | 39.5 | 44.5 | — |

## DUSTPENS

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| dust_02 | Surface Water Region | water | Swamp Sinners Low | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| dust_04 | Surface Water Region | water | Swamp Sinners Mid | — | 38.56 | 9–46 (26.0) | 20.0 | ∞ | large pool |
| dust_04 | Surface Water Region (1) | water | Swamp Sinners Mid | — | 38.56 | 9–46 (26.0) | 20.0 | ∞ | large pool |
| dust_05 | Surface Water Region | water | Swamp Sinners High | — | 144.78 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| dust_05 | Surface Water Region (2) | water | Swamp Sinners High | — | 54.73 | 13–66 (36.9) | 30.9 | ∞ | large pool |
| dust_06 | Surface Water Region (1) | water | Swamp Sinners High | — | 34.36 | 8–41 (23.2) | 17.2 | ∞ | large pool |
| dust_09 | Surface Water Region | water | Swamp Bilewater Low | — | 164.81 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| dust_09 | Surface Water Region (1) | water | Swamp Bilewater Low | — | 39.22 | 9–47 (26.5) | 20.5 | ∞ | large pool |
| dust_10 | Surface Water Region | water | Swamp Sinners Mid | — | 23.51 | 6–28 (15.9) | 9.9 | 14.9 | — |
| dust_10 | Surface Water Region (1) | water | Swamp Sinners Mid | — | 30.85 | 7–37 (20.8) | 14.8 | ∞ | large pool |
| dust_10 | Surface Water Region (2) | water | Swamp Sinners Mid | — | 16.58 | 4–20 (11.2) | 5.5 | 10.2 | — |
| dust_11 | Surface Water Region | water | Swamp Sinners Low | — | 34.36 | 8–41 (23.2) | 17.2 | ∞ | large pool |
| dust_barb | Surface Water Region | water | Swamp Sinners Low | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shadow_01 | Surface Water Region (3) | water | Swamp Bilewater High | — | 45.27 | 11–54 (30.6) | 24.6 | ∞ | large pool |
| shadow_03 | Surface Water Region | water | Swamp Bilewater Low | — | 19.28 | 5–23 (13.0) | 7.1 | 12.0 | — |
| shadow_03 | Surface Water Region (1) | water | Swamp Bilewater Low | — | 19.33 | 5–23 (13.0) | 7.1 | 12.1 | — |
| shadow_03 | Surface Water Region (2) | water | Swamp Bilewater Low | — | 19.89 | 5–24 (13.4) | 7.5 | 12.4 | — |
| shadow_03 | Surface Water Region (3) | water | Swamp Bilewater Low | — | 16.43 | 4–20 (11.1) | 5.4 | 10.1 | — |
| shadow_05 | Surface Water Region | water | Swamp Bilewater Low | — | 30.18 | 7–36 (20.4) | 14.4 | ∞ | large pool |
| shadow_05 | Surface Water Region (1) | water | Swamp Bilewater Low | — | 30.18 | 7–36 (20.4) | 14.4 | ∞ | large pool |
| shadow_05 | Surface Water Region (2) | water | Swamp Bilewater Low | — | 45.27 | 11–54 (30.6) | 24.6 | ∞ | large pool |
| shadow_05 | Surface Water Region (3) | water | Swamp Bilewater Low | — | 45.27 | 11–54 (30.6) | 24.6 | ∞ | large pool |
| shadow_09 | Surface Water Region | water | Swamp Bilewater Low | — | 126.75 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shadow_10 | Surface Water Region | water | Swamp Bilewater High | — | 35.66 | 9–43 (24.1) | 18.1 | ∞ | large pool |
| shadow_10 | Surface Water Region (1) | water | Swamp Bilewater High | — | 12.4 | 3–15 (8.4) | 2.9 | 7.3 | — |
| shadow_10 | Surface Water Region (2) | water | Swamp Bilewater High | — | 11.27 | 3–14 (7.6) | 2.2 | 6.6 | — |
| shadow_10 | Surface Water Region (3) | water | Swamp Bilewater High | — | 11.35 | 3–14 (7.7) | 2.3 | 6.7 | — |
| shadow_10 | Surface Water Region (4) | water | Swamp Bilewater High | — | 22.27 | 5–27 (15.0) | 9.1 | 14.0 | — |
| shadow_10 | Surface Water Region (5) | water | Swamp Bilewater High | — | 29.79 | 7–36 (20.1) | 14.1 | 19.1 | — |
| shadow_10 | Surface Water Region (6) | water | Swamp Bilewater High | — | 35.74 | 9–43 (24.1) | 18.1 | ∞ | large pool |
| shadow_10 | Surface Water Region (7) | water | Swamp Bilewater High | — | 35.74 | 9–43 (24.1) | 18.1 | ∞ | large pool |
| shadow_11 | Surface Water Region | water | Swamp Bilewater Pens Outer | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shadow_12 | Surface Water Region (8) | water | Swamp Bilewater High | — | 179.05 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shadow_12 | Surface Water Region (9) | water | Swamp Bilewater High | — | 16.29 | 4–20 (11.0) | 5.3 | 10.0 | — |
| shadow_13 | Surface Water Region | water | Swamp Bilewater Pens | — | 415.81 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shadow_13 | Surface Water Region (1) | water | Swamp Bilewater Pens | — | 207.9 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shadow_16 | Surface Water Region | water | Swamp Bilewater High | — | 15.16 | 4–18 (10.2) | 4.6 | 9.2 | — |
| shadow_16 | Surface Water Region (1) | water | Swamp Bilewater High | — | 35.66 | 9–43 (24.1) | 18.1 | ∞ | large pool |
| shadow_19 | Surface Water Region | water | Swamp Bilewater High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shadow_20 | Surface Water Region | water | Swamp Bilewater Low | — | 81.83 | 20–98 (55.2) | 49.2 | ∞ | large pool |
| shadow_20 | Surface Water Region (1) | water | Swamp Bilewater Low | — | 18.32 | 4–22 (12.4) | 6.5 | 11.4 | — |
| shadow_20 | Surface Water Region (2) | water | Swamp Bilewater Low | — | 34.35 | 8–41 (23.2) | 17.2 | ∞ | large pool |
| shadow_20 | Surface Water Region (3) | water | Swamp Bilewater Low | — | 38.64 | 9–46 (26.1) | 20.1 | ∞ | large pool |
| shadow_20 | Surface Water Region (4) | water | Swamp Bilewater Low | — | 20.29 | 5–24 (13.7) | 7.8 | 12.7 | — |
| shadow_20 | Surface Water Region - phantom defeated | water | Swamp Bilewater Low | — | 13.3 | 3–16 (9.0) | 3.5 | 8.0 | — |
| shadow_20 | Surface Water Region - phantom undefeated | water | Swamp Bilewater Junk Only | — | 13.3 | 3–16 (9.0) | 3.5 | 8.0 | — |
| shadow_22 | Surface Water Region | water | Swamp Bilewater High | Item Shard Pouch (10% per cast) | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shadow_28 | Surface Water Region (3) | water | Swamp Bilewater Low | — | 11.91 | 3–14 (8.0) | 2.7 | 7.0 | — |
| shadow_weavehome | Surface Water Region | water | Swamp Bilewater Weavehome | — | 90.55 | 22–109 (61.1) | 55.1 | ∞ | large pool |
| shadow_weavehome | Surface Water Region (1) | water | Swamp Bilewater Weavehome Salt | — | 45.06 | 11–54 (30.4) | 24.4 | ∞ | large pool |

## GREYMOOR

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| greymoor_03 | Surface Water Region | water | Greymoor High | — | 34.55 | 8–41 (23.3) | 17.3 | ∞ | large pool |
| greymoor_08 | Surface Water Region | water | Greymoor Low | — | 54.82 | 13–66 (37.0) | 31.0 | ∞ | large pool |
| greymoor_12 | Surface Water Region | water | Greymoor High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| greymoor_13 | Surface Water Region | water | Greymoor High | — | 30.46 | 7–37 (20.6) | 14.6 | ∞ | large pool |
| greymoor_13 | Surface Water Region (1) | water | Greymoor High | — | 30.46 | 7–37 (20.6) | 14.6 | ∞ | large pool |
| greymoor_15 | Surface Water Region | water | Greymoor Craw | Item Rosary String Frayed (10% per cast) | 85.51 | 21–103 (57.7) | 51.7 | ∞ | large pool |
| greymoor_15b | Surface Water Region | water | Greymoor Craw | — | 151.73 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| greymoor_16 | Surface Water Region | water | Greymoor Low | Item Shard Pouch (15% per cast) | 58.22 | 14–70 (39.3) | 33.3 | ∞ | large pool |
| greymoor_21 | Surface Water Region | water | Greymoor Low | — | 57.68 | 14–69 (38.9) | 32.9 | ∞ | large pool |
| greymoor_24 | Surface Water Region | water | Greymoor High | — | 20.56 | 5–25 (13.9) | 7.9 | 12.9 | — |
| room_crowcourt_02 | Surface Water Region | water | Greymoor Craw Room | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| room_crowcourt_02 | Surface Water Region (1) | water | Greymoor Craw Room | — | 18.23 | 4–22 (12.3) | 6.4 | 11.3 | — |

## HANG

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| hang_01 | Surface Water Region | water | Citadel Junk Only | Item Rosary String Large (20% per cast) | 5.03 | 1–6 (3.4) | 0.0 | 2.4 | — |
| hang_01 | Surface Water Region (2) | water | Citadel Junk Only | — | 38.5 | 9–46 (26.0) | 20.0 | ∞ | **no fishing** (angled water); large pool |
| hang_02 | Surface Water Region | water | Citadel Towers Low | — | 100 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (angled water); large pool |
| hang_02 | Surface Water Region (1) | water | Citadel Towers Low | — | 31.51 | 8–38 (21.3) | 15.3 | ∞ | large pool |
| hang_03 | Surface Water Region | water | Citadel Towers Low | — | 31.02 | 7–37 (20.9) | 15.0 | ∞ | large pool |
| hang_09 | Surface Water Region | water | Citadel Towers High | Item Shard Pouch (25% per cast) | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| hang_09 | Surface Water Region (1) | water | Citadel Towers High | — | 10.31 | 2–12 (7.0) | 1.7 | 6.0 | **no fishing** (angled water) |
| hang_10 | Surface Water Region | water | Citadel Towers Low | — | 131.61 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| hang_13 | Surface Water Region | water | Citadel Towers High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| hang_13 | Surface Water Region (2) | water | Citadel Towers High | — | 100 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (angled water); large pool |
| hang_13 | Surface Water Region (3) | water | Citadel Towers High | — | 100 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (angled water); large pool |

## KELP_FOREST

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bay_cave_01 | Surface Water Region | water | Bay Kelp Entrance | — | 40.65 | 10–49 (27.4) | 21.4 | ∞ | large pool |
| bay_cave_01 | Surface Water Region (2) | water | Bay Kelp Upper | — | 40.65 | 10–49 (27.4) | 21.4 | ∞ | large pool |
| bay_cave_02 | Surface Water Region | water | Bay Kelp East | — | 109.19 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_cave_03 | Surface Water Region | water | Bay Kelp West | — | 28.98 | 7–35 (19.6) | 13.6 | 18.6 | — |
| bay_cave_03 | Surface Water Region (1) | water | Bay Kelp West | — | 54.66 | 13–66 (36.9) | 30.9 | ∞ | large pool |
| bay_cave_04 | Surface Water Region | water | Bay Kelp Upper | — | 72.95 | 18–88 (49.2) | 43.2 | ∞ | large pool |
| bay_cave_05 | Surface Water Region | water | Bay Kelp Upper | — | 28.98 | 7–35 (19.6) | 13.6 | 18.6 | — |
| bay_cave_05 | Surface Water Region (2) | water | Bay Kelp Upper | — | 28.98 | 7–35 (19.6) | 13.6 | 18.6 | — |
| bay_cave_05 | Surface Water Region (3) | water | Bay Kelp Upper | — | 17.75 | 4–21 (12.0) | 6.1 | 11.0 | — |
| bay_cave_05 | Surface Water Region (4) | water | Bay Kelp Upper | — | 49.45 | 12–59 (33.4) | 27.4 | ∞ | large pool |
| bay_cave_06 | Surface Water Region | water | Bay Kelp West | — | 54.6 | 13–66 (36.9) | 30.9 | ∞ | large pool |
| bay_cave_07 | Surface Water Region (1) | water | Bay Kelp Lower | — | 50.79 | 12–61 (34.3) | 28.3 | ∞ | large pool |
| bay_cave_07 | Surface Water Region (1) | water | Bay Kelp Lower | — | 50.79 | 12–61 (34.3) | 28.3 | ∞ | large pool |
| bay_cave_08 | Surface Water Region (1) | water | Bay Kelp West | — | 64.15 | 15–77 (43.3) | 37.3 | ∞ | large pool |
| bay_cave_08 | Surface Water Region (1) | water | Bay Kelp West | — | 59.68 | 14–72 (40.3) | 34.3 | ∞ | large pool |
| bay_cave_10 | Surface Water Region Boss | water | Bay Kelp Deep Boss | — | 50.79 | 12–61 (34.3) | 28.3 | ∞ | large pool |
| bay_cave_10 | Surface Water Region Normal | water | Bay Kelp Deep | — | 50.79 | 12–61 (34.3) | 28.3 | ∞ | large pool |
| bay_cave_11 | Surface Water Region (1) | water | Bay Kelp East | — | 29.71 | 7–36 (20.1) | 14.1 | 19.1 | — |
| bay_cave_11 | Surface Water Region (5) | water | Bay Kelp East | — | 20.05 | 5–24 (13.5) | 7.6 | 12.5 | — |
| bay_cave_11 | Surface Water Region (6) | water | Bay Kelp East | — | 33.67 | 8–40 (22.7) | 16.7 | ∞ | large pool |
| bay_cave_11 | Surface Water Region (7) | water | Bay Kelp East | — | 12.03 | 3–14 (8.1) | 2.7 | 7.1 | — |
| bay_cave_12 | Surface Water Region | water | Bay Kelp Lower | — | 47.78 | 11–57 (32.3) | 26.3 | ∞ | large pool |
| bay_cave_12 | Surface Water Region (1) | water | Bay Kelp Lower | — | 31.74 | 8–38 (21.4) | 15.4 | ∞ | large pool |
| bay_cave_12 | Surface Water Region (2) | water | Bay Kelp Lower | — | 15.87 | 4–19 (10.7) | 5.0 | 9.7 | — |
| bay_cave_12 | Surface Water Region (3) | water | Bay Kelp Lower | — | 37.03 | 9–44 (25.0) | 19.0 | ∞ | large pool |
| bay_cave_sub | Surface Water Region (1) | water | Bay Kelp Lower | — | 50.79 | 12–61 (34.3) | 28.3 | ∞ | large pool |

## MOSSTOWN

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| mosstown_02c | Surface Water Region | water | No Reelbugs | — | 3.27 | 1–6 (3.4) | 0.0 | 2.4 | — |

## MOSS_CAVE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| tut_02 | Surface Water Region | water | Moss | — | 52.91 | 13–63 (35.7) | 29.7 | ∞ | large pool |

## NONE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| room_caravan_spa | Surface Water Region | water | Flea Spa | — | 72.71 | 17–87 (49.1) | 43.1 | ∞ | large pool |

## PATH_OF_BONE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bone_02 | Lava Box | lava | Lava Marrow Left | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_09 | Lava Box | lava | Lava Marrow Right | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_16 | Lava Box | lava | Lava Marrow Left | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |

## PEAK

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| peak_02 | Surface Water Region (2) | water | Peak Low | — | 101.19 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| peak_04 | Surface Water Region (1) | water | Peak Mid | — | 232.6 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| peak_05c | Surface Water Region | water | Peak Mid | — | 69.58 | 17–83 (47.0) | 41.0 | ∞ | large pool |
| peak_05e | Surface Water Region (1) | water | Peak Mid | — | 69.58 | 17–83 (47.0) | 41.0 | ∞ | large pool |
| peak_05e | Surface Water Region (2) | water | Peak High | — | 69.58 | 17–83 (47.0) | 41.0 | ∞ | large pool |
| peak_06 | Surface Water Region | water | Peak Core | — | 54.49 | 13–65 (36.8) | 30.8 | ∞ | large pool |

## PHARLOOM_BAY

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bay_01 | Surface Water Region | water | Bay Town | — | 1435.76 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_01 | Surface Water Region (1) | water | Bay Left | — | 161.62 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_03 | Surface Water Region (1) | water | Bay Left | — | 45.06 | 11–54 (30.4) | 24.4 | ∞ | large pool |
| bay_05 | Surface Water Region | water | White Lake Descent | — | 55.58 | 13–67 (37.5) | 31.5 | ∞ | large pool |
| bay_05 | Surface Water Region (1) | water | White Lake Descent | — | 44.81 | 11–54 (30.2) | 24.2 | ∞ | large pool |
| bay_05 | Surface Water Region (2) | water | White Lake Descent | — | 19.6 | 5–24 (13.2) | 7.3 | 12.2 | — |
| bay_05 | Surface Water Region (3) | water | White Lake Descent | — | 13.97 | 3–17 (9.4) | 3.9 | 8.4 | — |
| bay_05 | Surface Water Region (4) | water | White Lake Descent | — | 13.97 | 3–17 (9.4) | 3.9 | 8.4 | — |
| bay_05 | Surface Water Region (5) | water | White Lake Descent | — | 10.01 | 2–12 (6.8) | 1.5 | 5.8 | — |
| bay_06 | Surface Water Region (1) | water | Swamp Bilewater Pens Outer | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| bay_pirate_intro | Surface Water Region | water | Bay Generic (zone default) | — | 1798.55 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (you never have the rod here); large pool |
| bay_ship_01 | Surface Water Region | water | Bay Generic (zone default) | — | 28.2 | 7–34 (19.0) | 13.0 | 18.0 | **no fishing** (rejects the lure) |
| bay_ship_01 | Surface Water Region | water | Bay Generic (zone default) | — | 148.79 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_02 | Surface Water Region | water | Bay Generic (zone default) | — | 40.95 | 10–49 (27.6) | 21.6 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_02 | Surface Water Region | water | Bay Generic (zone default) | — | 148.79 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_02 | Surface Water Region | water | Bay Generic (zone default) | — | 29.69 | 7–36 (20.0) | 14.0 | 19.0 | **no fishing** (rejects the lure) |
| bay_ship_03 | Surface Water Region | water | Bay Generic (zone default) | — | 107.41 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_04 | Surface Water Region | water | Bay Generic (zone default) | — | 148.79 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_05 | Surface Water Region | water | Bay Generic (zone default) | — | 148.79 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_08 | Surface Water Region | water | Bay Generic (zone default) | — | 52.41 | 13–63 (35.4) | 29.4 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_ship_08 | Surface Water Region | water | Bay Generic (zone default) | — | 40.95 | 10–49 (27.6) | 21.6 | ∞ | **no fishing** (rejects the lure); large pool |

## SHELLWOOD_THICKET

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| shellwood_01 | Surface Water Region | water | Shellwood Low | — | 77.13 | 19–93 (52.1) | 46.1 | ∞ | large pool |
| shellwood_02 | Surface Water Region | water | Shellwood Low | — | 67.39 | 16–81 (45.5) | 39.5 | ∞ | large pool |
| shellwood_04b | Surface Water Region | water | Shellwood Low | — | 119.21 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shellwood_11 | Surface Water Region | water | Shellwood High | — | 28.79 | 7–35 (19.4) | 13.4 | 18.4 | — |
| shellwood_13 | Surface Water Region | water | Shellwood High | — | 32.89 | 8–39 (22.2) | 16.2 | ∞ | large pool |
| shellwood_14 | Surface Water Region | water | Shellwood High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shellwood_16 | Surface Water Region | water | Shellwood Low | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shellwood_18 | Surface Water Region (1) | water | Shellwood High | — | 17.27 | 4–21 (11.7) | 5.9 | 10.6 | — |
| shellwood_19 | Surface Water Region | water | Shellwood High | — | 13.06 | 3–16 (8.8) | 3.3 | 7.8 | — |
| shellwood_20 | Surface Water Region | water | Shellwood High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shellwood_25 | Surface Water Region | water | Shellwood Under | — | 46.63 | 11–56 (31.5) | 25.5 | ∞ | large pool |
| shellwood_25 | Surface Water Region (2) | water | Shellwood Under | — | 31.81 | 8–38 (21.5) | 15.5 | ∞ | large pool |
| shellwood_25 | Surface Water Region (3) | water | Shellwood Under | — | 31.81 | 8–38 (21.5) | 15.5 | ∞ | large pool |
| shellwood_26 | Surface Water Region (1) | water | Shellwood High | — | 52.83 | 13–63 (35.7) | 29.7 | ∞ | large pool |
| shellwood_26 | Surface Water Region (2) | water | Shellwood High | — | 29.72 | 7–36 (20.1) | 14.1 | 19.1 | — |

## SWAMP

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bay_04 | Surface Water Region (1) | water | Bay Left | — | 45.06 | 11–54 (30.4) | 24.4 | ∞ | large pool |
| bay_04 | Surface Water Region (2) | water | Bay Left | — | 23.09 | 6–28 (15.6) | 9.6 | 14.6 | — |
| bay_04 | Surface Water Region (3) | water | Swamp Bilewater Low | — | 19.15 | 5–23 (12.9) | 7.0 | 11.9 | — |
| bay_04 | Surface Water Region (4) | water | Swamp Bilewater Low | — | 19.15 | 5–23 (12.9) | 7.0 | 11.9 | — |
| shadow_02 | Surface Water Region | water | Swamp Bilewater Low | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| shadow_04 | Surface Water Region | water | Swamp Bilewater Low | — | 69.62 | 17–84 (47.0) | 41.0 | ∞ | large pool |
| shadow_04b | Surface Water Region (1) | water | Swamp Bilewater Low | — | 19.37 | 5–23 (13.1) | 7.2 | 12.1 | — |
| shadow_04b | Surface Water Region (2) | water | Swamp Bilewater Low | — | 27.39 | 7–33 (18.5) | 12.5 | 17.5 | — |
| shadow_04b | Surface Water Region (3) | water | Swamp Bilewater Low | — | 15.74 | 4–19 (10.6) | 4.9 | 9.6 | — |
| shadow_08 | Surface Water Region | water | Swamp Bilewater Pens Outer | — | 55.33 | 13–66 (37.3) | 31.3 | ∞ | large pool |
| shadow_15 | Surface Water Region (3) | water | Swamp Bilewater High | — | 54.91 | 13–66 (37.1) | 31.1 | ∞ | large pool |
| shadow_18 | Surface Water Region | water | Swamp Bilewater High | — | 179.18 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| shadow_21 | Surface Water Region | water | Swamp Bilewater Low | — | 19.28 | 5–23 (13.0) | 7.1 | 12.0 | — |
| shadow_21 | Surface Water Region (1) | water | Swamp Bilewater Low | — | 19.33 | 5–23 (13.0) | 7.1 | 12.1 | — |
| shadow_24 | Surface Water Region | water | Shakra Master Cave | — | 48.16 | 12–58 (32.5) | 26.5 | ∞ | large pool |
| shadow_24 | Surface Water Region (1) | water | Shakra Master Cave Outer | — | 60.8 | 15–73 (41.0) | 35.0 | ∞ | large pool |
| shadow_24 | Surface Water Region (2) | water | Shakra Master Cave Outer | — | 26.6 | 6–32 (18.0) | 12.0 | 17.0 | — |
| shadow_27 | Surface Water Region (1) | water | Swamp Bilewater Pens Outer | — | 37.46 | 9–45 (25.3) | 19.3 | ∞ | large pool |
| shadow_27 | Surface Water Region (2) | water | Swamp Bilewater Pens Outer | Item Rosary String Frayed (15% per cast) | 37.46 | 9–45 (25.3) | 19.3 | ∞ | large pool |

## THE_SLAB

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| slab_03 | Surface Water Region | water | Slab | — | 32.69 | 8–39 (22.1) | 16.1 | ∞ | large pool |
| slab_07 | Surface Water Region | water | Slab | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
| slab_12 | Surface Water Region | water | Slab | — | 33.53 | 8–40 (22.6) | 16.6 | ∞ | large pool |

## UNDERSEA

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bay_armada | Surface Water Region | water | Bay Generic (zone default) | — | 1849.44 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (flowing hazard water); large pool |
| bay_island | Surface Water Region | water | Bay Blue Island Left | — | 1342.95 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island | Surface Water Region (1) | water | Bay Blue Island | — | 1736.87 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island | Surface Water Region (2) | water | Bay Blue Island Right | — | 38.35 | 9–46 (25.9) | 19.9 | ∞ | large pool |
| bay_island_basement | Surface Water Region (3) | water | Bay Blue Island Basement | — | 87.9 | 21–105 (59.3) | 53.3 | ∞ | large pool |
| bay_island_basement_03 | Surface Water Region (1) | water | Bay Blue Island Basement | — | 376.7 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_basement_03 | Surface Water Region (2) | water | Bay Blue Island Basement | — | 376.7 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_clam | Surface Water Region | water | Bay Clam | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_pillars | Surface Water Region | water | Bay Pillars | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_tavern | Surface Water Region | water | Bay Tavern | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_test | Surface Water Region Left | water | Bay Reef Left | — | 1895.45 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_test | Surface Water Region Mid | water | Bay Reef Mid | — | 305.57 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_test | Surface Water Region Right | water | Bay Reef Right | — | 1416.17 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_island_twins | Surface Water Region | water | Bay Twins | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_mansion | Surface Water Region | water | Bay Mansion | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_mansion_basement | Surface Water Region | water | Bay Mansion Basement | — | 40.65 | 10–49 (27.4) | 21.4 | ∞ | large pool |
| bay_mansion_basement | Surface Water Region | water | Bay Mansion Basement | — | 40.65 | 10–49 (27.4) | 21.4 | ∞ | large pool |
| bay_open_sea | Surface Water Region | water | Bay Open Sea | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_raft | Surface Water Region | water | Bay Raft | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_treasure_island | Surface Water Region | water | Bay Treasure Island | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | large pool |
| bay_treasure_island | Surface Water Region | water | Bay Generic (zone default) | — | 5251.97 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (rejects the lure); large pool |
| bay_treasure_island | Surface Water Region | water | Bay Generic (zone default) | — | 1849.44 | 24–120 (67.5) | 61.5 | ∞ | **no fishing** (flowing hazard water); large pool |

## UNDERSTORE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| under_13 | Lava Box | lava | Lava Cauldron | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| under_18 | Lava Box | lava | Lava Cauldron Core | Item Pristine Core (10% per cast) | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |

## WEAVER_SHRINE

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| weave_03 | Surface Water Region | water | Moss Weave Low | — | 38.85 | 9–47 (26.2) | 20.2 | ∞ | large pool |
| weave_03 | Surface Water Region (1) | water | Moss Weave Low | — | 45.65 | 11–55 (30.8) | 24.8 | ∞ | large pool |
| weave_03 | Surface Water Region (2) | water | Moss Weave Low | — | 20.53 | 5–25 (13.9) | 7.9 | 12.9 | — |
| weave_05b | Lava Box | lava | Lava Marrow Weave | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| weave_07 | Surface Water Region | water | Moss Weave Low | — | 36.18 | 9–43 (24.4) | 18.4 | ∞ | large pool |
| weave_08 | Lava Box | lava | Lava | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| weave_11 | Surface Water Region | water | Moss Weave | — | 18.68 | 4–22 (12.6) | 6.7 | 11.6 | — |
| weave_11 | Surface Water Region | water | Moss Weave | — | 12.92 | 3–16 (8.7) | 3.3 | 7.7 | — |

## WILDS

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| bone_east_02 | Lava Box | lava | Lava Fields Left | — | 339.66 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_02b | Lava Box | lava | Lava Fields Left | — | 332.12 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_07 | Lava Box | lava | Lava Fields Left | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_08 | Lava Box | lava | Lava Fields_Mid | — | 154.95 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_09 | Lava Box | lava | Lava Fields_Mid | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_14 | Lava Box | lava | Lava Fields Right | — | 385.36 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_14b | Lava Box | lava | Lava Fields Right | — | 385.36 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_14b | Lava Box (1) | lava | Lava Fields Right | Item Beast Shard (20% per cast) | 385.36 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_lavachallenge | Lava Box | lava | Lava | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| bone_east_lavachallenge | Lava Box | lava | Lava | — | 134.74 | 24–120 (67.5) | 61.5 | 66.5 | — |
| sprintmaster_cave | Ankle Drip Region | other | Sprintmaster Cave | — | 92.11 | 22–111 (62.2) | 56.2 | 61.2 | — |

## WISP

| Scene | Object | Type | Table | One-off catch | Width | Fish limit | Bites at Medium | Bites total | Notes |
|---|---|---|---|---|---|---|---|---|---|
| wisp_02 | Surface Water Region | water | Greymoor Wisp | — | 61.2 | 15–73 (41.3) | 35.3 | ∞ | large pool |
| wisp_07 | Surface Water Region (1) | water | Swamp Sinners High | — | 67.06 | 16–80 (45.3) | 39.3 | ∞ | large pool |
