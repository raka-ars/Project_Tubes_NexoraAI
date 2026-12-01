"""
Utilitas pembacaan dataset UMKM, indikator ekonomi, dan generator riwayat awal untuk profil kustom.
"""

from __future__ import annotations

import io
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

HARI_LIST = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def load_profiles() -> list[dict[str, Any]]:
    path = DATA_DIR / "profil_umkm.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path).fillna("")
    return df.to_dict(orient="records")


def load_economic_indicators() -> pd.DataFrame:
    path = DATA_DIR / "indikator_ekonomi_indonesia.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def load_transactions_for_umkm(nama_umkm: str) -> list[dict[str, Any]]:
    path = DATA_DIR / "umkm_transaksi_harian.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path).fillna("")
    sub = df[df["nama_umkm"].str.strip().str.lower() == nama_umkm.strip().lower()]
    return sub.to_dict(orient="records")


def parse_uploaded_csv(content: bytes) -> list[dict[str, Any]]:
    text = content.decode("utf-8-sig", errors="replace")
    df = pd.read_csv(io.StringIO(text)).astype(object).fillna("")
    return df.to_dict(orient="records")


def synthesize_history_from_profile(
    nama_umkm: str,
    kategori: str,
    lokasi: str,
    omzet_harian_dasar: float,
    hari_operasional: int = 7,
    hari_tutup: str = "",
    days: int = 120,
) -> list[dict[str, Any]]:
    """
    Membuat riwayat transaksi sintetis realistis berbasis parameter UMKM yang diinput pedagang,
    diselaraskan dengan indikator ekonomi aktual agar model ML tetap memiliki fitur historis yang valid.
    """
    econ_df = load_economic_indicators()
    if not econ_df.empty:
        econ_tail = econ_df.tail(days).reset_index(drop=True)
    else:
        end_d = date(2026, 11, 30)
        dates = [(end_d - timedelta(days=days - 1 - i)) for i in range(days)]
        econ_tail = pd.DataFrame({
            "tanggal": [d.isoformat() for d in dates],
            "hari": [HARI_LIST[d.weekday()] for d in dates],
            "akhir_pekan": [1 if d.weekday() >= 5 else 0 for d in dates],
            "hari_libur": [0 for _ in dates],
            "inflasi_jawa_timur_yoy": [3.09 for _ in dates],
            "bi_rate": [6.00 for _ in dates],
        })

    # Tentukan hari tutup bila hari operasional < 7
    closed_days: set[str] = set()
    if hari_tutup:
        closed_days.add(hari_tutup.strip().title())
    if hari_operasional < 7 and len(closed_days) < (7 - hari_operasional):
        for candidate in ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]:
            if candidate not in closed_days and len(closed_days) < (7 - hari_operasional):
                closed_days.add(candidate)

    seed = abs(hash((nama_umkm, kategori, lokasi, int(omzet_harian_dasar)))) % (2**31)
    rng = np.random.default_rng(seed)

    # Sensitivitas per kategori
    cat_lower = kategori.lower()
    weekend_boost = 0.22 if "fashion" in cat_lower else (0.15 if "kuliner" in cat_lower else 0.12)
    base_cost_ratio = 0.35 if "kuliner" in cat_lower else (0.50 if "fashion" in cat_lower else 0.72)
    avg_ticket = max(5000.0, omzet_harian_dasar / 20.0)

    records: list[dict[str, Any]] = []
    n = len(econ_tail)
    for idx, row in econ_tail.iterrows():
        hari = str(row["hari"])
        if hari in closed_days:
            records.append({
                "tanggal": row["tanggal"],
                "nama_umkm": nama_umkm,
                "kategori": kategori,
                "omzet": 0,
                "jumlah_transaksi": 0,
                "harga_bahan_baku": 0,
                "lokasi": lokasi,
                "hari": hari,
                "inflasi": float(row.get("inflasi_jawa_timur_yoy", 3.09)),
                "bi_rate": float(row.get("bi_rate", 6.00)),
                "akhir_pekan": int(row.get("akhir_pekan", 0)),
                "hari_libur": int(row.get("hari_libur", 0)),
                "catatan": "Hari tutup operasional",
            })
            continue

        cur_d = date.fromisoformat(str(row["tanggal"]))
        trend = 1.0 + 0.004 * (idx / 30.0)
        dow_mult = 1.0 + (weekend_boost if row.get("akhir_pekan", 0) == 1 else (-0.04 if hari in ("Senin", "Selasa") else 0.0))
        payday_mult = 1.08 if (cur_d.day >= 25 or cur_d.day <= 3) else 1.0
        holiday_mult = 1.12 if row.get("hari_libur", 0) == 1 else 1.0
        noise = rng.normal(1.0, 0.06)

        omzet = max(10000, int(round((omzet_harian_dasar * trend * dow_mult * payday_mult * holiday_mult * noise) / 1000.0) * 1000))
        trx = max(2, int(round(omzet / (avg_ticket * rng.uniform(0.92, 1.08)))))
        cost = int(round((omzet * base_cost_ratio) / 500.0) * 500)

        records.append({
            "tanggal": row["tanggal"],
            "nama_umkm": nama_umkm,
            "kategori": kategori,
            "omzet": omzet,
            "jumlah_transaksi": trx,
            "harga_bahan_baku": cost,
            "lokasi": lokasi,
            "hari": hari,
            "inflasi": float(row.get("inflasi_jawa_timur_yoy", 3.09)),
            "bi_rate": float(row.get("bi_rate", 6.00)),
            "akhir_pekan": int(row.get("akhir_pekan", 0)),
            "hari_libur": int(row.get("hari_libur", 0)),
            "catatan": "Riwayat sintetis dari profil UMKM",
        })
    return records
