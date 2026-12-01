"""
Definisi State LangGraph untuk UMKM FORECAST AI.
"""

from __future__ import annotations

from typing import Any, TypedDict


class WhatIfParams(TypedDict, total=False):
    perubahan_harga_bahan_baku_pct: float
    perubahan_jumlah_pelanggan_pct: float
    efek_promosi_pct: float
    hari_operasional_override: int | None


class UMKMForecastState(TypedDict, total=False):
    # Input utama
    nama_umkm: str
    kategori: str
    lokasi: str
    hari_operasional: int
    hari_tutup: str
    omzet_harian_input: float | None
    raw_transactions: list[dict[str, Any]]
    what_if_params: WhatIfParams
    use_llm: bool

    # Orkestrasi Supervisor
    next_agent: str
    retry_count: int
    status_sistem: str
    agent_trace: list[dict[str, Any]]

    # Output Agent 1 - Data Analyst
    data_valid: bool
    cleaned_transactions: list[dict[str, Any]]
    data_quality_report: dict[str, Any]
    day_of_week_pattern: list[dict[str, Any]]
    anomalies: list[dict[str, Any]]

    # Output Agent 3 - Economic Analyst
    economic_analysis: dict[str, Any]

    # Output Agent 2 - Revenue Forecaster
    forecast_results: dict[str, Any]
    model_comparison: list[dict[str, Any]]
    best_model_name: str
    scenario_simulation: list[dict[str, Any]]
    what_if_results: dict[str, Any]
    revenue_alerts: list[dict[str, Any]]

    # Output Agent 4 - Business Advisor
    business_advice: dict[str, Any]


class BatchUMKMState(TypedDict, total=False):
    jalankan_semua: bool
    hasil: list[dict[str, Any]]
    ringkasan: dict[str, Any]
