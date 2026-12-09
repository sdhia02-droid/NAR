# S12: Presentation

| | |
|---|---|
| **Status** | 🟦 Material ready (deck, speaker notes, demo script, jury answers); the two timed rehearsals are the team's to do |
| **Date & time spent** | 2026-12-09 · planned 1.5h / actual ~1h (rehearsals not included) |
| **Technologies** | PowerPoint (generated with pptxgenjs, native charts), the S10 dashboard, the S11 backup video |

## 1. Goal
A clear 7-minute talk that an unbriefed jury follows, a live demo with a fallback, and ready answers for the questions they are most likely to ask.

## 2. Why this technology
A `.pptx` opens on any presentation machine without Internet, and its charts are native PowerPoint charts, so a number can be corrected on the spot. The talk is in French, like the dashboard, for the jury.

## 3. What we did
1. [`presentation/NAR_presentation.pptx`](../../presentation/NAR_presentation.pptx), 10 slides following the roadmap storyline: title · the problem (map, 25 727 detections, 13 patrols) · why it is not the usual student project · architecture (one technology, one role) · **live demo** (25 July 2023) · model results (native chart, recall@10 %) · patrol results (native chart + the three paired verdicts) · honest limits · next steps · thanks / questions.
2. Speaker notes on every slide with a time budget: 30 + 40 + 40 + 50 + 105 + 40 + 50 + 25 + 20 s = **6 min 40 s**, 20 s of margin.
3. [`presentation/demo_script.md`](../../presentation/demo_script.md): what to show and say second by second in the 1 min 45 demo, plus what to do when the map, the API or the laptop fails (→ `demo_backup.mp4`, S11).
4. [`presentation/jury_QA.md`](../../presentation/jury_QA.md): 10 likely questions with short, sourced answers (grid size, leakage, imbalance, baseline, MapReduce in 2026, false fires, agents vs optimiser, intervals, why three stores, what real use needs).
5. Every number on the slides comes from the final run (S05 test June 2023 → Dec 2024, S08 summer 2023); the patrol slide states the failed D45 rule instead of hiding it.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| step docs (slide material), `presentation/fig_s01_map.png`, `fig_s10_dashboard.png`, S05 and S08 final numbers | `presentation/NAR_presentation.pptx` (10 slides + notes), `demo_script.md`, `jury_QA.md` |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Deck opens cleanly | ✅ | OOXML validation PASS; rendered by PowerPoint itself, every slide checked: no overflow, no overlap |
| Talk fits in 7 minutes on paper | ✅ | note budgets sum to 6 min 40 s |
| Two full rehearsals within 7 minutes | ⬜ | to do by the team, with a stopwatch, demo included |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| First timing plan = 7 min 45 s | Demo planned at 2 min and repeated the backtest numbers of slide 7 | Demo cut to 1 min 45 (ends on the replay), other slides trimmed by 5–10 s |
| The S08 and S10 jury sentences quoted the 2022 numbers | Written on the dev data | Rewritten with the summer 2023 results |

## 7. Decisions taken
No new decision; the deck applies D45 (report the pre-registered verdict as it is) and D54.

## 8. How to re-run
Open `presentation/NAR_presentation.pptx`. Before the talk: `scripts\start.ps1`, then follow `presentation/demo_script.md`.

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
This step *is* the slide material.
