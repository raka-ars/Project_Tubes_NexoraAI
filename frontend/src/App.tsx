import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  CheckCircle2,
  ChevronRight,
  Cpu,
  Database,
  DollarSign,
  FileSpreadsheet,
  GitBranch,
  Landmark,
  Loader2,
  MapPin,
  MessageSquare,
  PlusCircle,
  RefreshCw,
  Send,
  Sliders,
  Sparkles,
  Store,
  TrendingDown,
  TrendingUp,
  Upload,
} from 'lucide-react';
import { AgentGraphDiagram } from './components/AgentGraphDiagram';
import { DayPatternChart } from './components/DayPatternChart';
import { RevenueChart } from './components/RevenueChart';
import { ForecastResponse, UMKMProfile } from './types';
import { formatPct, formatRupiah, formatRupiahCompact } from './utils/format';

type TabId = 'dashboard' | 'simulation' | 'economy' | 'orchestration' | 'consult';
type InputMode = 'preset' | 'custom' | 'csv';

interface ChatMsg {
  role: 'user' | 'assistant';
  content: string;
}

interface BatchItem {
  nama_umkm: string;
  kategori: string;
  lokasi: string;
  best_model: string;
  prediksi_7_hari: number;
  prediksi_30_hari: number;
  prediksi_12_bulan: number;
  alert_level: string;
}

export default function App() {
  const [profiles, setProfiles] = useState<UMKMProfile[]>([]);
  const [inputMode, setInputMode] = useState<InputMode>('preset');
  const [selectedProfileName, setSelectedProfileName] = useState<string>('Warung Makan Berkah');

  // Custom UMKM form (fokus Surabaya)
  const [customName, setCustomName] = useState('Warung Sate Wonokromo');
  const [customCategory, setCustomCategory] = useState('Kuliner');
  const [customLocation] = useState('Surabaya');
  const [customOmzet, setCustomOmzet] = useState<number>(100000);
  const [customDays, setCustomDays] = useState<number>(7);
  const [customClosedDay, setCustomClosedDay] = useState<string>('');
  const [csvFile, setCsvFile] = useState<File | null>(null);

  const [useLlm, setUseLlm] = useState(true);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [data, setData] = useState<ForecastResponse | null>(null);

  const [activeTab, setActiveTab] = useState<TabId>('dashboard');
  const [chartHorizon, setChartHorizon] = useState<'7d' | '30d' | '12m'>('7d');

  // What-if sliders
  const [rawMatChg, setRawMatChg] = useState(0);
  const [custChg, setCustChg] = useState(0);
  const [promoBoost, setPromoBoost] = useState(0);
  const [opDaysOverride, setOpDaysOverride] = useState<number>(7);
  const [whatIfLoading, setWhatIfLoading] = useState(false);

  // Batch overview
  const [batchData, setBatchData] = useState<{ hasil: BatchItem[]; ringkasan: Record<string, number> } | null>(null);
  const [batchLoading, setBatchLoading] = useState(false);

  // AI Consultation Chat
  const [chatInput, setChatInput] = useState('');
  const [chatHistory, setChatHistory] = useState<ChatMsg[]>([]);
  const [chatLoading, setChatLoading] = useState(false);

  useEffect(() => {
    fetch('/api/profiles')
      .then((r) => r.json())
      .then((res) => {
        if (res.profiles?.length) {
          setProfiles(res.profiles);
        }
      })
      .catch(() => {});

    runForecastPreset('Warung Makan Berkah', true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const syncWhatIfControls = (res: ForecastResponse) => {
    setRawMatChg(0);
    setCustChg(0);
    setPromoBoost(0);
    setOpDaysOverride(res.hari_operasional || 7);
    setChatHistory([
      {
        role: 'assistant',
        content: `Halo! Saya Konsultan Bisnis AI untuk ${res.nama_umkm} (Surabaya). Data transaksi historis, prediksi ${res.best_model_name}, dan indikator ekonomi Jawa Timur/Surabaya sudah siap. Tanyakan strategi meningkatkan omzet, pengaturan stok, atau antisipasi harga bahan baku.`,
      },
    ]);
  };

  const runForecastPreset = async (profileName: string, llmFlag = useLlm) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const prof = profiles.find((p) => p.nama_umkm === profileName);
      const body = {
        nama_umkm: profileName,
        kategori: prof?.kategori || 'Kuliner',
        lokasi: 'Surabaya',
        hari_operasional: prof ? Number(prof.hari_operasional) : 7,
        hari_tutup: prof?.hari_tutup || '',
        use_llm: llmFlag,
      };
      const resp = await fetch('/api/forecast', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const json: ForecastResponse = await resp.json();
      setData(json);
      syncWhatIfControls(json);
    } catch (err) {
      setErrorMsg(`Gagal menjalankan orkestrasi multi-agen: ${String(err)}`);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (inputMode === 'preset') {
      await runForecastPreset(selectedProfileName, useLlm);
      return;
    }

    if (inputMode === 'custom') {
      setLoading(true);
      setErrorMsg(null);
      try {
        const resp = await fetch('/api/forecast', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            nama_umkm: customName.trim() || 'UMKM Surabaya',
            kategori: customCategory,
            lokasi: 'Surabaya',
            hari_operasional: customDays,
            hari_tutup: customClosedDay,
            omzet_harian_input: customOmzet,
            use_llm: useLlm,
          }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const json: ForecastResponse = await resp.json();
        setData(json);
        syncWhatIfControls(json);
      } catch (err) {
        setErrorMsg(`Gagal memproses profil kustom: ${String(err)}`);
      } finally {
        setLoading(false);
      }
      return;
    }

    if (inputMode === 'csv') {
      if (!csvFile) {
        setErrorMsg('Pilih file CSV transaksi terlebih dahulu.');
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      try {
        const form = new FormData();
        form.append('file', csvFile);
        form.append('nama_umkm', customName.trim() || 'UMKM Surabaya CSV');
        form.append('kategori', customCategory);
        form.append('lokasi', 'Surabaya');
        form.append('hari_operasional', String(customDays));
        form.append('hari_tutup', customClosedDay);
        form.append('use_llm', String(useLlm));
        const resp = await fetch('/api/upload-csv', { method: 'POST', body: form });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const json: ForecastResponse = await resp.json();
        setData(json);
        syncWhatIfControls(json);
      } catch (err) {
        setErrorMsg(`Gagal memproses file CSV: ${String(err)}`);
      } finally {
        setLoading(false);
      }
    }
  };

  const applyWhatIf = async (
    nextRawMat: number,
    nextCust: number,
    nextPromo: number,
    nextDays: number
  ) => {
    if (!data) return;
    setWhatIfLoading(true);
    try {
      const resp = await fetch('/api/what-if', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          cleaned_transactions: data.cleaned_transactions,
          kategori: data.kategori,
          hari_operasional: data.hari_operasional,
          hari_tutup: data.hari_tutup,
          economic_analysis: data.economic_analysis,
          what_if_params: {
            perubahan_harga_bahan_baku_pct: nextRawMat,
            perubahan_jumlah_pelanggan_pct: nextCust,
            efek_promosi_pct: nextPromo,
            hari_operasional_override: nextDays,
          },
        }),
      });
      if (resp.ok) {
        const res = await resp.json();
        setData((prev) =>
          prev
            ? {
                ...prev,
                what_if_results: res.what_if_results,
                scenario_simulation: res.scenario_simulation,
              }
            : prev
        );
      }
    } finally {
      setWhatIfLoading(false);
    }
  };

  const loadBatchOverview = async () => {
    setBatchLoading(true);
    try {
      const resp = await fetch('/api/batch-overview');
      if (resp.ok) {
        setBatchData(await resp.json());
      }
    } finally {
      setBatchLoading(false);
    }
  };

  const sendConsult = async (promptText?: string) => {
    const q = (promptText ?? chatInput).trim();
    if (!q || !data || chatLoading) return;
    const nextHistory: ChatMsg[] = [...chatHistory, { role: 'user', content: q }];
    setChatHistory(nextHistory);
    if (!promptText) setChatInput('');
    setChatLoading(true);
    try {
      const resp = await fetch('/api/consult', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: q,
          context_state: {
            nama_umkm: data.nama_umkm,
            kategori: data.kategori,
            lokasi: data.lokasi,
            hari_operasional: data.hari_operasional,
            best_model_name: data.best_model_name,
            data_quality_report: data.data_quality_report,
            day_of_week_pattern: data.day_of_week_pattern,
            forecast_results: {
              prediksi_7_hari: data.forecast_results.prediksi_7_hari,
              prediksi_30_hari: data.forecast_results.prediksi_30_hari,
              prediksi_12_bulan: data.forecast_results.prediksi_12_bulan,
              tren_prediksi: data.forecast_results.tren_prediksi,
            },
            economic_analysis: data.economic_analysis,
            revenue_alerts: data.revenue_alerts,
            what_if_results: data.what_if_results,
          },
          chat_history: nextHistory.slice(0, -1),
        }),
      });
      const res = await resp.json();
      setChatHistory([...nextHistory, { role: 'assistant', content: res.answer || 'Tidak ada respons.' }]);
    } catch {
      setChatHistory([
        ...nextHistory,
        { role: 'assistant', content: 'Gagal menghubungi Konsultan AI. Pastikan backend aktif.' },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  const primaryAlert = data?.revenue_alerts?.[0];
  const alertPillClass =
    primaryAlert?.level === 'KRITIS'
      ? 'bg-rose-500/20 text-rose-100 border-rose-400/40'
      : primaryAlert?.level === 'WASPADA'
      ? 'bg-amber-400/20 text-amber-100 border-amber-300/40'
      : 'bg-emerald-400/20 text-emerald-100 border-emerald-300/40';

  const fc = data?.forecast_results;

  return (
    <div className="min-h-screen bg-[#f4f7f9] text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3.5">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-emerald-600 via-teal-600 to-slate-900 text-white shadow-md shadow-emerald-600/20">
              <TrendingUp className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-lg font-extrabold tracking-tight text-slate-900">
                  NEXORA
                </h1>
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700 ring-1 ring-emerald-600/20">
                  <MapPin className="h-3 w-3" />
                  UMKM Surabaya
                </span>
                <span className="hidden sm:inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                  LangGraph · LangChain · Groq
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Networked Expert Agents for Intelligent Automation
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <label className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs font-semibold text-slate-700 cursor-pointer hover:bg-slate-100 transition">
              <input
                type="checkbox"
                checked={useLlm}
                onChange={(e) => setUseLlm(e.target.checked)}
                className="rounded text-emerald-600 focus:ring-emerald-500"
              />
              Groq AI Advisor
            </label>
            <button
              onClick={handleRunAnalysis}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm shadow-emerald-600/25 transition hover:from-emerald-700 hover:to-teal-700 disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
              {loading ? 'Menganalisis...' : 'Analisis & Prediksi'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 space-y-6">
        {/* UMKM Selector & Input Panel */}
        <section className="rounded-2xl bg-white p-4 sm:p-5 shadow-sm ring-1 ring-slate-900/5">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="inline-flex flex-wrap gap-1.5 rounded-xl bg-slate-100 p-1">
              <button
                onClick={() => setInputMode('preset')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  inputMode === 'preset'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Database className="h-3.5 w-3.5 text-emerald-600" />
                UMKM Surabaya (Dataset)
              </button>
              <button
                onClick={() => setInputMode('custom')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  inputMode === 'custom'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <PlusCircle className="h-3.5 w-3.5 text-blue-600" />
                Input Usaha Baru
              </button>
              <button
                onClick={() => setInputMode('csv')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  inputMode === 'csv'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Upload className="h-3.5 w-3.5 text-purple-600" />
                Unggah CSV Transaksi
              </button>
            </div>

            {data && (
              <div className="inline-flex items-center gap-2 rounded-full bg-slate-50 px-3 py-1 text-xs text-slate-500 ring-1 ring-slate-200/80">
                <span>Periode:</span>
                <span className="font-bold text-slate-700">
                  {data.data_quality_report.date_start} — {data.data_quality_report.date_end}
                </span>
                <span className="text-slate-300">|</span>
                <span className="font-semibold text-emerald-700">{data.data_quality_report.total_clean_rows} hari</span>
              </div>
            )}
          </div>

          {inputMode === 'preset' && (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-2">
                {(profiles.length
                  ? profiles
                  : [
                      {
                        nama_umkm: 'Warung Makan Berkah',
                        kategori: 'Kuliner',
                        lokasi: 'Surabaya',
                        omzet_harian_dasar: 100000,
                        hari_operasional: 7,
                        hari_tutup: '',
                        komoditas_utama: '',
                        deskripsi: '',
                      },
                    ]
                ).map((p) => {
                  const active = selectedProfileName === p.nama_umkm;
                  return (
                    <button
                      key={p.nama_umkm}
                      onClick={() => {
                        setSelectedProfileName(p.nama_umkm);
                        runForecastPreset(p.nama_umkm, useLlm);
                      }}
                      className={`group flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-left transition ${
                        active
                          ? 'bg-slate-900 text-white shadow-sm'
                          : 'bg-slate-50 text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100'
                      }`}
                    >
                      <Store className={`h-4 w-4 ${active ? 'text-emerald-400' : 'text-slate-400'}`} />
                      <div>
                        <div className="text-xs font-bold leading-tight">{p.nama_umkm}</div>
                        <div className={`text-[10px] ${active ? 'text-slate-300' : 'text-slate-500'}`}>
                          {p.kategori} · Surabaya
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
              <p className="text-xs text-slate-500">
                {profiles.find((p) => p.nama_umkm === selectedProfileName)?.deskripsi ||
                  'Dataset historis UMKM Surabaya terintegrasi dengan indikator ekonomi Jawa Timur & harga komoditas pangan.'}
              </p>
            </div>
          )}

          {inputMode === 'custom' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <div className="lg:col-span-2">
                <label className="block text-xs font-semibold text-slate-600 mb-1">Nama UMKM (Surabaya)</label>
                <input
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Kategori Usaha</label>
                <select
                  value={customCategory}
                  onChange={(e) => setCustomCategory(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="Kuliner">Kuliner</option>
                  <option value="Toko Kelontong">Toko Kelontong</option>
                  <option value="Fashion">Fashion</option>
                  <option value="Retail">Retail</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Wilayah</label>
                <input
                  value={customLocation}
                  disabled
                  className="w-full rounded-xl border border-slate-200 bg-slate-100 px-3 py-2 text-sm font-semibold text-slate-600"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Omzet Harian (Rp)</label>
                <input
                  type="number"
                  min={10000}
                  step={5000}
                  value={customOmzet}
                  onChange={(e) => setCustomOmzet(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Hari Buka / Minggu</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    min={1}
                    max={7}
                    value={customDays}
                    onChange={(e) => setCustomDays(Number(e.target.value))}
                    className="w-16 rounded-xl border border-slate-300 px-2.5 py-2 text-sm tabular-nums"
                  />
                  <select
                    value={customClosedDay}
                    onChange={(e) => setCustomClosedDay(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-2 py-2 text-xs"
                  >
                    <option value="">Buka tiap hari</option>
                    <option value="Senin">Tutup Senin</option>
                    <option value="Minggu">Tutup Minggu</option>
                    <option value="Jumat">Tutup Jumat</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {inputMode === 'csv' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5 items-end">
              <div className="lg:col-span-2">
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  File CSV Transaksi (kolom: tanggal, omzet, dll.)
                </label>
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                  className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Nama UMKM</label>
                <input
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Kategori</label>
                <select
                  value={customCategory}
                  onChange={(e) => setCustomCategory(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="Kuliner">Kuliner</option>
                  <option value="Toko Kelontong">Toko Kelontong</option>
                  <option value="Fashion">Fashion</option>
                  <option value="Retail">Retail</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Wilayah</label>
                <input
                  value="Surabaya"
                  disabled
                  className="w-full rounded-xl border border-slate-200 bg-slate-100 px-3 py-2 text-sm font-semibold text-slate-600"
                />
              </div>
            </div>
          )}

          {errorMsg && (
            <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
              {errorMsg}
            </div>
          )}
        </section>

        {loading && !data && (
          <div className="rounded-2xl bg-white p-14 text-center shadow-sm ring-1 ring-slate-900/5">
            <Loader2 className="mx-auto h-9 w-9 animate-spin text-emerald-600 mb-3" />
            <p className="text-sm font-bold text-slate-800">
              Supervisor Agent sedang mengorkestrasi 4 agen spesialis...
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Data Analyst → Economic Analyst (Surabaya) → ML Forecaster → Business Advisor (Groq)
            </p>
          </div>
        )}

        {data && fc && (
          <>
            {/* Hero KPI Section */}
            <section className="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-900 to-emerald-950 p-5 sm:p-6 text-white shadow-lg">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4 mb-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-xl font-extrabold tracking-tight">{data.nama_umkm}</h2>
                    <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-200">
                      {data.kategori} · {data.lokasi}
                    </span>
                    <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-xs text-slate-200">
                      {data.hari_operasional} hari/minggu
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-300">
                    Model ML Terbaik: <span className="font-bold text-emerald-300">{data.best_model_name}</span> ·
                    Inflasi Regional Surabaya: <span className="font-semibold text-white">{data.economic_analysis.macro_indicators.inflasi_regional_yoy_pct}% yoy</span>
                  </p>
                </div>
                <div className="flex items-center gap-2.5">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-bold">
                    {fc.tren_prediksi === 'Menurun' ? (
                      <TrendingDown className="h-3.5 w-3.5 text-rose-400" />
                    ) : (
                      <TrendingUp className="h-3.5 w-3.5 text-emerald-400" />
                    )}
                    Tren {fc.tren_prediksi}
                  </span>
                  {primaryAlert && (
                    <span className={`rounded-full border px-3 py-1 text-xs font-bold ${alertPillClass}`}>
                      Alert: {primaryAlert.level}
                    </span>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-2xl bg-white/5 p-4 ring-1 ring-white/10">
                  <div className="flex items-center justify-between text-xs text-slate-300">
                    <span>Omzet Harian Rata-Rata</span>
                    <DollarSign className="h-4 w-4 text-slate-400" />
                  </div>
                  <div className="mt-2 text-2xl font-extrabold tabular-nums">
                    {formatRupiah(fc.omzet_harian_rata_rata)}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400">
                    Basis hari buka historis
                  </div>
                </div>

                <div className="rounded-2xl bg-white/10 p-4 ring-1 ring-emerald-400/25">
                  <div className="flex items-center justify-between text-xs text-emerald-200">
                    <span>Prediksi 7 Hari</span>
                    <span className="rounded-full bg-emerald-400/20 px-2 py-0.5 text-[11px] font-bold text-emerald-200">
                      {formatPct(fc.perubahan_7_hari_pct)}
                    </span>
                  </div>
                  <div className="mt-2 text-2xl font-extrabold text-emerald-300 tabular-nums">
                    {formatRupiah(fc.prediksi_7_hari)}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-300 tabular-nums">
                    Rentang: {formatRupiahCompact(fc.rentang_7_hari[0])} – {formatRupiahCompact(fc.rentang_7_hari[1])}
                  </div>
                </div>

                <div className="rounded-2xl bg-white/10 p-4 ring-1 ring-emerald-400/25">
                  <div className="flex items-center justify-between text-xs text-emerald-200">
                    <span>Prediksi 30 Hari</span>
                    <span className="rounded-full bg-emerald-400/20 px-2 py-0.5 text-[11px] font-bold text-emerald-200">
                      {formatPct(fc.perubahan_30_hari_pct)}
                    </span>
                  </div>
                  <div className="mt-2 text-2xl font-extrabold text-emerald-300 tabular-nums">
                    {formatRupiahCompact(fc.prediksi_30_hari)}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-300 tabular-nums">
                    {formatRupiah(fc.prediksi_30_hari)}
                  </div>
                </div>

                <div className="rounded-2xl bg-white/5 p-4 ring-1 ring-white/10">
                  <div className="flex items-center justify-between text-xs text-slate-300">
                    <span>Prediksi 12 Bulan</span>
                    <span className="rounded-full bg-white/10 px-2 py-0.5 text-[11px] font-bold text-emerald-200">
                      {formatPct(fc.perubahan_12_bulan_pct)}
                    </span>
                  </div>
                  <div className="mt-2 text-2xl font-extrabold text-white tabular-nums">
                    {formatRupiahCompact(fc.prediksi_12_bulan)}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400 tabular-nums">
                    {formatRupiah(fc.prediksi_12_bulan)}
                  </div>
                </div>
              </div>
            </section>

            {/* Navigation Tabs */}
            <nav className="flex flex-wrap gap-2">
              {[
                { id: 'dashboard', label: 'Dashboard & Rekomendasi AI', icon: BarChart3 },
                { id: 'simulation', label: 'Simulasi Ekonomi & What-If', icon: Sliders },
                { id: 'economy', label: 'Ekonomi Surabaya, ML & Audit Data', icon: Landmark },
                { id: 'orchestration', label: 'Orkestrasi LangGraph', icon: GitBranch },
                { id: 'consult', label: 'Konsultasi Bisnis AI', icon: MessageSquare },
              ].map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id as TabId)}
                    className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-xs sm:text-sm font-semibold transition ${
                      active
                        ? 'bg-slate-900 text-white shadow-sm'
                        : 'bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50 hover:text-slate-900'
                    }`}
                  >
                    <Icon className={`h-4 w-4 ${active ? 'text-emerald-400' : 'text-slate-400'}`} />
                    {tab.label}
                  </button>
                );
              })}
            </nav>

            {/* TAB 1: DASHBOARD */}
            {activeTab === 'dashboard' && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <div className="lg:col-span-8 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">
                        Visualisasi Tren & Prediksi Omzet
                      </h2>
                      <p className="text-xs text-slate-500">
                        Prediksi dihitung tanggal per tanggal oleh {data.best_model_name} dengan faktor akhir pekan, gajian, & ekonomi Surabaya.
                      </p>
                    </div>
                    <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs font-semibold">
                      {[
                        { id: '7d', label: '7 Hari' },
                        { id: '30d', label: '30 Hari' },
                        { id: '12m', label: '12 Bulan' },
                      ].map((h) => (
                        <button
                          key={h.id}
                          onClick={() => setChartHorizon(h.id as '7d' | '30d' | '12m')}
                          className={`rounded-lg px-3 py-1.5 transition ${
                            chartHorizon === h.id
                              ? 'bg-white text-slate-900 shadow-sm'
                              : 'text-slate-600 hover:text-slate-900'
                          }`}
                        >
                          {h.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  <RevenueChart
                    horizon={chartHorizon}
                    recentActual={fc.recent_actual_14d}
                    daily7d={fc.daily_7d}
                    daily30d={fc.daily_30d}
                    monthly12m={fc.monthly_12m}
                  />
                </div>

                <div className="lg:col-span-4 space-y-6">
                  <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-900/5">
                    <div className="flex items-center justify-between mb-3.5">
                      <h3 className="text-sm font-bold text-slate-900">Pola Penjualan per Hari</h3>
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700">
                        Akhir pekan {formatPct(data.data_quality_report.weekend_vs_weekday_lift_pct)}
                      </span>
                    </div>
                    <DayPatternChart data={data.day_of_week_pattern} />
                  </div>

                  <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-900/5">
                    <div className="flex items-center gap-2 mb-3">
                      <AlertTriangle className="h-4 w-4 text-amber-500" />
                      <h3 className="text-sm font-bold text-slate-900">Revenue Alert</h3>
                    </div>
                    <div className="space-y-2.5">
                      {data.revenue_alerts.map((al, i) => (
                        <div
                          key={i}
                          className={`rounded-xl border p-3.5 text-xs ${
                            al.level === 'KRITIS'
                              ? 'border-rose-200 bg-rose-50/70'
                              : al.level === 'WASPADA'
                              ? 'border-amber-200 bg-amber-50/70'
                              : 'border-emerald-200 bg-emerald-50/70'
                          }`}
                        >
                          <div className="flex items-center justify-between font-bold">
                            <span>{al.judul}</span>
                            <span className="uppercase text-[10px]">{al.level}</span>
                          </div>
                          <p className="mt-1 text-slate-700 leading-relaxed">{al.detail}</p>
                          <p className="mt-1.5 font-semibold text-slate-800">
                            Saran cepat: {al.rekomendasi_cepat}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Business Advisor LLM Card */}
                <div className="lg:col-span-12 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-100 text-purple-700">
                        <Sparkles className="h-4 w-4" />
                      </div>
                      <div>
                        <h2 className="text-base font-bold text-slate-900">
                          Analisis & Rekomendasi Strategis (Agent 4: Business Advisor)
                        </h2>
                        <p className="text-xs text-slate-500">
                          Berbasis bukti gabungan Agent 1–3 · Mesin AI: {data.business_advice.sumber_ai}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2 mb-5">
                    <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-4">
                      <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                        Ringkasan Eksekutif
                      </div>
                      <p className="text-sm text-slate-800 leading-relaxed">
                        {data.business_advice.ringkasan_eksekutif}
                      </p>
                    </div>
                    <div className="rounded-2xl bg-indigo-50/60 border border-indigo-200/80 p-4">
                      <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 mb-1.5">
                        Mengapa Omzet Diprediksi {fc.tren_prediksi}?
                      </div>
                      <p className="text-sm text-slate-800 leading-relaxed">
                        {data.business_advice.alasan_prediksi}
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    {data.business_advice.rekomendasi_strategis.map((rec, idx) => (
                      <div
                        key={idx}
                        className="rounded-2xl border border-slate-200 bg-white p-4 flex flex-col justify-between hover:border-emerald-300 hover:shadow-sm transition"
                      >
                        <div>
                          <span className="inline-block rounded-lg bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700 mb-2">
                            {rec.kategori}
                          </span>
                          <h4 className="text-sm font-bold text-slate-900 mb-1.5">{rec.judul}</h4>
                          <p className="text-xs text-slate-600 leading-relaxed">{rec.aksi}</p>
                        </div>
                        <div className="mt-3 pt-2.5 border-t border-slate-100 text-[11px] font-semibold text-emerald-700">
                          Dampak: {rec.dampak_diharapkan}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 2: SIMULATION & WHAT-IF */}
            {activeTab === 'simulation' && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <div className="lg:col-span-5 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <h2 className="text-base font-bold text-slate-900 mb-1">
                    Economic Impact Simulation
                  </h2>
                  <p className="text-xs text-slate-500 mb-4">
                    Bandingkan proyeksi omzet Surabaya di bawah tiga skenario kondisi pasar.
                  </p>
                  <div className="space-y-3">
                    {data.scenario_simulation.map((sc) => {
                      const badge =
                        sc.skenario === 'Optimistis'
                          ? 'bg-emerald-100 text-emerald-800'
                          : sc.skenario === 'Pesimistis'
                          ? 'bg-rose-100 text-rose-800'
                          : 'bg-blue-100 text-blue-800';
                      return (
                        <div key={sc.skenario} className="rounded-xl border border-slate-200 p-4">
                          <div className="flex items-center justify-between mb-1">
                            <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${badge}`}>
                              {sc.skenario} (×{sc.faktor_pengali.toFixed(2)})
                            </span>
                          </div>
                          <p className="text-xs text-slate-600 mb-3">{sc.kondisi}</p>
                          <div className="grid grid-cols-3 gap-2 text-xs tabular-nums">
                            <div className="rounded-lg bg-slate-50 p-2">
                              <div className="text-slate-500">7 Hari</div>
                              <div className="font-bold text-slate-900">{formatRupiahCompact(sc.omzet_7_hari)}</div>
                            </div>
                            <div className="rounded-lg bg-slate-50 p-2">
                              <div className="text-slate-500">30 Hari</div>
                              <div className="font-bold text-slate-900">{formatRupiahCompact(sc.omzet_30_hari)}</div>
                            </div>
                            <div className="rounded-lg bg-slate-50 p-2">
                              <div className="text-slate-500">12 Bulan</div>
                              <div className="font-bold text-slate-900">{formatRupiahCompact(sc.omzet_12_bulan)}</div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="lg:col-span-7 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">
                        What-If Business Simulator
                      </h2>
                      <p className="text-xs text-slate-500">
                        Geser asumsi biaya bahan baku, pelanggan, promo, atau hari buka untuk melihat perubahan omzet & margin.
                      </p>
                    </div>
                    {whatIfLoading && <Loader2 className="h-4 w-4 animate-spin text-emerald-600" />}
                  </div>

                  <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 mb-6">
                    <div className="rounded-xl border border-slate-200 p-4">
                      <div className="flex justify-between text-xs font-semibold mb-2">
                        <span>Perubahan Harga Bahan Baku</span>
                        <span className="text-amber-700 tabular-nums">{formatPct(rawMatChg)}</span>
                      </div>
                      <input
                        type="range"
                        min={-20}
                        max={40}
                        step={1}
                        value={rawMatChg}
                        onChange={(e) => {
                          const v = Number(e.target.value);
                          setRawMatChg(v);
                          applyWhatIf(v, custChg, promoBoost, opDaysOverride);
                        }}
                        className="w-full accent-emerald-600"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                        <span>-20%</span>
                        <span>0%</span>
                        <span>+40%</span>
                      </div>
                    </div>

                    <div className="rounded-xl border border-slate-200 p-4">
                      <div className="flex justify-between text-xs font-semibold mb-2">
                        <span>Perubahan Jumlah Pelanggan</span>
                        <span className="text-blue-700 tabular-nums">{formatPct(custChg)}</span>
                      </div>
                      <input
                        type="range"
                        min={-30}
                        max={40}
                        step={1}
                        value={custChg}
                        onChange={(e) => {
                          const v = Number(e.target.value);
                          setCustChg(v);
                          applyWhatIf(rawMatChg, v, promoBoost, opDaysOverride);
                        }}
                        className="w-full accent-emerald-600"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                        <span>-30%</span>
                        <span>0%</span>
                        <span>+40%</span>
                      </div>
                    </div>

                    <div className="rounded-xl border border-slate-200 p-4">
                      <div className="flex justify-between text-xs font-semibold mb-2">
                        <span>Dampak Promosi / Bundling</span>
                        <span className="text-emerald-700 tabular-nums">{formatPct(promoBoost)}</span>
                      </div>
                      <input
                        type="range"
                        min={0}
                        max={30}
                        step={1}
                        value={promoBoost}
                        onChange={(e) => {
                          const v = Number(e.target.value);
                          setPromoBoost(v);
                          applyWhatIf(rawMatChg, custChg, v, opDaysOverride);
                        }}
                        className="w-full accent-emerald-600"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                        <span>0%</span>
                        <span>+15%</span>
                        <span>+30%</span>
                      </div>
                    </div>

                    <div className="rounded-xl border border-slate-200 p-4">
                      <div className="flex justify-between text-xs font-semibold mb-2">
                        <span>Hari Operasional / Minggu</span>
                        <span className="text-slate-800 tabular-nums">{opDaysOverride} hari</span>
                      </div>
                      <input
                        type="range"
                        min={1}
                        max={7}
                        step={1}
                        value={opDaysOverride}
                        onChange={(e) => {
                          const v = Number(e.target.value);
                          setOpDaysOverride(v);
                          applyWhatIf(rawMatChg, custChg, promoBoost, v);
                        }}
                        className="w-full accent-emerald-600"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                        <span>1 hr</span>
                        <span>4 hr</span>
                        <span>7 hr</span>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4">
                      <div className="text-xs font-semibold text-slate-500">Simulasi Omzet 30 Hari</div>
                      <div className="mt-1 text-2xl font-extrabold text-slate-900 tabular-nums">
                        {formatRupiah(data.what_if_results.omzet_30_hari_simulasi)}
                      </div>
                      <div className="mt-1 text-xs tabular-nums">
                        Baseline: {formatRupiah(data.what_if_results.omzet_30_hari_baseline)}{' '}
                        <span
                          className={`font-bold ${
                            data.what_if_results.selisih_30_hari_rp >= 0
                              ? 'text-emerald-700'
                              : 'text-rose-700'
                          }`}
                        >
                          ({formatPct(data.what_if_results.selisih_30_hari_pct)})
                        </span>
                      </div>
                    </div>

                    <div className="rounded-2xl bg-emerald-50/70 border border-emerald-200 p-4">
                      <div className="text-xs font-semibold text-emerald-800">Estimasi Margin Kotor 30 Hari</div>
                      <div className="mt-1 text-2xl font-extrabold text-emerald-900 tabular-nums">
                        {formatRupiah(data.what_if_results.margin_30_hari_simulasi)}
                      </div>
                      <div className="mt-1 text-xs text-emerald-800 tabular-nums">
                        Selisih Margin:{' '}
                        <span className="font-bold">
                          {data.what_if_results.selisih_margin_30_hari_rp >= 0 ? '+' : ''}
                          {formatRupiah(data.what_if_results.selisih_margin_30_hari_rp)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* TAB 3: ECONOMY, ML MODELS & DATA AUDIT */}
            {activeTab === 'economy' && (
              <div className="space-y-6">
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                  <div className="lg:col-span-7 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <h2 className="text-base font-bold text-slate-900">
                        Agent 3: Indikator Ekonomi Surabaya & Jawa Timur
                      </h2>
                      <span className="text-[11px] font-semibold text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-0.5 rounded-full">
                        {data.economic_analysis.macro_indicators.periode_data}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 mb-4">
                      {data.economic_analysis.category_focus_note}
                    </p>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4 text-xs">
                      {[
                        { label: 'BI-Rate', val: `${data.economic_analysis.macro_indicators.bi_rate_pct}%` },
                        { label: 'Inflasi Nasional (yoy)', val: `${data.economic_analysis.macro_indicators.inflasi_nasional_yoy_pct}%` },
                        { label: 'Volatile Food (yoy)', val: `${data.economic_analysis.macro_indicators.inflasi_volatile_food_yoy_pct}%` },
                        { label: 'Inflasi Surabaya / Jatim', val: `${data.economic_analysis.macro_indicators.inflasi_regional_yoy_pct}%` },
                        { label: 'Pertumbuhan Ekonomi', val: `${data.economic_analysis.macro_indicators.pertumbuhan_ekonomi_yoy_pct}%` },
                        { label: 'Skor Daya Beli', val: `${data.economic_analysis.purchasing_power_score}/100` },
                      ].map((m) => (
                        <div key={m.label} className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                          <div className="text-slate-500">{m.label}</div>
                          <div className="text-base font-extrabold text-slate-900 mt-0.5 tabular-nums">{m.val}</div>
                        </div>
                      ))}
                    </div>

                    <div className="text-xs font-bold text-slate-700 mb-2">
                      Komoditas Biaya Utama Kategori {data.kategori}
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-3">
                      {data.economic_analysis.relevant_commodities.map((c) => (
                        <div key={c.nama} className="rounded-xl border border-slate-200 p-3 text-xs">
                          <div className="font-semibold text-slate-800">{c.nama}</div>
                          <div className="mt-1 text-sm font-bold text-slate-900 tabular-nums">
                            {c.harga > 500 ? formatRupiah(c.harga) : c.harga}
                          </div>
                          <div className="mt-0.5 text-[11px] text-slate-500">
                            30H:{' '}
                            <span className={c.perubahan_30h_pct > 0 ? 'text-rose-600 font-semibold' : 'text-emerald-600 font-semibold'}>
                              {formatPct(c.perubahan_30h_pct)}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>

                    <p className="text-[11px] text-slate-500 italic">
                      Catatan metodologis: {data.economic_analysis.macro_indicators.granularity_note}
                    </p>
                  </div>

                  <div className="lg:col-span-5 rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                    <div className="flex items-center gap-2 mb-2">
                      <Cpu className="h-4 w-4 text-emerald-600" />
                      <h2 className="text-base font-bold text-slate-900">
                        Agent 2: Evaluasi Model ML
                      </h2>
                    </div>
                    <p className="text-xs text-slate-500 mb-4">
                      Perbandingan performa pada data uji temporal (MAE, RMSE, MAPE). Model terbaik dipilih otomatis.
                    </p>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-slate-200 text-left text-slate-500">
                            <th className="pb-2 font-semibold">Algoritma</th>
                            <th className="pb-2 text-right font-semibold">MAE</th>
                            <th className="pb-2 text-right font-semibold">RMSE</th>
                            <th className="pb-2 text-right font-semibold">MAPE</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 tabular-nums">
                          {data.model_comparison.map((m) => {
                            const isBest = m.model === data.best_model_name;
                            return (
                              <tr key={m.model} className={isBest ? 'bg-emerald-50/70 font-semibold' : ''}>
                                <td className="py-2.5 pr-2">
                                  <div className="flex items-center gap-1.5">
                                    <span>{m.model}</span>
                                    {isBest && (
                                      <span className="rounded bg-emerald-600 px-1.5 py-0.5 text-[10px] text-white">
                                        Terbaik
                                      </span>
                                    )}
                                  </div>
                                </td>
                                <td className="py-2.5 text-right">{formatRupiah(m.mae)}</td>
                                <td className="py-2.5 text-right">{formatRupiah(m.rmse)}</td>
                                <td className="py-2.5 text-right">{m.mape_pct.toFixed(2)}%</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>

                    {data.economic_analysis.upcoming_30d_holidays.length > 0 && (
                      <div className="mt-4 rounded-xl bg-blue-50 border border-blue-200 p-3 text-xs">
                        <div className="font-bold text-blue-900 mb-1">Hari Besar 30 Hari Ke Depan</div>
                        {data.economic_analysis.upcoming_30d_holidays.map((h) => (
                          <div key={h.tanggal} className="text-blue-800">
                            • {h.tanggal}: {h.nama}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex items-center gap-2 mb-3">
                    <FileSpreadsheet className="h-4 w-4 text-blue-600" />
                    <h2 className="text-base font-bold text-slate-900">
                      Agent 1: Laporan Pembersihan & Audit Anomali Data (LangChain RunnableLambda)
                    </h2>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4 text-xs">
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-slate-500">Total Hari Bersih</div>
                      <div className="text-lg font-extrabold">{data.data_quality_report.total_clean_rows}</div>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-slate-500">Tanggal Kosong Dipulihkan</div>
                      <div className="text-lg font-extrabold">{data.data_quality_report.missing_dates_detected.length}</div>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-slate-500">Baris Diimputasi</div>
                      <div className="text-lg font-extrabold">{data.data_quality_report.imputed_rows}</div>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-slate-500">Duplikat Dihapus</div>
                      <div className="text-lg font-extrabold">{data.data_quality_report.duplicate_removed}</div>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-slate-500">Anomali Terdeteksi</div>
                      <div className="text-lg font-extrabold">{data.data_quality_report.anomalies_count}</div>
                    </div>
                  </div>

                  {data.anomalies.length > 0 && (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-slate-200 text-left text-slate-500">
                            <th className="pb-2">Tanggal</th>
                            <th className="pb-2">Hari</th>
                            <th className="pb-2">Tipe</th>
                            <th className="pb-2 text-right">Omzet</th>
                            <th className="pb-2 text-right">Z-Score</th>
                            <th className="pb-2 pl-4">Keterangan</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {data.anomalies.map((an, i) => (
                            <tr key={i}>
                              <td className="py-2 font-medium">{an.tanggal}</td>
                              <td className="py-2">{an.hari}</td>
                              <td className="py-2">
                                <span
                                  className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                                    an.tipe === 'LONJAKAN'
                                      ? 'bg-emerald-100 text-emerald-700'
                                      : 'bg-rose-100 text-rose-700'
                                  }`}
                                >
                                  {an.tipe}
                                </span>
                              </td>
                              <td className="py-2 text-right font-semibold tabular-nums">
                                {formatRupiah(an.omzet)}
                              </td>
                              <td className="py-2 text-right tabular-nums">{an.z_score}</td>
                              <td className="py-2 pl-4 text-slate-600">{an.keterangan}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 4: MULTI-AGENT ORCHESTRATION */}
            {activeTab === 'orchestration' && (
              <div className="space-y-6">
                <div className="rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">
                        Visualisasi Workflow LangGraph (Supervisor + 4 Specialist Agents)
                      </h2>
                      <p className="text-xs text-slate-500">
                        Status sistem akhir: <span className="font-bold text-emerald-700">{data.status_sistem}</span>
                      </p>
                    </div>
                  </div>
                  <AgentGraphDiagram trace={data.agent_trace} statusSistem={data.status_sistem} />
                </div>

                <div className="rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <h3 className="text-sm font-bold text-slate-900 mb-4 flex items-center gap-2">
                    <Activity className="h-4 w-4 text-indigo-600" />
                    Jejak Eksekusi & Komunikasi Antar-Agen
                  </h3>
                  <div className="space-y-3">
                    {data.agent_trace.map((step) => (
                      <div
                        key={step.step}
                        className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs"
                      >
                        <div className="flex items-start gap-3">
                          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-[11px] font-bold text-white">
                            {step.step}
                          </span>
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-bold text-slate-900">{step.agent}</span>
                              <span className="text-slate-500">({step.role})</span>
                            </div>
                            <p className="mt-1 text-slate-700">{step.summary}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                            {step.status}
                          </span>
                          <span className="text-slate-500 tabular-nums">{step.duration_ms} ms</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-2xl bg-white p-5 sm:p-6 shadow-sm ring-1 ring-slate-900/5">
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">
                        Evaluasi Batch Seluruh UMKM Surabaya (Graph `umkm_batch`)
                      </h3>
                      <p className="text-xs text-slate-500">
                        Jalankan orkestrasi untuk seluruh 5 UMKM Surabaya sekaligus.
                      </p>
                    </div>
                    <button
                      onClick={loadBatchOverview}
                      disabled={batchLoading}
                      className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
                    >
                      {batchLoading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                      Jalankan Batch 5 UMKM Surabaya
                    </button>
                  </div>
                  {batchData && (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="border-b border-slate-200 text-left text-slate-500">
                            <th className="pb-2">Nama UMKM</th>
                            <th className="pb-2">Kategori</th>
                            <th className="pb-2">Kota</th>
                            <th className="pb-2">Model Terbaik</th>
                            <th className="pb-2 text-right">Prediksi 7H</th>
                            <th className="pb-2 text-right">Prediksi 30H</th>
                            <th className="pb-2 text-right">Prediksi 12B</th>
                            <th className="pb-2 pl-3">Alert</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 tabular-nums">
                          {batchData.hasil.map((row) => (
                            <tr key={row.nama_umkm}>
                              <td className="py-2.5 font-semibold text-slate-900">{row.nama_umkm}</td>
                              <td className="py-2.5">{row.kategori}</td>
                              <td className="py-2.5">{row.lokasi}</td>
                              <td className="py-2.5">{row.best_model}</td>
                              <td className="py-2.5 text-right">{formatRupiah(row.prediksi_7_hari)}</td>
                              <td className="py-2.5 text-right font-semibold">{formatRupiah(row.prediksi_30_hari)}</td>
                              <td className="py-2.5 text-right">{formatRupiahCompact(row.prediksi_12_bulan)}</td>
                              <td className="py-2.5 pl-3">
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                    row.alert_level === 'AMAN'
                                      ? 'bg-emerald-100 text-emerald-700'
                                      : 'bg-amber-100 text-amber-700'
                                  }`}
                                >
                                  {row.alert_level}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 5: AI BUSINESS CONSULTATION */}
            {activeTab === 'consult' && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <div className="lg:col-span-4 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-900/5 space-y-4">
                  <div className="flex items-center gap-2">
                    <Bot className="h-5 w-5 text-emerald-600" />
                    <h2 className="text-base font-bold text-slate-900">Konteks Data Surabaya Aktif</h2>
                  </div>
                  <p className="text-xs text-slate-600">
                    Konsultan Groq AI menjawab pertanyaan berbasis data riil usaha Anda:
                  </p>
                  <ul className="space-y-2 text-xs text-slate-700">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      Profil: {data.nama_umkm} ({data.kategori} · Surabaya)
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      Proyeksi 30H: {formatRupiah(fc.prediksi_30_hari)}
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      Inflasi Surabaya: {data.economic_analysis.macro_indicators.inflasi_regional_yoy_pct}%
                    </li>
                  </ul>
                  <div className="pt-2 border-t border-slate-100">
                    <div className="text-xs font-bold text-slate-700 mb-2">Contoh Pertanyaan Cepat</div>
                    <div className="space-y-2">
                      {[
                        'Bagaimana cara meningkatkan omzet bulan depan?',
                        'Kapan waktu terbaik menambah stok bahan baku?',
                        'Apa strategi jika harga bahan baku naik 15%?',
                      ].map((q) => (
                        <button
                          key={q}
                          onClick={() => sendConsult(q)}
                          className="w-full flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-left text-xs font-medium text-slate-700 hover:bg-emerald-50 hover:border-emerald-200 transition"
                        >
                          <span>{q}</span>
                          <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="lg:col-span-8 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-900/5 flex flex-col h-[520px]">
                  <div className="flex-1 overflow-y-auto space-y-3 pr-1">
                    {chatHistory.map((m, idx) => (
                      <div
                        key={idx}
                        className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                      >
                        <div
                          className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
                            m.role === 'user'
                              ? 'bg-slate-900 text-white'
                              : 'bg-slate-100 text-slate-800 border border-slate-200'
                          }`}
                        >
                          {m.content}
                        </div>
                      </div>
                    ))}
                    {chatLoading && (
                      <div className="flex justify-start">
                        <div className="rounded-2xl bg-slate-100 border border-slate-200 px-4 py-2.5 text-xs text-slate-500 inline-flex items-center gap-2">
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          Konsultan Groq sedang menganalisis data usaha Anda...
                        </div>
                      </div>
                    )}
                  </div>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      sendConsult();
                    }}
                    className="mt-4 flex gap-2 border-t border-slate-100 pt-3"
                  >
                    <input
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Tanyakan strategi peningkatan omzet, promo, atau manajemen stok..."
                      className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-emerald-500 focus:outline-none"
                    />
                    <button
                      type="submit"
                      disabled={chatLoading || !chatInput.trim()}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <Send className="h-4 w-4" />
                      Kirim
                    </button>
                  </form>
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
