"""
Agent 4: Business Advisor (LLM Reasoning via Groq + LangChain)
Menghasilkan penjelasan mengapa omzet diprediksi naik/turun dan rekomendasi strategi bisnis
yang sepenuhnya berbasis bukti dari Agent 1 (Data Analyst), Agent 2 (Revenue Forecaster),
dan Agent 3 (Economic Analyst), serta melayani konsultasi bisnis interaktif.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()


DEFAULT_GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]


def _get_llm_candidates(temperature: float = 0.25) -> list[tuple[str, ChatGroq]]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return []
    primary = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODELS[0]).strip() or DEFAULT_GROQ_MODELS[0]
    models = [primary] + [m for m in DEFAULT_GROQ_MODELS if m != primary]
    return [
        (m, ChatGroq(api_key=api_key, model=m, temperature=temperature, timeout=25))
        for m in models
    ]


def _deterministic_fallback_advice(context_bundle: dict[str, Any]) -> dict[str, Any]:
    nama = context_bundle["nama_umkm"]
    kategori = context_bundle["kategori"]
    fc = context_bundle["forecast_summary"]
    econ = context_bundle["economic_summary"]
    dq = context_bundle["data_quality"]
    alerts = context_bundle["revenue_alerts"]

    weekend_lift = dq.get("weekend_vs_weekday_lift_pct", 0.0)
    top_day = max(context_bundle["day_of_week_pattern"], key=lambda x: x["rata_rata_omzet"], default={"hari": "Sabtu"})
    low_day = min(
        [d for d in context_bundle["day_of_week_pattern"] if d["rata_rata_omzet"] > 0] or context_bundle["day_of_week_pattern"],
        key=lambda x: x["rata_rata_omzet"],
        default={"hari": "Senin"},
    )

    alert_level = alerts[0]["level"] if alerts else "AMAN"
    rekomendasi = [
        {
            "kategori": "Stok & Persediaan",
            "judul": f"Optimalkan Stok Menjelang {top_day['hari']}",
            "aksi": f"Tambah alokasi bahan baku sekitar 15-20% sebelum hari {top_day['hari']} karena pola akhir pekan mencatat selisih +{weekend_lift:.1f}% dibanding hari kerja.",
            "dampak_diharapkan": "Mencegah kehabisan stok saat jam ramai.",
        },
        {
            "kategori": "Strategi Promosi",
            "judul": f"Promo Khusus Hari Sepi ({low_day['hari']})",
            "aksi": f"Buat paket hemat atau diskon bundling di hari {low_day['hari']} untuk mendongkrak jumlah transaksi saat traffic melandai.",
            "dampak_diharapkan": "Menaikkan omzet hari sepi 8-12%.",
        },
        {
            "kategori": "Harga & Margin",
            "judul": "Antisipasi Tekanan Bahan Baku",
            "aksi": f"Pantau komoditas utama kategori {kategori} karena inflasi volatile food berada di {econ['inflasi_volatile_food_yoy_pct']}% yoy; siapkan penyesuaian porsi atau menu unggulan bermargin tinggi.",
            "dampak_diharapkan": "Menjaga margin kotor tetap sehat tanpa menaikkan harga secara drastis.",
        },
        {
            "kategori": "Biaya Operasional",
            "judul": "Efisiensi Belanja Harian",
            "aksi": "Lakukan pembelian bahan baku non-perishable secara mingguan dalam jumlah terukur berdasarkan prediksi 7 hari ke depan.",
            "dampak_diharapkan": "Menekan pemborosan dan biaya logistik belanja.",
        },
    ]

    return {
        "ringkasan_eksekutif": (
            f"{nama} ({kategori}) diproyeksikan menghasilkan omzet Rp{fc['prediksi_7_hari']:,.0f} dalam 7 hari, "
            f"Rp{fc['prediksi_30_hari']:,.0f} dalam 30 hari ({fc['perubahan_30_hari_pct']:+.1f}%), dan "
            f"Rp{fc['prediksi_12_bulan']:,.0f} dalam 12 bulan dengan model terbaik {fc['best_model_name']}."
        ),
        "alasan_prediksi": (
            f"Tren {fc['tren_prediksi'].lower()} didorong oleh pola akhir pekan (+{weekend_lift:.1f}% vs hari kerja), "
            f"skor daya beli regional {econ['purchasing_power_score']}/100 (pertumbuhan ekonomi {econ['pertumbuhan_ekonomi_yoy_pct']}% yoy), "
            f"serta penyesuaian musiman dan hari besar."
        ),
        "rekomendasi_strategis": rekomendasi,
        "mitigasi_alert": (
            f"Status alert saat ini: {alert_level}. {alerts[0]['detail']} {alerts[0]['rekomendasi_cepat']}"
            if alerts
            else "Tidak ada anomali penurunan kritis terdeteksi."
        ),
        "sumber_ai": "Analytical Rule Engine (Fallback)",
    }


def _extract_json_block(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        brace = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace:
            cleaned = brace.group(1)
    try:
        return json.loads(cleaned)
    except Exception:
        return None


def run_business_advisor(state: dict[str, Any]) -> dict[str, Any]:
    fc = state.get("forecast_results", {})
    econ = state.get("economic_analysis", {})
    macro = econ.get("macro_indicators", {})
    dq = state.get("data_quality_report", {})
    alerts = state.get("revenue_alerts", [])

    context_bundle = {
        "nama_umkm": state.get("nama_umkm", "UMKM"),
        "kategori": state.get("kategori", "Kuliner"),
        "lokasi": state.get("lokasi", "Surabaya"),
        "hari_operasional": state.get("hari_operasional", 7),
        "data_quality": {
            "total_clean_rows": dq.get("total_clean_rows"),
            "avg_daily_omzet": dq.get("avg_daily_omzet"),
            "weekend_vs_weekday_lift_pct": dq.get("weekend_vs_weekday_lift_pct"),
            "anomalies_count": dq.get("anomalies_count"),
        },
        "day_of_week_pattern": state.get("day_of_week_pattern", []),
        "anomalies": state.get("anomalies", [])[:4],
        "economic_summary": {
            "bi_rate_pct": macro.get("bi_rate_pct"),
            "inflasi_nasional_yoy_pct": macro.get("inflasi_nasional_yoy_pct"),
            "inflasi_volatile_food_yoy_pct": macro.get("inflasi_volatile_food_yoy_pct"),
            "inflasi_regional_yoy_pct": macro.get("inflasi_regional_yoy_pct"),
            "pertumbuhan_ekonomi_yoy_pct": macro.get("pertumbuhan_ekonomi_yoy_pct"),
            "purchasing_power_score": econ.get("purchasing_power_score"),
            "cost_pressure_score": econ.get("cost_pressure_score"),
            "relevant_commodities": econ.get("relevant_commodities", []),
            "upcoming_30d_holidays": econ.get("upcoming_30d_holidays", []),
        },
        "forecast_summary": {
            "best_model_name": state.get("best_model_name"),
            "model_comparison": state.get("model_comparison", []),
            "prediksi_per_hari": fc.get("prediksi_per_hari"),
            "prediksi_7_hari": fc.get("prediksi_7_hari"),
            "perubahan_7_hari_pct": fc.get("perubahan_7_hari_pct"),
            "prediksi_30_hari": fc.get("prediksi_30_hari"),
            "perubahan_30_hari_pct": fc.get("perubahan_30_hari_pct"),
            "prediksi_12_bulan": fc.get("prediksi_12_bulan"),
            "perubahan_12_bulan_pct": fc.get("perubahan_12_bulan_pct"),
            "tren_prediksi": fc.get("tren_prediksi"),
        },
        "revenue_alerts": alerts,
    }

    if not state.get("use_llm", True):
        return _deterministic_fallback_advice(context_bundle)

    candidates = _get_llm_candidates(temperature=0.2)
    if not candidates:
        return _deterministic_fallback_advice(context_bundle)

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Anda adalah Business Advisor AI untuk UMKM Indonesia. "
            "Tugas Anda HANYA menjelaskan hasil analisis dan memberi strategi praktis dalam Bahasa Indonesia "
            "berdasarkan bukti angka dari Agent 1 (Data Analyst), Agent 2 (Revenue Forecaster), dan Agent 3 (Economic Analyst). "
            "DILARANG mengarang angka di luar data yang diberikan. "
            "Kembalikan HANYA JSON valid dengan struktur tepat:\n"
            "{{\n"
            '  "ringkasan_eksekutif": "2-3 kalimat padat dengan angka rupiah akurat",\n'
            '  "alasan_prediksi": "penjelasan mengapa omzet diperkirakan naik/turun mengacu pola hari, ekonomi, dan hari besar",\n'
            '  "rekomendasi_strategis": [\n'
            '    {{"kategori": "Stok & Persediaan", "judul": "...", "aksi": "...", "dampak_diharapkan": "..."}},\n'
            '    {{"kategori": "Strategi Promosi", "judul": "...", "aksi": "...", "dampak_diharapkan": "..."}},\n'
            '    {{"kategori": "Harga & Margin", "judul": "...", "aksi": "...", "dampak_diharapkan": "..."}},\n'
            '    {{"kategori": "Biaya Operasional", "judul": "...", "aksi": "...", "dampak_diharapkan": "..."}}\n'
            "  ],\n"
            '  "mitigasi_alert": "tindak lanjut konkret terkait status Revenue Alert"\n'
            "}}",
        ),
        ("human", "Data lengkap hasil orkestrasi multi-agen:\n{context_json}"),
    ])

    for model_name, llm in candidates:
        try:
            chain = prompt | llm
            resp = chain.invoke({"context_json": json.dumps(context_bundle, ensure_ascii=False)})
            parsed = _extract_json_block(str(resp.content))
            if parsed and isinstance(parsed.get("rekomendasi_strategis"), list):
                parsed["sumber_ai"] = f"Groq LLM ({model_name})"
                return parsed
        except Exception:
            continue

    return _deterministic_fallback_advice(context_bundle)


def consult_business_advisor(
    question: str,
    context_state: dict[str, Any],
    chat_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Konsultasi bisnis interaktif (RAG-style grounding atas data & hasil prediksi UMKM sendiri)."""
    fc = context_state.get("forecast_results", {})
    econ = context_state.get("economic_analysis", {})
    dq = context_state.get("data_quality_report", {})
    alerts = context_state.get("revenue_alerts", [])

    grounded_context = {
        "profil": {
            "nama_umkm": context_state.get("nama_umkm"),
            "kategori": context_state.get("kategori"),
            "lokasi": context_state.get("lokasi"),
            "hari_operasional": context_state.get("hari_operasional"),
        },
        "statistik_historis": {
            "avg_daily_omzet": dq.get("avg_daily_omzet"),
            "weekend_vs_weekday_lift_pct": dq.get("weekend_vs_weekday_lift_pct"),
            "day_of_week_pattern": context_state.get("day_of_week_pattern", []),
        },
        "prediksi_ml": {
            "best_model": context_state.get("best_model_name"),
            "prediksi_7_hari": fc.get("prediksi_7_hari"),
            "prediksi_30_hari": fc.get("prediksi_30_hari"),
            "prediksi_12_bulan": fc.get("prediksi_12_bulan"),
            "tren": fc.get("tren_prediksi"),
        },
        "indikator_ekonomi": econ.get("macro_indicators", {}),
        "komoditas_terkait": econ.get("relevant_commodities", []),
        "revenue_alerts": alerts,
        "what_if_terakhir": context_state.get("what_if_results", {}),
    }

    candidates = _get_llm_candidates(temperature=0.35)
    if not candidates:
        return {
            "answer": (
                f"Berdasarkan data {grounded_context['profil']['nama_umkm']}, rata-rata omzet harian Anda Rp{dq.get('avg_daily_omzet', 0):,.0f} "
                f"dengan proyeksi 30 hari Rp{fc.get('prediksi_30_hari', 0):,.0f}. Fokuskan promosi pada hari kerja yang lebih sepi dan amankan stok menjelang akhir pekan."
            ),
            "model": "Fallback",
        }

    messages: list[Any] = [
        SystemMessage(
            content=(
                "Anda adalah Konsultan Bisnis UMKM AI pada platform UMKM FORECAST AI. "
                "Jawab pertanyaan pemilik UMKM dalam Bahasa Indonesia yang jelas, ramah, konkret, dan praktis. "
                "Gunakan HANYA fakta dari konteks bisnis dan ekonomi berikut untuk mendasari saran Anda:\n"
                + json.dumps(grounded_context, ensure_ascii=False)
            )
        )
    ]
    for item in (chat_history or [])[-6:]:
        role = item.get("role")
        txt = item.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=txt))
        elif role == "assistant":
            messages.append(AIMessage(content=txt))
    messages.append(HumanMessage(content=question))

    last_exc = ""
    for model_name, llm in candidates:
        try:
            resp = llm.invoke(messages)
            return {
                "answer": str(resp.content).strip(),
                "model": model_name,
            }
        except Exception as exc:
            last_exc = str(exc)
            continue

    return {
        "answer": f"Maaf, koneksi ke layanan Groq AI sedang terkendala ({last_exc}). Namun berdasarkan prediksi model {context_state.get('best_model_name')}, proyeksi 30 hari Anda adalah Rp{fc.get('prediksi_30_hari', 0):,.0f}.",
        "model": "Fallback",
    }
