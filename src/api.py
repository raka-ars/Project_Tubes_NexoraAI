"""
Backend FastAPI untuk UMKM FORECAST AI.
Menyediakan API REST untuk orkestrasi LangGraph, simulasi What-If, unggah CSV,
konsultasi bisnis AI (Groq), dan menyajikan frontend React ter-build.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.agents.business_advisor import consult_business_advisor
from src.agents.revenue_forecaster import run_revenue_forecaster
from src.data_loader import load_economic_indicators, load_profiles, parse_uploaded_csv
from src.graph import graf_semua_umkm, graf_umkm

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"

app = FastAPI(
    title="UMKM FORECAST AI",
    description="Multi-Agent Intelligent Revenue Forecasting and Business Decision Support System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class WhatIfInput(BaseModel):
    perubahan_harga_bahan_baku_pct: float = 0.0
    perubahan_jumlah_pelanggan_pct: float = 0.0
    efek_promosi_pct: float = 0.0
    hari_operasional_override: int | None = None


class ForecastRequest(BaseModel):
    nama_umkm: str = "Warung Makan Berkah"
    kategori: str = "Kuliner"
    lokasi: str = "Surabaya"
    hari_operasional: int = Field(default=7, ge=1, le=7)
    hari_tutup: str = ""
    omzet_harian_input: float | None = None
    what_if_params: WhatIfInput | None = None
    use_llm: bool = True
    raw_transactions: list[dict[str, Any]] | None = None


class WhatIfRecalcRequest(BaseModel):
    cleaned_transactions: list[dict[str, Any]]
    kategori: str = "Kuliner"
    hari_operasional: int = 7
    hari_tutup: str = ""
    economic_analysis: dict[str, Any]
    what_if_params: WhatIfInput


class ConsultRequest(BaseModel):
    question: str
    context_state: dict[str, Any]
    chat_history: list[dict[str, str]] = []


def _extract_graph_topology() -> dict[str, Any]:
    g = graf_umkm.get_graph()
    nodes = [{"id": nid, "label": nid} for nid in g.nodes.keys()]
    edges = [
        {"source": e.source, "target": e.target, "conditional": bool(e.conditional)}
        for e in g.edges
    ]
    return {"nodes": nodes, "edges": edges}


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "groq_model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    }


@app.get("/api/profiles")
def get_profiles() -> dict[str, Any]:
    profiles = load_profiles()
    return {"profiles": profiles}


@app.get("/api/datasets/economic")
def get_economic_dataset() -> dict[str, Any]:
    df = load_economic_indicators()
    if df.empty:
        return {"records": [], "latest": {}}
    tail = df.tail(30).fillna("").to_dict(orient="records")
    latest = df.iloc[-1].fillna("").to_dict()
    return {"records": tail, "latest": latest}


@app.post("/api/forecast")
def run_forecast(req: ForecastRequest) -> dict[str, Any]:
    state_input: dict[str, Any] = {
        "nama_umkm": req.nama_umkm,
        "kategori": req.kategori,
        "lokasi": req.lokasi,
        "hari_operasional": req.hari_operasional,
        "hari_tutup": req.hari_tutup,
        "omzet_harian_input": req.omzet_harian_input,
        "use_llm": req.use_llm,
    }
    if req.what_if_params is not None:
        state_input["what_if_params"] = req.what_if_params.model_dump()
    if req.raw_transactions:
        state_input["raw_transactions"] = req.raw_transactions

    result = graf_umkm.invoke(state_input)
    result["graph_topology"] = _extract_graph_topology()
    return result


@app.post("/api/what-if")
def recalc_what_if(req: WhatIfRecalcRequest) -> dict[str, Any]:
    if not req.cleaned_transactions:
        raise HTTPException(status_code=400, detail="cleaned_transactions tidak boleh kosong.")
    res = run_revenue_forecaster(
        cleaned_transactions=req.cleaned_transactions,
        kategori=req.kategori,
        hari_operasional=req.hari_operasional,
        hari_tutup=req.hari_tutup,
        economic_analysis=req.economic_analysis,
        what_if_params=req.what_if_params.model_dump(),
    )
    return {
        "what_if_results": res["what_if_results"],
        "scenario_simulation": res["scenario_simulation"],
    }


@app.post("/api/upload-csv")
def upload_csv_forecast(
    file: UploadFile = File(...),
    nama_umkm: str = Form("UMKM Kustom"),
    kategori: str = Form("Kuliner"),
    lokasi: str = Form("Surabaya"),
    hari_operasional: int = Form(7),
    hari_tutup: str = Form(""),
    use_llm: bool = Form(True),
) -> dict[str, Any]:
    raw_bytes = file.file.read()
    rows = parse_uploaded_csv(raw_bytes)
    if not rows:
        raise HTTPException(status_code=400, detail="File CSV kosong atau gagal dibaca.")

    result = graf_umkm.invoke({
        "nama_umkm": nama_umkm,
        "kategori": kategori,
        "lokasi": lokasi,
        "hari_operasional": hari_operasional,
        "hari_tutup": hari_tutup,
        "raw_transactions": rows,
        "use_llm": use_llm,
    })
    result["graph_topology"] = _extract_graph_topology()
    return result


@app.post("/api/consult")
def consult_ai(req: ConsultRequest) -> dict[str, Any]:
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Pertanyaan konsultasi tidak boleh kosong.")
    return consult_business_advisor(
        question=req.question.strip(),
        context_state=req.context_state,
        chat_history=req.chat_history,
    )


@app.get("/api/batch-overview")
def batch_overview() -> dict[str, Any]:
    return graf_semua_umkm.invoke({"jalankan_semua": True})


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> Any:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        target = FRONTEND_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
