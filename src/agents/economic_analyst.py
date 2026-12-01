"""
Agent 3: Economic Analyst
Menganalisis indikator makroekonomi (BI-Rate, Inflasi Nasional/Regional/Volatile Food,
Pertumbuhan Ekonomi, IKK) secara terpisah dari indikator komoditas mingguan/harian serta kalender hari besar,
lalu menghitung indeks tekanan biaya dan daya beli sesuai kategori & lokasi UMKM.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pandas as pd

from src.data_loader import load_economic_indicators

REGIONAL_INFLATION = {
    "Surabaya": 3.09,
    "Jawa Timur": 3.09,
}

UPCOMING_HOLIDAYS = {
    date(2026, 12, 25): "Hari Raya Natal",
    date(2026, 12, 26): "Cuti Bersama Natal",
    date(2027, 1, 1): "Tahun Baru 2027",
    date(2027, 2, 6): "Tahun Baru Imlek 2027",
    date(2027, 3, 10): "Hari Raya Idulfitri 1448H (Perkiraan)",
    date(2027, 3, 11): "Idulfitri Hari Kedua (Perkiraan)",
    date(2027, 5, 1): "Hari Buruh Internasional",
    date(2027, 5, 17): "Hari Raya Iduladha 1448H (Perkiraan)",
    date(2027, 8, 17): "Hari Kemerdekaan RI",
}


def run_economic_analyst(
    kategori: str,
    lokasi: str,
    cleaned_transactions: list[dict[str, Any]],
) -> dict[str, Any]:
    econ_df = load_economic_indicators()
    latest = econ_df.iloc[-1] if not econ_df.empty else {}
    prev_30 = econ_df.iloc[-31] if len(econ_df) > 31 else latest

    bi_rate = float(latest.get("bi_rate", 6.00))
    inflasi_nasional = float(latest.get("inflasi_nasional_yoy", 3.23))
    inflasi_volatile_food = float(latest.get("inflasi_volatile_food_yoy", 5.81))
    pertumbuhan_ekonomi = float(latest.get("pertumbuhan_ekonomi_yoy", 5.47))
    ikk = float(latest.get("indeks_keyakinan_konsumen", 125.7))
    inflasi_regional = REGIONAL_INFLATION.get(lokasi.strip().title(), float(latest.get("inflasi_jawa_timur_yoy", 3.09)))

    # Perubahan harga komoditas 30 hari terakhir (indikator frekuensi harian/mingguan)
    def _pct_change(col: str, default_now: float) -> tuple[float, float]:
        if econ_df.empty or col not in econ_df.columns:
            return default_now, 0.0
        now_v = float(latest[col])
        old_v = float(prev_30[col]) or now_v
        return now_v, round(((now_v - old_v) / old_v) * 100.0, 2)

    beras_now, beras_chg = _pct_change("harga_beras_kg", 15200)
    cabai_now, cabai_chg = _pct_change("harga_cabai_kg", 44500)
    minyak_now, minyak_chg = _pct_change("harga_minyak_goreng_liter", 18300)
    gula_now, gula_chg = _pct_change("harga_gula_kg", 18400)
    kain_now, kain_chg = _pct_change("indeks_harga_kain", 103.1)

    cat_lower = kategori.lower()
    if "kuliner" in cat_lower or "makanan" in cat_lower or "minuman" in cat_lower:
        relevant_commodities = [
            {"nama": "Cabai Merah (kg)", "harga": cabai_now, "perubahan_30h_pct": cabai_chg, "relevansi": "Tinggi"},
            {"nama": "Minyak Goreng (liter)", "harga": minyak_now, "perubahan_30h_pct": minyak_chg, "relevansi": "Tinggi"},
            {"nama": "Beras Medium (kg)", "harga": beras_now, "perubahan_30h_pct": beras_chg, "relevansi": "Tinggi"},
        ]
        cost_pressure_score = round(0.45 * max(0.0, cabai_chg) + 0.35 * max(0.0, minyak_chg) + 0.20 * inflasi_volatile_food, 2)
        focus_note = "UMKM kuliner sensitif terhadap inflasi pangan bergejolak (volatile food 5,81% yoy), khususnya cabai, minyak goreng, dan beras."
    elif "fashion" in cat_lower or "pakaian" in cat_lower or "batik" in cat_lower:
        relevant_commodities = [
            {"nama": "Indeks Harga Kain/Tekstil", "harga": kain_now, "perubahan_30h_pct": kain_chg, "relevansi": "Tinggi"},
            {"nama": "Inflasi Regional", "harga": inflasi_regional, "perubahan_30h_pct": 0.0, "relevansi": "Sedang"},
        ]
        cost_pressure_score = round(0.6 * max(0.0, kain_chg) + 0.4 * inflasi_nasional, 2)
        focus_note = "UMKM fashion lebih dipengaruhi daya beli sekunder (IKK & pertumbuhan ekonomi) serta indeks bahan tekstil dibandingkan harga pangan."
    else:
        relevant_commodities = [
            {"nama": "Beras Medium (kg)", "harga": beras_now, "perubahan_30h_pct": beras_chg, "relevansi": "Tinggi"},
            {"nama": "Minyak Goreng (liter)", "harga": minyak_now, "perubahan_30h_pct": minyak_chg, "relevansi": "Tinggi"},
            {"nama": "Gula Pasir (kg)", "harga": gula_now, "perubahan_30h_pct": gula_chg, "relevansi": "Tinggi"},
        ]
        cost_pressure_score = round(0.4 * max(0.0, beras_chg) + 0.3 * max(0.0, minyak_chg) + 0.3 * inflasi_nasional, 2)
        focus_note = "Toko kelontong & retail dipengaruhi perputaran barang pokok harian dan stabilitas harga sembako serta momentum gajian."

    # Skor daya beli masyarakat (0-100): didukung pertumbuhan 5,47% dan IKK > 120, sedikit tertahan inflasi
    purchasing_power_score = round(
        min(95.0, max(40.0, 68.0 + (pertumbuhan_ekonomi - 5.0) * 8.0 + (ikk - 120.0) * 1.2 - max(0.0, inflasi_regional - 3.0) * 3.5)),
        1,
    )

    # Korelasi historis bahan baku vs omzet pada data UMKM sendiri
    trx_df = pd.DataFrame(cleaned_transactions)
    empirical_corr = 0.0
    if not trx_df.empty and len(trx_df) > 14:
        open_df = trx_df[trx_df["omzet"] > 0]
        if len(open_df) > 10 and open_df["harga_bahan_baku"].std() > 0:
            corr_val = open_df["omzet"].corr(open_df["harga_bahan_baku"])
            if pd.notna(corr_val):
                empirical_corr = round(float(corr_val), 3)

    # Cek hari besar dalam 30 hari ke depan dari tanggal transaksi terakhir
    last_date = date.fromisoformat(str(trx_df["tanggal"].iloc[-1])) if not trx_df.empty else date(2026, 11, 30)
    upcoming_30d_holidays = [
        {"tanggal": d.isoformat(), "nama": name}
        for d, name in sorted(UPCOMING_HOLIDAYS.items())
        if last_date < d <= last_date + timedelta(days=30)
    ]

    # Sinyal penyesuaian makro untuk Agent 2 (halus, terkalibrasi secara metodologis)
    # Pertumbuhan ekonomi 5.47% + IKK 125.7 memberi dorongan positif moderat; volatile food memberi tekanan margin
    macro_demand_multiplier = round(
        1.0 + 0.004 * (pertumbuhan_ekonomi - 5.0) + 0.001 * (ikk - 120.0) - 0.003 * max(0.0, inflasi_regional - 3.0),
        4,
    )

    return {
        "macro_indicators": {
            "periode_data": "November 2026 (Tinjauan Kebijakan Moneter BI & BPS)",
            "granularity_note": "Indikator makro (BI-Rate, Inflasi, PDB) berskala bulanan/triwulanan; harga komoditas & kalender berskala harian/mingguan.",
            "bi_rate_pct": bi_rate,
            "inflasi_nasional_yoy_pct": inflasi_nasional,
            "inflasi_volatile_food_yoy_pct": inflasi_volatile_food,
            "inflasi_regional_yoy_pct": inflasi_regional,
            "pertumbuhan_ekonomi_yoy_pct": pertumbuhan_ekonomi,
            "indeks_keyakinan_konsumen": ikk,
        },
        "relevant_commodities": relevant_commodities,
        "upcoming_30d_holidays": upcoming_30d_holidays,
        "purchasing_power_score": purchasing_power_score,
        "cost_pressure_score": cost_pressure_score,
        "empirical_cost_revenue_corr": empirical_corr,
        "macro_demand_multiplier": macro_demand_multiplier,
        "category_focus_note": focus_note,
    }
