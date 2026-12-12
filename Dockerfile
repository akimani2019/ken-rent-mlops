# Extends the official Airflow image with the libraries our tasks need.
FROM apache/airflow:3.4.1
COPY requirements.txt /requirements.txt
# Re-pinning apache-airflow stops pip from upgrading or downgrading Airflow itself.
RUN pip install --no-cache-dir "apache-airflow==3.4.1" -r /requirements.txt
