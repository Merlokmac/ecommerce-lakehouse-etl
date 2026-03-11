# E-commerce Lakehouse End-to-End (Batch + Incremental)

[QUICKSTART.md](QUICKSTART.md) cung cấp hướng dẫn cài đặt, sinh dữ liệu, chạy pipeline và vận hành Airflow.

Project này mô phỏng pipeline ETL/ELT cho e-commerce theo kiến trúc Medallion `Bronze/Silver/Gold`, bao gồm:

- Đa nguồn, đa định dạng (`CSV`, `JSONL`, `JSON`).
- Incremental ingestion bằng state file.
- Data quality checks ở tầng Silver.
- Star Schema ở tầng Gold (`fact_orders`, `dim_customer`, `dim_product`, `dim_date`).
- Kho phân tích DuckDB và KPI query.
- ETL monitoring và BI dashboard bằng Streamlit.
- Airflow DAG cho orchestration và scheduling.

## 1) Phases phát triển

1. **Phase 1 - Ingestion foundations**
   - Chuẩn hóa cấu trúc thư mục dữ liệu.
   - Sinh dữ liệu mô phỏng từ nhiều nguồn.
2. **Phase 2 - Bronze incremental ETL**
   - Nạp dữ liệu raw vào Bronze theo file mới.
   - Theo dõi trạng thái ingest để tránh load lại.
3. **Phase 3 - Silver standardization + quality**
   - Làm sạch, cast type, deduplicate.
   - Validate null/duplicate/referential integrity.
4. **Phase 4 - Gold modeling**
   - Xây Star Schema và KPI mart.
   - Tối ưu truy vấn theo mô hình phân tích.
5. **Phase 5 - Orchestration / automation**
   - Chạy end-to-end pipeline bằng CLI.
6. **Phase 6 - Airflow + Monitoring + BI Dashboard**
   - Orchestration bằng DAG Airflow.
   - ETL run logging theo phase và health report.
   - Dashboard KPI, top products và ETL logs bằng Streamlit.

## 2) Cấu trúc

```
data/
  raw/{orders,clickstream,products}
  bronze/
  silver/
  gold/
state/
src/etl/
orchestration/airflow/dags/
dashboard/
```

## 3) Cài đặt

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 4) Chạy nhanh

### Chạy sample workflow end-to-end

```bash
bash demo.sh
```

### Chạy theo từng bước

```bash
/usr/bin/python3 run_pipeline.py generate --batch-id 1 --orders 2000 --events 5000
/usr/bin/python3 run_pipeline.py all
/usr/bin/python3 run_pipeline.py query-kpi --limit 10
/usr/bin/python3 run_pipeline.py monitor --limit 10
```

### Chạy incremental load

```bash
bash demo_incremental.sh
```

## 5) Dashboard

```bash
streamlit run dashboard/app.py
```

## 6) Airflow

- DAG file: `orchestration/airflow/dags/ecommerce_lakehouse_dag.py`
- Task flow: `generate_raw_batch` -> `run_etl_all` -> `monitor_report`
- Schedule mặc định: `0 * * * *`

Khởi động Airflow local:

```bash
bash start_airflow.sh
```

Dừng Airflow:

```bash
bash stop_airflow.sh
```

Trigger DAG thủ công:

```bash
bash trigger_dag.sh
```
