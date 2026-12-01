"""Unit dan integrasi test untuk sistem Multi-Agent UMKM FORECAST AI."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
from starlette.datastructures import UploadFile

from src.api import ForecastRequest, get_profiles, health, run_forecast, upload_csv_forecast
from src.graph import graf_semua_umkm, graf_umkm

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_datasets_exist_and_valid() -> None:
    trx_path = ROOT_DIR / "data" / "umkm_transaksi_harian.csv"
    econ_path = ROOT_DIR / "data" / "indikator_ekonomi_indonesia.csv"
    profil_path = ROOT_DIR / "data" / "profil_umkm.csv"
    dirty_path = ROOT_DIR / "data" / "umkm_transaksi_raw_kotor.csv"

    assert trx_path.exists()
    assert econ_path.exists()
    assert profil_path.exists()
    assert dirty_path.exists()

    trx_df = pd.read_csv(trx_path)
    profil_df = pd.read_csv(profil_path)
    assert len(trx_df) >= 1800
    assert set(profil_df["lokasi"].unique()) == {"Surabaya"}
    assert set(trx_df["lokasi"].unique()) == {"Surabaya"}
    assert {"tanggal", "nama_umkm", "kategori", "omzet", "jumlah_transaksi", "harga_bahan_baku", "lokasi", "hari", "inflasi"}.issubset(trx_df.columns)


def test_langgraph_single_umkm_pipeline_and_missing_date_recovery() -> None:
    out = graf_umkm.invoke({
        "nama_umkm": "Warung Makan Berkah",
        "kategori": "Kuliner",
        "lokasi": "Surabaya",
        "hari_operasional": 7,
        "use_llm": False,
    })
    assert out["status_sistem"] == "COMPLETED"
    assert out["data_valid"] is True
    dq = out["data_quality_report"]
    assert "2026-09-15" in dq["missing_dates_detected"]
    assert dq["total_clean_rows"] == 365

    fc = out["forecast_results"]
    assert len(fc["daily_7d"]) == 7
    assert len(fc["daily_30d"]) == 30
    assert len(fc["monthly_12m"]) == 12
    assert fc["prediksi_7_hari"] > 0
    assert fc["prediksi_30_hari"] > fc["prediksi_7_hari"]
    assert fc["prediksi_12_bulan"] > fc["prediksi_30_hari"]
    assert len(out["model_comparison"]) == 3
    assert len(out["revenue_alerts"]) >= 1


def test_closed_day_handling_for_batik_semanggi_surabaya() -> None:
    out = graf_umkm.invoke({
        "nama_umkm": "Batik Semanggi Surabaya",
        "kategori": "Fashion",
        "lokasi": "Surabaya",
        "hari_operasional": 6,
        "hari_tutup": "Senin",
        "use_llm": False,
    })
    assert out["status_sistem"] == "COMPLETED"
    mondays = [d for d in out["forecast_results"]["daily_30d"] if d["hari"] == "Senin"]
    assert len(mondays) >= 4
    assert all(m["prediksi_omzet"] == 0 for m in mondays)


def test_review_gate_on_insufficient_data() -> None:
    out = graf_umkm.invoke({
        "nama_umkm": "UMKM Baru",
        "kategori": "Kuliner",
        "lokasi": "Surabaya",
        "raw_transactions": [
            {"tanggal": "2026-11-28", "omzet": 100000},
            {"tanggal": "2026-11-29", "omzet": 110000},
        ],
        "use_llm": False,
    })
    assert out["data_valid"] is False
    assert out["status_sistem"] == "REVIEW_REQUIRED"


def test_dirty_csv_cleaning_and_api_endpoints() -> None:
    h = health()
    assert h["status"] == "ok"

    prof = get_profiles()
    assert len(prof["profiles"]) == 5

    # Upload dirty CSV
    dirty_bytes = (ROOT_DIR / "data" / "umkm_transaksi_raw_kotor.csv").read_bytes()
    upload = UploadFile(filename="raw.csv", file=io.BytesIO(dirty_bytes))
    body = upload_csv_forecast(
        file=upload,
        nama_umkm="Warung Makan Berkah",
        kategori="Kuliner",
        lokasi="Surabaya",
        hari_operasional=7,
        hari_tutup="",
        use_llm=False,
    )
    assert body["data_valid"] is True
    assert body["data_quality_report"]["duplicate_removed"] >= 1
    assert body["data_quality_report"]["invalid_rows_fixed"] >= 1
    assert body["data_quality_report"]["imputed_rows"] >= 1

    # Custom profile forecast + What-If
    fc_body = run_forecast(
        ForecastRequest(
            nama_umkm="Warung Bakso Makmur",
            kategori="Kuliner",
            lokasi="Surabaya",
            hari_operasional=7,
            omzet_harian_input=100000,
            what_if_params={
                "perubahan_harga_bahan_baku_pct": 10,
                "perubahan_jumlah_pelanggan_pct": -15,
                "efek_promosi_pct": 0,
            },
            use_llm=False,
        )
    )
    wif = fc_body["what_if_results"]
    assert wif["omzet_30_hari_simulasi"] < wif["omzet_30_hari_baseline"]


def test_batch_graph() -> None:
    res = graf_semua_umkm.invoke({"jalankan_semua": True})
    assert res["ringkasan"]["total_umkm"] == 5
    assert len(res["hasil"]) == 5
