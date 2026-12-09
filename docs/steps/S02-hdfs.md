# S02: HDFS data lake

| | |
|---|---|
| **Status** | ✅ Done: grid, FIRMS and the 5 weather years in HDFS, replication 2, HEALTHY |
| **Date & time spent** | 2026-12-09 · planned 1h / actual ~45 min |
| **Technologies** | HDFS (Hadoop 2.7.2, 1 NameNode + 2 DataNodes), Python loader |

## 1. Goal
Store all raw data on the cluster in organised zones, each file replicated on both DataNodes, readable from the master.

## 2. Why this technology
HDFS splits files into 128 MB blocks and copies each block to several machines, so the next steps (MapReduce, Spark) can process the blocks in parallel where they are stored and survive the loss of one node. A local folder would work at 0.4 GB, but not at the 40 GB the architecture is sized for, and MapReduce/Spark on YARN read HDFS natively.

## 3. What we did
1. Defined the lake zones: `/nar/raw` (as downloaded) → `/nar/clean` (S03) → `/nar/features` (S04) → `/nar/models`, `/nar/outputs`; `/nar/ref` for reference tables.
2. [`ingestion/load_hdfs.py`](../../ingestion/load_hdfs.py): idempotent loader (skips what is already in HDFS, `--force` to overwrite).
   - Files are stored **without header**; column names go to a `_schema.tsv` next to the data (Hadoop ignores `_` files, mappers never have to skip a header).
   - Weather uses Hive-style partitions `year=YYYY/`, so a job can read one year or all of them.
   - Only complete weather years are loaded.
3. **Small-files problem solved:** the download produced 98 files × 5 years of ~650 KB; they are merged into **one file per year (~64 MB)** before upload.
4. Set Spark's HDFS client to replication 2 ([`spark/conf/spark-defaults.conf`](../../spark/conf/spark-defaults.conf)): its default of 3 left every Spark output under-replicated on our 2 DataNodes.
5. Removed the S00 smoke-test files.

## 4. Inputs → outputs
| Inputs (local) | Outputs (HDFS) |
|---|---|
| `data/ref/grid.tsv` (98 cells) | `/nar/ref/grid/grid.tsv` (3.5 KB) |
| `data/raw/firms/firms_viirs.tsv` | `/nar/raw/firms/firms_viirs.tsv` (2.4 MB, 25 727 lines) |
| `data/raw/weather/2021/*.tsv` (98 files) | `/nar/raw/weather/year=2021/weather_2021.tsv` (63.8 MB, 858 480 lines = 98 × 8 760, 1 block) |
| other years (downloading) | `/nar/raw/weather/year=YYYY/` after re-running the loader |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Every raw file in HDFS | ✅ | grid, FIRMS and `year=2020` … `year=2024`: 98 distinct cells each, 860 832 rows in 2020 and 2024, 858 480 in 2021–2023 (`hdfs dfs -cat \| cut -f1 \| sort -u`); `/nar/raw` = 304.7 MB |
| Replication = 2 | ✅ | `hdfs fsck /nar` → 187 files, Average block replication 2.0, Under-replicated 0, Corrupt 0, HEALTHY |
| Blocks on both DataNodes | ✅ | `fsck -locations` → every block on 172.19.0.2 and 172.19.0.7 |
| Readable from the master | ✅ | `hdfs dfs -cat … \| wc -l` = 25 727 (FIRMS), 858 480 (weather 2021, 98 distinct cells) |
| Re-run is safe | ✅ | second run prints `skip (already in HDFS)` |

Full command output: [`docs/evidence/S02_hdfs_before_weather.txt`](../evidence/S02_hdfs_before_weather.txt).

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| Spark output had replication 3 | Spark's bundled HDFS client defaults to 3, the cluster has 2 DataNodes | `spark.hadoop.dfs.replication 2` in `spark-defaults.conf` |
| 490 files of 650 KB | One download request per cell-year | Merge per year before upload (small-files problem) |
| Weather 2020, 2023, 2024 first loaded with 97 cells | The local grid had lost its header line (see S01), so the loader's `next(f)` skipped the first cell | Header restored, the 3 years deleted and reloaded: 98 cells each |
| Browser pane too narrow for a UI screenshot | - | Text evidence from `dfsadmin`/`fsck`; take the UI screenshot manually for the slides |

## 7. Decisions taken
D19 headerless files + `_schema.tsv` · D20 one merged file per weather year, partitioned `year=YYYY`. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
python -X utf8 ingestion\load_hdfs.py             # adds whatever is new, skips the rest
docker exec nar-hadoop-master bash -c "hdfs fsck /nar -files -blocks -locations"
docker exec nar-hadoop-master bash -c "hdfs dfs -du -h /nar"
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** NameNode UI → Datanodes tab (http://localhost:9870), showing 2 nodes in service, + the lake layout tree.
- **One sentence for the jury:** "Our raw data sits in a zoned HDFS lake, every block copied on two machines; we merged 490 small files into 5 so the cluster works with full blocks instead of empty ones."
