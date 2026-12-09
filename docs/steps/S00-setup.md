# S00: Kickoff & environment

| | |
|---|---|
| **Status** | ✅ Done |
| **Date & time spent** | 2026-12-09 · planned 1h / actual ~2h (Docker repair + move to D:) |
| **Technologies** | Docker Compose, Hadoop 2.7.2 (HDFS + YARN), Spark 3.5.3 (PySpark), MongoDB 7, Redis 7, git |

## 1. Goal
Have one command that brings up the whole NAR platform (storage, processing, serving, messaging) and prove that Spark can read from and write to HDFS.

## 2. Why this technology
Docker Compose describes the six services, their network and their ports in one file, so the jury can restart the platform identically with `docker compose up -d`. Starting the containers by hand, as in the TPs, would mean six `docker run` commands to remember and to type in the right order.

## 3. What we did
1. Checked the machine: 16 threads, 15.4 GB RAM (8 GB given to Docker), C: only ~11 GB free, D: 705 GB free, so the project lives in **`D:\NAR`**.
2. Repaired Docker Desktop. It crashed on a corrupted runtime file (folder renamed `run.broken-2026-12-09`) and WSL2 could not start until the Windows hypervisor was turned back on.
3. Created the project skeleton (one folder per step), `.env.example` → `.env` (FIRMS key + study area), `.gitignore`, and `git init`.
4. Inspected the TP image `takwabag/spark-hadoop:hv-2.7.2`: Hadoop 2.7.2, **Spark 2.2.0, Python 3.5**, Java 8. That Spark is too old for our feature jobs.
5. Wrote [`docker-compose.yml`](../../docker-compose.yml): 3 Hadoop nodes (same image as the TPs) + a separate Spark 3.5.3 container ([`spark/Dockerfile`](../../spark/Dockerfile)) + MongoDB + Redis on a private network `nar`.
6. Formatted HDFS, started HDFS + YARN, created the data-lake zones `/nar/{raw,ref,clean,features,models,outputs}`.
7. Smoke test [`spark/checks/smoke_hdfs.py`](../../spark/checks/smoke_hdfs.py): read a TSV from HDFS, write it as Parquet into HDFS, read the Parquet back.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| TP image, `docker-compose.yml`, `spark/Dockerfile` | 6 running containers: `nar-hadoop-master`, `nar-hadoop-slave1/2`, `nar-spark`, `nar-mongo`, `nar-redis` |
| 3-line test TSV | `/nar/raw/smoke.tsv`, `/nar/outputs/smoke_parquet/` in HDFS |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Every service is up | ✅ | `docker compose ps` → 6 × `Up` |
| HDFS has 2 live DataNodes | ✅ | `hdfs dfsadmin -report` → `Live datanodes (2)` |
| PySpark reads an HDFS file | ✅ | table with `TN_001`, `TN_002` printed |
| PySpark writes Parquet to HDFS | ✅ | `ROWS_BACK_FROM_PARQUET 2 \| spark 3.5.3` |
| MongoDB and Redis answer | ✅ | `ping` → `1`, `PONG` |
| Web UIs | ✅ | NameNode http://localhost:9870 (200), YARN http://localhost:8088 |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| Docker engine never starts | Corrupted `userAnalyticsOtlpHttp.sock` in `%LOCALAPPDATA%\Docker\run` | Closed Docker, renamed the `run` folder, restarted |
| `HCS_E_HYPERV_NOT_INSTALLED` | Windows hypervisor turned off (BIOS virtualization was on) | `bcdedit /set hypervisorlaunchtype auto` + Virtual Machine Platform feature, reboot |
| `pip install pandas==2.2.3` fails in the Spark image | The image ships Python 3.8 | Pinned pandas 2.0.3, pyarrow 14.0.2, numpy 1.24.4 |
| `spark-submit` path became `C:/Program Files/Git/opt/...` | Git Bash converts Unix paths | Prefix with `MSYS_NO_PATHCONV=1` (or use PowerShell) |
| `Permission denied: user=spark` on HDFS write | HDFS zones are owned by `root` | `HADOOP_USER_NAME=root` on the Spark service |
| Cannot create `D:\NAR` | Root of D: is admin-only | One admin command created it and granted the user full control |

## 7. Decisions taken
D11 project in `D:\NAR` · D12 Spark 3.5.3 in its own container · D13 `HADOOP_USER_NAME=root` · D14 separate `nar-*` stack, NameNode UI on 9870. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
docker compose up -d
# first time only: format HDFS. Later starts: just start-hadoop.sh
docker exec nar-hadoop-master bash -c "hdfs namenode -format -nonInteractive -force"
docker exec nar-hadoop-master bash -c "./start-hadoop.sh"
docker exec nar-hadoop-master bash -c "hdfs dfs -mkdir -p /nar/raw /nar/ref /nar/clean /nar/features /nar/models /nar/outputs"
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[2]" /opt/nar/spark/checks/smoke_hdfs.py
```
Stop everything: `docker compose stop`. The TP containers (`hadoop-master`, …) must stay stopped while NAR runs.

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** screenshot of the NameNode UI (http://localhost:9870) showing 2 live DataNodes + `docker compose ps`.
- **One sentence for the jury:** "One command starts our whole platform: a 3-node Hadoop cluster as the data lake, Spark 3.5 for features, MongoDB to serve results and Redis for the agents."
