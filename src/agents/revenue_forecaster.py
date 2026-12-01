"""
Agent 2: Revenue Forecaster
Melatih dan mengevaluasi model ML (Linear Regression, Random Forest, XGBoost),
memilih model terbaik berdasarkan MAE/RMSE/MAPE, menghasilkan prediksi harian untuk
7 hari, 30 hari, dan 12 bulan beserta rentang ketidakpastian, simulasi skenario ekonomi,
simulasi What-If, dan deteksi Revenue Alert.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from xgboost import XGBRegressor

from src.agents.economic_analyst import UPCOMING_HOLIDAYS

HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Minggu",
}
BULAN_ID = [
    "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
]

FEATURE_COLS = [
    "dow",
    "sin_dow",
    "cos_dow",
    "akhir_pekan",
    "is_payday",
    "hari_libur",
    "trend_idx",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "inflasi",
    "cost_ratio",
]


def _build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["date_obj"] = pd.to_datetime(work["tanggal"]).dt.date
    work["dow"] = work["date_obj"].apply(lambda d: d.weekday())
    work["sin_dow"] = np.sin(2 * np.pi * work["dow"] / 7.0)
    work["cos_dow"] = np.cos(2 * np.pi * work["dow"] / 7.0)
    work["is_payday"] = work["date_obj"].apply(lambda d: 1 if (d.day >= 25 or d.day <= 3) else 0)
    work["trend_idx"] = np.arange(len(work), dtype=float)

    open_mean_cost = float(work.loc[work["omzet"] > 0, "harga_bahan_baku"].mean() or 1.0)
    work["cost_ratio"] = work["harga_bahan_baku"].apply(lambda x: float(x) / max(1.0, open_mean_cost))

    work["lag_1"] = work["omzet"].shift(1).bfill()
    work["lag_7"] = work["omzet"].shift(7).bfill()
    work["lag_14"] = work["omzet"].shift(14).bfill()
    work["rolling_mean_7"] = work["omzet"].rolling(7, min_periods=1).mean().shift(1).bfill()
    work["rolling_mean_14"] = work["omzet"].rolling(14, min_periods=1).mean().shift(1).bfill()
    return work


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true > 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def _seasonal_holiday_multiplier(cur_d: date, kategori: str) -> tuple[float, int]:
    is_holiday = 1 if cur_d in UPCOMING_HOLIDAYS else 0
    cat_lower = kategori.lower()
    mult = 1.0
    if is_holiday:
        mult += 0.14 if ("fashion" in cat_lower or "kuliner" in cat_lower) else 0.07
    # Ramadan / Idulfitri 2027 window (Feb 9 - Mar 12, 2027)
    if date(2027, 2, 9) <= cur_d <= date(2027, 3, 12):
        mult += 0.25 if "fashion" in cat_lower else 0.12
    # Akhir tahun Des 2026
    if date(2026, 12, 20) <= cur_d <= date(2026, 12, 31):
        mult += 0.10 if "kuliner" in cat_lower or "fashion" in cat_lower else 0.06
    return mult, is_holiday


def _detect_closed_weekdays(df: pd.DataFrame, hari_tutup: str, hari_operasional: int) -> set[int]:
    closed: set[int] = set()
    if hari_tutup:
        for idx, name in HARI_ID.items():
            if name.lower() == hari_tutup.strip().lower():
                closed.add(idx)
    # Deteksi otomatis dari data historis jika ada hari yang selalu omzet 0
    df_d = df.copy()
    df_d["dow"] = pd.to_datetime(df_d["tanggal"]).dt.day_of_week
    for dow, grp in df_d.groupby("dow"):
        if len(grp) >= 2 and float(grp["omzet"].sum()) == 0:
            closed.add(int(dow))
    if hari_operasional < 7 and len(closed) < (7 - hari_operasional):
        for candidate in range(7):
            if candidate not in closed and len(closed) < (7 - hari_operasional):
                closed.add(candidate)
    return closed


def run_revenue_forecaster(
    cleaned_transactions: list[dict[str, Any]],
    kategori: str,
    hari_operasional: int,
    hari_tutup: str,
    economic_analysis: dict[str, Any],
    what_if_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    df = pd.DataFrame(cleaned_transactions)
    df = df.sort_values("tanggal").reset_index(drop=True)
    feat_df = _build_feature_frame(df)

    # Split temporal holdout untuk evaluasi jujur
    n = len(feat_df)
    test_size = min(21, max(5, int(round(n * 0.2))))
    train_df = feat_df.iloc[:-test_size].copy()
    test_df = feat_df.iloc[-test_size:].copy()

    # Hanya latih di hari operasional aktif jika ada hari tutup agar model tidak bingung oleh 0 rutin
    closed_dows = _detect_closed_weekdays(df, hari_tutup, hari_operasional)
    train_active = train_df[~train_df["dow"].isin(closed_dows)] if closed_dows else train_df
    if len(train_active) < 7:
        train_active = train_df

    X_train = train_active[FEATURE_COLS].to_numpy(dtype=float)
    y_train = train_active["omzet"].to_numpy(dtype=float)
    X_test = test_df[FEATURE_COLS].to_numpy(dtype=float)
    y_test = test_df["omzet"].to_numpy(dtype=float)

    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=8, n_jobs=1, random_state=42),
        "XGBoost": XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            n_jobs=1,
            random_state=42,
            verbosity=0,
        ),
    }

    model_comparison: list[dict[str, Any]] = []
    fitted_models: dict[str, Any] = {}
    residuals_map: dict[str, float] = {}

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = np.maximum(0.0, model.predict(X_test))
        # Hari tutup diset 0 sebelum evaluasi
        for i, dow_val in enumerate(test_df["dow"].values):
            if int(dow_val) in closed_dows:
                preds[i] = 0.0

        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(root_mean_squared_error(y_test, preds))
        mape = _safe_mape(y_test, preds)
        model_comparison.append({
            "model": name,
            "mae": round(mae, 0),
            "rmse": round(rmse, 0),
            "mape_pct": round(mape, 2),
        })
        fitted_models[name] = model
        residuals_map[name] = float(np.std(y_test - preds)) if len(y_test) > 1 else mae

    model_comparison.sort(key=lambda m: (m["rmse"], m["mae"]))
    best_model_name = model_comparison[0]["model"]
    best_rmse = model_comparison[0]["rmse"]

    # Latih ulang model terbaik pada seluruh data aktif agar prediksi ke depan menggunakan informasi terbaru
    full_active = feat_df[~feat_df["dow"].isin(closed_dows)] if closed_dows else feat_df
    if len(full_active) < 7:
        full_active = feat_df

    if best_model_name == "Linear Regression":
        final_model = LinearRegression()
    elif best_model_name == "Random Forest":
        final_model = RandomForestRegressor(n_estimators=140, max_depth=8, n_jobs=1, random_state=42)
    else:
        final_model = XGBRegressor(
            n_estimators=140,
            max_depth=4,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            n_jobs=1,
            random_state=42,
            verbosity=0,
        )
    final_model.fit(full_active[FEATURE_COLS].to_numpy(dtype=float), full_active["omzet"].to_numpy(dtype=float))

    # Siapkan prediksi rekursif 365 hari ke depan
    last_date = date.fromisoformat(str(feat_df["tanggal"].iloc[-1]))
    history_omzet = list(feat_df["omzet"].astype(float).values)
    last_inflasi = float(feat_df["inflasi"].iloc[-1])
    macro_mult = float(economic_analysis.get("macro_demand_multiplier", 1.0))
    residual_std = max(residuals_map.get(best_model_name, 5000.0), float(full_active["omzet"].mean()) * 0.05)

    # Hitung baseline historis aktual
    open_hist = feat_df[feat_df["omzet"] > 0]
    hist_daily_avg = float(open_hist["omzet"].mean())
    hist_7d_sum = float(feat_df["omzet"].tail(7).sum())
    hist_30d_sum = float(feat_df["omzet"].tail(30).sum())
    hist_annual_est = float(feat_df["omzet"].mean() * 365.0)

    # Pola DOW historis untuk menjaga stabilitas horizon panjang
    dow_means = feat_df.groupby("dow")["omzet"].mean().to_dict()
    base_trend_slope = 0.0028  # ~3.4% pertumbuhan tahunan moderat bila kondisi stabil

    daily_predictions: list[dict[str, Any]] = []
    sim_history = list(history_omzet)
    base_trend_idx = float(feat_df["trend_idx"].iloc[-1])

    for step in range(1, 366):
        cur_d = last_date + timedelta(days=step)
        dow = cur_d.weekday()
        hari_nama = HARI_ID[dow]

        if dow in closed_dows:
            daily_predictions.append({
                "tanggal": cur_d.isoformat(),
                "hari": hari_nama,
                "prediksi_omzet": 0,
                "batas_bawah": 0,
                "batas_atas": 0,
                "hari_libur": 0,
            })
            sim_history.append(0.0)
            continue

        seasonal_mult, is_hol = _seasonal_holiday_multiplier(cur_d, kategori)
        row_arr = np.array([[
            float(dow),
            math.sin(2 * math.pi * dow / 7.0),
            math.cos(2 * math.pi * dow / 7.0),
            1.0 if dow >= 5 else 0.0,
            1.0 if (cur_d.day >= 25 or cur_d.day <= 3) else 0.0,
            float(is_hol),
            min(base_trend_idx + step, base_trend_idx + 45),
            sim_history[-1],
            sim_history[-7] if len(sim_history) >= 7 else hist_daily_avg,
            sim_history[-14] if len(sim_history) >= 14 else hist_daily_avg,
            float(np.mean(sim_history[-7:])),
            float(np.mean(sim_history[-14:])),
            last_inflasi,
            1.0,
        ]], dtype=float)

        ml_pred = float(max(0.0, final_model.predict(row_arr)[0]))
        # Untuk horizon > 30 hari, padukan prediksi rekursif dengan anchor musiman DOW + pertumbuhan moderat
        dow_anchor = float(dow_means.get(dow, hist_daily_avg)) * (1.0 + base_trend_slope * (step / 30.0))
        blend_w = max(0.35, 1.0 - (step / 120.0) * 0.65)
        raw_pred = (blend_w * ml_pred + (1.0 - blend_w) * dow_anchor) * macro_mult * seasonal_mult

        pred_rounded = int(round(raw_pred / 500.0) * 500)
        horizon_scale = 1.0 + 0.35 * math.sqrt(step / 30.0)
        margin = int(round((1.28 * residual_std * horizon_scale) / 500.0) * 500)
        lower = max(0, pred_rounded - margin)
        upper = pred_rounded + margin

        daily_predictions.append({
            "tanggal": cur_d.isoformat(),
            "hari": hari_nama,
            "prediksi_omzet": pred_rounded,
            "batas_bawah": lower,
            "batas_atas": upper,
            "hari_libur": is_hol,
        })
        sim_history.append(float(pred_rounded))

    # Agregasi 7 hari, 30 hari, dan 12 bulan (per bulan)
    pred_7d = daily_predictions[:7]
    pred_30d = daily_predictions[:30]

    sum_7d = sum(d["prediksi_omzet"] for d in pred_7d)
    sum_30d = sum(d["prediksi_omzet"] for d in pred_30d)
    sum_12m = sum(d["prediksi_omzet"] for d in daily_predictions)

    low_7d = sum(d["batas_bawah"] for d in pred_7d)
    high_7d = sum(d["batas_atas"] for d in pred_7d)
    low_30d = sum(d["batas_bawah"] for d in pred_30d)
    high_30d = sum(d["batas_atas"] for d in pred_30d)
    low_12m = sum(d["batas_bawah"] for d in daily_predictions)
    high_12m = sum(d["batas_atas"] for d in daily_predictions)

    # Agregasi bulanan 12 bulan
    monthly_buckets: dict[str, dict[str, Any]] = {}
    for item in daily_predictions:
        ym = item["tanggal"][:7]
        y_num, m_num = int(ym[:4]), int(ym[5:7])
        label = f"{BULAN_ID[m_num]} {y_num}"
        if ym not in monthly_buckets:
            monthly_buckets[ym] = {"periode": ym, "label": label, "prediksi_omzet": 0, "batas_bawah": 0, "batas_atas": 0}
        monthly_buckets[ym]["prediksi_omzet"] += item["prediksi_omzet"]
        monthly_buckets[ym]["batas_bawah"] += item["batas_bawah"]
        monthly_buckets[ym]["batas_atas"] += item["batas_atas"]
    monthly_forecast = list(monthly_buckets.values())[:12]

    pct_7d = round(((sum_7d - hist_7d_sum) / max(1.0, hist_7d_sum)) * 100.0, 1)
    pct_30d = round(((sum_30d - hist_30d_sum) / max(1.0, hist_30d_sum)) * 100.0, 1)
    pct_12m = round(((sum_12m - hist_annual_est) / max(1.0, hist_annual_est)) * 100.0, 1)

    trend_label = "Meningkat" if pct_30d >= 1.0 else ("Menurun" if pct_30d <= -1.0 else "Stabil")

    # Economic Impact Simulation: Optimistis, Normal, Pesimistis
    scenario_simulation = [
        {
            "skenario": "Optimistis",
            "kondisi": "Daya beli naik, bahan baku stabil, & promosi berjalan efektif",
            "faktor_pengali": 1.12,
            "omzet_7_hari": int(round(sum_7d * 1.12 / 1000.0) * 1000),
            "omzet_30_hari": int(round(sum_30d * 1.12 / 1000.0) * 1000),
            "omzet_12_bulan": int(round(sum_12m * 1.12 / 1000.0) * 1000),
        },
        {
            "skenario": "Normal",
            "kondisi": "Kondisi ekonomi dan permintaan relatif stabil sesuai tren ML",
            "faktor_pengali": 1.00,
            "omzet_7_hari": sum_7d,
            "omzet_30_hari": sum_30d,
            "omzet_12_bulan": sum_12m,
        },
        {
            "skenario": "Pesimistis",
            "kondisi": "Permintaan melemah atau kenaikan harga komoditas menekan daya beli",
            "faktor_pengali": 0.87,
            "omzet_7_hari": int(round(sum_7d * 0.87 / 1000.0) * 1000),
            "omzet_30_hari": int(round(sum_30d * 0.87 / 1000.0) * 1000),
            "omzet_12_bulan": int(round(sum_12m * 0.87 / 1000.0) * 1000),
        },
    ]

    # What-If Simulation
    wif = what_if_params or {}
    raw_mat_chg = float(wif.get("perubahan_harga_bahan_baku_pct", 0.0) or 0.0)
    cust_chg = float(wif.get("perubahan_jumlah_pelanggan_pct", 0.0) or 0.0)
    promo_boost = float(wif.get("efek_promosi_pct", 0.0) or 0.0)
    op_days_override = wif.get("hari_operasional_override")

    # Kenaikan bahan baku berdampak negatif ringan pada volume (elastisitas -0.22) dan menekan margin bersih
    demand_mult = (1.0 + cust_chg / 100.0) * (1.0 + promo_boost / 100.0) * max(0.5, 1.0 - 0.22 * (raw_mat_chg / 100.0))
    op_days_ratio = 1.0
    if op_days_override is not None and 1 <= int(op_days_override) <= 7 and hari_operasional > 0:
        op_days_ratio = int(op_days_override) / float(hari_operasional)

    total_wif_mult = demand_mult * op_days_ratio
    wif_7d = int(round((sum_7d * total_wif_mult) / 1000.0) * 1000)
    wif_30d = int(round((sum_30d * total_wif_mult) / 1000.0) * 1000)
    wif_12m = int(round((sum_12m * total_wif_mult) / 1000.0) * 1000)

    # Estimasi dampak margin bersih
    avg_cost_ratio = float(open_hist["harga_bahan_baku"].sum() / max(1.0, open_hist["omzet"].sum()))
    base_margin_30d = sum_30d * (1.0 - avg_cost_ratio)
    sim_cost_ratio = min(0.95, avg_cost_ratio * (1.0 + raw_mat_chg / 100.0))
    sim_margin_30d = wif_30d * (1.0 - sim_cost_ratio)

    what_if_results = {
        "input_asumsi": {
            "perubahan_harga_bahan_baku_pct": raw_mat_chg,
            "perubahan_jumlah_pelanggan_pct": cust_chg,
            "efek_promosi_pct": promo_boost,
            "hari_operasional_baru": int(op_days_override) if op_days_override else hari_operasional,
        },
        "omzet_30_hari_baseline": sum_30d,
        "omzet_30_hari_simulasi": wif_30d,
        "selisih_30_hari_rp": wif_30d - sum_30d,
        "selisih_30_hari_pct": round(((wif_30d - sum_30d) / max(1, sum_30d)) * 100.0, 1),
        "omzet_7_hari_simulasi": wif_7d,
        "omzet_12_bulan_simulasi": wif_12m,
        "margin_30_hari_baseline": int(round(base_margin_30d)),
        "margin_30_hari_simulasi": int(round(sim_margin_30d)),
        "selisih_margin_30_hari_rp": int(round(sim_margin_30d - base_margin_30d)),
    }

    # Revenue Alert Detection
    revenue_alerts: list[dict[str, Any]] = []
    recent_7_open = open_hist.tail(7)
    prior_30_open = open_hist.iloc[-37:-7] if len(open_hist) > 14 else open_hist
    recent_avg = float(recent_7_open["omzet"].mean()) if not recent_7_open.empty else hist_daily_avg
    prior_avg = float(prior_30_open["omzet"].mean()) if not prior_30_open.empty else hist_daily_avg
    recent_drop_pct = ((recent_avg - prior_avg) / max(1.0, prior_avg)) * 100.0

    if recent_drop_pct <= -15.0:
        revenue_alerts.append({
            "level": "KRITIS",
            "judul": "Penurunan Omzet Tajam 7 Hari Terakhir",
            "detail": f"Rata-rata omzet 7 hari terakhir (Rp{recent_avg:,.0f}/hari) turun {abs(recent_drop_pct):.1f}% dibanding 30 hari sebelumnya (Rp{prior_avg:,.0f}/hari).",
            "rekomendasi_cepat": "Segera evaluasi stok, promo penarik kunjungan, dan cek gangguan operasional.",
        })
    elif recent_drop_pct <= -7.0:
        revenue_alerts.append({
            "level": "WASPADA",
            "judul": "Indikasi Pelemahan Omzet Mingguan",
            "detail": f"Rata-rata omzet 7 hari terakhir (Rp{recent_avg:,.0f}/hari) lebih rendah {abs(recent_drop_pct):.1f}% dari rata-rata periode sebelumnya.",
            "rekomendasi_cepat": "Pantau transaksi harian 3 hari ke depan dan siapkan paket bundling hemat.",
        })

    # Cek hari spesifik terbaru yang turun > 30% di bawah rata-rata
    for _, r in recent_7_open.iterrows():
        val = float(r["omzet"])
        if val < prior_avg * 0.70:
            drop_day_pct = ((val - prior_avg) / max(1.0, prior_avg)) * 100.0
            revenue_alerts.append({
                "level": "WASPADA",
                "judul": f"Anomali Penurunan Harian ({r['tanggal']})",
                "detail": f"Omzet pada {r['hari']}, {r['tanggal']} sebesar Rp{val:,.0f} ({drop_day_pct:.1f}% di bawah rata-rata normal Rp{prior_avg:,.0f}).",
                "rekomendasi_cepat": str(r.get("catatan") or "Periksa faktor cuaca, ketersediaan stok, atau jam buka pada tanggal tersebut."),
            })

    if not revenue_alerts:
        revenue_alerts.append({
            "level": "AMAN",
            "judul": "Performa Omzet Stabil Sesuai Ekspektasi",
            "detail": f"Rata-rata omzet 7 hari terakhir (Rp{recent_avg:,.0f}/hari) bergerak sehat ({recent_drop_pct:+.1f}% dibanding periode sebelumnya).",
            "rekomendasi_cepat": "Pertahankan ketersediaan stok menjelang akhir pekan dan tanggal gajian.",
        })

    # Ambil 14 hari historis terakhir untuk grafik perbandingan aktual vs prediksi
    recent_actual_14d = [
        {
            "tanggal": str(r["tanggal"]),
            "hari": str(r["hari"]),
            "omzet_aktual": int(round(float(r["omzet"]))),
        }
        for _, r in feat_df.tail(14).iterrows()
    ]

    forecast_results = {
        "omzet_harian_rata_rata": int(round(hist_daily_avg)),
        "prediksi_per_hari": int(round(sum_7d / max(1, sum(1 for d in pred_7d if d["prediksi_omzet"] > 0)))),
        "prediksi_7_hari": sum_7d,
        "rentang_7_hari": [low_7d, high_7d],
        "perubahan_7_hari_pct": pct_7d,
        "prediksi_30_hari": sum_30d,
        "rentang_30_hari": [low_30d, high_30d],
        "perubahan_30_hari_pct": pct_30d,
        "prediksi_12_bulan": sum_12m,
        "rentang_12_bulan": [low_12m, high_12m],
        "perubahan_12_bulan_pct": pct_12m,
        "tren_prediksi": trend_label,
        "best_model_rmse": round(best_rmse, 0),
        "recent_actual_14d": recent_actual_14d,
        "daily_7d": pred_7d,
        "daily_30d": pred_30d,
        "monthly_12m": monthly_forecast,
    }

    return {
        "forecast_results": forecast_results,
        "model_comparison": model_comparison,
        "best_model_name": best_model_name,
        "scenario_simulation": scenario_simulation,
        "what_if_results": what_if_results,
        "revenue_alerts": revenue_alerts,
    }
