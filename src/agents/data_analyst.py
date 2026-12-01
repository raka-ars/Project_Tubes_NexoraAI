"""
Agent 1: Data Analyst
Bertanggung jawab membersihkan data transaksi UMKM menggunakan LangChain RunnableLambda,
mendeteksi tanggal kosong, memperbaiki nilai tidak valid, menghitung pola harian, dan mendeteksi anomali.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from langchain_core.runnables import RunnableLambda

HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu",
}
HARI_ORDER = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _normalize_records(payload: dict[str, Any]) -> dict[str, Any]:
    raw_rows = payload.get("raw_transactions") or []
    nama_default = " ".join(str(payload.get("nama_umkm") or "UMKM").split()).title()
    kategori_default = " ".join(str(payload.get("kategori") or "Kuliner").split()).title()
    lokasi_default = " ".join(str(payload.get("lokasi") or "Surabaya").split()).title()

    cleaned_rows: list[dict[str, Any]] = []
    invalid_rows = 0
    normalized_text_count = 0

    for row in raw_rows:
        tgl_raw = str(row.get("tanggal") or "").strip()
        if not tgl_raw:
            invalid_rows += 1
            continue
        try:
            tgl_parsed = pd.to_datetime(tgl_raw, errors="raise").date()
        except Exception:
            invalid_rows += 1
            continue

        raw_nama = str(row.get("nama_umkm") or nama_default)
        norm_nama = " ".join(raw_nama.split()).title()
        raw_kat = str(row.get("kategori") or kategori_default)
        norm_kat = " ".join(raw_kat.split()).title()
        raw_lok = str(row.get("lokasi") or lokasi_default)
        norm_lok = " ".join(raw_lok.split()).title()
        if raw_nama != norm_nama or raw_kat != norm_kat or raw_lok != norm_lok:
            normalized_text_count += 1

        omzet_val = pd.to_numeric(row.get("omzet"), errors="coerce")
        if pd.isna(omzet_val) or omzet_val < 0:
            invalid_rows += 1
            omzet_clean = None
        else:
            omzet_clean = float(omzet_val)

        trx_val = pd.to_numeric(row.get("jumlah_transaksi"), errors="coerce")
        cost_val = pd.to_numeric(row.get("harga_bahan_baku"), errors="coerce")
        inflasi_val = pd.to_numeric(row.get("inflasi"), errors="coerce")
        bi_rate_val = pd.to_numeric(row.get("bi_rate"), errors="coerce")
        libur_val = pd.to_numeric(row.get("hari_libur"), errors="coerce")

        cleaned_rows.append({
            "tanggal": tgl_parsed.isoformat(),
            "nama_umkm": norm_nama or nama_default,
            "kategori": norm_kat or kategori_default,
            "lokasi": norm_lok or lokasi_default,
            "omzet": omzet_clean,
            "jumlah_transaksi": None if pd.isna(trx_val) or trx_val < 0 else int(trx_val),
            "harga_bahan_baku": None if pd.isna(cost_val) or cost_val < 0 else float(cost_val),
            "hari": HARI_ID[tgl_parsed.weekday()],
            "akhir_pekan": 1 if tgl_parsed.weekday() >= 5 else 0,
            "hari_libur": 0 if pd.isna(libur_val) else int(libur_val),
            "inflasi": 3.09 if pd.isna(inflasi_val) else float(inflasi_val),
            "bi_rate": 6.00 if pd.isna(bi_rate_val) else float(bi_rate_val),
            "catatan": str(row.get("catatan") or "").strip(),
        })

    return {
        "rows": cleaned_rows,
        "invalid_rows": invalid_rows,
        "normalized_text_count": normalized_text_count,
        "hari_tutup": str(payload.get("hari_tutup") or "").strip().title(),
    }


def _deduplicate_and_impute(data: dict[str, Any]) -> dict[str, Any]:
    rows = data["rows"]
    if not rows:
        return {
            "df": pd.DataFrame(),
            "duplicate_removed": 0,
            "missing_dates": [],
            "imputed_omzet_count": 0,
            **data,
        }

    df = pd.DataFrame(rows)
    before_dedup = len(df)
    # Jika duplikat tanggal ada, ambil nilai omzet valid terakhir
    df = df.sort_values("tanggal").drop_duplicates(subset=["tanggal"], keep="last").reset_index(drop=True)
    duplicate_removed = before_dedup - len(df)

    # Identifikasi tanggal kosong di rentang min..max
    df["date_obj"] = pd.to_datetime(df["tanggal"]).dt.date
    min_d = df["date_obj"].min()
    max_d = df["date_obj"].max()
    full_dates = [min_d + timedelta(days=i) for i in range((max_d - min_d).days + 1)]
    existing_dates = set(df["date_obj"])
    missing_dates = [d.isoformat() for d in full_dates if d not in existing_dates]

    # Bangun grid tanggal lengkap dan imputasi nilai hilang memakai median hari yang sama
    full_df = pd.DataFrame({"date_obj": full_dates})
    full_df["tanggal"] = full_df["date_obj"].apply(lambda d: d.isoformat())
    full_df["hari"] = full_df["date_obj"].apply(lambda d: HARI_ID[d.weekday()])
    full_df["akhir_pekan"] = full_df["date_obj"].apply(lambda d: 1 if d.weekday() >= 5 else 0)

    merged = full_df.merge(df.drop(columns=["hari", "akhir_pekan", "date_obj"]), on="tanggal", how="left")
    merged["nama_umkm"] = merged["nama_umkm"].ffill().bfill()
    merged["kategori"] = merged["kategori"].ffill().bfill()
    merged["lokasi"] = merged["lokasi"].ffill().bfill()
    merged["hari_libur"] = merged["hari_libur"].fillna(0).astype(int)
    merged["inflasi"] = merged["inflasi"].ffill().bfill().fillna(3.09)
    merged["bi_rate"] = merged["bi_rate"].ffill().bfill().fillna(6.00)
    merged["catatan"] = merged["catatan"].fillna("")

    # Imputasi omzet null/invalid menggunakan median per hari dalam seminggu
    imputed_omzet_count = int(merged["omzet"].isna().sum())
    hari_tutup = data.get("hari_tutup", "")
    day_medians = merged.groupby("hari")["omzet"].median().to_dict()
    global_median = float(merged["omzet"].median()) if not merged["omzet"].dropna().empty else 0.0

    def _fill_omzet(r: pd.Series) -> float:
        if pd.notna(r["omzet"]):
            return float(r["omzet"])
        if hari_tutup and r["hari"] == hari_tutup:
            return 0.0
        val = day_medians.get(r["hari"])
        if val is None or pd.isna(val):
            return global_median
        return float(val)

    merged["is_imputed"] = merged["omzet"].isna()
    merged["omzet"] = merged.apply(_fill_omzet, axis=1)

    # Imputasi jumlah_transaksi dan harga_bahan_baku berbasis rasio historis
    valid_trx = merged["jumlah_transaksi"].dropna()
    valid_omz = merged.loc[valid_trx.index, "omzet"]
    avg_ticket = float((valid_omz.sum() / max(1, valid_trx.sum()))) if not valid_trx.empty else 5000.0
    avg_ticket = max(1000.0, avg_ticket)

    valid_cost = merged["harga_bahan_baku"].dropna()
    cost_ratio = float((valid_cost.sum() / max(1.0, merged.loc[valid_cost.index, "omzet"].sum()))) if not valid_cost.empty else 0.35

    merged["jumlah_transaksi"] = merged.apply(
        lambda r: int(r["jumlah_transaksi"]) if pd.notna(r["jumlah_transaksi"]) else (0 if r["omzet"] == 0 else max(1, int(round(r["omzet"] / avg_ticket)))),
        axis=1,
    )
    merged["harga_bahan_baku"] = merged.apply(
        lambda r: float(r["harga_bahan_baku"]) if pd.notna(r["harga_bahan_baku"]) else (0.0 if r["omzet"] == 0 else round(r["omzet"] * cost_ratio, 0)),
        axis=1,
    )

    return {
        "df": merged.drop(columns=["date_obj"]),
        "duplicate_removed": duplicate_removed,
        "missing_dates": missing_dates,
        "imputed_omzet_count": imputed_omzet_count,
        "invalid_rows": data["invalid_rows"],
        "normalized_text_count": data["normalized_text_count"],
    }


def _detect_anomalies_and_patterns(data: dict[str, Any]) -> dict[str, Any]:
    df: pd.DataFrame = data["df"]
    if df.empty or len(df) < 7 or float(df["omzet"].sum()) <= 0:
        return {
            "data_valid": False,
            "cleaned_transactions": [],
            "day_of_week_pattern": [],
            "anomalies": [],
            "data_quality_report": {
                "total_raw_rows": 0,
                "total_clean_rows": len(df),
                "invalid_rows_fixed": data["invalid_rows"],
                "duplicate_removed": data["duplicate_removed"],
                "missing_dates_detected": data["missing_dates"],
                "imputed_rows": data["imputed_omzet_count"],
                "normalized_text_count": data["normalized_text_count"],
                "data_valid": False,
                "reason": "Minimal 7 hari transaksi valid dengan omzet > 0 diperlukan untuk analisis dan peramalan.",
            },
        }

    # Hitung statistik hanya pada hari buka (omzet > 0) untuk deteksi anomali yang adil
    open_df = df[df["omzet"] > 0].copy()
    q1 = float(open_df["omzet"].quantile(0.25))
    q3 = float(open_df["omzet"].quantile(0.75))
    iqr = max(1.0, q3 - q1)
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr
    mean_omzet = float(open_df["omzet"].mean())
    std_omzet = float(open_df["omzet"].std()) if len(open_df) > 1 else 1.0

    anomalies: list[dict[str, Any]] = []
    for _, r in open_df.iterrows():
        val = float(r["omzet"])
        z = (val - mean_omzet) / max(1.0, std_omzet)
        if val > upper_fence or z > 2.4:
            anomalies.append({
                "tanggal": r["tanggal"],
                "hari": r["hari"],
                "omzet": round(val, 0),
                "tipe": "LONJAKAN",
                "z_score": round(z, 2),
                "keterangan": r["catatan"] or f"Omzet jauh di atas pola normal (+{((val / mean_omzet) - 1) * 100:.0f}%)",
            })
        elif val < lower_fence or z < -2.0:
            anomalies.append({
                "tanggal": r["tanggal"],
                "hari": r["hari"],
                "omzet": round(val, 0),
                "tipe": "PENURUNAN",
                "z_score": round(z, 2),
                "keterangan": r["catatan"] or f"Omzet jauh di bawah pola normal ({((val / mean_omzet) - 1) * 100:.0f}%)",
            })

    # Pola per hari dalam seminggu
    dow_stats = (
        df.groupby("hari", as_index=False)
        .agg(
            rata_rata_omzet=("omzet", "mean"),
            median_omzet=("omzet", "median"),
            rata_rata_transaksi=("jumlah_transaksi", "mean"),
            jumlah_hari=("omzet", "count"),
        )
    )
    dow_map = {r["hari"]: r for _, r in dow_stats.iterrows()}
    day_of_week_pattern = []
    for h in HARI_ORDER:
        if h in dow_map:
            r = dow_map[h]
            day_of_week_pattern.append({
                "hari": h,
                "rata_rata_omzet": round(float(r["rata_rata_omzet"]), 0),
                "median_omzet": round(float(r["median_omzet"]), 0),
                "rata_rata_transaksi": round(float(r["rata_rata_transaksi"]), 1),
                "jumlah_hari": int(r["jumlah_hari"]),
            })

    avg_open_omzet = float(open_df["omzet"].mean())
    avg_all_omzet = float(df["omzet"].mean())
    weekend_avg = float(open_df[open_df["akhir_pekan"] == 1]["omzet"].mean()) if not open_df[open_df["akhir_pekan"] == 1].empty else avg_open_omzet
    weekday_avg = float(open_df[open_df["akhir_pekan"] == 0]["omzet"].mean()) if not open_df[open_df["akhir_pekan"] == 0].empty else avg_open_omzet
    weekend_lift_pct = ((weekend_avg - weekday_avg) / max(1.0, weekday_avg)) * 100.0

    report = {
        "total_clean_rows": int(len(df)),
        "open_days_count": int(len(open_df)),
        "closed_days_count": int((df["omzet"] == 0).sum()),
        "date_start": str(df["tanggal"].iloc[0]),
        "date_end": str(df["tanggal"].iloc[-1]),
        "invalid_rows_fixed": int(data["invalid_rows"]),
        "duplicate_removed": int(data["duplicate_removed"]),
        "missing_dates_detected": data["missing_dates"],
        "imputed_rows": int(data["imputed_omzet_count"]),
        "normalized_text_count": int(data["normalized_text_count"]),
        "avg_daily_omzet": round(avg_open_omzet, 0),
        "avg_calendar_daily_omzet": round(avg_all_omzet, 0),
        "median_daily_omzet": round(float(open_df["omzet"].median()), 0),
        "weekend_vs_weekday_lift_pct": round(weekend_lift_pct, 1),
        "anomalies_count": len(anomalies),
        "data_valid": True,
        "reason": "Data tervalidasi dan siap untuk analisis ekonomi serta pemodelan ML.",
    }

    cleaned_records = df.drop(columns=["is_imputed"]).to_dict(orient="records")
    return {
        "data_valid": True,
        "cleaned_transactions": cleaned_records,
        "day_of_week_pattern": day_of_week_pattern,
        "anomalies": anomalies,
        "data_quality_report": report,
    }


def run_data_analyst(payload: dict[str, Any]) -> dict[str, Any]:
    """Menjalankan pipeline LangChain RunnableLambda untuk Agent 1."""
    pipeline = (
        RunnableLambda(_normalize_records)
        | RunnableLambda(_deduplicate_and_impute)
        | RunnableLambda(_detect_anomalies_and_patterns)
    )
    return pipeline.invoke(payload)
