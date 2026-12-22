# Evaluation plan: bars set before the runs

Written 2026-12-23, before the inner band and the Steam estimate were run. Results go in the last section; the bars above it
are not edited afterwards. If one ever is, the change and the reason are listed there.

**Seen beforehand (so not fully blind):** an earlier test on 7 games gave an error of 0.28 and range coverage from 27% (ARK) to
83%. The median FPS of each of the 15 games was also known. The bars below were chosen knowing that.

Errors are on log(1 + FPS). "Coverage" = share of individual measurements inside the range. "Width" = top / bottom.

## 1. Data
Removed: single results of exactly 0 FPS (a finished benchmark cannot average 0). Nothing else is removed. High values,
strange-looking settings and caps stay, because they may be real.

## 2. Ranges for the 15 measured games
- Test: the same 15 groups of graphics cards as before; each card is predicted by a model that never saw it. Corrections for
  one card are learned from the other cards.
- Outer range: at least 80% per card, dedicated and integrated separately (unchanged rule).
- Inner band: 25th to 75th percentile models, widened until coverage per card reaches 50%.
  **Passes if coverage per card is 45-60%, for dedicated and for integrated cards separately.**
- Noisy games: a game whose own coverage per card is below 80% (outer) or 50% (inner) gets extra width. The amount for one card
  is learned from the other cards only.

## 3. FPS estimate for Steam games without measurements
- Test: leave one GAME out, on all 15 measured games. Requirements come from Steam where linked, otherwise from
  `data/game_requirements_manual.csv`.
- Main model (decided now): FPS = effect of the hardware and settings + effect of the game. The hardware part is learned from the
  other 14 games. The game part is a ridge regression on requirement scores, RAM and year; its inputs and strength are chosen
  inside those 14 games only. The range comes from the errors on those 14 games, each game counting equally, 10th to 90th
  percentile.
- Compared, but never used to pass: the earlier requirement model, and ignoring the game.

**Passes only if all four hold:**
1. mean coverage over the 15 games is at least 75%;
2. the worst single game is at least 50%;
3. median width is under 4;
4. on integrated graphics (the laptops this site is for), mean coverage over the games is at least 75%. If only this one fails, the
   estimate may be shown for dedicated cards and stays hidden for integrated graphics.

## 4. If it fails: a Light / Medium / Heavy tier
- A game's tier is its FPS on one reference PC (GTX 1060 6 GB, Core i5-7600K, 1080p, high): Light 120 or more, Medium 70-119,
  Heavy under 70. The prediction uses the same main model with that game left out.
- **Passes only if:** at least 11 of 15 games get the right tier, no Light game is called Heavy or the reverse, and it is right for
  at least 3 more games than always answering the most common tier.
- If that fails too, nothing is shown.

## 5. RAM and memory channels
A penalty is added only if a source measured our kind of chip and we know what memory the FPS rows had.

## Results (2026-12-23)

Everything here is VERIFIED (computed by the scripts named) unless marked INFERRED. All tests use graphics cards or games the model had
not seen. "Per card" gives every graphics card the same weight.

### Changes made after the plan was written
- The data has no plain "GTX 1060 6 GB". The reference PC uses "NVIDIA GeForce GTX 1060 6 GB 9Gbps". Changed before any result was seen.
- The inner band is widened until it covers 50% per card **and** per single result; the plan says per card only. This matters only for
  integrated graphics. With the plan's rule the per-card coverage there jumps from 44% to 61% in one step and only 26-33% of
  single results are inside, so 5 chips cannot confirm either version. We kept the wider one.
- **Tier: changed after seeing the results.** The three-way test passed, but the final formula never gives a value under 70 FPS inside the
  tested range, so it can never say "Heavy" (it would call Cyberpunk 2077 "Medium"). The site therefore shows only "Light" or
  "Medium or heavier". No threshold was moved.

### Ranges (`scripts/train_v2.py bands`; 22,732 setups, 200,938 single results)

| | Before: inside / width | After: inside / width | Inner band: inside / width | Inner bar 45-60% |
|---|---|---|---|---|
| Dedicated, per card | 80.4% / 2.62x | 80.1% / 2.57x | 50.2% / 1.60x | **passes** |
| Integrated, per card | 82.0% / 4.65x | 84.4% / 5.47x | 70.5% / 2.81x | **fails** (too wide, 5 chips) |

Width is the top divided by the bottom. The worst single card still has 0% of its results inside the range.
Integrated inner band per chip: Vega 11 95%, Vega 8 72%, HD 2500 29%, HD 5500 57%, Iris 6100 100% (2 results).
Typical error (log units): 0.210 for all rows, 0.433 for integrated.

### FPS for Steam games without measurements: **FAILS**, not shown (`scripts/eval_steam_estimate.py`)

| Condition | Result | |
|---|---|---|
| Mean coverage at least 75% | 78.7% | passes |
| Worst game at least 50% | **37.5%** (Grand Theft Auto V); Minecraft 45%, Rocket League 48% | **fails** |
| Median width under 4x | 3.14x | passes |
| Integrated mean at least 75% | 79.9% | passes |

Error 0.319 log units, against 0.431 when the game is ignored and 0.367 for the earlier requirement model. A looser bar of
"75% coverage and under 4x" alone would have passed.

### Tier
Three-way: 11 of 15 right (the minimum), no Light/Heavy mix-up, most common tier 8 of 15: **passes, only just**. Heavy was never predicted.
As shown (Light or not): 12 of 15 right, against 8 of 15 for always saying "Light". Wrong: Fortnite and Rocket League (called heavier than they
are) and Grand Theft Auto V (called light). It rests almost entirely on the RAM the page asks for.

### RAM penalty: not added
Published tests of single against dual channel differ from about 27% to 90%, none covers our main chips reliably, and we do not know
what memory the FPS rows had, so a penalty could be counted twice.
