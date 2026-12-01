"""
Definisi Graph LangGraph untuk UMKM FORECAST AI:
1. graf_umkm       : Orkestrasi Supervisor + 4 Agen Spesialis + Review Gate
2. graf_semua_umkm : Menjalankan analisis ringkas seluruh UMKM pada dataset
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from src.data_loader import load_profiles
from src.nodes import (
    business_advisor_node,
    data_analyst_node,
    economic_analyst_node,
    revenue_forecaster_node,
    review_node,
    supervisor_node,
)
from src.state import BatchUMKMState, UMKMForecastState


def _route_from_supervisor(state: UMKMForecastState) -> str:
    nxt = state.get("next_agent", "FINISH")
    if nxt in ("data_analyst", "economic_analyst", "revenue_forecaster", "business_advisor", "review_node"):
        return nxt
    return "FINISH"


builder = StateGraph(UMKMForecastState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("data_analyst", data_analyst_node)
builder.add_node("economic_analyst", economic_analyst_node)
builder.add_node("revenue_forecaster", revenue_forecaster_node)
builder.add_node("business_advisor", business_advisor_node)
builder.add_node("review_node", review_node)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    _route_from_supervisor,
    {
        "data_analyst": "data_analyst",
        "economic_analyst": "economic_analyst",
        "revenue_forecaster": "revenue_forecaster",
        "business_advisor": "business_advisor",
        "review_node": "review_node",
        "FINISH": END,
    },
)
builder.add_edge("data_analyst", "supervisor")
builder.add_edge("economic_analyst", "supervisor")
builder.add_edge("revenue_forecaster", "supervisor")
builder.add_edge("business_advisor", "supervisor")
builder.add_edge("review_node", END)

graf_umkm = builder.compile()


def proses_semua_umkm(state: BatchUMKMState) -> dict[str, Any]:
    if not state.get("jalankan_semua", False):
        return {"hasil": [], "ringkasan": {}}

    profiles = load_profiles()
    hasil: list[dict[str, Any]] = []
    for p in profiles:
        out = graf_umkm.invoke({
            "nama_umkm": p["nama_umkm"],
            "kategori": p["kategori"],
            "lokasi": p["lokasi"],
            "hari_operasional": int(p["hari_operasional"]),
            "hari_tutup": str(p.get("hari_tutup") or ""),
            "use_llm": False,
        })
        fc = out.get("forecast_results", {})
        alerts = out.get("revenue_alerts", [])
        hasil.append({
            "nama_umkm": p["nama_umkm"],
            "kategori": p["kategori"],
            "lokasi": p["lokasi"],
            "best_model": out.get("best_model_name"),
            "prediksi_7_hari": fc.get("prediksi_7_hari", 0),
            "prediksi_30_hari": fc.get("prediksi_30_hari", 0),
            "prediksi_12_bulan": fc.get("prediksi_12_bulan", 0),
            "alert_level": alerts[0]["level"] if alerts else "AMAN",
        })

    ringkasan = {
        "total_umkm": len(hasil),
        "aman": sum(1 for h in hasil if h["alert_level"] == "AMAN"),
        "waspada": sum(1 for h in hasil if h["alert_level"] == "WASPADA"),
        "kritis": sum(1 for h in hasil if h["alert_level"] == "KRITIS"),
    }
    return {"hasil": hasil, "ringkasan": ringkasan}


batch_builder = StateGraph(BatchUMKMState)
batch_builder.add_node("proses_semua_umkm", proses_semua_umkm)
batch_builder.add_edge(START, "proses_semua_umkm")
batch_builder.add_edge("proses_semua_umkm", END)
graf_semua_umkm = batch_builder.compile()
