# S05: Machine learning

| | |
|---|---|
| **Status** | ✅ Done: final split (train 2020–2022, test Jun 2023 → Dec 2024), Done when PASS |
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
| `/nar/features/daily` (S04), `/nar/clean/climatology` (J4), `/nar/clean/fires_daily` (J2) | `/nar/models/lightgbm_final.txt` + `.json` (features, split, params, metrics, versions) |
| **Final split (D07):** train 2020–2022 · valid Jan–May 2023 (14 798 rows, 119 fires) · test 1 Jun 2023 → 30 Dec 2024 (56 742 rows, 933 fires) | `/nar/outputs/predictions/predictions_final.parquet` (every test cell-day, all scores) |
| Dev split (first run, D28): train 2021 · valid Jan–May 2022 · test Jun–Dec 2022 | `lightgbm_dev.*`, `predictions_dev.parquet` |
| | `/nar/outputs/fire_events/fire_events.csv`: 3 460 fire cell-days → **1 375 events** (2020–2024) |
| | `data/outputs/s05_results.csv`, `s05_importance.csv`, `s05_new_ignitions.csv`, `presentation/fig_s05_*.png` |

## 5. Evidence (Done when)
**Final test, 1 June 2023 → 30 December 2024** (933 fires, base rate 1.6 %, never seen in training or model choice):

| Model | PR-AUC | Recall@top 10 % | Brier | ROC-AUC |
|---|---|---|---|---|
| Logistic regression | 0.143 | 41.4 % | 0.0151 | 0.813 |
| Random Forest | 0.141 | 42.6 % | 0.0152 | 0.819 |
| **LightGBM** (chosen on validation: PR-AUC 0.030 vs 0.025 and 0.019) | **0.139** | **41.8 %** | 0.0151 | 0.828 |
| B1 climatology | 0.083 | 35.3 % | 0.0165 | 0.776 |
| B2 hot-dry-windy index | 0.021 | 8.0 % | – | 0.590 |

New ignitions only (558 of the 933 fires): recall@10 % **34.2 %** (LightGBM) vs 28.1 % climatology and 9.9 % HDW; PR-AUC 0.058 vs 0.034.
The three models are within one point of each other: the gain over the baselines comes from the features, not the algorithm.

Development run (dev split), kept for comparison. Test, Jun–Dec 2022 (754 fires, base rate 3.6 %):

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
| LightGBM beats both baselines on PR-AUC and recall@10 % (test) | ✅ PASS on the final split (and on the dev split) | `train.py --split final` output, table above |
| Model saved with metadata | ✅ | `/nar/models/lightgbm_final.{txt,json}` |
| Predictions for every test cell-day | ✅ | 56 742 rows in `predictions_final.parquet` |
| Fire events built | ✅ | every fire cell-day in exactly one event (assert) |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| 2023–2024 weather not downloaded yet (first run) | API rate limits (S01) | Dev split shifted one year back (D28); final run was one command once the download finished |
| The top features are `fire_7d`, `nb_fire_7d` | Fires last several days: persistence is a strong, legitimate signal (known on D) | Added the **new-ignitions** metric: the model still beats the baselines there (D32) |
| Validation (Jan–May) has only 71 fires (base rate 0.5 %) | Winter/spring is outside the fire season | Kept per D07 in the final run too (119 validation fires): changing the split after the dev results would have been a choice made on test-like data (D52) |
| LightGBM slightly behind logistic regression on test | One training year (704 positives) is little data for boosting | Model choice stays on validation (D31). With 3 training years the three models tie (PR-AUC 0.139–0.143): reported as is |
| One "event" of 48 days and 46 cells | 1-day gap allowed chaining through a whole season | Consecutive days only (D29): largest event = 14 days |
| HDW index below random on test | Hot-dry-windy days are frequent in the dry south, where there is little to burn | Kept as a baseline: it shows weather alone is not enough |

## 7. Decisions taken
D28 dev split · D52 final split unchanged · D29 event linking · D30 baseline 2 · D31 model chosen on validation · D32 new-ignitions metric. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR\ml
python -X utf8 train.py --split dev
python -X utf8 fire_events.py
python -X utf8 s05_figures.py --split dev
```
The final run uses `--split final` (the default) after S01–S04 were rerun on 2020–2024 with `--train-years 2020,2021,2022`.

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** `presentation/fig_s05_recall_k.png` (fires caught vs % of cells watched).
- **One sentence for the jury:** "If every day the civil protection watches only the 10 % riskiest cells our model points to, it covers 42 % of tomorrow's fires, against 35 % with the historical fire map, and it also anticipates fires that have not started yet."
