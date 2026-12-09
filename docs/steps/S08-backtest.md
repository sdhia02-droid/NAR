# S08: Backtest of the patrol decisions

| | |
|---|---|
| **Status** | ✅ Done: final test on **summer 2023** run exactly as fixed in advance (D45). **The D45 success rule is not met**: NAR beats fixed bases (proven) but not agents guided by climatology (not proven), and prevention does not beat the baselines |
| **Date & time spent** | 2026-12-09 · planned 1h / actual ~1.5h |
| **Technologies** | the S07 agents (121 days replayed per strategy), MongoDB `$geoNear` + 2dsphere, pandas, bootstrap confidence intervals |

## 1. Goal
Prove the *decisions* are better, not only the predictions: with the same 13 patrol units, are they closer to the fires that actually happened?

## 2. Why this technology / method
- **Same agents, different perception.** Every agent strategy runs the *same* S07 agents and rules; only the risk they receive changes. So differences between strategies come from the information, not from the code.
- **MongoDB `$geoNear`** answers "nearest patrol of this strategy, that day, to this fire" with the 2dsphere index; checked against a haversine scan.
- **Bootstrap over days** gives 95 % intervals. Fires of one day are linked (a big fire = several cell-days), so whole days are resampled.
- **Two questions, two metrics:** *response* = all fires (is a unit near the fire?), *prevention* = **new ignitions** (no fire in the cell in the 7 previous days: was a unit already there before it started?).

## 3. What we did
1. Agents made strategy-aware (`NAR_RUN`): messages and decisions are tagged with their run.
2. Forecaster **prevention rule** (`PREVENTk`): cells that burned in the k days before are left to the fire-fighters; the 10 % "high" class goes to the riskiest cells *not* burning. k = 1 and 3.
3. [`backtest/run_backtest.py`](../../backtest/run_backtest.py): runs the agents per strategy (Verifier must be OK every day), builds A, stores every unit's daily position in `patrol_positions`, scores each fire cell-day with `$geoNear`, cross-checks, bootstraps, splits all fires / new ignitions.
4. [`backtest/s08_figures.py`](../../backtest/s08_figures.py): coverage bars (both questions), share of fires vs distance.

| Strategy | Units are sent to |
|---|---|
| A FIXED | nowhere: they stay at their bases |
| B CLIMATOLOGY | the cells with the highest historical fire rate for the month |
| C NAR | the cells with the highest model risk (in practice, often cells already burning) |
| PREVENT1 / PREVENT3 | the highest model risk among cells **not** burning the day before / in the 3 days before |

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| Mongo `risk_daily` (final predictions), `resources`, `cells`, `fire_days`; climatology | `decisions` (CLIMATOLOGY, NAR, PREVENT3 × 122 days × 4 regions), `patrol_positions`, `backtest_results` (label `summer2023`), `data/outputs/s08_results_summer2023.csv`, `presentation/fig_s08_coverage_summer2023.png`, `fig_s08_distance_summer2023.png` |
| (dev run) Mongo `risk_daily` (dev predictions) | label `summer2022_variants`, `presentation/fig_s08_*_summer2022_variants.png` |

## 5. Evidence (Done when)
### Final test: summer 2023 (plan D45, fixed before looking)
Full output: [`docs/evidence/S08_backtest_summer2023.txt`](../evidence/S08_backtest_summer2023.txt). Period 1 June – 30 Sept 2023 (122 days); **135 fire cell-days** in the 4 regions, of which **67 new ignitions**. Strategies and rule exactly as written in D45: NAR judged on all fires (response), PREVENT3 on new ignitions (prevention); success = 95 % interval of the paired gain above 0 against **both** baselines.

| Strategy | All fires ≤ 20 km [95 %] | Mean distance | New ignitions ≤ 20 km [95 %] |
|---|---|---|---|
| A Fixed at bases | 46.7 % [40.1, 53.9] | 20.8 km | 49.3 % [38.1, 60.9] |
| B Agents + climatology | 59.3 % [52.1, 66.4] | 11.7 km | 53.7 % [43.2, 64.4] |
| **C NAR** | **65.2 %** [57.0, 72.8] | **10.8 km** | 44.8 % [34.4, 56.2] |
| NAR prevention, 3 days | 44.4 % [36.4, 52.3] | 15.9 km | 53.7 % [42.6, 65.2] |

| D45 test (paired gain, points [95 %]) | vs A Fixed | vs B Climatology | Verdict |
|---|---|---|---|
| NAR, all fires (response) | **+18.5 [8.4, 28.3]** ✅ | +5.9 [−2.7, 14.7] ❌ | **not met**: proven only against fixed bases |
| Prevention 3 days, new ignitions | +4.5 [−8.5, 16.9] ❌ | +0.0 [−12.7, 12.5] ❌ | **not met** |

Coverage by month (all fires, NAR vs fixed): June 16.7 vs 16.7 % (few fires, risk still low), July 60.7 vs 53.6 %, August 71.4 vs 47.6 %, September 67.8 vs 45.8 %. Checks: `$geoNear` = haversine (max 0.063 km on 200 fires), Verifier OK every day, all agents exit 0.

### Development run: summer 2022 (used to design the strategies)
Full output: [`docs/evidence/S08_backtest_summer2022_variants.txt`](../evidence/S08_backtest_summer2022_variants.txt). Period 2 June – 30 Sept 2022 (121 days); **314 fire cell-days** in the 4 regions, of which **99 new ignitions**.

| Strategy | All fires ≤ 20 km [95 %] | Mean distance | New ignitions ≤ 20 km [95 %] |
|---|---|---|---|
| A Fixed at bases | 43.9 % [39.0, 48.9] | 22.0 km | 51.5 % [42.2, 60.2] |
| B Agents + climatology | 57.6 % [52.6, 62.2] | 13.8 km | 48.5 % [39.6, 57.6] |
| **C NAR** | **64.6 %** [60.1, 69.3] | **11.1 km** | 40.4 % [30.5, 50.0] |
| NAR prevention, 1 day | 53.5 % [48.5, 58.7] | 14.0 km | 45.5 % [35.6, 54.9] |
| **NAR prevention, 3 days** | 49.7 % [44.4, 54.8] | 15.2 km | **56.6 %** [46.4, 66.4] |

Paired differences (same fires, points):

| | vs A Fixed | vs B Climatology |
|---|---|---|
| C NAR, all fires | **+20.7 [15.0, 26.3]** | **+7.0 [1.5, 12.7]** |
| C NAR, new ignitions | −11.1 [−22.6, 1.0] | −8.1 [−18.7, 2.9] |
| Prevention 3 days, new ignitions | +5.1 [−7.2, 17.5] | +8.1 [−4.2, 20.2] |
| Prevention 3 days, all fires | +5.7 [0.3, 11.2] | −8.0 [−13.9, −1.7] |

| Check | Result |
|---|---|
| `$geoNear` distances = haversine scan | ✅ max difference 0.063 km on 200 fires |
| Verifier OK on all 4 × 121 simulated days | ✅ |
| Units move in agent strategies, never in A | ✅ assertion |

## 6. What it means (say it to the jury)
- There is a **trade-off between response and prevention**. Following the model's highest risk (C) puts patrols next to fires that are already burning: best for **response** (65 % vs 44 % for fixed bases, significant). It is not prevention: for new fires, C does worse than fixed bases.
- Leaving active fires to the fire-fighters and patrolling the riskiest cells *not* burning (prevention, 3 days) gives the best coverage of **new ignitions** (57 % vs 49–52 %), but with 99 new fires in one summer the gain is **not proven** (intervals include 0).
- So NAR should offer **two modes**. The final test on summer 2023 says whether each mode beats the baselines on its own question.

**What summer 2023 says (final):**
- Response holds against **fixed bases**: +19 points, interval well above 0. Moving patrols with the forecast is clearly worth it.
- Against agents that use only the **historical fire map**, NAR's edge shrinks from +7.0 (2022, significant) to +5.9 (2023, interval −2.7 to +14.7). With 135 fires instead of 314 the interval is twice as wide; the point estimate barely moved, the proof did. **We do not claim it.**
- **Prevention** fails its own test: on 67 new ignitions it ties climatology. The 2022 hint (+8.1, not significant either) did not replicate.
- Lesson for the jury: the model's forecast advantage (S05, 933 test fires, proven) does not automatically become a patrol advantage that one summer can prove. Several summers, or a measure closer to the real decision, are needed.

## 7. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| Summer 2023 not available yet | Final predictions wait for the weather download | Built and run on summer 2022 = development data (D41); summer 2023 stays untouched |
| Scoring crashed on dates | pymongo returns naive UTC dates, our days were timezone-aware; the same mismatch would have silently left every unit "at base" in B and C | Dates normalised + assertion that units move in agent strategies, never in A |
| Overall result looked like a clear win | Persistence: patrols follow active fires | New-ignitions metric (D42) and prevention variants (D44) |
| Temptation to tune the prevention rule further | Only 99 new ignitions: more variants would fit noise | Two variants only; the test plan for 2023 is fixed now (D45) |

## 8. Decisions taken
D41 summer 2022 as development data · D42 new ignitions reported separately · D43 B uses the same agents · D44 prevention rule · **D45 test plan fixed before seeing summer 2023**. See [`DECISIONS.md`](../DECISIONS.md).

## 9. How to re-run
```powershell
cd D:\NAR
python -X utf8 backtest\run_backtest.py --start 2022-06-02 --end 2022-09-30 --label summer2022_variants --strategies CLIMATOLOGY,NAR,PREVENT1,PREVENT3
python -X utf8 backtest\s08_figures.py --label summer2022_variants
```
Final test (after S04–S06 on 2020–2024), exactly as fixed in D45:
```powershell
python -X utf8 backtest\run_backtest.py --start 2023-06-01 --end 2023-09-30 --label summer2023 --strategies CLIMATOLOGY,NAR,PREVENT3
```

## 10. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 11. Slide material
- **One figure:** `presentation/fig_s08_coverage_summer2023.png` (two panels: response / prevention).
- **One sentence for the jury:** "On summer 2023, with the same 13 patrols, NAR puts a unit within 20 km of 65 % of the fires instead of 47 % with fixed bases; its edge over agents guided by the historical fire map is not proven, and we fixed that rule before looking."
