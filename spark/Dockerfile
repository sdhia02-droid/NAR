# Spark 3.5 + the Python libraries our feature jobs need (applyInPandas needs pandas + pyarrow).
FROM spark:3.5.3-python3

USER root
# The base image ships Python 3.8, so pins must stay on versions that support it.
RUN pip install --no-cache-dir "pandas==2.0.3" "pyarrow==14.0.2" "numpy==1.24.4"
USER spark

WORKDIR /opt/nar
