# QUICKSTART: Chạy E-commerce Lakehouse Pipeline

Hướng dẫn chi tiết để cài đặt, sinh dữ liệu, chạy pipeline và vận hành các thành phần liên quan.

---

## 1. Yêu cầu hệ thống

- **Python**: 3.9 trở lên
- **macOS/Linux**: Project đã được kiểm tra trên macOS; trên Linux có thể thay đường dẫn `/usr/bin/python3` bằng `python3`
- **Dung lượng trống**: khoảng 500MB cho môi trường và dữ liệu mẫu

---

## 2. Chuẩn bị môi trường Python

### 2.1 Di chuyển vào thư mục project

```bash
cd /Users/apple/Desktop/my_project
```

### 2.2 Tạo và kích hoạt virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2.3 Cài đặt dependencies

```bash
/usr/bin/python3 -m pip install -r requirements.txt
```

---

## 3. Sinh dữ liệu raw

Dự án sinh dữ liệu mô phỏng từ 3 nguồn:

- **orders.csv**: dữ liệu đơn hàng
- **clickstream.jsonl**: dữ liệu sự kiện người dùng
- **products.json**: danh mục sản phẩm

### 3.1 Sinh batch đầu tiên

```bash
/usr/bin/python3 run_pipeline.py generate --batch-id 1 --orders 2000 --events 5000
```

### 3.2 Kiểm tra raw files

```bash
ls -la data/raw/orders/
ls -la data/raw/clickstream/
ls -la data/raw/products/
```

---

## 4. Chạy ETL pipeline (Bronze -> Silver -> Gold)

### 4.1 Chạy toàn bộ pipeline

```bash
/usr/bin/python3 run_pipeline.py all
```

Các bước được thực hiện:

1. **Bronze**: nạp dữ liệu raw vào Parquet và theo dõi state file.
2. **Silver**: chuẩn hóa kiểu dữ liệu, deduplicate, kiểm tra khóa tham chiếu.
3. **Quality**: kiểm tra null ratio, duplicate ratio, missing foreign keys.
4. **Gold**: xây Star Schema và KPI view trong DuckDB.

### 4.2 Chạy từng phase riêng lẻ

```bash
/usr/bin/python3 run_pipeline.py bronze
/usr/bin/python3 run_pipeline.py silver
/usr/bin/python3 run_pipeline.py quality
/usr/bin/python3 run_pipeline.py gold
```

---

## 5. Xem KPI metrics

```bash
/usr/bin/python3 run_pipeline.py query-kpi --limit 10
```

Output gồm các trường chính:

- `order_date`
- `total_orders`
- `revenue`
- `aov`
- `active_customers`

---

## 6. Xem monitoring report

```bash
/usr/bin/python3 run_pipeline.py monitor --limit 20
```

Report bao gồm:

- `status_counts`
- `max_order_date`
- `latest_logs`

Monitoring cho phép theo dõi tình trạng pipeline, thời gian chạy và dữ liệu mới nhất.

---

## 7. Chạy dashboard BI (Streamlit)

```bash
streamlit run dashboard/app.py
```

Dashboard hiển thị:

- Daily KPI
- Top products theo doanh thu
- Lịch sử ETL runs

---

## 8. Tạo batch incremental

### 8.1 Sinh batch mới

```bash
/usr/bin/python3 run_pipeline.py generate --batch-id 2 --orders 600 --events 2000
```

### 8.2 Chạy lại pipeline

```bash
/usr/bin/python3 run_pipeline.py all
```

Bronze chỉ ingest file mới vì trạng thái đã được lưu trong `state/bronze_state.json`.

### 8.3 Kiểm tra kết quả cập nhật

```bash
/usr/bin/python3 run_pipeline.py query-kpi --limit 10
```

---

## 9. Kiểm tra file output

```bash
ls -la data/bronze/orders/
ls -la data/bronze/clickstream/
ls -la data/bronze/products/
ls -la data/silver/
ls -la data/gold/
file data/gold/warehouse.duckdb
cat state/bronze_state.json
```

---

## 10. Chạy Airflow

### 10.1 Khởi động Airflow

```bash
bash start_airflow.sh
```

Kết quả kỳ vọng:

```
Starting Airflow...
Starting scheduler...
Starting webserver...
Waiting for webserver...
Airflow is ready.

URL: http://localhost:8080
User: admin
Password: admin
```

### 10.2 Trigger DAG thủ công

Có thể tạo một batch mới trước khi trigger:

```bash
.venv/bin/python run_pipeline.py generate --batch-id 3 --orders 500 --events 1500
bash trigger_dag.sh
```

Hoặc trigger bằng CLI:

```bash
source .venv/bin/activate
export AIRFLOW_HOME=/Users/apple/Desktop/my_project/orchestration/airflow
airflow dags trigger ecommerce_lakehouse_daily
```

### 10.3 Theo dõi DAG trên UI

1. Mở `http://localhost:8080`
2. Chọn DAG `ecommerce_lakehouse_daily`
3. Xem tab **Grid** để theo dõi từng task
4. Mở **Logs** của từng task khi cần kiểm tra chi tiết

Task flow:

```
generate_raw_batch -> run_etl_all -> monitor_report
```

### 10.4 Lịch chạy tự động

DAG hiện được cấu hình với:

```python
schedule="0 * * * *"
```

Nghĩa là chạy mỗi giờ tròn. Có thể chỉnh lịch trực tiếp trong file DAG.

### 10.5 Dừng Airflow

```bash
bash stop_airflow.sh
```

---

## 11. Troubleshooting

### Q: Gặp lỗi `ModuleNotFoundError`?

```bash
source .venv/bin/activate
pip install -r requirements.txt --force-reinstall
```

### Q: Bronze không xử lý file mới ở lần chạy thứ 2?

```bash
rm -rf state/bronze_state.json
```

### Q: Dashboard không load data?

```bash
.venv/bin/python run_pipeline.py all
streamlit run dashboard/app.py
```

### Q: Airflow webserver không start?

```bash
bash stop_airflow.sh
bash start_airflow.sh
tail -f orchestration/airflow/logs/startup/webserver.log
```

### Q: Muốn xóa dữ liệu và chạy lại từ đầu?

```bash
rm -rf data/bronze/* data/silver/* data/gold/* state/*
/usr/bin/python3 run_pipeline.py generate --batch-id 1 --orders 2000 --events 5000
/usr/bin/python3 run_pipeline.py all
```

---

## 12. Ghi chú

1. Dữ liệu mẫu có duplicate ở một tỷ lệ nhỏ để kiểm tra deduplication.
2. DuckDB phù hợp cho local analytics và demo nhanh.
3. Incremental load dựa trên file-level state.
4. Threshold cho quality checks có thể chỉnh trong `config/settings.yaml`.

---

## 13. Mở rộng tiếp theo

- Tích hợp Kafka cho ingestion gần thời gian thực
- Tích hợp Great Expectations cho data quality framework
- Thêm benchmark và query tuning analysis
- Thêm CI/CD hoặc test tự động cho pipeline
