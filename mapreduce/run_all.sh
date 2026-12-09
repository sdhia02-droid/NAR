#!/bin/bash
# Run the whole S03 pipeline in dependency order (inside nar-hadoop-master):
#   docker exec nar-hadoop-master bash /root/nar/mapreduce/run_all.sh [train_years]
# J3 persistent spots -> J2 fires per cell-day (needs J3) -> J1 daily weather -> J4 climatology (needs J1, J2)
set -e
M=/root/nar/mapreduce
bash $M/run_job.sh j3
bash $M/run_job.sh j2
bash $M/run_job.sh j1
bash $M/run_job.sh j1 --no-combiner
bash $M/run_job.sh j4 ${1:-2020,2021,2022}
hdfs dfs -du -h /nar/clean /nar/ref
