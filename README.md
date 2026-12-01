# UMKM FORECAST AI

**Multi-Agent Intelligent Revenue Forecasting and Business Decision Support System** berbasis **LangGraph**, **LangChain**, **Machine Learning (Linear Regression, Random Forest, XGBoost)**, dan **Groq LLM**.

## Arsitektur Multi-Agent (Supervisor + 4 Specialist Agents)

1. **Supervisor Agent (`supervisor_node`)** — Mengatur alur eksekusi, memvalidasi kualitas data (mengarahkan ke `review_node` bila data tidak mencukupi), dan mengonsolidasikan hasil.
2. **Agent 1 — Data Analyst (`data_analyst_node`)** — Menggunakan LangChain `RunnableLambda` pipeline untuk normalisasi teks, penghapusan duplikat, pemulihan tanggal kosong, imputasi nilai hilang, analisis pola Senin–Minggu, dan deteksi anomali (IQR & Z-score).
3. **Agent 3 — Economic Analyst (`economic_analyst_node`)** — Mengukur dampak indikator makroekonomi (BI-Rate, Inflasi Nasional, Inflasi Volatile Food, Inflasi Regional, Pertumbuhan Ekonomi, IKK) secara terpisah dari indikator komoditas (cabai, minyak goreng, beras, gula, kain) dan kalender hari besar nasional.
4. **Agent 2 — Revenue Forecaster (`revenue_forecaster_node`)** — Melatih dan mengevaluasi 3 model ML (`LinearRegression`, `RandomForestRegressor`, `XGBRegressor`) dengan metrik **MAE, RMSE, MAPE**, lalu menghasilkan prediksi harian tanggal-per-tanggal untuk **7 hari, 30 hari, dan 12 bulan**, rentang ketidakpastian, simulasi skenario (**Optimistis, Normal, Pesimistis**), simulasi **What-If**, dan **Revenue Alert**.
5. **Agent 4 — Business Advisor (`business_advisor_node`)** — Menggunakan **Groq LLM (`ChatGroq`)** untuk menjelaskan alasan prediksi dan merumuskan rekomendasi strategi bisnis berbasis bukti hasil Agent 1–3, serta melayani **Konsultasi Bisnis AI** interaktif.

## Dataset yang Dihasilkan (`data/`)

- `data/umkm_transaksi_harian.csv` — 1.824 baris transaksi harian (365 hari, Des 2025 – Nov 2026) untuk 5 UMKM lintas kategori & kota (`Warung Makan Berkah`, `Toko Kelontong Maju Jaya`, `Kedai Kopi Nusantara`, `Batik Pesona Gallery`, `Minimarket Sinar Harapan`).
- `data/indikator_ekonomi_indonesia.csv` — 365 hari indikator ekonomi makro (BI-Rate 6,00%, Inflasi 3,23%, Volatile Food 5,81%, Pertumbuhan Ekonomi 5,47% pada akhir periode Nov 2026) dan harga komoditas harian.
- `data/profil_umkm.csv` — Profil dan karakteristik 5 UMKM.
- `data/umkm_transaksi_raw_kotor.csv` — Sampel data mentah dengan duplikat, spasi/kapital tidak konsisten, nilai kosong, dan nilai negatif untuk menguji Agent 1.

## Cara Menjalankan

### 1. Menjalankan Web Dashboard (FastAPI + React Terintegrasi)

```powershell
cd "C:\Users\Raka Aditya\.gemini\antigravity\scratch\umkm-forecast-ai"
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Lalu buka browser di: `http://127.0.0.1:8000`

### 2. Menjalankan Mode CLI

```powershell
.\.venv\Scripts\python.exe main.py
```

### 3. Menjalankan Pengujian (Pytest)

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
