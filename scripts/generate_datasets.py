"""
Generator dataset sintetis realistis untuk UMKM FORECAST AI.
Menghasilkan:
1. data/indikator_ekonomi_indonesia.csv  (indikator makro bulanan BI/BPS & harga komoditas harian/mingguan)
2. data/profil_umkm.csv                  (profil 5 UMKM lintas kategori & kota)
3. data/umkm_transaksi_harian.csv        (365 hari transaksi harian per UMKM, 2025-12-01 s.d. 2026-11-30)
4. data/umkm_transaksi_raw_kotor.csv     (contoh data mentah tidak rapi untuk demonstrasi Agent 1 Data Analyst)
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu",
}

# Kalender hari besar & musim penting Indonesia 2025-2026 (representatif)
HARI_LIBUR = {
    date(2025, 12, 25): "Hari Raya Natal",
    date(2025, 12, 26): "Cuti Bersama Natal",
    date(2026, 1, 1): "Tahun Baru 2026",
    date(2026, 1, 16): "Isra Mikraj",
    date(2026, 2, 17): "Tahun Baru Imlek",
    date(2026, 3, 19): "Hari Raya Nyepi",
    date(2026, 3, 20): "Hari Raya Idulfitri (Perkiraan)",
    date(2026, 3, 21): "Idulfitri Hari Kedua",
    date(2026, 4, 3): "Wafat Yesus Kristus",
    date(2026, 5, 1): "Hari Buruh Internasional",
    date(2026, 5, 14): "Kenaikan Yesus Kristus",
    date(2026, 5, 27): "Hari Raya Iduladha",
    date(2026, 5, 31): "Hari Raya Waisak",
    date(2026, 6, 1): "Hari Lahir Pancasila",
    date(2026, 6, 16): "Tahun Baru Islam",
    date(2026, 8, 17): "Hari Kemerdekaan RI",
    date(2026, 8, 25): "Maulid Nabi Muhammad SAW",
}

# Data makro bulanan mengacu pada tren 2026 dan Tinjauan Kebijakan Moneter BI Nov 2026
MAKRO_BULANAN = {
    (2025, 12): {"bi_rate": 6.25, "inflasi_nasional": 2.98, "inflasi_volatile_food": 5.10, "inflasi_jatim": 2.89, "pertumbuhan_ekonomi": 5.21, "ikk": 124.2},
    (2026, 1):  {"bi_rate": 6.25, "inflasi_nasional": 3.02, "inflasi_volatile_food": 5.25, "inflasi_jatim": 2.94, "pertumbuhan_ekonomi": 5.28, "ikk": 123.5},
    (2026, 2):  {"bi_rate": 6.25, "inflasi_nasional": 3.11, "inflasi_volatile_food": 5.65, "inflasi_jatim": 3.01, "pertumbuhan_ekonomi": 5.28, "ikk": 123.8},
    (2026, 3):  {"bi_rate": 6.25, "inflasi_nasional": 3.38, "inflasi_volatile_food": 6.30, "inflasi_jatim": 3.24, "pertumbuhan_ekonomi": 5.34, "ikk": 126.4},
    (2026, 4):  {"bi_rate": 6.00, "inflasi_nasional": 3.19, "inflasi_volatile_food": 5.55, "inflasi_jatim": 3.05, "pertumbuhan_ekonomi": 5.34, "ikk": 124.9},
    (2026, 5):  {"bi_rate": 6.00, "inflasi_nasional": 3.14, "inflasi_volatile_food": 5.42, "inflasi_jatim": 3.02, "pertumbuhan_ekonomi": 5.39, "ikk": 124.5},
    (2026, 6):  {"bi_rate": 6.00, "inflasi_nasional": 3.08, "inflasi_volatile_food": 5.20, "inflasi_jatim": 2.97, "pertumbuhan_ekonomi": 5.39, "ikk": 124.1},
    (2026, 7):  {"bi_rate": 6.00, "inflasi_nasional": 3.12, "inflasi_volatile_food": 5.38, "inflasi_jatim": 3.01, "pertumbuhan_ekonomi": 5.47, "ikk": 124.6},
    (2026, 8):  {"bi_rate": 6.00, "inflasi_nasional": 3.16, "inflasi_volatile_food": 5.49, "inflasi_jatim": 3.04, "pertumbuhan_ekonomi": 5.47, "ikk": 125.0},
    (2026, 9):  {"bi_rate": 6.00, "inflasi_nasional": 3.20, "inflasi_volatile_food": 5.64, "inflasi_jatim": 3.06, "pertumbuhan_ekonomi": 5.47, "ikk": 125.2},
    (2026, 10): {"bi_rate": 6.00, "inflasi_nasional": 3.23, "inflasi_volatile_food": 5.81, "inflasi_jatim": 3.09, "pertumbuhan_ekonomi": 5.47, "ikk": 125.5},
    (2026, 11): {"bi_rate": 6.00, "inflasi_nasional": 3.23, "inflasi_volatile_food": 5.81, "inflasi_jatim": 3.09, "pertumbuhan_ekonomi": 5.47, "ikk": 125.7},
}

REGIONAL_INFLATION_OFFSET = {
    "Surabaya": 0.00,  # Acuan inflasi Jawa Timur / Surabaya (3,09% Okt 2026)
}

UMKM_PROFILES = [
    {
        "nama_umkm": "Warung Makan Berkah",
        "kategori": "Kuliner",
        "lokasi": "Surabaya",
        "omzet_harian_dasar": 100000,
        "hari_operasional": 7,
        "hari_tutup": "",
        "rata_rata_nilai_transaksi": 5000,
        "bahan_baku_dasar": 35000,
        "sensitivitas_akhir_pekan": 0.14,
        "sensitivitas_gajian": 0.09,
        "sensitivitas_bahan_baku": -0.18,
        "tren_bulanan": 0.0045,
        "komoditas_utama": "cabai,minyak_goreng,beras",
        "deskripsi": "Warung makan harian di kawasan Wonokromo, Surabaya dengan rata-rata omzet awal Rp100.000/hari.",
    },
    {
        "nama_umkm": "Toko Kelontong Maju Jaya",
        "kategori": "Toko Kelontong",
        "lokasi": "Surabaya",
        "omzet_harian_dasar": 420000,
        "hari_operasional": 7,
        "hari_tutup": "",
        "rata_rata_nilai_transaksi": 28000,
        "bahan_baku_dasar": 310000,
        "sensitivitas_akhir_pekan": 0.10,
        "sensitivitas_gajian": 0.15,
        "sensitivitas_bahan_baku": -0.10,
        "tren_bulanan": 0.0030,
        "komoditas_utama": "beras,minyak_goreng,gula",
        "deskripsi": "Toko kelontong kebutuhan pokok harian warga perumahan Rungkut, Surabaya.",
    },
    {
        "nama_umkm": "Kedai Kopi Tunjungan",
        "kategori": "Kuliner",
        "lokasi": "Surabaya",
        "omzet_harian_dasar": 650000,
        "hari_operasional": 7,
        "hari_tutup": "",
        "rata_rata_nilai_transaksi": 25000,
        "bahan_baku_dasar": 215000,
        "sensitivitas_akhir_pekan": 0.34,
        "sensitivitas_gajian": 0.14,
        "sensitivitas_bahan_baku": -0.12,
        "tren_bulanan": 0.0065,
        "komoditas_utama": "gula,kopi,susu",
        "deskripsi": "Kedai kopi & minuman kekinian di kawasan Genteng / Tunjungan, Surabaya.",
    },
    {
        "nama_umkm": "Batik Semanggi Surabaya",
        "kategori": "Fashion",
        "lokasi": "Surabaya",
        "omzet_harian_dasar": 850000,
        "hari_operasional": 6,
        "hari_tutup": "Senin",
        "rata_rata_nilai_transaksi": 170000,
        "bahan_baku_dasar": 430000,
        "sensitivitas_akhir_pekan": 0.42,
        "sensitivitas_gajian": 0.18,
        "sensitivitas_bahan_baku": -0.08,
        "tren_bulanan": 0.0040,
        "komoditas_utama": "kain_tekstil,pewarna",
        "deskripsi": "Butik UMKM busana batik khas Surabaya di kawasan Sukolilo (tutup setiap hari Senin).",
    },
    {
        "nama_umkm": "Minimarket Sinar Harapan",
        "kategori": "Retail",
        "lokasi": "Surabaya",
        "omzet_harian_dasar": 1350000,
        "hari_operasional": 7,
        "hari_tutup": "",
        "rata_rata_nilai_transaksi": 45000,
        "bahan_baku_dasar": 980000,
        "sensitivitas_akhir_pekan": 0.18,
        "sensitivitas_gajian": 0.16,
        "sensitivitas_bahan_baku": -0.09,
        "tren_bulanan": 0.0050,
        "komoditas_utama": "beras,minyak_goreng,gula",
        "deskripsi": "Retail sembako & kebutuhan rumah tangga skala UMKM di kawasan Tambaksari, Surabaya.",
    },
]


def build_economic_table(start_date: date, end_date: date, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    cur = start_date
    idx = 0
    while cur <= end_date:
        makro = MAKRO_BULANAN[(cur.year, cur.month)]
        # Harga komoditas bergerak harian/mingguan dengan faktor musiman
        season_wave = math.sin(2 * math.pi * idx / 90.0)
        ramadan_boost = 0.08 if date(2026, 2, 18) <= cur <= date(2026, 3, 25) else 0.0
        cabai = round(42000 * (1 + 0.16 * season_wave + ramadan_boost + rng.normal(0, 0.03)), -2)
        minyak = round(17800 * (1 + 0.03 * (idx / 365.0) + 0.04 * ramadan_boost + rng.normal(0, 0.01)), -2)
        beras = round(14900 * (1 + 0.04 * (idx / 365.0) + 0.03 * ramadan_boost + rng.normal(0, 0.008)), -2)
        gula = round(18000 * (1 + 0.025 * (idx / 365.0) + 0.05 * ramadan_boost + rng.normal(0, 0.008)), -2)
        indeks_kain = round(100.0 + 3.2 * (idx / 365.0) + rng.normal(0, 0.35), 2)

        is_weekend = 1 if cur.weekday() >= 5 else 0
        holiday_name = HARI_LIBUR.get(cur, "")
        is_holiday = 1 if holiday_name else 0

        rows.append({
            "tanggal": cur.isoformat(),
            "periode_makro": f"{cur.year:04d}-{cur.month:02d}",
            "hari": HARI_ID[cur.weekday()],
            "akhir_pekan": is_weekend,
            "hari_libur": is_holiday,
            "nama_hari_libur": holiday_name,
            "bi_rate": makro["bi_rate"],
            "inflasi_nasional_yoy": makro["inflasi_nasional"],
            "inflasi_volatile_food_yoy": makro["inflasi_volatile_food"],
            "inflasi_jawa_timur_yoy": makro["inflasi_jatim"],
            "pertumbuhan_ekonomi_yoy": makro["pertumbuhan_ekonomi"],
            "indeks_keyakinan_konsumen": makro["ikk"],
            "harga_beras_kg": int(beras),
            "harga_cabai_kg": int(cabai),
            "harga_minyak_goreng_liter": int(minyak),
            "harga_gula_kg": int(gula),
            "indeks_harga_kain": indeks_kain,
        })
        cur += timedelta(days=1)
        idx += 1
    return pd.DataFrame(rows)


def generate_transactions(econ_df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    records = []
    n_days = len(econ_df)

    for profile in UMKM_PROFILES:
        base_rev = profile["omzet_harian_dasar"]
        base_cost = profile["bahan_baku_dasar"]
        avg_ticket = profile["rata_rata_nilai_transaksi"]
        closed_day = profile["hari_tutup"]
        loc = profile["lokasi"]
        reg_offset = REGIONAL_INFLATION_OFFSET.get(loc, 0.0)

        for idx, row in econ_df.iterrows():
            cur_date = date.fromisoformat(row["tanggal"])
            hari = row["hari"]

            # Tanggal tutup operasional rutin (contoh Batik Pesona tutup Senin)
            if closed_day and hari == closed_day:
                records.append({
                    "tanggal": row["tanggal"],
                    "nama_umkm": profile["nama_umkm"],
                    "kategori": profile["kategori"],
                    "omzet": 0,
                    "jumlah_transaksi": 0,
                    "harga_bahan_baku": 0,
                    "lokasi": loc,
                    "hari": hari,
                    "inflasi": round(row["inflasi_jawa_timur_yoy"] + reg_offset, 2),
                    "bi_rate": row["bi_rate"],
                    "akhir_pekan": row["akhir_pekan"],
                    "hari_libur": row["hari_libur"],
                    "catatan": "Hari libur operasional rutin",
                })
                continue

            months_elapsed = idx / 30.4
            trend_factor = 1.0 + profile["tren_bulanan"] * months_elapsed

            # Pola hari dalam minggu
            dow_mult = 1.0
            if hari == "Jumat":
                dow_mult += profile["sensitivitas_akhir_pekan"] * 0.45
            elif hari == "Sabtu":
                dow_mult += profile["sensitivitas_akhir_pekan"] * 0.90
            elif hari == "Minggu":
                dow_mult += profile["sensitivitas_akhir_pekan"] * 1.05
            elif hari in ("Senin", "Selasa"):
                dow_mult -= 0.05

            # Efek gajian (tgl 25 - 3)
            payday_mult = 1.0 + (profile["sensitivitas_gajian"] if (cur_date.day >= 25 or cur_date.day <= 3) else 0.0)

            # Efek Ramadan / Idulfitri & Libur Nasional
            seasonal_mult = 1.0
            if date(2026, 2, 19) <= cur_date <= date(2026, 3, 19):
                if profile["kategori"] == "Fashion":
                    seasonal_mult += 0.35
                elif profile["kategori"] in ("Kuliner", "Toko Kelontong", "Retail"):
                    seasonal_mult += 0.14
            if row["hari_libur"] == 1:
                if profile["kategori"] in ("Fashion", "Kuliner"):
                    seasonal_mult += 0.18
                else:
                    seasonal_mult += 0.07

            # Biaya bahan baku terhubung ke harga komoditas
            if profile["kategori"] == "Kuliner":
                cost_ratio = (
                    0.45 * (row["harga_cabai_kg"] / 42000.0)
                    + 0.30 * (row["harga_minyak_goreng_liter"] / 17800.0)
                    + 0.25 * (row["harga_beras_kg"] / 14900.0)
                )
            elif profile["kategori"] == "Fashion":
                cost_ratio = row["indeks_harga_kain"] / 100.0
            else:
                cost_ratio = (
                    0.40 * (row["harga_beras_kg"] / 14900.0)
                    + 0.35 * (row["harga_minyak_goreng_liter"] / 17800.0)
                    + 0.25 * (row["harga_gula_kg"] / 18000.0)
                )

            # Dampak makro halus (daya beli vs inflasi)
            macro_mult = 1.0 + 0.008 * (row["pertumbuhan_ekonomi_yoy"] - 5.2) - 0.005 * max(0.0, row["inflasi_nasional_yoy"] - 3.0)
            cost_impact = 1.0 + profile["sensitivitas_bahan_baku"] * (cost_ratio - 1.0)

            noise = rng.normal(1.0, 0.065)
            omzet_raw = base_rev * trend_factor * dow_mult * payday_mult * seasonal_mult * macro_mult * cost_impact * noise
            catatan = ""

            # Sisipkan beberapa anomali realistis pada Warung Makan Berkah untuk menguji Agent 1 & Revenue Alert
            if profile["nama_umkm"] == "Warung Makan Berkah":
                if cur_date == date(2026, 6, 12):
                    # Lonjakan pesanan katering hajatan
                    omzet_raw *= 2.45
                    catatan = "Lonjakan pesanan katering acara warga"
                elif cur_date == date(2026, 11, 24):
                    # Penurunan signifikan dekat akhir periode untuk memicu Revenue Alert
                    omzet_raw *= 0.54
                    catatan = "Hujan deras seharian & gangguan pasokan"
                elif cur_date == date(2026, 11, 28):
                    omzet_raw *= 0.62
                    catatan = "Penurunan kunjungan pelanggan"

            omzet = max(15000, int(round(omzet_raw / 1000.0) * 1000))
            jml_trx = max(3, int(round(omzet / (avg_ticket * rng.uniform(0.92, 1.08)))))
            bahan_baku = int(round((base_cost * cost_ratio * (omzet / base_rev) ** 0.55) / 500.0) * 500)

            records.append({
                "tanggal": row["tanggal"],
                "nama_umkm": profile["nama_umkm"],
                "kategori": profile["kategori"],
                "omzet": omzet,
                "jumlah_transaksi": jml_trx,
                "harga_bahan_baku": bahan_baku,
                "lokasi": loc,
                "hari": hari,
                "inflasi": round(row["inflasi_jawa_timur_yoy"] + reg_offset, 2),
                "bi_rate": row["bi_rate"],
                "akhir_pekan": row["akhir_pekan"],
                "hari_libur": row["hari_libur"],
                "catatan": catatan,
            })

    df = pd.DataFrame(records)
    # Hilangkan 1 tanggal pada Warung Makan Berkah (2026-09-15) agar Agent 1 bisa mendeteksi missing date
    mask_missing = (df["nama_umkm"] == "Warung Makan Berkah") & (df["tanggal"] == "2026-09-15")
    df = df.loc[~mask_missing].reset_index(drop=True)
    return df


def generate_dirty_sample(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Membuat sampel 45 hari terakhir Warung Makan Berkah dengan kotoran realistis untuk uji Data Analyst."""
    sub = clean_df[clean_df["nama_umkm"] == "Warung Makan Berkah"].tail(45).copy()
    sub = sub.reset_index(drop=True)
    # Kotoran 1: spasi berlebih & huruf tidak konsisten
    sub.loc[2, "nama_umkm"] = "  warung   makan berkah "
    sub.loc[2, "kategori"] = " kuliner "
    sub.loc[4, "lokasi"] = "SURABAYA"
    # Kotoran 2: omzet kosong & nilai negatif/salah ketik
    sub.loc[10, "omzet"] = None
    sub.loc[18, "omzet"] = -50000
    # Kotoran 3: baris duplikat tanggal
    dup = sub.iloc[[25]].copy()
    sub = pd.concat([sub, dup], ignore_index=True)
    return sub


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    start_date = date(2025, 12, 1)
    end_date = date(2026, 11, 30)

    econ_df = build_economic_table(start_date, end_date, rng)
    econ_path = DATA_DIR / "indikator_ekonomi_indonesia.csv"
    econ_df.to_csv(econ_path, index=False)

    profil_df = pd.DataFrame(UMKM_PROFILES)
    profil_path = DATA_DIR / "profil_umkm.csv"
    profil_df.to_csv(profil_path, index=False)

    trx_df = generate_transactions(econ_df, rng)
    trx_path = DATA_DIR / "umkm_transaksi_harian.csv"
    trx_df.to_csv(trx_path, index=False)

    dirty_df = generate_dirty_sample(trx_df)
    dirty_path = DATA_DIR / "umkm_transaksi_raw_kotor.csv"
    dirty_df.to_csv(dirty_path, index=False)

    print(f"Generated {econ_path} ({len(econ_df)} rows)")
    print(f"Generated {profil_path} ({len(profil_df)} rows)")
    print(f"Generated {trx_path} ({len(trx_df)} rows)")
    print(f"Generated {dirty_path} ({len(dirty_df)} rows)")


if __name__ == "__main__":
    main()
