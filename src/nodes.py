"""
Node-node LangGraph untuk Orkestrasi Multi-Agent UMKM FORECAST AI:
- supervisor_node (Orkestrator utama & pengendali alur)
- data_analyst_node (Agent 1)
- economic_analyst_node (Agent 3)
- revenue_forecaster_node (Agent 2)
- business_advisor_node (Agent 4)
- review_node (Jalur fallback bila data belum valid)
"""

from __future__ import annotations

import time
from typing import Any

from src.agents.business_advisor import run_business_advisor
from src.agents.data_analyst import run_data_analyst
from src.agents.economic_analyst import run_economic_analyst
from src.agents.revenue_forecaster import run_revenue_forecaster
from src.data_loader import load_transactions_for_umkm, synthesize_history_from_profile
from src.state import UMKMForecastState


def _append_trace(
    state: UMKMForecastState,
    agent: str,
    role: str,
    status: str,
    summary: str,
    duration_ms: float,
) -> list[dict[str, Any]]:
    trace = list(state.get("agent_trace") or [])
    trace.append({
        "step": len(trace) + 1,
        "agent": agent,
        "role": role,
        "status": status,
        "summary": summary,
        "duration_ms": round(duration_ms, 1),
    })
    return trace


def supervisor_node(state: UMKMForecastState) -> dict[str, Any]:
    """Supervisor Agent mengatur urutan, validasi data, dan penggabungan hasil antaragen."""
    t0 = time.perf_counter()

    if "data_valid" not in state:
        msg = "Menginisialisasi orkestrasi dan menugaskan Agent 1 (Data Analyst) untuk audit & pembersihan transaksi."
        return {
            "next_agent": "data_analyst",
            "status_sistem": "ANALYZING_DATA",
            "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "ROUTING", msg, (time.perf_counter() - t0) * 1000),
        }

    if not state.get("data_valid", False):
        msg = "Data tidak memenuhi ambang validasi minimum (<7 hari valid). Mengarahkan ke Review Node."
        return {
            "next_agent": "review_node",
            "status_sistem": "NEEDS_REVIEW",
            "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "ESCALATED", msg, (time.perf_counter() - t0) * 1000),
        }

    if "economic_analysis" not in state:
        msg = "Data tervalidasi. Menugaskan Agent 3 (Economic Analyst) mengevaluasi inflasi, daya beli, dan komoditas."
        return {
            "next_agent": "economic_analyst",
            "status_sistem": "ANALYZING_ECONOMY",
            "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "ROUTING", msg, (time.perf_counter() - t0) * 1000),
        }

    if "forecast_results" not in state:
        msg = "Konteks ekonomi siap. Menugaskan Agent 2 (Revenue Forecaster) melatih model ML & menyusun prediksi."
        return {
            "next_agent": "revenue_forecaster",
            "status_sistem": "FORECASTING_REVENUE",
            "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "ROUTING", msg, (time.perf_counter() - t0) * 1000),
        }

    if "business_advice" not in state:
        msg = "Prediksi & alert selesai. Menugaskan Agent 4 (Business Advisor / Groq LLM) menyusun rekomendasi berbasis bukti."
        return {
            "next_agent": "business_advisor",
            "status_sistem": "GENERATING_ADVICE",
            "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "ROUTING", msg, (time.perf_counter() - t0) * 1000),
        }

    msg = "Seluruh 4 agen spesialis selesai berkoordinasi. Hasil akhir dikonsolidasikan ke Dashboard."
    return {
        "next_agent": "FINISH",
        "status_sistem": "COMPLETED",
        "agent_trace": _append_trace(state, "Supervisor Agent", "Orkestrator Utama", "COMPLETED", msg, (time.perf_counter() - t0) * 1000),
    }


def data_analyst_node(state: UMKMForecastState) -> dict[str, Any]:
    t0 = time.perf_counter()
    nama = state.get("nama_umkm") or "Warung Makan Berkah"
    kategori = state.get("kategori") or "Kuliner"
    lokasi = state.get("lokasi") or "Surabaya"
    hari_op = int(state.get("hari_operasional") or 7)
    hari_tutup = state.get("hari_tutup") or ""

    raw_trx = state.get("raw_transactions")
    if not raw_trx:
        raw_trx = load_transactions_for_umkm(nama)
    if not raw_trx and state.get("omzet_harian_input"):
        raw_trx = synthesize_history_from_profile(
            nama_umkm=nama,
            kategori=kategori,
            lokasi=lokasi,
            omzet_harian_dasar=float(state["omzet_harian_input"]),
            hari_operasional=hari_op,
            hari_tutup=hari_tutup,
        )

    res = run_data_analyst({
        "nama_umkm": nama,
        "kategori": kategori,
        "lokasi": lokasi,
        "hari_tutup": hari_tutup,
        "raw_transactions": raw_trx or [],
    })

    dq = res["data_quality_report"]
    if res["data_valid"]:
        summary = (
            f"Membersihkan {dq['total_clean_rows']} hari data (imputasi {dq['imputed_rows']} baris, "
            f"{len(dq['missing_dates_detected'])} tanggal kosong dipulihkan, {dq['anomalies_count']} anomali terdeteksi). "
            f"Rata-rata omzet hari buka: Rp{dq['avg_daily_omzet']:,.0f}."
        )
    else:
        summary = f"Validasi gagal: {dq.get('reason', 'Data tidak mencukupi')}."

    return {
        **res,
        "agent_trace": _append_trace(state, "Agent 1: Data Analyst", "Pembersihan & Audit Data", "DONE" if res["data_valid"] else "WARNING", summary, (time.perf_counter() - t0) * 1000),
    }


def economic_analyst_node(state: UMKMForecastState) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = run_economic_analyst(
        kategori=state.get("kategori") or "Kuliner",
        lokasi=state.get("lokasi") or "Surabaya",
        cleaned_transactions=state.get("cleaned_transactions") or [],
    )
    macro = res["macro_indicators"]
    summary = (
        f"BI-Rate {macro['bi_rate_pct']}%, Inflasi Regional {macro['inflasi_regional_yoy_pct']}%, "
        f"Volatile Food {macro['inflasi_volatile_food_yoy_pct']}%. "
        f"Skor Daya Beli: {res['purchasing_power_score']}/100, Tekanan Biaya: {res['cost_pressure_score']}."
    )
    return {
        "economic_analysis": res,
        "agent_trace": _append_trace(state, "Agent 3: Economic Analyst", "Analisis Makro & Komoditas", "DONE", summary, (time.perf_counter() - t0) * 1000),
    }


def revenue_forecaster_node(state: UMKMForecastState) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = run_revenue_forecaster(
        cleaned_transactions=state.get("cleaned_transactions") or [],
        kategori=state.get("kategori") or "Kuliner",
        hari_operasional=int(state.get("hari_operasional") or 7),
        hari_tutup=state.get("hari_tutup") or "",
        economic_analysis=state.get("economic_analysis") or {},
        what_if_params=state.get("what_if_params"),
    )
    fc = res["forecast_results"]
    summary = (
        f"Model terbaik: {res['best_model_name']} (RMSE Rp{fc['best_model_rmse']:,.0f}). "
        f"Prediksi 7H: Rp{fc['prediksi_7_hari']:,.0f} | 30H: Rp{fc['prediksi_30_hari']:,.0f} | "
        f"12B: Rp{fc['prediksi_12_bulan']:,.0f}."
    )
    return {
        **res,
        "agent_trace": _append_trace(state, "Agent 2: Revenue Forecaster", "Pemodelan ML & Simulasi", "DONE", summary, (time.perf_counter() - t0) * 1000),
    }


def business_advisor_node(state: UMKMForecastState) -> dict[str, Any]:
    t0 = time.perf_counter()
    advice = run_business_advisor(dict(state))
    summary = f"Menghasilkan ringkasan alasan prediksi dan {len(advice.get('rekomendasi_strategis', []))} rekomendasi via {advice.get('sumber_ai')}."
    return {
        "business_advice": advice,
        "agent_trace": _append_trace(state, "Agent 4: Business Advisor", "Konsultan Strategi LLM", "DONE", summary, (time.perf_counter() - t0) * 1000),
    }


def review_node(state: UMKMForecastState) -> dict[str, Any]:
    t0 = time.perf_counter()
    reason = state.get("data_quality_report", {}).get("reason", "Data transaksi tidak lengkap.")
    advice = {
        "ringkasan_eksekutif": f"Proses peramalan dihentikan sementara untuk peninjauan data: {reason}",
        "alasan_prediksi": "Data historis valid minimal 7 hari belum terpenuhi.",
        "rekomendasi_strategis": [
            {
                "kategori": "Kualitas Data",
                "judul": "Lengkapi Riwayat Transaksi Harian",
                "aksi": "Unggah minimal 14–30 hari catatan omzet harian atau gunakan input estimasi omzet rata-rata harian untuk inisialisasi.",
                "dampak_diharapkan": "Mengaktifkan pelatihan model ML dan analisis pola mingguan.",
            }
        ],
        "mitigasi_alert": "Status REVIEW: perlu kelengkapan data sebelum rekomendasi bisnis dibuat.",
        "sumber_ai": "Supervisor Review Gate",
    }
    return {
        "status_sistem": "REVIEW_REQUIRED",
        "business_advice": advice,
        "agent_trace": _append_trace(state, "Review Gate", "Validasi Data", "REVIEW", reason, (time.perf_counter() - t0) * 1000),
    }
