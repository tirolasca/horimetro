export const nf = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });

export const fmtDate = (iso: string | null) =>
  iso ? new Date(iso + "T12:00:00").toLocaleDateString("pt-BR") : "sem ritmo";

export const todayISO = () => new Date().toISOString().slice(0, 10);

/** Dígitos do horímetro; cresce além de 5 casas em vez de truncar o valor. */
export function odometerDigits(value: number, minDigits = 5): string[] {
  const safe = Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0;
  return String(safe).padStart(minDigits, "0").split("");
}
