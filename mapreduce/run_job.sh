#!/bin/bash
# Run one NAR MapReduce job with Hadoop Streaming.  Usage (inside nar-hadoop-master):
#   bash /root/nar/mapreduce/run_job.sh j1 [--no-combiner] [input_glob]
#   bash /root/nar/mapreduce/run_job.sh j3        (must run before j2)
#   bash /root/nar/mapreduce/run_job.sh j2
#   bash /root/nar/mapreduce/run_job.sh j4 [train_years e.g. 2020,2021,2022]
# Output: /nar/clean/<table>, job log in /root/nar/mapreduce/logs/<job>.log (with counters)
# Both key settings matter: the combiner runs as a "reducer", so its output is re-parsed
# with stream.num.reduce.output.key.fields (default 1 -> key would lose the date).
set -e
JAR=/usr/local/hadoop/share/hadoop/tools/lib/hadoop-streaming-2.7.2.jar
MR=/root/nar/mapreduce
FS=hdfs://hadoop-master:9000
mkdir -p $MR/logs
JOB=$1; shift

case $JOB in
  j1)
    COMBINE=(-combiner "python3 j1_reducer.py --combine"); TAG=j1
    if [ "$1" == "--no-combiner" ]; then COMBINE=(); TAG=j1_nocombiner; shift; fi
    IN=${1:-/nar/raw/weather/year=*}
    OUT=/nar/clean/weather_daily; [ $TAG == j1_nocombiner ] && OUT=/nar/outputs/weather_daily_nocombiner
    ARGS=(-D mapreduce.job.name="NAR J1 hourly->daily weather ($TAG)" -D stream.num.map.output.key.fields=2 -D stream.num.reduce.output.key.fields=2
          -D mapreduce.job.reduces=2
          -files $MR/j1_mapper.py,$MR/j1_reducer.py
          -mapper "python3 j1_mapper.py" "${COMBINE[@]}" -reducer "python3 j1_reducer.py"
          -input "$IN" -output $OUT)
    ;;
  j3)
    TAG=j3; OUT=/nar/ref/persistent_sources
    ARGS=(-D mapreduce.job.name="NAR J3 persistent hot spots" -D stream.num.map.output.key.fields=2 -D stream.num.reduce.output.key.fields=2
          -D mapreduce.job.reduces=1
          -files $MR/j3_mapper.py,$MR/j3_reducer.py -cmdenv MIN_DAYS=10
          -mapper "python3 j3_mapper.py" -combiner "python3 j3_reducer.py --combine"
          -reducer "python3 j3_reducer.py" -input /nar/raw/firms/firms_viirs.tsv -output $OUT)
    ;;
  j2)
    TAG=j2; OUT=/nar/clean/fires_daily
    ARGS=(-D mapreduce.job.name="NAR J2 detections->cell-day" -D stream.num.map.output.key.fields=2 -D stream.num.reduce.output.key.fields=2
          -D mapreduce.job.reduces=1
          -files $MR/j2_mapper.py,$MR/j2_reducer.py,$FS/nar/ref/grid/grid.tsv,$FS/nar/ref/persistent_sources/part-00000#persistent.tsv
          -mapper "python3 j2_mapper.py" -combiner "python3 j2_reducer.py --combine"
          -reducer "python3 j2_reducer.py" -input /nar/raw/firms/firms_viirs.tsv -output $OUT)
    ;;
  j4)
    TAG=j4; YEARS=${1:-2020,2021,2022}; OUT=/nar/clean/climatology
    ARGS=(-D mapreduce.job.name="NAR J4 climatology (train $YEARS)" -D stream.num.map.output.key.fields=2 -D stream.num.reduce.output.key.fields=2
          -D mapreduce.job.reduces=1
          -files $MR/j4_mapper.py,$MR/j4_reducer.py,$FS/nar/clean/fires_daily/part-00000#fires.tsv
          -cmdenv TRAIN_YEARS=$YEARS
          -mapper "python3 j4_mapper.py" -combiner "python3 j4_reducer.py --combine"
          -reducer "python3 j4_reducer.py" -input /nar/clean/weather_daily -output $OUT)
    ;;
  *) echo "unknown job $JOB"; exit 1 ;;
esac

hdfs dfs -rm -r -f -skipTrash $OUT > /dev/null
START=$(date +%s)
hadoop jar $JAR "${ARGS[@]}" > $MR/logs/$TAG.log 2>&1 || { tail -30 $MR/logs/$TAG.log; exit 1; }
echo "$TAG: SUCCEEDED in $(( $(date +%s) - START )) s -> $OUT"
grep -E "Running job|Map input records|Map output records|Map output materialized bytes|Combine input records|Combine output records|Reduce input records|Reduce shuffle bytes|Reduce output records|NAR_J|^\s+(kept|dropped|detections_in|bad_lines|days_not)" $MR/logs/$TAG.log | sed 's/^\s*/  /'
