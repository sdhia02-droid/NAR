"""S04 - Build the modelling table: one row per cell x day D, label = fire on D+1.

Inputs (HDFS, produced by S03):
  /nar/clean/weather_daily  J1: cell date n_hours t_max t_min t_mean rh_min rh_mean wind_max
                            wind_mean gust_max precip_sum sm_mean vpd_max et0_sum hdw_hours
  /nar/clean/fires_daily    J2: cell date n_det frp_sum frp_max n_snpp n_noaa20 n_night
  /nar/ref/grid/grid.tsv    cell_id lat lon governorate land_frac
Output:
  /nar/features/daily       Parquet, partitioned by year

Rule: every feature of row D uses data from day D or earlier. Day D's own detections are
allowed (VIIRS data arrive within hours), D+1 only appears in the label. Weather "normals"
used for anomalies come from the TRAINING years only. tests: spark/checks/test_no_leakage.py

Run: spark-submit --master local[8] /opt/nar/spark/features.py --train-years 2020,2021,2022
"""
import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

HDFS = "hdfs://hadoop-master:9000"
HISTORY_DAYS = 90       # rows need 90 days of history so that every window is complete
DRY_CAP = 120           # days_since_rain is capped (and used when no rain is in the history)
RAIN_MM = 1.0           # a "rain day" has more than 1 mm

WEATHER_COLS = ["cell_id", "date", "n_hours", "t_max", "t_min", "t_mean", "rh_min", "rh_mean",
                "wind_max", "wind_mean", "gust_max", "precip_sum", "sm_mean", "vpd_max", "et0_sum",
                "hdw_hours"]
FIRE_COLS = ["cell_id", "date", "n_det", "frp_sum", "frp_max", "n_snpp", "n_noaa20", "n_night"]
GRID_COLS = ["cell_id", "lat", "lon", "governorate", "land_frac"]


def read_tsv(spark, path, cols):
    df = spark.read.option("sep", "\t").option("inferSchema", True).csv(path).toDF(*cols)
    return df


def load_inputs(spark):
    weather = read_tsv(spark, HDFS + "/nar/clean/weather_daily", WEATHER_COLS)
    fires = read_tsv(spark, HDFS + "/nar/clean/fires_daily", FIRE_COLS)
    grid = read_tsv(spark, HDFS + "/nar/ref/grid/grid.tsv", GRID_COLS)
    return weather, fires, grid


def with_dayn(df):
    """Integer day number: windows use rangeBetween on it, so gaps in dates are handled."""
    return df.withColumn("date", F.to_date("date")).withColumn("dayn", F.datediff("date", F.lit("1970-01-01")))


def weather_normals(weather, train_years):
    """Mean per (cell, calendar month) over the training years only (no leakage)."""
    w = with_dayn(weather).where(F.year("date").isin([int(y) for y in train_years]))
    return (w.groupBy("cell_id", F.month("date").alias("month"))
             .agg(F.avg("t_max").alias("n_t_max"), F.avg("rh_min").alias("n_rh_min"),
                  F.avg("sm_mean").alias("n_sm"), F.avg("vpd_max").alias("n_vpd_max"),
                  F.avg("precip_sum").alias("n_precip")))


def neighbours(grid):
    """8-neighbourhood: cells whose centres are at most one step (0.25 deg) away."""
    a, b = grid.alias("a"), grid.alias("b")
    return (a.join(b, (F.abs(F.col("a.lat") - F.col("b.lat")) < 0.26)
                   & (F.abs(F.col("a.lon") - F.col("b.lon")) < 0.26)
                   & (F.col("a.cell_id") != F.col("b.cell_id")))
             .select(F.col("a.cell_id").alias("cell_id"), F.col("b.cell_id").alias("nb_id")))


def build_features(weather, fires, grid, normals, require_label=True, _mutate=None):
    """_mutate: test-only hook applied to the working frame (see checks/test_no_leakage.py)."""
    w = with_dayn(weather)
    f = with_dayn(fires).select("cell_id", "dayn", "n_det", "frp_sum")

    # complete cell-day frame: weather exists for every cell-day; fires only for fire days
    d = (w.join(f, ["cell_id", "dayn"], "left")
          .fillna(0, subset=["n_det", "frp_sum"])
          .withColumn("fire", (F.col("n_det") > 0).cast("int")))

    # neighbour fire activity on day D (sum over the 8 neighbours)
    nb = neighbours(grid)
    nb_fire = (nb.join(d.select(F.col("cell_id").alias("nb_id"), "dayn", "fire", "frp_sum"), "nb_id")
                 .groupBy("cell_id", "dayn")
                 .agg(F.sum("fire").alias("nb_fire_cells"), F.sum("frp_sum").alias("nb_frp")))
    d = d.join(nb_fire, ["cell_id", "dayn"], "left").fillna(0, subset=["nb_fire_cells", "nb_frp"])

    def past(days):  # window = the `days` days ending on D (inclusive), never after D
        return Window.partitionBy("cell_id").orderBy("dayn").rangeBetween(-(days - 1), 0)

    hist = Window.partitionBy("cell_id").orderBy("dayn").rangeBetween(Window.unboundedPreceding, 0)
    nxt = Window.partitionBy("cell_id").orderBy("dayn")

    d = (d
         # history length (rows with < HISTORY_DAYS are dropped at the end)
         .withColumn("hist_days", F.col("dayn") - F.min("dayn").over(hist) + 1)
         # drought / dryness
         .withColumn("rain_7d", F.sum("precip_sum").over(past(7)))
         .withColumn("rain_30d", F.sum("precip_sum").over(past(30)))
         .withColumn("rain_90d", F.sum("precip_sum").over(past(90)))
         .withColumn("last_rain", F.max(F.when(F.col("precip_sum") > RAIN_MM, F.col("dayn"))).over(hist))
         .withColumn("days_since_rain",
                     F.least(F.coalesce(F.col("dayn") - F.col("last_rain"), F.lit(DRY_CAP)), F.lit(DRY_CAP)))
         .withColumn("sm_7d_ago", F.first("sm_mean").over(past(8)))   # first row of the 8-day window = D-7
         .withColumn("sm_trend_7d", F.col("sm_mean") - F.col("sm_7d_ago"))
         # recent heat / dryness
         .withColumn("t_max_7d", F.avg("t_max").over(past(7)))
         .withColumn("rh_min_7d", F.avg("rh_min").over(past(7)))
         .withColumn("vpd_max_7d", F.avg("vpd_max").over(past(7)))
         .withColumn("hdw_hours_7d", F.sum("hdw_hours").over(past(7)))
         # past fire activity: own cell and neighbours
         .withColumn("fire_7d", F.sum("fire").over(past(7)))
         .withColumn("fire_365d", F.sum("fire").over(past(365)))
         .withColumn("nb_fire_3d", F.sum("nb_fire_cells").over(past(3)))
         .withColumn("nb_fire_7d", F.sum("nb_fire_cells").over(past(7)))
         # label: fire in the cell on D+1 (only if D+1 is in the data)
         .withColumn("next_dayn", F.lead("dayn").over(nxt))
         .withColumn("next_fire", F.lead("fire").over(nxt))
         .withColumn("label", F.when(F.col("next_dayn") == F.col("dayn") + 1, F.col("next_fire"))))

    # anomalies against the training-years normals of the same calendar month
    d = (d.withColumn("month", F.month("date"))
          .join(normals, ["cell_id", "month"], "left")
          .withColumn("t_max_anom", F.col("t_max") - F.col("n_t_max"))
          .withColumn("rh_min_anom", F.col("rh_min") - F.col("n_rh_min"))
          .withColumn("sm_anom", F.col("sm_mean") - F.col("n_sm"))
          .withColumn("vpd_max_anom", F.col("vpd_max") - F.col("n_vpd_max")))

    # calendar of the TARGET day D+1 (known in advance, so no leakage); Tunisian weekend = Sat-Sun
    target = F.date_add("date", 1)
    d = (d.withColumn("target_date", target)
          .withColumn("doy", F.dayofyear(target))
          .withColumn("dow", F.dayofweek(target))                       # 1 = Sunday ... 7 = Saturday
          .withColumn("is_weekend", F.col("dow").isin(1, 7).cast("int"))
          .withColumn("year", F.year("date")))

    d = d.join(grid.select("cell_id", "lat", "lon", "governorate", "land_frac"), "cell_id")
    if _mutate is not None:
        d = _mutate(d)
    d = d.where(F.col("hist_days") >= HISTORY_DAYS)
    if require_label:                      # the last day has no D+1, hence no label
        d = d.where(F.col("label").isNotNull())
    return d.select("cell_id", "date", "target_date", "year", *FEATURES, "label")


FEATURES = [
    # weather on day D
    "t_max", "t_min", "t_mean", "rh_min", "rh_mean", "wind_max", "wind_mean", "gust_max",
    "precip_sum", "sm_mean", "vpd_max", "et0_sum", "hdw_hours",
    # anomalies vs training-years normals
    "t_max_anom", "rh_min_anom", "sm_anom", "vpd_max_anom",
    # drought and recent conditions
    "rain_7d", "rain_30d", "rain_90d", "days_since_rain", "sm_trend_7d",
    "t_max_7d", "rh_min_7d", "vpd_max_7d", "hdw_hours_7d",
    # fire activity up to D
    "fire", "n_det", "frp_sum", "fire_7d", "fire_365d", "nb_fire_cells", "nb_frp", "nb_fire_3d", "nb_fire_7d",
    # calendar of the target day D+1, static cell attributes
    "doy", "month", "dow", "is_weekend", "lat", "lon", "land_frac", "governorate",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-years", default="2020,2021,2022")
    ap.add_argument("--out", default=HDFS + "/nar/features/daily")
    ap.add_argument("--figdata", default="/opt/nar/data/outputs/s04")
    a = ap.parse_args()

    spark = SparkSession.builder.appName("NAR S04 features").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    spark.conf.set("spark.sql.session.timeZone", "UTC")

    weather, fires, grid = load_inputs(spark)
    normals = weather_normals(weather, a.train_years.split(","))
    feats = build_features(weather, fires, grid, normals).cache()

    feats.write.mode("overwrite").partitionBy("year").parquet(a.out)

    # quality report
    n = feats.count()
    nulls = feats.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in FEATURES + ["label"]]).first().asDict()
    bad = {k: v for k, v in nulls.items() if v}
    pos = feats.agg(F.sum("label")).first()[0]
    print("ROWS", n, "| positives", pos, "| rate %.4f" % (pos / float(n)))
    print("PERIOD", feats.agg(F.min("date"), F.max("date")).first())
    print("NULLS", bad if bad else "none")
    feats.groupBy("year").agg(F.count("*").alias("rows"), F.sum("label").alias("fires")).orderBy("year").show()

    # small aggregates for the S04 figures (plotted on the host)
    (feats.groupBy("month").agg(F.avg("label").alias("fire_rate"), F.count("*").alias("rows"))
          .orderBy("month").toPandas().to_csv(a.figdata + "_seasonality.csv", index=False))
    (feats.groupBy("cell_id", "governorate", "lat", "lon").agg(F.sum("label").alias("fire_days"))
          .orderBy(F.desc("fire_days")).toPandas().to_csv(a.figdata + "_cells.csv", index=False))
    (feats.where(F.col("month").between(6, 9))
          .withColumn("dry_bin", F.least(F.floor(F.col("days_since_rain") / 10) * 10, F.lit(DRY_CAP)))
          .groupBy("dry_bin").agg(F.avg("label").alias("fire_rate"), F.count("*").alias("rows"))
          .orderBy("dry_bin").toPandas().to_csv(a.figdata + "_drought.csv", index=False))
    spark.stop()


if __name__ == "__main__":
    main()
