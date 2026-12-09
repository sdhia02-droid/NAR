# Feature dictionary: `/nar/features/daily`

One row = one cell × one day **D**. Built by [`spark/features.py`](../spark/features.py) from the S03 tables.
Rule: every feature uses data from day D or before; only the label looks at D+1 (proved by [`spark/checks/test_no_leakage.py`](../spark/checks/test_no_leakage.py)).

## Keys and label
| Column | Meaning |
|---|---|
| `cell_id` | grid cell (0.25°), e.g. `c_3675_0875` = 36.75°N 8.75°E |
| `date` | day D (UTC) |
| `target_date` | D+1, the day we predict |
| `year` | year of D (Parquet partition) |
| **`label`** | **1 if the cell has at least one kept VIIRS detection on D+1**, else 0 |

## Weather on day D (from J1)
| Column | Unit | Meaning |
|---|---|---|
| `t_max`, `t_min`, `t_mean` | °C | 2 m temperature |
| `rh_min`, `rh_mean` | % | relative humidity (the daily minimum is what dries fuels) |
| `wind_max`, `wind_mean` | km/h | 10 m wind speed |
| `gust_max` | km/h | strongest gust |
| `precip_sum` | mm | rain on day D |
| `sm_mean` | m³/m³ | soil moisture 0–7 cm |
| `vpd_max` | kPa | vapour pressure deficit (how strongly the air pulls water from vegetation) |
| `et0_sum` | mm | reference evapotranspiration |
| `hdw_hours` | hours | hours that were hot (≥ 30 °C), dry (≤ 30 % RH) and windy (≥ 20 km/h) at once |

## Anomalies (vs normals of the training years, same cell and calendar month)
| Column | Meaning |
|---|---|
| `t_max_anom` | t_max − normal t_max |
| `rh_min_anom` | rh_min − normal rh_min |
| `sm_anom` | soil moisture − normal |
| `vpd_max_anom` | vpd_max − normal |

## Drought and recent conditions (windows ending on D, D included)
| Column | Meaning |
|---|---|
| `rain_7d`, `rain_30d`, `rain_90d` | total rain over the last 7 / 30 / 90 days (mm) |
| `days_since_rain` | days since the last day with > 1 mm, capped at 120 |
| `sm_trend_7d` | soil moisture today − 7 days ago |
| `t_max_7d`, `rh_min_7d`, `vpd_max_7d` | 7-day means |
| `hdw_hours_7d` | hot-dry-windy hours over 7 days |

## Fire activity up to D (from J2)
| Column | Meaning |
|---|---|
| `fire` | 1 if the cell burned on D |
| `n_det`, `frp_sum` | detections and total fire radiative power (MW) in the cell on D |
| `fire_7d`, `fire_365d` | fire days in the cell over the last 7 / 365 days (365: partial during the first year of data) |
| `nb_fire_cells` | number of the 8 neighbouring cells burning on D |
| `nb_frp` | total FRP of the neighbours on D |
| `nb_fire_3d`, `nb_fire_7d` | neighbour fire cell-days over 3 / 7 days |

## Calendar of the target day D+1 and static cell attributes
| Column | Meaning |
|---|---|
| `doy`, `month` | day of year of D+1, month of D |
| `dow`, `is_weekend` | day of week of D+1 (1 = Sunday … 7 = Saturday); weekend = Saturday or Sunday in Tunisia |
| `lat`, `lon` | cell centre |
| `land_frac` | share of the cell that is Tunisian land |
| `governorate` | majority governorate (string; encode it in S05) |

## Deliberately NOT a feature
| Candidate | Why not |
|---|---|
| J4 fire climatology `p_fire(cell, month)` | Computed on the training years, so for training rows it already contains the label: a target-encoding leak. It stays **baseline 1**. `fire_365d` carries the same "this cell burns" information without leakage. |
| Anything from D+1 except the calendar | Not known when the forecast is made |
