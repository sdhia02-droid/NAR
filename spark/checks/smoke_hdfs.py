"""S00 smoke test: Spark 3.5 reads a TSV from HDFS and writes/reads Parquet back."""
from pyspark.sql import SparkSession, functions as F

HDFS = "hdfs://hadoop-master:9000"
spark = SparkSession.builder.appName("nar-smoke").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

df = spark.read.option("header", True).option("sep", "\t").csv(HDFS + "/nar/raw/smoke.tsv")
df.show()
out = HDFS + "/nar/outputs/smoke_parquet"
df.withColumn("val", F.col("val").cast("int")).write.mode("overwrite").parquet(out)
print("ROWS_BACK_FROM_PARQUET", spark.read.parquet(out).count(), "| spark", spark.version)
spark.stop()
