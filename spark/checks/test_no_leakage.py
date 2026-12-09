"""S04 - Prove that no feature of day D uses information from after D.

Truncation test: compute the features twice,
  A) with all the data,
  B) after deleting every weather and fire record AFTER a cut-off date T,
and compare every feature of every row with date <= T (row T included: its label is unknown
in B, but its features must not be). If a feature looked into the future, even by one day,
its value would change (a value turning into null counts as a change).
The weather normals are computed once and passed to both runs (fixed training-years statistics).

--inject-leak adds a buggy feature inside the pipeline (t_max replaced by TOMORROW's t_max,
as a badly bounded window would do): the test must then FAIL. This shows the test can catch
a one-day leak, not only that our features happen to pass it.

A second check confirms the label is the fire status of D+1.

Run: spark-submit --master local[8] /opt/nar/spark/checks/test_no_leakage.py --cut 2021-08-15 --train-years 2021
"""
import argparse
import sys

sys.path.insert(0, "/opt/nar/spark")
from pyspark.sql import SparkSession, Window  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402

from features import FEATURES, build_features, load_inputs, weather_normals  # noqa: E402


def same(a, b):
    """True when both null, or both present and within 1e-9."""
    return (a.isNull() & b.isNull()) | (a.isNotNull() & b.isNotNull() & (F.abs(a - b) <= 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="2021-08-15")
    ap.add_argument("--train-years", default="2020,2021,2022")
    ap.add_argument("--inject-leak", action="store_true")
    a = ap.parse_args()

    spark = SparkSession.builder.appName("NAR S04 leakage test").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    weather, fires, grid = load_inputs(spark)
    normals = weather_normals(weather, a.train_years.split(",")).cache()
    mutate = None
    if a.inject_leak:
        w = Window.partitionBy("cell_id").orderBy("dayn")
        mutate = lambda d: d.withColumn("t_max", F.lead("t_max").over(w))  # noqa: E731
        print("MUTANT: t_max replaced by tomorrow's t_max inside the pipeline")

    cut = F.to_date(F.lit(a.cut))
    full = build_features(weather, fires, grid, normals, require_label=False, _mutate=mutate)
    trunc = build_features(weather.where(F.to_date("date") <= cut), fires.where(F.to_date("date") <= cut),
                           grid, normals, require_label=False, _mutate=mutate)

    keep = F.col("date") <= cut
    numeric = [c for c in FEATURES if c != "governorate"]
    A = full.where(keep).select("cell_id", "date", *[F.col(c).alias("a_" + c) for c in numeric])
    B = trunc.where(keep).select("cell_id", "date", *[F.col(c).alias("b_" + c) for c in numeric])
    j = A.join(B, ["cell_id", "date"], "full_outer").cache()

    n_a, n_b = A.count(), B.count()
    missing = j.where(F.col("a_lat").isNull() | F.col("b_lat").isNull()).count()
    diffs = j.select([F.sum((~same(F.col("a_" + c), F.col("b_" + c))).cast("int")).alias(c)
                      for c in numeric]).first().asDict()
    changed = {k: v for k, v in diffs.items() if v}
    print("rows up to the cut (included): full=%d truncated=%d, missing on one side=%d" % (n_a, n_b, missing))
    print("features changed by deleting the future:", changed if changed else "none")

    # label check: label(D) must equal fire(D+1) in the input fire table
    lab = build_features(weather, fires, grid, normals)
    fd = fires.select(F.col("cell_id").alias("f_cell"), F.to_date("date").alias("fdate")).distinct()
    chk = (lab.join(fd, (lab.cell_id == fd.f_cell) & (fd.fdate == F.date_add(lab.date, 1)), "left")
              .select("label", F.col("f_cell").isNotNull().cast("int").alias("fire_next")))
    label_bad = chk.where(F.col("label") != F.col("fire_next")).count()
    print("labels different from fire(D+1):", label_bad, "of", lab.count())

    ok = n_a == n_b and missing == 0 and not changed and label_bad == 0
    print("LEAKAGE TEST", "PASS" if ok else "FAIL")
    spark.stop()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
