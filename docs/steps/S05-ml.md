# S05: Machine learning

| | |
|---|---|
| **Status** | 🟦 Pipeline built and checked on the provisional **dev split** (Done when: PASS); final run on the D07 split after the 2023–2024 weather download |
| **Date & time spent** | 2026-12-09 · planned 2h / actual ~1.5h |
| **Technologies** | scikit-learn 1.9 (logistic regression, Random Forest), LightGBM 4.7, pandas/pyarrow, HDFS (models and predictions stored back) |

## 1. Goal
A model that ranks the cells by their risk of burning tomorrow, clearly better than the two baselines, with honest metrics on a period it has never seen.

## 2. Why this technology
- The table is small after Spark (tens of thousands of rows × 43 features): it fits in memory, so scikit-learn/LightGBM on one machine is the right tool. Spark did the heavy part (S04); copying the result out of HDFS takes seconds.
- **LightGBM** (gradient-boosted trees) handles non-linear thresholds ("very dry *and* windy"), mixed scales and a categorical column without preprocessing. Logistic regression and Random Forest are the classic references.
- **Baselines** answer "is ML worth it?": B1 = J4 climatology (the cell's past fire rate in that month), B2 = the published **hot-dry-windy index** (VPD × wind).

## 3. What we did
1. [`ml/common.py`](../../ml/common.py): copies `/nar/features/daily` and `/nar/clean/climatology` out of HDFS, defines the splits.
2. [`ml/metrics.py`](../../ml/metrics.py): PR-AUC, **recall@top 10 %** (each day flag the 10 % riskiest cells, share of next-day fires caught; random tie-break), Brier score, ROC-AUC.
3. [`ml/train.py`](../../ml/train.py): baselines + 3 models; LightGBM with early stopping on validation; test scored once; saves the model, metadata, feature importance, test predictions; copies them to HDFS (`/nar/models`, `/nar/outputs/predictions`).
4. Extra honesty check: metrics on **new ignitions only** (no fire in the cell in the 7 days before).
5. [`ml/fire_events.py`](../../ml/fire_events.py): groups fire cell-days into events (touching cells, consecutive days) for S06–S08.
6. [`ml/s05_figures.py`](../../ml/s05_figures.py): PR curves, recall vs % of cells watched, importance, calibration.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| `/nar/features/daily` (S04), `/nar/clean/climatology` (J4), `/nar/clean/fires_daily` (J2) | `/nar/models/lightgbm_dev.txt` + `.json` (features, split, params, metrics, versions) |
| Dev split: train 2021 (27 048 rows, 704 fires) · valid Jan–May 2022 (14 798, 71) · test Jun–Dec 2022 (20 874, 754) | `/nar/outputs/predictions/predictions_dev.parquet` (every test cell-day, all scores) |
| | `/nar/outputs/fire_events/fire_events.csv`: 3 460 fire cell-days → **1 375 events** (2020–2024) |
| | `data/outputs/s05_results.csv`, `s05_importance.csv`, `s05_new_ignitions.csv`, `presentation/fig_s05_*.png` |

## 5. Evidence (Done when)
Test, Jun–Dec 2022 (754 fires, base rate 3.6 %):

| Model | PR-AUC | Recall@top 10 % | Brier | ROC-AUC |
|---|---|---|---|---|
| Logistic regression | 0.230 | 46.3 % | 0.0316 | 0.832 |
| Random Forest | 0.224 | 43.8 % | 0.0312 | 0.831 |
| **LightGBM** (chosen on validation) | **0.207** | **43.0 %** | 0.0314 | 0.834 |
| B1 climatology | 0.112 | 31.8 % | 0.0343 | 0.737 |
| B2 hot-dry-windy index | 0.039 | 7.8 % | – | 0.543 |

New ignitions only (325 of the 754 fires): recall@10 % **35.7 %** (LightGBM and logistic regression) vs 22.5 % climatology and 8.6 % HDW.

| Criterion | Result | Proof |
|---|---|---|
| LightGBM beats both baselines on PR-AUC and recall@10 % (test) | ✅ PASS (dev split) | `train.py` output, table above |
| Model saved with metadata | ✅ | `/nar/models/lightgbm_dev.{txt,json}` |
| Predictions for every test cell-day | ✅ | 20 874 rows in `predictions_dev.parquet` |
| Fire events built | ✅ | every fire cell-day in exactly one event (assert) |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| 2023–2024 weather not downloaded yet | API rate limits (S01) | Dev split shifted one year back (D28); final run is one command |
| The top features are `fire_7d`, `nb_fire_7d` | Fires last several days: persistence is a strong, legitimate signal (known on D) | Added the **new-ignitions** metric: the model still beats the baselines there (D32) |
| Validation (Jan–May) has only 71 fires (base rate 0.5 %) | Winter/spring is outside the fire season | Kept per D07 for now; **open question for the final run**: tune on the 2022 fire season, then refit on 2020–2022 |
| LightGBM slightly behind logistic regression on test | One training year (704 positives) is little data for boosting | Model choice stays on validation (D31); recheck with 3 training years |
| One "event" of 48 days and 46 cells | 1-day gap allowed chaining through a whole season | Consecutive days only (D29): largest event = 14 days |
| HDW index below random on test | Hot-dry-windy days are frequent in the dry south, where there is little to burn | Kept as a baseline: it shows weather alone is not enough |

## 7. Decisions taken
D28 dev split · D29 event linking · D30 baseline 2 · D31 model chosen on validation · D32 new-ignitions metric. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR\ml
python -X utf8 train.py --split dev
python -X utf8 fire_events.py
python -X utf8 s05_figures.py --split dev
```
Final run (after S01–S04 are rerun on 2020–2024 with `--train-years 2020,2021,2022`): replace `dev` by `final`.

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** `presentation/fig_s05_recall_k.png` (fires caught vs % of cells watched).
- **One sentence for the jury:** "If every day the civil protection watches only the 10 % riskiest cells our model points to, it covers 43 % of tomorrow's fires, against 32 % with the historical fire map, and it also anticipates fires that have not started yet."
