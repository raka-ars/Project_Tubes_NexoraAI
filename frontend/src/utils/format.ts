export function formatRupiah(value: number | undefined | null): string {
  const num = Number(value ?? 0);
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(num);
}

export function formatRupiahCompact(value: number | undefined | null): string {
  const num = Number(value ?? 0);
  if (Math.abs(num) >= 1_000_000_000) {
    return `Rp${(num / 1_000_000_000).toFixed(2).replace('.', ',')} M`;
  }
  if (Math.abs(num) >= 1_000_000) {
    return `Rp${(num / 1_000_000).toFixed(1).replace('.', ',')} jt`;
  }
  if (Math.abs(num) >= 1_000) {
    return `Rp${(num / 1_000).toFixed(0)} rb`;
  }
  return `Rp${num.toFixed(0)}`;
}

export function formatPct(val: number | undefined | null): string {
  const n = Number(val ?? 0);
  return `${n >= 0 ? '+' : ''}${n.toFixed(1)}%`;
}
