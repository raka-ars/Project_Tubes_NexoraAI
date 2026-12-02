import React from 'react';
import { DailyForecastItem, MonthlyForecastItem } from '../types';
import { formatRupiah, formatRupiahCompact } from '../utils/format';

interface RevenueChartProps {
  horizon: '7d' | '30d' | '12m';
  recentActual: { tanggal: string; hari: string; omzet_aktual: number }[];
  daily7d: DailyForecastItem[];
  daily30d: DailyForecastItem[];
  monthly12m: MonthlyForecastItem[];
}

export const RevenueChart: React.FC<RevenueChartProps> = ({
  horizon,
  recentActual,
  daily7d,
  daily30d,
  monthly12m,
}) => {
  const [hoverIdx, setHoverIdx] = React.useState<number | null>(null);

  const points = React.useMemo(() => {
    if (horizon === '12m') {
      return monthly12m.map((m) => ({
        label: m.label,
        sublabel: m.periode,
        actual: null as number | null,
        forecast: m.prediksi_omzet,
        low: m.batas_bawah,
        high: m.batas_atas,
      }));
    }

    const actualSlice = horizon === '7d' ? recentActual.slice(-7) : recentActual.slice(-10);
    const predSlice = horizon === '7d' ? daily7d : daily30d;

    const actPts = actualSlice.map((a) => ({
      label: a.tanggal.slice(5),
      sublabel: `${a.hari}, ${a.tanggal}`,
      actual: a.omzet_aktual,
      forecast: null as number | null,
      low: null as number | null,
      high: null as number | null,
    }));

    const predPts = predSlice.map((p) => ({
      label: p.tanggal.slice(5),
      sublabel: `${p.hari}, ${p.tanggal}${p.hari_libur ? ' • Hari Libur' : ''}`,
      actual: null as number | null,
      forecast: p.prediksi_omzet,
      low: p.batas_bawah,
      high: p.batas_atas,
    }));

    return [...actPts, ...predPts];
  }, [horizon, recentActual, daily7d, daily30d, monthly12m]);

  if (points.length === 0) return null;

  const width = 760;
  const height = 290;
  const padL = 72;
  const padR = 24;
  const padT = 26;
  const padB = 38;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxVal = Math.max(
    10000,
    ...points.map((p) => Math.max(p.actual ?? 0, p.high ?? p.forecast ?? 0))
  );
  const yMax = maxVal * 1.14;

  const xAt = (i: number) =>
    padL + (points.length === 1 ? plotW / 2 : (i / (points.length - 1)) * plotW);
  const yAt = (v: number) => padT + plotH - (v / yMax) * plotH;

  const actualIndices = points
    .map((p, i) => (p.actual !== null ? i : -1))
    .filter((i) => i >= 0);
  const predIndices = points
    .map((p, i) => (p.forecast !== null ? i : -1))
    .filter((i) => i >= 0);

  const actualPath = actualIndices
    .map((i, idx) => `${idx === 0 ? 'M' : 'L'} ${xAt(i).toFixed(1)} ${yAt(points[i].actual!).toFixed(1)}`)
    .join(' ');

  const actualArea =
    actualIndices.length > 1
      ? `${actualPath} L ${xAt(actualIndices[actualIndices.length - 1]).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xAt(actualIndices[0]).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`
      : '';

  const bridgeIdx = actualIndices.length > 0 ? [actualIndices[actualIndices.length - 1], ...predIndices] : predIndices;
  const forecastPath = bridgeIdx
    .map((i, idx) => {
      const val = points[i].forecast ?? points[i].actual ?? 0;
      return `${idx === 0 ? 'M' : 'L'} ${xAt(i).toFixed(1)} ${yAt(val).toFixed(1)}`;
    })
    .join(' ');

  const forecastArea =
    bridgeIdx.length > 1
      ? `${forecastPath} L ${xAt(bridgeIdx[bridgeIdx.length - 1]).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xAt(bridgeIdx[0]).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`
      : '';

  const bandPoly =
    predIndices.length > 1
      ? [
          ...predIndices.map((i) => `${xAt(i).toFixed(1)},${yAt(points[i].high ?? points[i].forecast!).toFixed(1)}`),
          ...[...predIndices].reverse().map((i) => `${xAt(i).toFixed(1)},${yAt(points[i].low ?? points[i].forecast!).toFixed(1)}`),
        ].join(' ')
      : '';

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => Math.round((yMax * t) / 1000) * 1000);
  const xStep = points.length > 18 ? 4 : points.length > 10 ? 2 : 1;
  const splitIdx = actualIndices.length > 0 ? actualIndices[actualIndices.length - 1] : null;
  const activePoint = hoverIdx !== null ? points[hoverIdx] : null;

  return (
    <div className="relative w-full">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto overflow-visible select-none">
        <defs>
          <linearGradient id="actualGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3b82f6" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#3b82f6" stopOpacity="0.01" />
          </linearGradient>
          <linearGradient id="forecastGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.24" />
            <stop offset="100%" stopColor="#10b981" stopOpacity="0.01" />
          </linearGradient>
        </defs>

        {yTicks.map((tv, idx) => (
          <g key={idx}>
            <line
              x1={padL}
              y1={yAt(tv)}
              x2={width - padR}
              y2={yAt(tv)}
              stroke="#e2e8f0"
              strokeDasharray="3 4"
            />
            <text
              x={padL - 10}
              y={yAt(tv) + 4}
              textAnchor="end"
              className="fill-slate-400 text-[11px] font-medium"
            >
              {formatRupiahCompact(tv)}
            </text>
          </g>
        ))}

        {splitIdx !== null && horizon !== '12m' && (
          <g>
            <line
              x1={xAt(splitIdx)}
              y1={padT}
              x2={xAt(splitIdx)}
              y2={padT + plotH}
              stroke="#94a3b8"
              strokeWidth="1.2"
              strokeDasharray="4 4"
            />
            <text
              x={xAt(splitIdx)}
              y={padT - 8}
              textAnchor="middle"
              className="fill-slate-500 text-[10px] font-semibold"
            >
              Mulai Prediksi
            </text>
          </g>
        )}

        {actualArea && <path d={actualArea} fill="url(#actualGrad)" />}
        {forecastArea && <path d={forecastArea} fill="url(#forecastGrad)" />}
        {bandPoly && <polygon points={bandPoly} fill="rgba(16, 185, 129, 0.12)" />}

        {actualPath && (
          <path d={actualPath} fill="none" stroke="#2563eb" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
        )}

        {forecastPath && (
          <path
            d={forecastPath}
            fill="none"
            stroke="#059669"
            strokeWidth="2.8"
            strokeDasharray={horizon === '12m' ? undefined : '6 4'}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}

        {hoverIdx !== null && (
          <line
            x1={xAt(hoverIdx)}
            y1={padT}
            x2={xAt(hoverIdx)}
            y2={padT + plotH}
            stroke="#0f172a"
            strokeOpacity="0.18"
            strokeWidth="1.5"
          />
        )}

        {points.map((p, i) => {
          const val = p.forecast ?? p.actual ?? 0;
          const isPred = p.forecast !== null;
          return (
            <g key={i}>
              {i % xStep === 0 && (
                <text
                  x={xAt(i)}
                  y={height - 10}
                  textAnchor="middle"
                  className="fill-slate-400 text-[10px] font-medium"
                >
                  {p.label}
                </text>
              )}
              <circle
                cx={xAt(i)}
                cy={yAt(val)}
                r={hoverIdx === i ? 6.5 : 3.5}
                fill={isPred ? '#059669' : '#2563eb'}
                stroke="#ffffff"
                strokeWidth="2"
              />
              <rect
                x={xAt(i) - plotW / (points.length * 2)}
                y={padT}
                width={Math.max(12, plotW / points.length)}
                height={plotH}
                fill="transparent"
                onMouseEnter={() => setHoverIdx(i)}
                onMouseLeave={() => setHoverIdx(null)}
              />
            </g>
          );
        })}
      </svg>

      {activePoint ? (
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200/80 bg-emerald-50/70 px-3.5 py-2 text-xs">
          <span className="font-bold text-slate-800">{activePoint.sublabel}</span>
          <div className="flex items-center gap-4 tabular-nums">
            {activePoint.actual !== null && (
              <span className="text-blue-700 font-bold">
                Aktual: {formatRupiah(activePoint.actual)}
              </span>
            )}
            {activePoint.forecast !== null && (
              <>
                <span className="text-emerald-700 font-bold">
                  Prediksi: {formatRupiah(activePoint.forecast)}
                </span>
                <span className="text-slate-600">
                  Rentang: {formatRupiah(activePoint.low)} – {formatRupiah(activePoint.high)}
                </span>
              </>
            )}
          </div>
        </div>
      ) : (
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <div className="flex flex-wrap items-center gap-5">
            {horizon !== '12m' && (
              <span className="inline-flex items-center gap-1.5 font-medium">
                <span className="h-2.5 w-2.5 rounded-full bg-blue-600" />
                Omzet Aktual Historis
              </span>
            )}
            <span className="inline-flex items-center gap-1.5 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />
              Prediksi Model ML
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium">
              <span className="h-2.5 w-5 rounded bg-emerald-500/20 border border-emerald-500/40" />
              Rentang Ketidakpastian
            </span>
          </div>
          <span className="text-[11px] text-slate-400">Arahkan kursor ke titik grafik untuk detail</span>
        </div>
      )}
    </div>
  );
};
