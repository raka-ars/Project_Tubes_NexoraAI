export interface UMKMProfile {
  nama_umkm: string;
  kategori: string;
  lokasi: string;
  omzet_harian_dasar: number;
  hari_operasional: number;
  hari_tutup: string;
  komoditas_utama: string;
  deskripsi: string;
}

export interface AgentTraceStep {
  step: number;
  agent: string;
  role: string;
  status: string;
  summary: string;
  duration_ms: number;
}

export interface DailyForecastItem {
  tanggal: string;
  hari: string;
  prediksi_omzet: number;
  batas_bawah: number;
  batas_atas: number;
  hari_libur: number;
}

export interface MonthlyForecastItem {
  periode: string;
  label: string;
  prediksi_omzet: number;
  batas_bawah: number;
  batas_atas: number;
}

export interface ModelComparisonItem {
  model: string;
  mae: number;
  rmse: number;
  mape_pct: number;
}

export interface ScenarioItem {
  skenario: string;
  kondisi: string;
  faktor_pengali: number;
  omzet_7_hari: number;
  omzet_30_hari: number;
  omzet_12_bulan: number;
}

export interface WhatIfResults {
  input_asumsi: {
    perubahan_harga_bahan_baku_pct: number;
    perubahan_jumlah_pelanggan_pct: number;
    efek_promosi_pct: number;
    hari_operasional_baru: number;
  };
  omzet_30_hari_baseline: number;
  omzet_30_hari_simulasi: number;
  selisih_30_hari_rp: number;
  selisih_30_hari_pct: number;
  omzet_7_hari_simulasi: number;
  omzet_12_bulan_simulasi: number;
  margin_30_hari_baseline: number;
  margin_30_hari_simulasi: number;
  selisih_margin_30_hari_rp: number;
}

export interface RevenueAlert {
  level: 'AMAN' | 'WASPADA' | 'KRITIS';
  judul: string;
  detail: string;
  rekomendasi_cepat: string;
}

export interface BusinessRecommendation {
  kategori: string;
  judul: string;
  aksi: string;
  dampak_diharapkan: string;
}

export interface ForecastResponse {
  nama_umkm: string;
  kategori: string;
  lokasi: string;
  hari_operasional: number;
  hari_tutup: string;
  status_sistem: string;
  data_valid: boolean;
  cleaned_transactions: Record<string, unknown>[];
  data_quality_report: {
    total_clean_rows: number;
    open_days_count: number;
    closed_days_count: number;
    date_start: string;
    date_end: string;
    invalid_rows_fixed: number;
    duplicate_removed: number;
    missing_dates_detected: string[];
    imputed_rows: number;
    normalized_text_count: number;
    avg_daily_omzet: number;
    median_daily_omzet: number;
    weekend_vs_weekday_lift_pct: number;
    anomalies_count: number;
    data_valid: boolean;
    reason: string;
  };
  day_of_week_pattern: {
    hari: string;
    rata_rata_omzet: number;
    median_omzet: number;
    rata_rata_transaksi: number;
    jumlah_hari: number;
  }[];
  anomalies: {
    tanggal: string;
    hari: string;
    omzet: number;
    tipe: string;
    z_score: number;
    keterangan: string;
  }[];
  economic_analysis: {
    macro_indicators: {
      periode_data: string;
      granularity_note: string;
      bi_rate_pct: number;
      inflasi_nasional_yoy_pct: number;
      inflasi_volatile_food_yoy_pct: number;
      inflasi_regional_yoy_pct: number;
      pertumbuhan_ekonomi_yoy_pct: number;
      indeks_keyakinan_konsumen: number;
    };
    relevant_commodities: {
      nama: string;
      harga: number;
      perubahan_30h_pct: number;
      relevansi: string;
    }[];
    upcoming_30d_holidays: { tanggal: string; nama: string }[];
    purchasing_power_score: number;
    cost_pressure_score: number;
    empirical_cost_revenue_corr: number;
    macro_demand_multiplier: number;
    category_focus_note: string;
  };
  forecast_results: {
    omzet_harian_rata_rata: number;
    prediksi_per_hari: number;
    prediksi_7_hari: number;
    rentang_7_hari: [number, number];
    perubahan_7_hari_pct: number;
    prediksi_30_hari: number;
    rentang_30_hari: [number, number];
    perubahan_30_hari_pct: number;
    prediksi_12_bulan: number;
    rentang_12_bulan: [number, number];
    perubahan_12_bulan_pct: number;
    tren_prediksi: string;
    best_model_rmse: number;
    recent_actual_14d: { tanggal: string; hari: string; omzet_aktual: number }[];
    daily_7d: DailyForecastItem[];
    daily_30d: DailyForecastItem[];
    monthly_12m: MonthlyForecastItem[];
  };
  model_comparison: ModelComparisonItem[];
  best_model_name: string;
  scenario_simulation: ScenarioItem[];
  what_if_results: WhatIfResults;
  revenue_alerts: RevenueAlert[];
  business_advice: {
    ringkasan_eksekutif: string;
    alasan_prediksi: string;
    rekomendasi_strategis: BusinessRecommendation[];
    mitigasi_alert: string;
    sumber_ai: string;
  };
  agent_trace: AgentTraceStep[];
  graph_topology?: {
    nodes: { id: string; label: string }[];
    edges: { source: string; target: string; conditional: boolean }[];
  };
}
