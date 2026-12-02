import React from 'react';
import { formatRupiahCompact } from '../utils/format';

interface DayPatternProps {
  data: {
    hari: string;
    rata_rata_omzet: number;
    rata_rata_transaksi: number;
  }[];
}

export const DayPatternChart: React.FC<DayPatternProps> = ({ data }) => {
  if (!data || data.length === 0) return null;
  const maxVal = Math.max(1000, ...data.map((d) => d.rata_rata_omzet));

  return (
    <div className="space-y-2.5">
      {data.map((d) => {
        const pct = Math.max(4, (d.rata_rata_omzet / maxVal) * 100);
        const isPeak = d.rata_rata_omzet === maxVal && maxVal > 0;
        const isWeekend = d.hari === 'Sabtu' || d.hari === 'Minggu';
        return (
          <div key={d.hari} className="grid grid-cols-12 items-center gap-2 text-xs">
            <div className="col-span-3 flex items-center gap-1.5">
              <span className={`font-semibold ${isPeak ? 'text-emerald-700' : 'text-slate-700'}`}>
                {d.hari.slice(0, 3)}
              </span>
              {isPeak && (
                <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[9px] font-bold text-emerald-700">
                  Puncak
                </span>
              )}
            </div>
            <div className="col-span-6 h-3 rounded-full bg-slate-100 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  d.rata_rata_omzet === 0
                    ? 'bg-slate-300'
                    : isPeak
                    ? 'bg-gradient-to-r from-emerald-500 to-teal-500'
                    : isWeekend
                    ? 'bg-emerald-400'
                    : 'bg-blue-500/85'
                }`}
                style={{ width: `${d.rata_rata_omzet === 0 ? 0 : pct}%` }}
              />
            </div>
            <span className="col-span-3 text-right font-bold text-slate-700 tabular-nums">
              {d.rata_rata_omzet === 0 ? 'Tutup' : formatRupiahCompact(d.rata_rata_omzet)}
            </span>
          </div>
        );
      })}
    </div>
  );
};
