# S12: Presentation

| | |
|---|---|
| **Status** | 🟦 Material ready (deck, speaker notes, demo script, jury answers); the two timed rehearsals are the team's to do |
| **Date & time spent** | 2026-12-09 → 12-10 · planned 1.5h / actual ~3h (theme comparison and captures included; rehearsals not included) |
| **Technologies** | PowerPoint (generated with pptxgenjs, native charts), Chrome DevTools captures of the S10 dashboard, matplotlib, the S11 backup video |

## 1. Goal
A clear 7-minute talk that an unbriefed jury follows, a live demo with a fallback, and ready answers for the questions they are most likely to ask.

## 2. Why this technology
A `.pptx` opens on any presentation machine without Internet, and its charts are native PowerPoint charts, so a number can be corrected on the spot. The talk is in French, like the dashboard, for the jury.

## 3. What we did
1. **Dashboard captures** ([`presentation/captures/`](../../presentation/captures/)): the real dashboard at 1920×1080 on 25 July 2023 (the demo day), 1 September 2023 (a Contract-Net loan, 5/5 fires in high-risk cells), 15 June and 28 August 2023; close-ups of the patrol map and the agent panel; the HDFS explorer and the API documentation. Taken by headless Chrome after the stack was restarted with `start.ps1`.
2. **A French figure of the problem** ([`presentation/make_fig_carte_fr.py`](../../presentation/make_fig_carte_fr.py) → `fig_carte_feux_fr.png`): fire days per cell 2020–2024 with the 4 patrol regions outlined. Its numbers feed the slide: 64 % of fire days fall in June–September, 54 % in the 4 regions.
3. **Three themes built on the same content**, rendered by PowerPoint and compared side by side: *Braise* (dark charcoal, ember accents), *Carte* (warm paper, Georgia titles), *Signal* (white, navy band, red and orange signals, Bahnschrift). **Signal was chosen**: it uses the dashboard's own colours (navy patrols, red fire, white panels), so the screenshots and the slides read as one; it holds up best on a projector in a lit room; and its titles fit on one line where Georgia wrapped. The other two are kept in `presentation/variantes/`. Every theme keeps the dashboard's risk scale (green, amber, red) as its signature mark.
4. [`presentation/NAR_presentation.pptx`](../../presentation/NAR_presentation.pptx), **11 slides; the talk ends on « Merci »**. Story: title (dashboard) · the problem (map + monthly chart) · what makes NAR different · architecture (one technology, one role, one number each) · **live demo** (annotated capture with 5 markers, which doubles as the fallback) · model results · how the agents decide (1 September 2023 capture) · patrol results with the three paired verdicts · limits · next steps · thanks with the 3 numbers to remember. A separate [`presentation/NAR_annexes.pptx`](../../presentation/NAR_annexes.pptx) (6 slides) is opened only if a question needs detail: data pipeline numbers + HDFS, the leakage test, model comparison + feature importance, the D45 rule and the full summer 2023 table, a real Contract-Net exchange (27 ms), the smoke test + API.
5. Speaker notes on every slide with a time budget: 20 + 30 + 30 + 40 + 90 + 40 + 30 + 50 + 25 + 20 + 10 s = **6 min 25 s**, 35 s of margin.
6. [`presentation/demo_script.md`](../../presentation/demo_script.md): what to show and say second by second in the 1 min 30 demo, the exact gestures (click the left end of the timeline, then ▶; checked in a browser: 5 days in 4.6 s, pause holds), what to do when the map, the API or the laptop fails, and how to unblock Docker Desktop.
7. [`presentation/jury_QA.md`](../../presentation/jury_QA.md): 10 likely questions with short, sourced answers (grid size, leakage, imbalance, baseline, MapReduce in 2026, false fires, agents vs optimiser, intervals, why three stores, what real use needs).
8. Every number on the slides comes from the final run (S05 test June 2023 → Dec 2024, S08 summer 2023); the patrol slide states the failed D45 rule instead of hiding it.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| step docs (slide material), the running dashboard, `data/clean/fires_daily.tsv`, S05 and S08 final numbers | `presentation/NAR_presentation.pptx` (11 slides + notes), `NAR_annexes.pptx` (6), `presentation/captures/` (8 PNG), `fig_carte_feux_fr.png`, `variantes/` (2 rejected themes), `demo_script.md`, `jury_QA.md` |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Deck opens cleanly | ✅ | OOXML validation PASS; rendered by PowerPoint itself, every slide checked: no overflow, no overlap |
| Talk fits in 7 minutes on paper | ✅ | note budgets sum to 6 min 25 s |
| Dashboard captures in the deck | ✅ | slides 1, 5, 7, 11; HDFS and API captures in the annexes |
| Demo gestures work | ✅ | scripted browser run: 25 Jul → click left of timeline → 2 Jun → ▶ → 5 days in 4.6 s → pause |
| Two full rehearsals within 7 minutes | ⬜ | to do by the team, with a stopwatch, demo included |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| First timing plan = 7 min 45 s | Demo planned at 2 min and repeated the backtest numbers of slide 7 | Demo cut to 1 min 45 (ends on the replay), other slides trimmed by 5–10 s |
| The S08 and S10 jury sentences quoted the 2022 numbers | Written on the dev data | Rewritten with the summer 2023 results |
| Docker Desktop would not start after a reboot (10 Dec) | Its backend crashed on a stale `userAnalyticsOtlpHttp.sock` left from the day before, which could not be deleted | Moved `%LOCALAPPDATA%\Docker\run` aside, restarted Docker, then `start.ps1`: SMOKE TEST PASS. Written into the demo script |
| Demo markers hid what they pointed at; rotated chart labels; unreadable HDFS/API captures | First layout | Markers moved beside their targets, horizontal bars, captures cropped |
| The deck went on after « Merci » with 6 annex slides | Annexes built into the same file | Split: the talk ends on « Merci », annexes in `NAR_annexes.pptx` (same generator, `annexes` part) |
| "Press Home to go back to 2 June" | The dashboard only handles space and arrows | Click the left end of the timeline, then ▶ |

## 7. Decisions taken
No new decision; the deck applies D45 (report the pre-registered verdict as it is) and D54.

## 8. How to re-run
Open `presentation/NAR_presentation.pptx` on this laptop (Bahnschrift and Segoe UI are Windows fonts). Before the talk: `scripts\start.ps1`, then follow `presentation/demo_script.md`.
```powershell
python -X utf8 presentation\make_fig_carte_fr.py   # the French problem map
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
This step *is* the slide material.
